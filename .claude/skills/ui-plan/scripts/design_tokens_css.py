# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6.0,<7"]
# ///
"""Generate or check the :root CSS custom-property block of a prototype stylesheet from the YAML tokens of a DESIGN.md.

Usage:
    uv run scripts/design_tokens_css.py --design <ui/DESIGN.md> --css <ui/prototype/assets/style.css> [--check]

Naming: colors -> --<name> (nested groups joined by "-"), typography -> --font-<name> (fontFamily) and
--text-<name> (fontSize), rounded -> --radius-<level>, spacing -> --space-<level>. "{group.path}" references
become var(--...). The block sits between the START and END markers; everything outside it is left untouched.
--check writes nothing: it reports a block that differs from DESIGN.md and hex colors hard-coded outside the
block that equal a color token, and exits 1 when either is found.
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

START = "/* design-tokens:start (generated from DESIGN.md by design_tokens_css.py; do not edit) */"
END = "/* design-tokens:end */"
_BLOCK = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
_REF = re.compile(r"^\{(?P<path>[A-Za-z0-9_.-]+)\}$")
_HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_FRONT = re.compile(r"\A---\s*\n(?P<yaml>.*?)\n---\s*\n", re.S)


def load_tokens(design: Path) -> dict:
    m = _FRONT.match(design.read_text(encoding="utf-8"))
    if not m:
        sys.exit(f"{design}: no YAML front matter delimited by --- lines")
    data = yaml.safe_load(m.group("yaml")) or {}
    if not isinstance(data, dict):
        sys.exit(f"{design}: front matter is not a mapping")
    return data


def flatten(group: dict, prefix: str = "") -> dict[str, object]:
    out: dict[str, object] = {}
    for key, value in (group or {}).items():
        name = f"{prefix}-{key}" if prefix else str(key)
        if isinstance(value, dict):
            out.update(flatten(value, name))
        else:
            out[name] = value
    return out


def var_name(path: str) -> str:
    # Map a token path such as "colors.brand.primary" or "typography.px" to its custom property.
    group, _, rest = path.partition(".")
    rest = rest.replace(".", "-")
    if group == "colors":
        return f"--{rest}"
    if group == "typography":
        return f"--font-{rest}"
    if group == "rounded":
        return f"--radius-{rest}"
    if group == "spacing":
        return f"--space-{rest}"
    sys.exit(f"unsupported token reference group: {path}")


def css_value(value: object) -> str:
    text = str(value)
    m = _REF.match(text)
    return f"var({var_name(m.group('path'))})" if m else text


def declarations(tokens: dict) -> list[tuple[str, str]]:
    decls: list[tuple[str, str]] = []
    for name, value in flatten(tokens.get("colors")).items():
        decls.append((f"--{name}", css_value(value)))
    for name, spec in (tokens.get("typography") or {}).items():
        if not isinstance(spec, dict):
            continue
        if "fontFamily" in spec:
            decls.append((f"--font-{name}", css_value(spec["fontFamily"])))
        if "fontSize" in spec:
            decls.append((f"--text-{name}", css_value(spec["fontSize"])))
    for group, prefix in (("rounded", "radius"), ("spacing", "space")):
        for name, value in flatten(tokens.get(group)).items():
            decls.append((f"--{prefix}-{name}", css_value(value)))
    return decls


def render(decls: list[tuple[str, str]]) -> str:
    body = "\n".join(f"  {prop}: {value};" for prop, value in decls)
    return f"{START}\n:root {{\n{body}\n}}\n{END}"


def hardcoded(css: str, block: re.Match | None, tokens: dict) -> list[str]:
    # Line numbers refer to the whole stylesheet; lines inside the generated block are skipped.
    colors = {str(v).lower(): k for k, v in flatten(tokens.get("colors")).items() if _HEX.fullmatch(str(v))}
    skip = range(0)
    if block:
        first = css.count("\n", 0, block.start()) + 1
        skip = range(first, first + block.group(0).count("\n") + 1)
    hits = []
    for lineno, line in enumerate(css.splitlines(), 1):
        if lineno in skip:
            continue
        for hexv in _HEX.findall(line):
            if hexv.lower() in colors:
                hits.append(f"line {lineno}: {hexv} equals token --{colors[hexv.lower()]}; use var(--{colors[hexv.lower()]})")
    return hits


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--design", required=True, type=Path, help="Path to <plan>/ui/DESIGN.md")
    parser.add_argument("--css", required=True, type=Path, help="Path to <plan>/ui/prototype/assets/style.css")
    parser.add_argument("--check", action="store_true", help="Only compare; write nothing")
    args = parser.parse_args()

    block = render(declarations(load_tokens(args.design)))
    css = args.css.read_text(encoding="utf-8") if args.css.exists() else ""
    current = _BLOCK.search(css)

    if not args.check:
        if current:
            css = css[: current.start()] + block + css[current.end():]
        else:
            css = block + ("\n\n" + css if css else "\n")
        args.css.parent.mkdir(parents=True, exist_ok=True)
        args.css.write_text(css, encoding="utf-8")
        print(f"wrote {len(declarations(load_tokens(args.design)))} tokens to {args.css}")
        return 0

    problems = []
    if not current:
        problems.append("token block markers not found; run without --check to generate it")
    elif current.group(0) != block:
        problems.append("token block differs from DESIGN.md; rerun without --check to regenerate it")
    problems += hardcoded(css, current, load_tokens(args.design))
    for p in problems:
        print(p)
    if not problems:
        print("OK: token block matches DESIGN.md and no hard-coded token colors outside it")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
