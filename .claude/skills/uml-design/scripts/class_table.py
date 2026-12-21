# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Turn a PlantUML class diagram into a Markdown catalog of each class's role, responsibility note and method pseudocode.

The headings start at level 3 so the output drops into a report section as is.
For every class (class, abstract class, interface, enum) the output gives its package, kind,
the role its fill colour stands for, its responsibility note and, per method, the signature
and the text of the note attached to it. Notes are found the same way note_coverage.py finds
them: `note <pos> of Class`, an anchored `note <pos>` right after the class, a floating note
linked with `..` to the class or to `Class::method`, and `note <pos> of Class::"sig"`.
Hidden links never attach a note. Inline markup (<code>, <color:...>, <s>, <b>) is removed.

Fill colours follow the uml-design palette: #FFFFCC Context or client side, #DDF4FF
abstraction, #DDFFDD concrete implementation, #EEEEEE or no fill external, internal or untouched by any pattern.

Exit codes: 0 rendered; 2 bad arguments or unreadable file.

Usage:
    uv run scripts/class_table.py --puml <dir>/04-design-class.clean.puml
"""
import argparse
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
    r"^(?P<kind>abstract\s+class|abstract|class|interface|enum)\s+"
    rf"(?P<name>{NAME})(?:\s+as\s+(?P<alias>{NAME}))?(?P<rest>.*)$"
)
PACKAGE = re.compile(r'^(?:package|namespace)\s+(?P<name>"[^"]+"|\S+)[^{]*\{\s*$')
NOTE_OF = re.compile(
    rf"^note\s+(?:left|right|top|bottom)\s+of\s+(?P<target>{NAME}(?:::(?:\"[^\"]+\"|[\w$]+))?)"
    r"\s*(?::\s*(?P<inline>.*))?$"
)
NOTE_ANCHORED = re.compile(r"^note\s+(?:left|right|top|bottom)\b(?!\s+of\b)\s*(?::\s*(?P<inline>.*))?$")
NOTE_FLOAT_INLINE = re.compile(rf'^note\s+"(?P<text>[^"]*)"\s+as\s+(?P<alias>{NAME})')
NOTE_FLOAT = re.compile(rf"^note\s+as\s+(?P<alias>{NAME})\s*$")
ENDPOINT = rf'{NAME}(?:::(?:"[^"]+"|[\w$]+))?'
LINK = re.compile(
    rf"^(?P<left>{ENDPOINT})\s*(?:\"[^\"]*\"\s*)?"
    r"[<|o*#x}+^]*[-.]+(?:\[(?P<style>[^\]]*)\])?(?:(?:left|right|up|down)[-.]+)?[-.]*[>|o*#x{+^]*"
    rf"\s*(?:\"[^\"]*\"\s*)?(?P<right>{ENDPOINT})"
)
SEPARATOR = re.compile(r"^(?:--+|\.\.+|==+|__+)(?:.*(?:--+|\.\.+|==+|__+))?$")
MARKUP = re.compile(r"</?(?:code|b|i|u|s|color(?::[^>]*)?|size(?::[^>]*)?|back(?::[^>]*)?)>")
COLOR = re.compile(r"#(?P<hex>[0-9A-Fa-f]{6})\b")
ROLES = {
    "FFFFCC": "Context／Client 端",
    "DDF4FF": "抽象（interface／abstract）",
    "DDFFDD": "具體實作",
    "EEEEEE": "外部、內部或未受模式影響",
    "": "外部、內部或未受模式影響",
}


def _unquote(name: str) -> str:
    return name[1:-1] if name.startswith('"') and name.endswith('"') else name


def _clean(text: str) -> str:
    return MARKUP.sub("", text).rstrip()


def _strip_comments(text: str) -> list[str]:
    out: list[str] = []
    in_block = False
    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if in_block:
            if "'/" in stripped:
                in_block = False
            continue
        if stripped.startswith("/'"):
            in_block = "'/" not in stripped[2:]
            continue
        if stripped.startswith("'"):
            continue
        out.append(line)
    return out


def _method(member: str) -> tuple[str, str] | None:
    # Return (name, normalized signature) for a method member line, else None.
    body = _clean(member)
    if "(" not in body:
        return None
    body = re.sub(r"\{(?:static|abstract|classifier)\}", "", body).strip().lstrip("+-#~").strip()
    body = re.sub(r"^(?:<<[^>]*>>\s*)+", "", body)
    match = re.match(r"^(?:[\w<>\[\],.?]+\s+)*?(?P<name>[\w$]+)\s*\((?P<params>[^)]*)\)", body)
    if not match:
        return None
    sig = re.sub(r"\s+", " ", f"{match.group('name')}({match.group('params')})")
    return match.group("name"), re.sub(r"\s*([(),:\[\]<>])\s*", r"\1", sig)


def _body(lines: list[str], index: int) -> tuple[list[str], int]:
    # Collect a multi-line note body; return (lines, index of `end note`).
    collected = []
    while index < len(lines) and not re.match(r"^\s*end\s*note\b", lines[index]):
        collected.append(lines[index])
        index += 1
    # Drop the common indentation so pseudocode keeps its relative nesting.
    texts = [_clean(l) for l in collected]
    widths = [len(t) - len(t.lstrip()) for t in texts if t.strip()]
    cut = min(widths) if widths else 0
    return [t[cut:] for t in texts if t.strip()], index


def analyze(text: str) -> list[dict]:
    lines = _strip_comments(text)
    classes: dict[str, dict] = {}
    aliases: dict[str, str] = {}
    floating: dict[str, list[str]] = {}
    attached: list[tuple[str, list[str]]] = []
    links: list[tuple[str, str]] = []
    packages: list[str] = []
    depth_stack: list[str] = []
    last_class: str | None = None

    def resolve(name: str) -> str | None:
        name = _unquote(name)
        if name in aliases:
            return aliases[name]
        short = name.rsplit(".", 1)[-1]
        return short if short in classes else None

    i = 0
    while i < len(lines):
        line = lines[i].strip()
        pkg = PACKAGE.match(line)
        if pkg:
            depth_stack.append("pkg")
            packages.append(_unquote(pkg.group("name")))
            i += 1
            continue
        if line == "}" and depth_stack:
            depth_stack.pop()
            packages.pop()
            i += 1
            continue
        cls = CLASS_DEF.match(line)
        if cls:
            name = _unquote(cls.group("name")).rsplit(".", 1)[-1]
            rest = cls.group("rest")
            kind = re.sub(r"\s+", " ", cls.group("kind"))
            color = COLOR.search(rest)
            stereos = re.findall(r"<<([^>]+)>>", rest)
            info = classes.setdefault(name, {
                "name": name, "kind": "abstract class" if kind == "abstract" else kind,
                "package": " / ".join(packages), "color": color.group("hex").upper() if color else "",
                "stereotypes": stereos, "note": [], "attributes": [], "methods": [],
            })
            if cls.group("alias"):
                aliases[_unquote(cls.group("alias"))] = name
            last_class = name
            if "{" in rest and not rest.rstrip().endswith("}"):
                i += 1
                while i < len(lines) and lines[i].strip() != "}":
                    member = lines[i].strip()
                    if member and not SEPARATOR.match(member):
                        parsed = _method(member)
                        if parsed:
                            info["methods"].append({"name": parsed[0], "sig": parsed[1], "display": _clean(member), "note": []})
                        else:
                            info["attributes"].append(_clean(member))
                    i += 1
            i += 1
            continue
        note_of = NOTE_OF.match(line)
        anchored = NOTE_ANCHORED.match(line)
        float_inline = NOTE_FLOAT_INLINE.match(line)
        float_multi = NOTE_FLOAT.match(line)
        if note_of or anchored:
            target = note_of.group("target") if note_of else last_class
            inline = (note_of or anchored).group("inline")
            if inline is not None:
                body = [_clean(inline)]
            else:
                body, i = _body(lines, i + 1)
            if target:
                attached.append((target, body))
        elif float_inline:
            floating[_unquote(float_inline.group("alias"))] = [_clean(float_inline.group("text"))]
        elif float_multi:
            body, i = _body(lines, i + 1)
            floating[_unquote(float_multi.group("alias"))] = body
        elif line.startswith("note "):
            if ":" not in line:
                _, i = _body(lines, i + 1)
        else:
            link = LINK.match(line)
            if link and "hidden" not in (link.group("style") or ""):
                links.append((link.group("left"), link.group("right")))
        i += 1

    for left, right in links:
        for note, other in ((left, right), (right, left)):
            if _unquote(note) in floating and _unquote(other) not in floating:
                attached.append((other, floating[_unquote(note)]))

    for target, body in attached:
        cls_part, _, method_part = target.partition("::")
        name = resolve(cls_part)
        if name is None:
            continue
        if not method_part:
            classes[name]["note"].extend(body)
            continue
        methods = classes[name]["methods"]
        if method_part.startswith('"'):
            wanted = re.sub(r"\s*([(),:\[\]<>])\s*", r"\1", re.sub(r"\s+", " ", _unquote(method_part)))
            hits = [m for m in methods if m["sig"] == wanted]
        else:
            hits = [m for m in methods if m["name"] == method_part]
        if len(hits) == 1:
            hits[0]["note"].extend(body)
    return list(classes.values())


def render(classes: list[dict]) -> str:
    out = ["### 類別總覽", "", "| Class | Package | 種類 | 角色 | 職責 |", "|---|---|---|---|---|"]
    for c in classes:
        role = ROLES.get(c["color"], "—")
        duty = " ".join(c["note"]).replace("|", "\\|") or "（無職責 note）"
        out.append(f"| `{c['name']}` | {c['package'] or '—'} | {c['kind']} | {role} | {duty} |")
    out += ["", "### 各類別的方法做什麼", ""]
    for c in classes:
        out.append(f"#### {c['name']}")
        out.append("")
        if c["note"]:
            out += [f"> {line}" for line in c["note"]] + [""]
        if c["attributes"]:
            out.append("屬性：" + "、".join(f"`{a}`" for a in c["attributes"]))
            out.append("")
        if not c["methods"]:
            out += ["（沒有方法）", ""]
            continue
        for m in c["methods"]:
            out.append(f"- `{m['display']}`")
            if m["note"]:
                out.append("")
                out.append("  ```")
                out += [f"  {line}" for line in m["note"]]
                out.append("  ```")
            else:
                out.append("  （無 note）")
        out.append("")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Turn a PlantUML class diagram into a Markdown catalog of each class's role, responsibility note and method pseudocode."
    )
    parser.add_argument("--puml", required=True, help="Path to the PlantUML class diagram (.puml) without change marks")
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
    sys.stdout.write(render(analyze(text)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
