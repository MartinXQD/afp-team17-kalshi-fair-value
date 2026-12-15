"""Run the reviewed team archive in a private working directory, never in Git."""

from pathlib import Path
from zipfile import ZipFile
from snapshot import digest, GROUP
import subprocess, sys, io
import pandas as pd


def replay(project, out):
    zfile = project / GROUP
    if (
        digest(zfile)
        != "430b53dcf68c4957b28c64321c6932b8a8dc1b8f31bf9ed54d1d5f04fe62a0cd"
    ):
        raise ValueError("Review the changed team package before execution")
    work = out / "pilot"
    (work / "data").mkdir(parents=True, exist_ok=True)
    with ZipFile(zfile) as z:
        for name in z.namelist():
            rel = Path(name).relative_to("AFP_Team17")
            if rel.suffix in (".py", ".parquet"):
                (work / rel).write_bytes(z.read(name))
        with open(work / "reproduction.log", "w") as log:
            subprocess.run(
                [sys.executable, "-B", "phase2.py"], cwd=work, stdout=log, check=True
            )
        for f in (work / "results").glob("*.csv"):
            pd.testing.assert_frame_equal(
                pd.read_csv(f),
                pd.read_csv(io.BytesIO(z.read("AFP_Team17/results/" + f.name))),
                check_dtype=False,
                atol=1e-8,
                rtol=1e-10,
            )
        assert len(list((work / "results").glob("*.csv"))) == 19
    return work / "results"


if __name__ == "__main__":
    replay(*map(Path, sys.argv[1:]))
