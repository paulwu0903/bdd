# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""List the classes and methods of a PlantUML class diagram that no note points to, as JSON.

A class counts as noted when a note targets it (`note <pos> of Class`), when an anchored note
(`note <pos>` with no `of`) directly follows its definition, or when a floating note
(`note "..." as N` / `note as N ... end note`) is linked to it (`N .. Class` or `Class .. N`).
A method counts as noted when a note targets `Class::method` or `Class::"method(params)"`, or
when a floating note is linked to the member (`Class::method .. N`). Hidden links
(`-[hidden]-`) only steer the layout and never count as a note link.
A note whose target class or method does not exist, or whose plain method name matches several
overloads, is reported as dangling. Deciding which missing notes are acceptable is not done here.
Removed classes and members that arch_diff.py put back into a marked diagram are ignored.

Output keys: classes, methods, classes_without_note, methods_without_note, dangling_notes.
Exit codes: 0 parsed (findings are data); 2 bad arguments or unreadable file.

Usage:
    uv run scripts/note_coverage.py --puml <dir>/01-current-class.puml
"""
import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

_PEP723 = r"(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$"


def _declared_dependencies() -> list[str]:
    # Read this file's own inline script metadata with the PEP 723 reference regex.
    src = Path(__file__).read_text(encoding="utf-8")
    block = next((m for m in re.finditer(_PEP723, src) if m.group("type") == "script"), None)
    if block is None:
        return []
    content = "".join(
        line[2:] if line.startswith("# ") else line[1:]
        for line in block.group("content").splitlines(keepends=True)
    )
    return tomllib.loads(content).get("dependencies", [])


def _require(*modules: str) -> None:
    # Fail fast with the exact remediation when a declared dependency is missing.
    missing = []
    for module in modules:
        try:
            __import__(module)
        except ImportError:
            missing.append(module)
    if not missing:
        return
    me = Path(__file__).resolve()
    deps = " ".join(f'"{d}"' for d in _declared_dependencies())
    sys.stderr.write(
        f"[{me.name}] missing module(s): {', '.join(missing)}\n"
        "Dependencies are declared in this file's '# /// script' block.\n"
        f"Preferred (uv manages the environment):  uv run {me}\n"
        "  install uv on macOS/Linux:  curl -LsSf https://astral.sh/uv/install.sh | sh\n"
        "  install uv on Windows:      powershell -ExecutionPolicy ByPass -c \"irm https://astral.sh/uv/install.ps1 | iex\"\n"
        f"Fallback (current interpreter):          {sys.executable} -m pip install {deps}\n"
    )
    sys.exit(1)


NAME = r'(?:"[^"]+"|[\w$]+(?:\.[\w$]+)*)'
CLASS_DEF = re.compile(
    r"^(?:abstract\s+class|abstract|class|interface|enum|annotation|entity|protocol|struct)\s+"
    rf"(?P<name>{NAME})(?:\s+as\s+(?P<alias>{NAME}))?(?P<rest>.*)$"
)
NOTE_OF = re.compile(
    rf"^note\s+(?:left|right|top|bottom)\s+of\s+(?P<target>{NAME}(?:::(?:\"[^\"]+\"|[\w$]+))?)"
    r"(?P<rest>.*)$"
)
NOTE_ANCHORED = re.compile(r"^note\s+(?:left|right|top|bottom)\b(?!\s+of\b)(?P<rest>.*)$")
NOTE_FLOAT = re.compile(rf'^note\s+(?:"[^"]*"\s+)?as\s+(?P<alias>{NAME})(?P<rest>.*)$')
NOTE_ON_LINK = re.compile(r"^note\s+(?:left|right|top|bottom\s+)?\s*on\s+link\b(?P<rest>.*)$")
ENDPOINT = rf'{NAME}(?:::(?:"[^"]+"|[\w$]+))?'
LINK = re.compile(
    rf"^(?P<left>{ENDPOINT})\s*(?:\"[^\"]*\"\s*)?"
    r"[<|o*#x}+^]*[-.]+(?:\[(?P<style>[^\]]*)\])?(?:(?:left|right|up|down)[-.]+)?[-.]*[>|o*#x{+^]*"
    rf"\s*(?:\"[^\"]*\"\s*)?(?P<right>{ENDPOINT})"
)
MEMBER_LINE = re.compile(rf"^(?P<cls>{NAME})\s*:\s*(?P<member>.+)$")
SEPARATOR = re.compile(r"^(?:--+|\.\.+|==+|__+)(?:.*(?:--+|\.\.+|==+|__+))?$")


def _unquote(name: str) -> str:
    return name[1:-1] if name.startswith('"') and name.endswith('"') else name


def _strip_comments(text: str) -> list[tuple[int, str]]:
    # Drop block comments /' ... '/ and single-quote line comments, keeping line numbers.
    out: list[tuple[int, str]] = []
    in_block = False
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if in_block:
            if "'/" in line:
                in_block = False
                line = line.split("'/", 1)[1].strip()
            else:
                continue
        if line.startswith("/'"):
            if "'/" not in line[2:]:
                in_block = True
                continue
            line = line.split("'/", 1)[1].strip()
        if line.startswith("'"):
            continue
        out.append((number, line))
    return out


def _parse_method(member: str) -> tuple[str, str] | None:
    # Return (name, normalized signature) for a member line that is a method, else None.
    if "(" not in member:
        return None
    # Drop inline markup such as <color:Red>...</color> or <s>...</s> before reading the name.
    member = re.sub(r"</?(?:code|b|i|u|s|color(?::[^>]*)?)>", "", member)
    body = re.sub(r"\{(?:static|abstract|classifier)\}", "", member).strip()
    body = body.lstrip("+-#~").strip()
    body = re.sub(r"^<<[^>]*>>\s*", "", body)
    match = re.match(r"^(?:[\w<>\[\],.?]+\s+)*?(?P<name>[\w$]+)\s*\((?P<params>[^)]*)\)", body)
    if not match:
        return None
    name = match.group("name")
    return name, _normalize_signature(f"{name}({match.group('params')})")


def _normalize_signature(sig: str) -> str:
    # Collapse whitespace but keep the space that separates a type from a parameter name.
    sig = re.sub(r"\s+", " ", sig.strip())
    return re.sub(r"\s*([(),:\[\]<>])\s*", r"\1", sig)


def _skip_note_body(lines: list[tuple[int, str]], index: int) -> int:
    # Advance past a multi-line note body; return the index of its `end note` line.
    while index < len(lines) and not re.match(r"^end\s*note\b", lines[index][1]):
        index += 1
    return index


# What arch_diff.py puts back to show removals: a delimited block, and struck-through member lines.
PUT_BACK = re.compile(
    r"(?ms)^\s*' arch_diff:removed-begin$.*?^\s*' arch_diff:removed-end$|^\s*<color:Red><s>[^\n]*</s></color>$"
)


def analyze(text: str) -> dict:
    # Blank the matches instead of deleting them so reported line numbers stay right.
    text = PUT_BACK.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    lines = _strip_comments(text)
    classes: dict[str, dict] = {}
    aliases: dict[str, str] = {}
    targets: list[tuple[int, str]] = []
    floating: set[str] = set()
    links: list[tuple[int, str, str]] = []
    last_class: str | None = None

    def resolve(name: str) -> str | None:
        name = _unquote(name)
        if name in aliases:
            return aliases[name]
        if name in classes:
            return name
        short = name.rsplit(".", 1)[-1]
        return short if short in classes else None

    def add_member(cls: str, member: str) -> None:
        parsed = _parse_method(member)
        if parsed:
            classes[cls]["methods"].append({"name": parsed[0], "signature": parsed[1]})

    i = 0
    while i < len(lines):
        number, line = lines[i]
        class_match = CLASS_DEF.match(line)
        if class_match:
            name = _unquote(class_match.group("name")).rsplit(".", 1)[-1]
            classes.setdefault(name, {"line": number, "methods": []})
            if class_match.group("alias"):
                aliases[_unquote(class_match.group("alias"))] = name
            last_class = name
            rest = class_match.group("rest")
            if "{" in rest and not rest.rstrip().endswith("}"):
                i += 1
                while i < len(lines) and lines[i][1] != "}":
                    member = lines[i][1]
                    if member and not SEPARATOR.match(member):
                        add_member(name, member)
                    i += 1
            i += 1
            continue

        multi = False
        note_match = NOTE_OF.match(line)
        if note_match:
            targets.append((number, note_match.group("target")))
            multi = ":" not in note_match.group("rest")
        elif NOTE_ON_LINK.match(line):
            multi = ":" not in line
        elif NOTE_FLOAT.match(line):
            float_match = NOTE_FLOAT.match(line)
            floating.add(_unquote(float_match.group("alias")))
            multi = '"' not in line
        elif NOTE_ANCHORED.match(line):
            if last_class:
                targets.append((number, last_class))
            multi = ":" not in NOTE_ANCHORED.match(line).group("rest")
        elif line.startswith("note "):
            multi = False
        else:
            link_match = LINK.match(line)
            if link_match:
                if "hidden" not in (link_match.group("style") or ""):
                    links.append((number, link_match.group("left"), link_match.group("right")))
            else:
                member_match = MEMBER_LINE.match(line)
                if member_match and resolve(member_match.group("cls")):
                    add_member(resolve(member_match.group("cls")), member_match.group("member"))
            i += 1
            continue
        if multi:
            i = _skip_note_body(lines, i + 1)
        i += 1

    # A floating note linked to a class or member is treated like a note targeting it.
    for number, left, right in links:
        for note, other in ((left, right), (right, left)):
            if _unquote(note) in floating and _unquote(other) not in floating:
                targets.append((number, other))

    noted_classes: set[str] = set()
    noted_methods: set[tuple[str, str]] = set()
    dangling: list[dict] = []

    for number, target in targets:
        cls_part, _, method_part = target.partition("::")
        cls = resolve(cls_part)
        if cls is None:
            dangling.append({"line": number, "target": target, "reason": "class not found"})
            continue
        if not method_part:
            noted_classes.add(cls)
            continue
        methods = classes[cls]["methods"]
        if method_part.startswith('"'):
            wanted = _normalize_signature(_unquote(method_part))
            hits = [m for m in methods if m["signature"] == wanted]
        else:
            hits = [m for m in methods if m["name"] == method_part]
            if len(hits) > 1:
                dangling.append({
                    "line": number,
                    "target": target,
                    "reason": "ambiguous overload; use Class::\"name(params)\"",
                })
                continue
        if not hits:
            dangling.append({"line": number, "target": target, "reason": "method not found"})
            continue
        noted_methods.add((cls, hits[0]["signature"]))

    method_count = sum(len(c["methods"]) for c in classes.values())
    return {
        "classes": len(classes),
        "methods": method_count,
        "classes_without_note": [name for name in classes if name not in noted_classes],
        "methods_without_note": [
            {"class": name, "method": m["signature"]}
            for name, info in classes.items()
            for m in info["methods"]
            if (name, m["signature"]) not in noted_methods
        ],
        "dangling_notes": dangling,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="List the classes and methods of a PlantUML class diagram that no note points to, as JSON."
    )
    parser.add_argument("--puml", required=True, help="Path to the PlantUML class diagram (.puml)")
    args = parser.parse_args()
    source = Path(args.puml)
    if not source.is_file():
        sys.stderr.write(f"error: '{source}' is not a file; pass the path to an existing .puml file\n")
        return 2
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        sys.stderr.write(f"error: '{source}' is not UTF-8 text; re-save it as UTF-8\n")
        return 2
    if "@startuml" not in text:
        sys.stderr.write(f"error: '{source}' has no @startuml; pass a PlantUML diagram file\n")
        return 2
    sys.stdout.write(json.dumps(analyze(text), ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
