"""Recreate the ColorOS r2 ZIP from pinned installer sources and built payloads."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / "lock.json").read_text())


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"SHA-256 mismatch: {path}")


def package(ak3, artifacts):
    root = HERE.parents[2]
    name = next(n for n in LOCK["artifacts"] if n.endswith(".zip"))
    for n, checksum in LOCK["artifacts"].items():
        if n != name:
            verify(artifacts / n, checksum)
    revision = subprocess.check_output(["git", "-C", ak3, "rev-parse", "HEAD"], text=True).strip()
    if revision != LOCK["anykernel3"]:
        raise SystemExit("Unexpected AnyKernel3 revision")
    with tempfile.TemporaryDirectory(dir=artifacts) as temp:
        stage = Path(temp)
        subprocess.run(["git", "init", "-q", stage], check=True)
        with tempfile.TemporaryFile() as tar:
            subprocess.run(["git", "-C", ak3, "archive", revision], stdout=tar, check=True)
            tar.seek(0)
            subprocess.run(["tar", "-xf", "-", "-C", stage], stdin=tar, check=True)
        for n in ("anykernel.sh", "tools/ak3-core.sh"):
            target = stage / "anykernel_template" / n
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / "anykernel_template" / n, target)
        for patch, key in [("installer.patch", "installer_patch_sha256"),
                           ("twrp-devicecheck.patch", "twrp_patch_sha256")]:
            verify(HERE / patch, LOCK[key])
            subprocess.run(["git", "-C", stage, "apply", str(HERE / patch)], check=True)
        for n in ("anykernel.sh", "tools/ak3-core.sh"):
            shutil.copyfile(stage / "anykernel_template" / n, stage / n)
        for n in ("dtb_stock", "dtb_oc"):
            shutil.copyfile(artifacts / n, stage / n)
        dest = stage / "kernels/coloros/Image.xz"
        dest.parent.mkdir(parents=True)
        with dest.open("wb") as stream:
            subprocess.run(["xz", "-6", "--check=crc32", "-T3", "-c", artifacts / "Image"],
                           stdout=stream, check=True)
        with ZipFile(stage / name, "w") as archive:
            for n, meta in LOCK["zip_entries"].items():
                info = ZipInfo(n, tuple(meta["date"]))
                info.create_system = 3
                info.external_attr = meta["mode"] << 16
                archive.writestr(info, (stage / n).read_bytes(), compress_type=meta["compression"],
                                 compresslevel=9 if meta["compression"] == ZIP_DEFLATED else None)
        verify(stage / name, LOCK["artifacts"][name])
        (stage / name).replace(artifacts / name)
    print(artifacts / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("anykernel", type=Path)
    parser.add_argument("artifacts", type=Path)
    args = parser.parse_args()
    package(args.anykernel.resolve(), args.artifacts.resolve())
