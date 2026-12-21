# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml>=6,<7",
# ]
# ///
"""Judge which design patterns a group of Forces satisfies, printing the verdicts and the full cards as Markdown.

The catalog directory holds `forces.md` (canonical Force names, aliases and forms in its YAML
front matter) and one card per pattern named `NN-<name>.md` (front matter: id, name, english,
forces [{key, name, form}], min, required). A card Force matches an input Force when the
canonical names are equal and the card leaves the form empty or names the same form.
A pattern meets its threshold when at least `min` of its Forces match and every Force named
in `required` matches. Context fit is not judged here; that stays with the reader of the card.

Output: a verdict table of every pattern that shares at least one Force with the input, then
the body of each card that meets its threshold.
Exit codes: 0 judged (no match is still a result); 2 bad arguments, unknown Force or form,
unreadable catalog, or a card that names a Force missing from forces.md.

Usage:
    uv run scripts/match_patterns.py --catalog <skill>/patterns --forces 行為變動性:原始型 擴充性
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


_require("yaml")

import yaml  # noqa: E402

FRONT = re.compile(r"\A---\s*\n(?P<meta>.*?)\n---\s*\n(?P<body>.*)\Z", re.S)


class CatalogError(Exception):
    pass


def _split(path: Path) -> tuple[dict, str]:
    # Return (front matter, body) of a catalog Markdown file.
    text = path.read_text(encoding="utf-8")
    match = FRONT.match(text)
    if not match:
        raise CatalogError(f"'{path}' has no '---' YAML front matter; add one at the top of the file")
    try:
        meta = yaml.safe_load(match.group("meta")) or {}
    except yaml.YAMLError as exc:
        raise CatalogError(f"'{path}' front matter is not valid YAML: {exc}") from exc
    return meta, match.group("body").strip()


def load_forces(catalog: Path) -> tuple[dict[str, dict], dict[str, str]]:
    # Map canonical name -> entry, and every name or alias -> canonical name.
    path = catalog / "forces.md"
    if not path.is_file():
        raise CatalogError(f"'{path}' not found; --catalog must point at the skill's patterns/ directory")
    meta, _ = _split(path)
    entries: dict[str, dict] = {}
    lookup: dict[str, str] = {}
    for item in meta.get("forces") or []:
        name = str(item["name"])
        entries[name] = {"forms": [str(f) for f in item.get("forms") or []]}
        lookup[name] = name
        for alias in item.get("aliases") or []:
            lookup[str(alias)] = name
    if not entries:
        raise CatalogError(f"'{path}' front matter has no 'forces' list")
    return entries, lookup


def load_cards(catalog: Path, entries: dict[str, dict], lookup: dict[str, str]) -> list[dict]:
    cards = []
    for path in sorted(catalog.glob("[0-9][0-9]-*.md")):
        meta, body = _split(path)
        forces = []
        for force in meta.get("forces") or []:
            raw = str(force["name"])
            if raw not in lookup:
                raise CatalogError(f"'{path.name}' names Force '{raw}' that forces.md does not list; add it there or fix the card")
            canonical = lookup[raw]
            form = str(force.get("form") or "")
            if form and form not in entries[canonical]["forms"]:
                raise CatalogError(f"'{path.name}' gives form '{form}' that forces.md does not list for '{canonical}'")
            forces.append({"key": str(force.get("key", "")), "name": canonical, "form": form})
        required = [lookup.get(str(r), str(r)) for r in meta.get("required") or []]
        cards.append({
            "file": path.name,
            "id": str(meta.get("id", path.name[:2])),
            "name": str(meta.get("name", path.stem)),
            "english": str(meta.get("english", "")),
            "forces": forces,
            "min": int(meta.get("min", 2)),
            "required": required,
            "body": body,
        })
    if not cards:
        raise CatalogError(f"no 'NN-<name>.md' pattern cards in '{catalog}'")
    return cards


def parse_inputs(raw: list[str], entries: dict[str, dict], lookup: dict[str, str]) -> list[tuple[str, str]]:
    parsed = []
    for item in raw:
        name, _, form = item.partition(":")
        name, form = name.strip(), form.strip()
        if name not in lookup:
            raise CatalogError(f"unknown Force '{name}'; use a canonical name from forces.md: {', '.join(entries)}")
        canonical = lookup[name]
        forms = entries[canonical]["forms"]
        if forms and not form:
            raise CatalogError(f"Force '{canonical}' needs a form; pass it as '{canonical}:<form>' with one of: {', '.join(forms)}")
        if form and form not in forms:
            allowed = ", ".join(forms) if forms else "none (drop the ':form' part)"
            raise CatalogError(f"Force '{canonical}' has no form '{form}'; allowed: {allowed}")
        parsed.append((canonical, form))
    return parsed


def judge(cards: list[dict], inputs: list[tuple[str, str]]) -> list[dict]:
    verdicts = []
    for card in cards:
        hits, misses = [], []
        for force in card["forces"]:
            matched = any(
                name == force["name"] and (not force["form"] or form == force["form"])
                for name, form in inputs
            )
            label = f"{force['key']} {force['name']}" + (f"（{force['form']}）" if force["form"] else "")
            (hits if matched else misses).append((force, label))
        if not hits:
            continue
        hit_names = {f["name"] for f, _ in hits}
        missing_required = [r for r in card["required"] if r not in hit_names]
        meets = len(hits) >= card["min"] and not missing_required
        verdicts.append({
            "card": card,
            "hits": [label for _, label in hits],
            "misses": [label for _, label in misses],
            "missing_required": missing_required,
            "meets": meets,
        })
    verdicts.sort(key=lambda v: (not v["meets"], -len(v["hits"]), v["card"]["id"]))
    return verdicts


def render(inputs: list[tuple[str, str]], verdicts: list[dict]) -> str:
    shown = "、".join(n + (f"（{f}）" if f else "") for n, f in inputs)
    out = [f"# 模式門檻判定", "", f"輸入 Force：{shown}", ""]
    if not verdicts:
        out += ["沒有任何模式包含這些 Force：不形成 Problem，維持直觀設計。", ""]
        return "\n".join(out)
    out += ["| 模式 | 命中 | 缺少 | 門檻 | 判定 |", "|---|---|---|---|---|"]
    for v in verdicts:
        card = v["card"]
        rule = f"≥ {card['min']}" + (f"，必含 {'、'.join(card['required'])}" if card["required"] else "")
        if v["meets"]:
            verdict = "達門檻"
        elif v["missing_required"]:
            verdict = f"未達：缺必要 Force {'、'.join(v['missing_required'])}"
        else:
            verdict = f"未達：命中 {len(v['hits'])} 個"
        out.append(
            f"| {card['id']} {card['name']}（{card['english']}） | {'、'.join(v['hits'])} | "
            f"{'、'.join(v['misses']) or '—'} | {rule} | {verdict} |"
        )
    out.append("")
    met = [v for v in verdicts if v["meets"]]
    if not met:
        out += ["沒有模式達門檻：記為「未套用」並保留原因。", ""]
    for v in met:
        out += ["---", "", f"<!-- card: {v['card']['file']} -->", v["card"]["body"], ""]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Judge which design patterns a group of Forces satisfies, printing the verdicts and the full cards as Markdown."
    )
    parser.add_argument("--catalog", required=True, help="Path to the skill's patterns/ directory (forces.md + NN-*.md cards)")
    parser.add_argument("--forces", required=True, nargs="+", help="Forces of one group, as 'name' or 'name:form' using forces.md names")
    args = parser.parse_args()
    catalog = Path(args.catalog)
    if not catalog.is_dir():
        sys.stderr.write(f"error: '{catalog}' is not a directory; pass the skill's patterns/ directory\n")
        return 2
    try:
        entries, lookup = load_forces(catalog)
        cards = load_cards(catalog, entries, lookup)
        inputs = parse_inputs(args.forces, entries, lookup)
    except CatalogError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 2
    except (KeyError, TypeError, ValueError) as exc:
        sys.stderr.write(f"error: malformed catalog entry ({exc}); check the front matter fields\n")
        return 2
    sys.stdout.write(render(inputs, judge(cards, inputs)) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
