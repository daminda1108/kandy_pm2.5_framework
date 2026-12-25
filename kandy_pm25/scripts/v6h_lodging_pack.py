"""v6h_lodging_pack.py -- build the file bundle for lodging the V6-H Kandy 2027 registration on OSF, then record the DOI.

Run on the machine that holds the frozen objects (they are not in git).

  python scripts/v6h_lodging_pack.py pack
      1. checks the sha256 of every hashed script and spec against the value the registration records
         (line endings are pinned by the repository's .gitattributes);
      2. checks the frozen objects the scorer and predictor pin (V6-H manifest, GEOS-CF bridge, phase reference,
         V5 reference predictions, V6-H reference predictions via the manifest);
      3. copies the registration text, those files and the whole frozen/ and frozen_v6h/ folders into
         <EXP>/lodging_pack/, writes SHA256SUMS.txt beside them and zips the folder.
      Refuses (exit 1) on any mismatch or missing file, and writes nothing in that case.

  python scripts/v6h_lodging_pack.py registered --doi 10.17605/OSF.IO/XXXXX --url https://osf.io/xxxxx
      writes frozen_v6h/REGISTERED.json, which the frozen scorer requires before it scores 2027.
      Refuses to overwrite an existing file.

Standard library only. Nothing here changes the model, the scorer or the predictor.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]                       # kandy_pm25/
EXP = REPO / "data" / "processed" / "experiments" / "v5_audit_2026-12-15"
FROZEN_V5, FROZEN_V6H = EXP / "frozen", EXP / "frozen_v6h"
PACK = EXP / "lodging_pack"
REGISTRATION = REPO / "docs" / "prereg_v6h_kandy_2027_LODGING.md"

# sha256 recorded in the registration (section 2 and the r4 table) and pinned in the frozen code
GIT_FILES = {
    "scripts/v6h_predict.py": "66df8fe386b672dbeca145951f498df29549734f9beaded4b93693fd1a7f43b2",
    "scripts/prospective_2027_score.py": "e3527da27aafa082db74af28366397b629868b0db89519e2c524d624e6ed94ff",
    "scripts/pull_cea_kandy_aqms.py": "ceaa358d31996a9e7693ccce0471a4d8bf66aa6df9f6be0447b8f41a91ec257b",
    "scripts/v6h_geoscf_bridge.py": "2e35e30afcb991c3df0d8433dac50fd55c79356028b56ca6305f3785ee80d7f9",
    "docs/spec_v5_corrected_rebuild_2026-12-15.md": "298764b7f11d91895d7e8532b849d5c4522979934637eccd943d0e3c1cc2965f",
    "docs/spec_v5_addendum_seeds_forward_2026-12-15.md": "de85077dc0819f8805005969af4f93062ecaa805b21b4572a37a657974e8f99d",
    "docs/spec_v5_addendum_A2_baselines_2026-12-15.md": "79cb79694947ac20308d42aa749bbca87bf14494642df1110ad1faa5cfafc09d",
    "docs/spec_v6_nights_2026-12-15.md": "3c71a09aeeccd838fd370a04e008eac80a7a4565dacbd3987cce09747077481f",
}
FROZEN_FILES = {
    "MANIFEST.json": "eb00307345d3c86f0aee83ad90282d2dde6e05099371b9d2cbc5caca9f67ef33",
    "geoscf_bridge_r4.json": "8a4dcd3d175b17c4ab8d85209bc584e73fab1bca6647bb5f34f95039bf9f0f09",
    "phase_reference_r4.json": "26c60758b42503c8cadfd433971eadeb1476757709ed20183c908c208f584fea",
    "reference_predictions_v5_2019_2025.parquet": "d8e8de3229fd65a2eff65b77e6f490415e354a6e52667d1869e9f056e2f2fc0c",
}
# shipped for the reader; not hashed by the registration
EXTRA = ["scripts/tests/test_prospective_2027.py", "docs/audit_2026-12-16/v6h_prelodging_fixes_r4.md",
         "docs/audit_2026-12-16/review_v6h_2027_model.md"]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check() -> list[str]:
    bad = []
    for rel, want in GIT_FILES.items():
        p = REPO / rel
        if not p.exists():
            bad.append(f"missing {rel}")
        elif not sha256(p).startswith(want):
            bad.append(f"{rel}: sha {sha256(p)[:16]}... != registered {want[:16]}... "
                       f"(line endings? delete the file and run `git checkout -- {rel}`)")
    for name, want in FROZEN_FILES.items():
        p = FROZEN_V6H / name
        if not p.exists():
            bad.append(f"missing frozen_v6h/{name}")
        elif sha256(p) != want:
            bad.append(f"frozen_v6h/{name}: sha {sha256(p)[:16]}... != {want[:16]}...")
    man = FROZEN_V6H / "MANIFEST.json"
    if man.exists():
        ref = json.loads(man.read_text(encoding="utf-8")).get("reference_predictions", {})
        p = FROZEN_V6H / "reference_predictions_2019_2025.parquet"
        if not p.exists():
            bad.append("missing frozen_v6h/reference_predictions_2019_2025.parquet")
        elif sha256(p) != ref.get("sha256"):
            bad.append("frozen_v6h/reference_predictions_2019_2025.parquet: sha differs from the manifest")
    if not FROZEN_V5.is_dir():
        bad.append(f"missing folder {FROZEN_V5}")
    if not REGISTRATION.exists():
        bad.append(f"missing {REGISTRATION.relative_to(REPO)}")
    elif "\u27e8" in REGISTRATION.read_text(encoding="utf-8"):
        bad.append(f"{REGISTRATION.name} still has a \u27e8...\u27e9 placeholder (the CEA check date and status)")
    return bad


def pack() -> None:
    bad = check()
    if bad:
        print("REFUSING, nothing written:\n  " + "\n  ".join(bad))
        sys.exit(1)
    if PACK.exists():
        shutil.rmtree(PACK)
    items: list[tuple[Path, str]] = [(REGISTRATION, REGISTRATION.name)]
    items += [(REPO / r, r) for r in GIT_FILES]
    items += [(REPO / r, r) for r in EXTRA if (REPO / r).exists()]
    for root, tag in ((FROZEN_V5, "frozen"), (FROZEN_V6H, "frozen_v6h")):
        items += [(p, f"{tag}/{p.relative_to(root).as_posix()}") for p in sorted(root.rglob("*")) if p.is_file()]
    sums, total = [], 0
    for src, rel in items:
        dst = PACK / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)                                   # bytes as on disk (line endings kept)
        sums.append(f"{sha256(dst)}  {rel}")
        total += dst.stat().st_size
    tmp = PACK / "SHA256SUMS.txt.tmp"
    tmp.write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, PACK / "SHA256SUMS.txt")
    z = shutil.make_archive(str(EXP / "v6h_kandy_2027_lodging_pack"), "zip", PACK)
    print(f"OK: {len(items)} files, {total / 1e6:.1f} MB -> {PACK}")
    print(f"zip: {z}  (sha256 {sha256(Path(z))})")
    print("Upload to the OSF project: the .md registration text, SHA256SUMS.txt and the zip.")


def registered(doi: str, url: str) -> None:
    out = FROZEN_V6H / "REGISTERED.json"
    if out.exists():
        print(f"REFUSING: {out} exists:\n{out.read_text(encoding='utf-8')}")
        sys.exit(1)
    if not doi.startswith("10."):
        print("REFUSING: give the DOI itself, e.g. 10.17605/OSF.IO/ABCDE")
        sys.exit(1)
    rec = {"doi": doi, "url": url, "written_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "registration_text_sha256": sha256(REGISTRATION) if REGISTRATION.exists() else None}
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rec, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, out)
    print(f"wrote {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pack")
    r = sub.add_parser("registered")
    r.add_argument("--doi", required=True)
    r.add_argument("--url", required=True)
    a = ap.parse_args()
    pack() if a.cmd == "pack" else registered(a.doi, a.url)
