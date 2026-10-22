"""build.py -- build the Kandy PM2.5 research study guide (2026-10-22).

1. (optional --figs) run figures/build_figures.py; refuses to continue if it fails.
2. Copy guide.tex, guide.sty and parts/*.tex into build/, replacing every \\claim{tag} with the value stored in
   kandy_pm25/data/processed/modular/claims.json (the project's single source of numbers). An unknown tag STOPS the
   build -- no number in the guide is typed by hand.
3. xelatex -> biber -> xelatex -> xelatex; copies build/guide.pdf to study_guide/Kandy_PM25_Research_Guide.pdf and
   reports undefined references or citations.

Usage:  python build.py [--figs]
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CLAIMS = ROOT / "kandy_pm25" / "data" / "processed" / "modular" / "claims.json"
BUILD = HERE / "build"
PY = ROOT / "kandy_pm25" / ".venv" / "Scripts" / "python.exe"
TOKEN = re.compile(r"\\claim\{([^}]+)\}")


def fmt(row: dict) -> str:
    v, dp = row["value"], row.get("dp")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, int) or (dp is None and float(v).is_integer() and abs(v) >= 100):
        s = f"{int(round(v)):,}" if abs(v) >= 10_000 else f"{int(round(v))}"
    elif dp is not None:
        s = f"{v:.{dp}f}"
    else:
        s = f"{v}"
    return s.replace("-", "\u2212")


def substitute(text: str, claims: dict, used: set, missing: set) -> str:
    def rep(m):
        k = m.group(1)
        if k not in claims:
            missing.add(k); return "??"
        used.add(k)
        return fmt(claims[k])
    return TOKEN.sub(rep, text)


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout + r.stderr


def main() -> int:
    if "--figs" in sys.argv:
        code, out = run([str(PY), str(HERE / "figures" / "build_figures.py")], HERE / "figures")
        print(out[-1500:])
        if code:
            print("figure build FAILED -- refusing to continue"); return 1
    claims = json.load(open(CLAIMS, encoding="utf-8"))["claims"]
    BUILD.mkdir(exist_ok=True)
    (BUILD / "parts").mkdir(exist_ok=True)
    used, missing = set(), set()
    for src in [HERE / "guide.tex", *sorted((HERE / "parts").glob("*.tex"))]:
        rel = src.relative_to(HERE)
        txt = substitute(src.read_text(encoding="utf-8"), claims, used, missing)
        dst = BUILD / rel
        tmp = dst.with_suffix(".tmp"); tmp.write_text(txt, encoding="utf-8"); os.replace(tmp, dst)
    shutil.copy2(HERE / "guide.sty", BUILD / "guide.sty")
    # the project folder contains '#', which TeX cannot take in a path: figures and bibliography are copied in
    shutil.copytree(HERE / "figures" / "out", BUILD / "figs", dirs_exist_ok=True)
    # library.bib (merged, with PDFs) plus any guide entry not merged into it yet
    lib = (ROOT / "references" / "library" / "library.bib").read_text(encoding="utf-8")
    have = set(re.findall(r"@\w+\{\s*([^,\s]+)\s*,", lib))
    extra = re.split(r"(?=^@)", (ROOT / "references" / "theory_guide.bib").read_text(encoding="utf-8"), flags=re.M)
    extra = [e for e in extra if (m := re.match(r"@\w+\{\s*([^,\s]+)\s*,", e)) and m.group(1) not in have]
    (BUILD / "refs.bib").write_text(lib + "\n" + "\n".join(extra), encoding="utf-8")
    if missing:
        print("UNKNOWN CLAIM TAGS (build stopped):", sorted(missing)); return 1
    print(f"{len(used)} claim tokens resolved")
    for cmd in (["xelatex", "-interaction=nonstopmode", "-halt-on-error", "guide.tex"], ["biber", "guide"],
                ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "guide.tex"],
                ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "guide.tex"]):
        code, out = run(cmd, BUILD)
        if code:
            print(" ".join(cmd), "FAILED"); print(out[-3000:]); return 1
    log = (BUILD / "guide.log").read_text(encoding="utf-8", errors="replace")
    warn = sorted(set(re.findall(r"(?:Reference|Citation) [`'][^']+' (?:on page \d+ )?undefined", log)))
    blg = (BUILD / "guide.blg").read_text(encoding="utf-8", errors="replace")
    warn += sorted(set(re.findall(r"didn't find a database entry for '[^']+'", blg)))
    for w in warn:
        print("WARNING", w)
    over = len(re.findall(r"Overfull \\hbox \((\d+\.\d+)pt too wide", log))
    pages = re.search(r"Output written on guide\.pdf \((\d+) pages", log)
    shutil.copy2(BUILD / "guide.pdf", HERE / "Kandy_PM25_Research_Guide.pdf")
    print(f"built: {pages.group(1) if pages else '?'} pages, {len(warn)} undefined refs/cites, {over} overfull boxes")
    return 0 if not warn else 2


if __name__ == "__main__":
    sys.exit(main())
