# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Compare the classes and methods of a PlantUML class diagram with the source files that implement them, as JSON.

A diagram class is found when a source file declares it (class, interface, type, enum, struct,
trait, object, function, def, or a top-level const, let, var) under exactly the same name, or under
the name of its factory (`createX`, `makeX`, `buildX`, `newX`, ignoring letter case). Local variables
do not count: `const skill` inside a function is not the interface `Skill`. A class with the stereotype
<<module>> stands for a file of plain functions and is found by file name, ignoring case and
separators (`ChatFormat` is `chat-format.ts`).
A method is found when its name is followed by `(`, `<`, `:` or `=` in a file that declares its
class. Constructors (<<create>>) and members marked <<unsupported>> are not checked.
Names only are compared: signatures, relations and behaviour stay with the reader.

Output keys: classes_not_in_code, methods_not_in_code, code_types_not_in_diagram (classes,
interfaces and enums declared in the given files but absent from the diagram), located.
Exit codes: 0 compared (findings are data); 2 bad arguments or unreadable file.

Usage:
    uv run scripts/code_match.py --puml <dir>/04-design-class.clean.puml --src backend/src/role.ts backend/src/skill
"""
import argparse
import json
import re
import sys
from pathlib import Path

SOURCE_SUFFIXES = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".py", ".java", ".kt", ".cs",
    ".go", ".rs", ".rb", ".php", ".swift", ".scala",
}
CLASS_DEF = re.compile(
    r'^(?:abstract\s+class|abstract|class|interface|enum)\s+(?P<name>"[^"]+"|[\w$.]+)(?P<rest>.*)$'
)
MARKUP = re.compile(r"</?(?:b|i|u|s|color(?::[^>]*)?)>")
METHOD = re.compile(r"(?P<name>[\w$]+)\s*\(")
DECLARATION = re.compile(
    r"(?:\b(?P<kind>class|interface|type|enum|struct|trait|object|function|def|func|fn)"
    r"|^(?:export\s+)?(?P<binding>const|let|var))"
    r"\s*\*?\s+(?P<name>[A-Za-z_$][\w$]*)",
    re.MULTILINE,
)
COMMENT = re.compile(r"/\*.*?\*/|(?<![:\"'])//[^\n]*", re.DOTALL)
FACTORY_PREFIXES = ("", "create", "make", "build", "new")
DIAGRAM_KINDS = {"class", "interface", "enum"}


def _key(name: str) -> str:
    return re.sub(r"[^0-9a-z]", "", name.lower())


def parse_diagram(text: str) -> list[dict]:
    classes, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i].strip()
        i += 1
        # Note bodies hold pseudocode and prose that may look like a class definition.
        if re.match(r"^note\b", line) and ":" not in line and '"' not in line.split(" as ")[0]:
            while i < len(lines) and not re.match(r"^\s*end\s*note\b", lines[i]):
                i += 1
            continue
        found = CLASS_DEF.match(line)
        if not found:
            continue
        rest = found.group("rest")
        methods = []
        if "{" in rest and not rest.rstrip().endswith("}"):
            while i < len(lines) and lines[i].strip() != "}":
                member = MARKUP.sub("", lines[i])
                i += 1
                if "<<create>>" in member or "<<unsupported>>" in member:
                    continue
                method = METHOD.search(member)
                if method:
                    methods.append(method.group("name"))
        name = found.group("name").strip('"').rsplit(".", 1)[-1]
        classes.append({"name": name, "module": "<<module>>" in rest, "methods": methods})
    return classes


def collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files += [p for p in sorted(path.rglob("*")) if p.is_file() and p.suffix in SOURCE_SUFFIXES]
        elif path.is_file():
            files.append(path)
        else:
            raise ValueError(f"--src '{raw}' does not exist; pass source files or directories")
    return list(dict.fromkeys(files))


def compare(classes: list[dict], sources: dict[str, str]) -> dict:
    declared: dict[str, list[tuple[str, str, str]]] = {}
    for path, text in sources.items():
        for hit in DECLARATION.finditer(text):
            declared.setdefault(hit.group("name").lower(), []).append((path, hit.group("kind") or hit.group("binding"), hit.group("name")))
    missing_classes, missing_methods, located = [], [], {}
    for cls in classes:
        if cls["module"]:
            files = [p for p in sources if _key(Path(p).stem) == _key(cls["name"])]
        else:
            wanted = [prefix + cls["name"].lower() for prefix in FACTORY_PREFIXES]
            files = [
                path for name in wanted for path, _, spelled in declared.get(name, [])
                if name != cls["name"].lower() or spelled == cls["name"]
            ]
        files = list(dict.fromkeys(files))
        if not files:
            missing_classes.append(cls["name"])
            continue
        located[cls["name"]] = files
        for method in dict.fromkeys(cls["methods"]):
            pattern = re.compile(rf"(?<![\w$]){re.escape(method)}\??\s*[(<:=]")
            if not any(pattern.search(sources[path]) for path in files):
                missing_methods.append(f"{cls['name']}.{method}")
    drawn = {cls["name"].lower() for cls in classes}
    undrawn = sorted({
        f"{name} ({path})"
        for hits in declared.values() for path, kind, name in hits
        if kind in DIAGRAM_KINDS and name.lower() not in drawn
    })
    return {
        "classes_not_in_code": missing_classes,
        "methods_not_in_code": missing_methods,
        "code_types_not_in_diagram": undrawn,
        "located": located,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare the classes and methods of a PlantUML class diagram with the source files that implement them, as JSON."
    )
    parser.add_argument("--puml", required=True, help="Class diagram without change marks (04-design-class.clean.puml)")
    parser.add_argument("--src", required=True, nargs="+", help="Source files or directories that implement the diagram")
    args = parser.parse_args()
    puml = Path(args.puml)
    if not puml.is_file():
        sys.stderr.write(f"error: --puml '{puml}' is not a file; pass an existing .puml\n")
        return 2
    try:
        classes = parse_diagram(puml.read_text(encoding="utf-8"))
        sources = {str(p): COMMENT.sub("", p.read_text(encoding="utf-8")) for p in collect(args.src)}
    except UnicodeDecodeError as exc:
        sys.stderr.write(f"error: a file is not UTF-8 text ({exc.reason}); re-save it as UTF-8\n")
        return 2
    except ValueError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    if not classes:
        sys.stderr.write(f"error: '{puml}' defines no class; pass a class diagram\n")
        return 2
    sys.stdout.write(json.dumps(compare(classes, sources), ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
