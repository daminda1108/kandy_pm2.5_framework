"""Engine step of the synthetic gate on Kaggle (made-up data only): 4 private CPU scripts, each a quarter of the jobs.

  python scripts/p1v2_gate_kaggle.py build --jobs DIR --work DIR      DIR/in{0..3}.csv(.gz) -> dataset folder and kernel folders
  then: kaggle datasets create -p WORK/data ; kaggle kernels push -p WORK/k0 ... k3 ; kaggle kernels output ... -p RESULTS
  python scripts/p1v2_synth.py gate --engine RESULTS ...              checks that the jobs are the same and finishes the gate

Kaggle takes no R scripts any more, so a Python script installs R 4.5.1 (Matrix 1.7-4, not 1.7-3) and runs p1v2_gate_kaggle.R."""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

HERE, USER = Path(__file__).resolve().parent, "damindaalahakoon"
DATA = "p1v2-gate-jobs"
WRAP = '''import os, subprocess, sys, tarfile, urllib.request
R = %r
os.chdir("/kaggle/working")
urllib.request.urlretrieve("https://micro.mamba.pm/api/micromamba/linux-64/latest", "/tmp/mm.tar.bz2")
tarfile.open("/tmp/mm.tar.bz2").extract("bin/micromamba", "/tmp")
subprocess.run(["/tmp/bin/micromamba", "create", "-y", "-r", "/tmp/mm", "-n", "r", "-c", "conda-forge", "r-base=4.5.1", "r-matrix=1.7_4",
                "r-nlme", "r-pbapply", "r-digest", "r-zoo", "r-lifecycle", "r-mathjaxr"], check=True)
env = dict(os.environ, PATH="/tmp/mm/envs/r/bin:" + os.environ["PATH"], OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
env.pop("R_HOME", None); env.pop("R_LIBS_USER", None)
open("run.R", "w").write(R)
sys.exit(subprocess.run(["Rscript", "run.R"], env=env).returncode)
'''


def build(jobs: Path, work: Path) -> None:
    D = work / "data"
    D.mkdir(parents=True, exist_ok=True)
    for f in [*jobs.glob("in?.csv*"), jobs / "canary_plain.csv", jobs / "canary_plain_in.csv", HERE / "p1v2_meta.R", HERE / "p1v2_cwb.R"]:
        shutil.copy(f, D)
    (D / "dataset-metadata.json").write_text(json.dumps(dict(title=DATA, id=f"{USER}/{DATA}", licenses=[dict(name="other")])))
    src = (HERE / "p1v2_gate_kaggle.R").read_text(encoding="utf-8")
    if src.count("SHARD <- 0") != 1:
        raise SystemExit("p1v2_gate_kaggle.R has no single SHARD line")
    for i in range(4):
        n, k = f"p1v2-gate-py-s{i}", work / f"k{i}"
        shutil.rmtree(k, ignore_errors=True)
        k.mkdir()
        (k / f"{n}.py").write_text(WRAP % src.replace("SHARD <- 0", f"SHARD <- {i}"), encoding="utf-8")
        (k / "kernel-metadata.json").write_text(json.dumps(dict(
            id=f"{USER}/{n}", title=n, code_file=f"{n}.py", language="python", kernel_type="script", is_private=True, enable_gpu=False,
            enable_internet=True, dataset_sources=[f"{USER}/{DATA}"], competition_sources=[], kernel_sources=[])))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["build"])
    ap.add_argument("--jobs", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    build(a.jobs, a.work)
