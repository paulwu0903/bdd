# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Check that every API operation this plan adds or modifies has an entry method in the class diagram, as JSON.

An entry method declares the operation it serves with a line `operationId: <id>` in its method note
(`note <pos> of Class::method`, or a floating note linked to `Class::method`). The operations come from the
contracts section of the plan's truth-delta.md, rows located `openapi.yaml › operationId <id>` (or
`asyncapi.yaml › operationId <id>`): ADD and MODIFY rows need an entry method, DELETE rows must no longer be
referenced. With --openapi, every referenced operationId must also exist in the contract.
Whether the API lacks something a requirement needs is a judgement, not done here.

Output keys: entries (operationId -> notes that reference it), missing_entry, deleted_still_referenced,
unknown_operation.
Exit codes: 0 parsed (findings are data); 2 bad arguments or unreadable file.

Usage:
    uv run scripts/api_coverage.py --puml <dir>/04-design-class.puml --delta <plan>/truth-delta.md [--openapi specs/truth/contracts/openapi.yaml]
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


CONTRACTS_HEADING = "## /api-plan — truth/contracts/"
DELTA_ROW = re.compile(r"^\|\s*(ADD|MODIFY|DELETE)\s*\|\s*`?[^|`]*?(?:openapi|asyncapi)\.ya?ml › operationId\s+([\w.-]+)`?\s*\|")
NAME = r'(?:"[^"]+"|[\w$]+(?:\.[\w$]+)*)'
TARGET = rf"{NAME}(?:::(?:\"[^\"]+\"|[\w$]+))?"
NOTE_OF = re.compile(rf"^note\s+(?:left|right|top|bottom)\s+of\s+(?P<target>{TARGET})\s*(?::\s*(?P<inline>.*))?$")
NOTE_AS = re.compile(rf"^note\s+(?:\"[^\"]*\"\s+)?as\s+(?P<alias>{NAME})\s*$")
NOTE_INLINE_AS = re.compile(rf"^note\s+\"(?P<text>[^\"]*)\"\s+as\s+(?P<alias>{NAME})\s*$")
LINK = re.compile(rf"^(?P<left>{TARGET})\s*[-.]+(?:\[[^\]]*\])?[-.]*\s*(?P<right>{TARGET})\s*$")
OPERATION = re.compile(r"operationId:\s*([\w.-]+)")
END_NOTE = re.compile(r"^end\s*note$")


def delta_operations(text: str) -> dict[str, str]:
    """operationId -> action, from the contracts section of truth-delta.md."""
    ops: dict[str, str] = {}
    inside = False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == CONTRACTS_HEADING
            continue
        m = DELTA_ROW.match(line.strip()) if inside else None
        if m:
            ops[m.group(2)] = m.group(1)
    return ops


def note_references(text: str) -> dict[str, list[str]]:
    """operationId -> note targets (Class::method, or the floating note alias when unlinked)."""
    lines = [l.strip() for l in text.splitlines()]
    floating: dict[str, list[str]] = {}
    anchored: list[tuple[str, list[str]]] = []
    links: list[tuple[str, str]] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if (m := NOTE_OF.match(line)):
            note = [m.group("inline")] if m.group("inline") is not None else []
            if m.group("inline") is None:
                i += 1
                while i < len(lines) and not END_NOTE.match(lines[i]):
                    note.append(lines[i])
                    i += 1
            anchored.append((m.group("target"), note))
        elif (m := NOTE_INLINE_AS.match(line)):
            floating[m.group("alias")] = [m.group("text")]
        elif (m := NOTE_AS.match(line)):
            note = []
            i += 1
            while i < len(lines) and not END_NOTE.match(lines[i]):
                note.append(lines[i])
                i += 1
            floating[m.group("alias")] = note
        elif (m := LINK.match(line)) and "hidden" not in line:
            links.append((m.group("left"), m.group("right")))
        i += 1
    targets: dict[str, list[str]] = {alias: [] for alias in floating}
    for left, right in links:
        if left in floating:
            targets[left].append(right)
        elif right in floating:
            targets[right].append(left)
    refs: dict[str, list[str]] = {}
    for target, note in anchored:
        for op in OPERATION.findall("\n".join(note)):
            refs.setdefault(op, []).append(target)
    for alias, note in floating.items():
        for op in OPERATION.findall("\n".join(note)):
            refs.setdefault(op, []).extend(targets[alias] or [alias])
    return refs


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check that every API operation this plan adds or modifies has an entry method in the class diagram, as JSON."
    )
    parser.add_argument("--puml", required=True, help="Class diagram whose entry-method notes carry `operationId: <id>`")
    parser.add_argument("--delta", required=True, help="The plan's truth-delta.md (its contracts section lists the operations)")
    parser.add_argument("--openapi", action="append", default=[], help="Contract file whose operationIds every reference must match; repeat for asyncapi.yaml")
    args = parser.parse_args()
    texts = {}
    for label, path in [("--puml", args.puml), ("--delta", args.delta)] + [("--openapi", p) for p in args.openapi]:
        source = Path(path)
        if not source.is_file():
            sys.stderr.write(f"error: {label} '{source}' is not a file; pass the path to an existing file\n")
            return 2
        try:
            texts[path] = source.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            sys.stderr.write(f"error: {label} '{source}' is not UTF-8 text; re-save it as UTF-8\n")
            return 2
    if "@startuml" not in texts[args.puml]:
        sys.stderr.write(f"error: '{args.puml}' has no @startuml; pass a PlantUML diagram file\n")
        return 2
    ops = delta_operations(texts[args.delta])
    refs = note_references(texts[args.puml])
    known = set()
    for path in args.openapi:
        known |= set(re.findall(r"operationId:\s*['\"]?([\w.-]+)", texts[path]))
    report = {
        "entries": refs,
        "missing_entry": sorted(op for op, action in ops.items() if action in ("ADD", "MODIFY") and op not in refs),
        "deleted_still_referenced": sorted(op for op, action in ops.items() if action == "DELETE" and op in refs),
        "unknown_operation": sorted(op for op in refs if args.openapi and op not in known),
    }
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
