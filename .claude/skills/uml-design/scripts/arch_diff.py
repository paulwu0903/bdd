# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Mark what a class diagram changed against a base class diagram, writing the marks back and printing the change list as JSON.

Steps, in order:
1. Strip any marks this script wrote before, so reruns are idempotent, and save that clean
   text to --clean-out (the copy that class_table.py and code_match.py read).
2. Load the base diagram given by --base-file.
3. Compare classes by name, members by name (method signature or attribute text decides
   "modified"), and relations by their two endpoints (same endpoints with different text is
   "modified"). A method whose own note (its pseudocode) differs is "modified" too and is listed
   under body_changed. Colours, other notes, hidden links and note links are not compared.
4. Write the marks back into --puml:
   - class line: stereotype <<新增>> / <<修改>> / <<刪除>>, border Green bold / DarkOrange bold /
     Red dashed, fill colour kept;
   - member line: wrapped in <color:Green> / <color:DarkOrange>; removed members are put back
     as <color:Red><s>...</s></color>;
   - relation: [#Green,bold] / [#DarkOrange,bold]; removed relations are put back as [#Red,dashed];
   - removed classes are put back (members only) in a block, and a legend line explains the marks
     (joined into the existing legend when the diagram has one, since PlantUML draws only one).

Exit codes: 0 compared (changes are data); 2 bad arguments or unreadable file.

Usage:
    uv run scripts/arch_diff.py --puml <dir>/04-design-class.puml --base-file <dir>/01-current-class.puml --clean-out <dir>/04-design-class.clean.puml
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


MARK = {"added": ("新增", "Green", "bold"), "modified": ("修改", "DarkOrange", "bold"), "removed": ("刪除", "Red", "dashed")}
LEGEND_BEGIN = "' arch_diff:legend-begin"
LEGEND_END = "' arch_diff:legend-end"
REMOVED_BEGIN = "' arch_diff:removed-begin"
REMOVED_END = "' arch_diff:removed-end"

NAME = r'(?:"[^"]+"|[\w$]+(?:\.[\w$]+)*)'
CLASS_DEF = re.compile(
    r"^(?P<indent>\s*)(?P<kind>abstract\s+class|abstract|class|interface|enum)\s+"
    rf"(?P<name>{NAME})(?P<rest>.*)$"
)
ENDPOINT = rf'{NAME}(?:::(?:"[^"]+"|[\w$]+))?'
ARROW = (
    r"(?P<head>[<|o*#x}+^]*)(?P<body>[-.]+)(?:\[(?P<style>[^\]]*)\])?"
    r"(?P<dir>(?:left|right|up|down)[-.]+)?(?P<tail_body>[-.]*)(?P<tail>[>|o*#x{+^]*)"
)
LINK = re.compile(
    rf"^(?P<indent>\s*)(?P<left>{ENDPOINT})(?P<lm>\s*(?:\"[^\"]*\"\s*)?)"
    + ARROW
    + rf"(?P<rm>\s*(?:\"[^\"]*\"\s*)?)(?P<right>{ENDPOINT})(?P<label>.*)$"
)
MARKUP = re.compile(r"</?(?:code|b|i|u|s|color(?::[^>]*)?)>")
SEPARATOR = re.compile(r"^(?:--+|\.\.+|==+|__+)(?:.*(?:--+|\.\.+|==+|__+))?$")


def _unquote(name: str) -> str:
    return name[1:-1] if name.startswith('"') and name.endswith('"') else name


# ---------------------------------------------------------------- strip

def strip_marks(text: str) -> str:
    out, skip = [], False
    for line in text.splitlines():
        s = line.strip()
        if s in (LEGEND_BEGIN, REMOVED_BEGIN):
            skip = True
            continue
        if s in (LEGEND_END, REMOVED_END):
            skip = False
            continue
        if skip:
            continue
        if re.fullmatch(r"<color:Red><s>.*</s></color>", s):
            continue  # a removed member that was put back
        if re.search(r"\[#Red,dashed\]", line):
            continue  # a removed relation that was put back
        line = re.sub(r"\s*<<(?:新增|修改|刪除)>>", "", line)
        line = re.sub(r";line:(?:Green|DarkOrange|Red);line\.(?:bold|dashed)", "", line)
        line = re.sub(r"\s*#line:(?:Green|DarkOrange|Red);line\.(?:bold|dashed)", "", line)
        line = re.sub(r"\[#(?:Green|DarkOrange),bold\]", "", line)
        m = re.fullmatch(r"(\s*)<color:(?:Green|DarkOrange)>(.*)</color>", line)
        if m:
            line = m.group(1) + m.group(2)
        out.append(line)
    return "\n".join(out) + ("\n" if text.endswith("\n") else "")


# ---------------------------------------------------------------- parse

def _member_key(member: str) -> tuple[str, str]:
    # Return (identity key, normalized text). Methods are keyed by name, attributes by name.
    clean = re.sub(r"\s+", " ", MARKUP.sub("", member)).strip()
    body = re.sub(r"\{(?:static|abstract|classifier)\}", "", clean).strip().lstrip("+-#~").strip()
    body = re.sub(r"^(?:<<[^>]*>>\s*)+", "", body)
    method = re.match(r"^(?:[\w<>\[\],.?]+\s+)*?(?P<name>[\w$]+)\s*\(", body)
    if method:
        return "m:" + method.group("name"), clean
    attr = re.match(r"^(?P<name>[\w$]+)", body)
    return ("a:" + attr.group("name")) if attr else ("a:" + body), clean


def parse(text: str) -> dict:
    lines = text.splitlines()
    classes: dict[str, dict] = {}
    floating: set[str] = set()
    relations: list[dict] = []
    note_text: dict[str, str] = {}
    bodies: dict[tuple[str, str], list[str]] = {}
    i = 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        m = CLASS_DEF.match(line)
        if m:
            name = _unquote(m.group("name")).rsplit(".", 1)[-1]
            info = {"name": name, "line": i, "kind": re.sub(r"\s+", " ", m.group("kind")), "members": [], "body_end": None}
            if "{" in m.group("rest") and not m.group("rest").rstrip().endswith("}"):
                j = i + 1
                while j < len(lines) and lines[j].strip() != "}":
                    member = lines[j].strip()
                    if member and not SEPARATOR.match(member):
                        key, norm = _member_key(member)
                        info["members"].append({"key": key, "text": norm, "raw": member, "line": j})
                    j += 1
                info["body_end"] = j
                i = j
            classes[name] = info
            i += 1
            continue
        note = re.match(rf"^note\s+(?:\"[^\"]*\"\s+)?as\s+(?P<alias>{NAME})", s)
        if note:
            floating.add(_unquote(note.group("alias")))
        if s.startswith("note ") and ":" not in s and '"' not in s:
            start = i + 1
            while i < len(lines) and not re.match(r"^\s*end\s*note\b", lines[i]):
                i += 1
            if note:
                body = (re.sub(r"\s+", " ", MARKUP.sub("", l)).strip() for l in lines[start:i])
                note_text[_unquote(note.group("alias"))] = "\n".join(l for l in body if l)
            i += 1
            continue
        link = LINK.match(line)
        if link:
            relations.append({"line": i, "m": link, "text": line})
        i += 1
    rels = []
    for r in relations:
        m = r["m"]
        left, right = _unquote(m.group("left")), _unquote(m.group("right"))
        if "::" in left or "::" in right or left in floating or right in floating:
            member, alias = (left, right) if "::" in left else (right, left)
            if "::" in member and alias in note_text:
                cls, method = member.split("::", 1)
                bodies.setdefault((cls.rsplit(".", 1)[-1], _unquote(method)), []).append(note_text[alias])
            continue
        if "hidden" in (m.group("style") or ""):
            continue
        left_cls, right_cls = left.rsplit(".", 1)[-1], right.rsplit(".", 1)[-1]
        norm = re.sub(r"\[[^\]]*\]", "", r["text"].strip())
        norm = re.sub(r"(?<=[-.])(?:left|right|up|down)(?=[-.])", "", norm)
        norm = re.sub(r"\s+", " ", norm)
        rels.append({"line": r["line"], "pair": tuple(sorted((left_cls, right_cls))), "text": norm, "m": m})
    return {"classes": classes, "relations": rels, "bodies": {k: sorted(v) for k, v in bodies.items()}}


# ---------------------------------------------------------------- compare

def compare(base: dict, new: dict) -> dict:
    result = {"classes": {"added": [], "modified": [], "removed": []}, "relations": {"added": [], "modified": [], "removed": []}}
    member_marks: dict[int, str] = {}
    class_marks: dict[str, str] = {}
    removed_members: dict[str, list[str]] = {}
    for name, info in new["classes"].items():
        if name not in base["classes"]:
            class_marks[name] = "added"
            result["classes"]["added"].append(name)
            for mem in info["members"]:
                member_marks[mem["line"]] = "added"
            continue
        old = base["classes"][name]
        old_by_key: dict[str, list[str]] = {}
        for mem in old["members"]:
            old_by_key.setdefault(mem["key"], []).append(mem["text"])
        change = {"name": name, "added": [], "modified": [], "removed": [], "body_changed": []}
        pending: list[dict] = []
        for mem in info["members"]:
            bucket = old_by_key.get(mem["key"], [])
            if mem["text"] in bucket:
                bucket.remove(mem["text"])
                slot = (name, mem["key"][2:])
                if mem["key"].startswith("m:") and base["bodies"].get(slot) != new["bodies"].get(slot):
                    member_marks[mem["line"]] = "modified"
                    change["body_changed"].append(mem["text"])
            else:
                pending.append(mem)
        for mem in pending:
            bucket = old_by_key.get(mem["key"], [])
            if bucket:
                bucket.pop(0)
                member_marks[mem["line"]] = "modified"
                change["modified"].append(mem["text"])
            else:
                member_marks[mem["line"]] = "added"
                change["added"].append(mem["text"])
        leftovers = [t for texts in old_by_key.values() for t in texts]
        change["removed"] = leftovers
        if leftovers:
            removed_members[name] = [m["raw"] for m in old["members"] if m["text"] in leftovers]
        if old["kind"] != info["kind"] or change["added"] or change["modified"] or change["removed"] or change["body_changed"]:
            class_marks[name] = "modified"
            result["classes"]["modified"].append(change)
    removed_classes = [name for name in base["classes"] if name not in new["classes"]]
    result["classes"]["removed"] = removed_classes

    rel_marks: dict[int, str] = {}
    base_texts = [r["text"] for r in base["relations"]]
    unmatched_new = []
    for r in new["relations"]:
        if r["text"] in base_texts:
            base_texts.remove(r["text"])
        else:
            unmatched_new.append(r)
    leftover_base = [r for r in base["relations"] if r["text"] in base_texts]
    for r in unmatched_new:
        twin = next((b for b in leftover_base if b["pair"] == r["pair"]), None)
        if twin:
            leftover_base.remove(twin)
            rel_marks[r["line"]] = "modified"
            result["relations"]["modified"].append({"from": twin["text"], "to": r["text"]})
        else:
            rel_marks[r["line"]] = "added"
            result["relations"]["added"].append(r["text"])
    removed_rels = leftover_base
    result["relations"]["removed"] = [r["text"] for r in removed_rels]
    return {
        "result": result,
        "class_marks": class_marks,
        "member_marks": member_marks,
        "removed_members": removed_members,
        "removed_classes": [base["classes"][n] for n in removed_classes],
        "rel_marks": rel_marks,
        "removed_rels": removed_rels,
    }


# ---------------------------------------------------------------- mark

def _style_class_line(line: str, status: str) -> str:
    label, color, style = MARK[status]
    m = CLASS_DEF.match(line)
    rest = m.group("rest")
    brace = ""
    if rest.rstrip().endswith("{"):
        rest, brace = rest.rstrip()[:-1].rstrip(), " {"
    fill = re.search(r"#([0-9A-Za-z]+)(?![;:\w])", rest)
    if fill:
        rest = rest.replace(fill.group(0), f"{fill.group(0)};line:{color};line.{style}", 1)
        styled = rest
    else:
        styled = f"{rest} #line:{color};line.{style}"
    # Put the stereotype right after the name (and its alias), before any other stereotype or colour.
    head = line[: m.start("rest")]
    return f"{head} <<{label}>>{styled}{brace}"


def _style_relation(line: str, m: re.Match, color: str, style: str) -> str:
    body = m.group("body")
    if m.group("style"):
        return line
    start = m.start("body") + 1
    return line[:start] + f"[#{color},{style}]" + line[start:]


def mark(clean: str, base: dict, new: dict, diff: dict) -> str:
    lines = clean.splitlines()
    out_lines = list(lines)
    for name, status in diff["class_marks"].items():
        idx = new["classes"][name]["line"]
        out_lines[idx] = _style_class_line(lines[idx], status)
    for idx, status in diff["member_marks"].items():
        _, color, _ = MARK[status]
        indent = re.match(r"\s*", lines[idx]).group(0)
        out_lines[idx] = f"{indent}<color:{color}>{lines[idx].strip()}</color>"
    for idx, status in diff["rel_marks"].items():
        _, color, style = MARK[status]
        rel = next(r for r in new["relations"] if r["line"] == idx)
        out_lines[idx] = _style_relation(lines[idx], rel["m"], color, style)
    # Put removed members back at the end of their class body (insert from the bottom up).
    inserts: list[tuple[int, list[str]]] = []
    for name, raws in diff["removed_members"].items():
        info = new["classes"][name]
        if info["body_end"] is None:
            continue
        indent = "    "
        inserts.append((info["body_end"], [f"{indent}<color:Red><s>{MARKUP.sub('', r)}</s></color>" for r in raws]))
    for at, block in sorted(inserts, key=lambda x: x[0], reverse=True):
        out_lines[at:at] = block
    tail: list[str] = []
    if diff["removed_classes"] or diff["removed_rels"]:
        tail.append(REMOVED_BEGIN)
        for info in diff["removed_classes"]:
            kind = "abstract class" if info["kind"] == "abstract" else info["kind"]
            tail.append(f"{kind} {info['name']} <<刪除>> #line:Red;line.dashed {{")
            tail += [f"  <color:Red><s>{MARKUP.sub('', m['raw'])}</s></color>" for m in info["members"]]
            tail.append("}")
        for r in diff["removed_rels"]:
            tail.append(_style_relation(r["m"].string.strip(), LINK.match(r["m"].string.strip()), "Red", "dashed"))
        tail.append(REMOVED_END)
    change_line = (
        "  本次異動：<color:Green>綠框／綠字＝新增</color>　<color:DarkOrange>橘框／橘字＝修改</color>"
        "　<color:Red>紅虛線／刪除線＝刪除</color>　黑＝未變"
    )
    # PlantUML draws only one legend, so join an existing legend (e.g. the colour key) when there is one.
    legend_end = next((i for i, l in enumerate(out_lines) if l.strip() == "endlegend"), None)
    if legend_end is not None:
        out_lines[legend_end:legend_end] = [LEGEND_BEGIN, change_line, LEGEND_END]
    else:
        tail += [LEGEND_BEGIN, "legend right", change_line, "endlegend", LEGEND_END]
    end = max(i for i, l in enumerate(out_lines) if l.strip() == "@enduml")
    out_lines[end:end] = tail
    return "\n".join(out_lines) + "\n"


# ---------------------------------------------------------------- main

def read_diagram(path: Path, option: str) -> str:
    if not path.is_file():
        raise ValueError(f"{option} '{path}' is not a file; pass an existing .puml")
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ValueError(f"{option} '{path}' is not UTF-8 text; re-save it as UTF-8") from None
    if "@enduml" not in text:
        raise ValueError(f"{option} '{path}' has no @enduml; pass a PlantUML diagram file")
    return text


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Mark what a class diagram changed against a base class diagram, writing the marks back and printing the change list as JSON."
    )
    parser.add_argument("--puml", required=True, help="Class diagram to mark in place (04-design-class.puml)")
    parser.add_argument("--base-file", required=True, help="Class diagram to compare against (01-current-class.puml)")
    parser.add_argument("--clean-out", required=True, help="Where to write the diagram without marks")
    args = parser.parse_args()
    puml = Path(args.puml)
    try:
        clean = strip_marks(read_diagram(puml, "--puml"))
        base_text = read_diagram(Path(args.base_file), "--base-file")
    except ValueError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    Path(args.clean_out).write_text(clean, encoding="utf-8")
    base_model, new_model = parse(strip_marks(base_text)), parse(clean)
    diff = compare(base_model, new_model)
    puml.write_text(mark(clean, base_model, new_model, diff), encoding="utf-8")
    result = diff["result"]
    counts = {
        f"{part}_{kind}": len(result[part][kind])
        for part in ("classes", "relations") for kind in ("added", "modified", "removed")
    }
    report = {"clean_out": args.clean_out, "counts": counts, **result}
    sys.stdout.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
