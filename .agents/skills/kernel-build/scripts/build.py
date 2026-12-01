"""Incremental Kbuild for the project's arm64/Clang analysis profile."""
import argparse
from collections import deque
import datetime
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from verify import verify

TOOLS = ("clang", "ld.lld", "llvm-ar", "llvm-nm", "llvm-objcopy", "llvm-objdump",
         "llvm-readelf", "llvm-strip", "gcc", "ld", "make", "bc", "flex", "bison",
         "perl", "python3", "git", "openssl", "xz", "zip", "dtc", "pahole")
FLAGS = ["ARCH=arm64", "CC=clang", "LD=ld.lld", "AR=llvm-ar", "NM=llvm-nm",
         "OBJCOPY=llvm-objcopy", "OBJDUMP=llvm-objdump", "READELF=llvm-readelf",
         "STRIP=llvm-strip", "HOSTCC=gcc", "CROSS_COMPILE=aarch64-linux-gnu-",
         "CLANG_FLAGS=--target=aarch64-linux-gnu", "LLVM_IAS=1"]


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def check_config(out, expected):
    config = out / ".config"
    if not config.is_file():
        raise ValueError(f"Требуется подготовленный {config}")
    values = {}
    for line in config.read_text().splitlines():
        if line.startswith("CONFIG_") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line.split()[1]] = "n"
    for item in ["CONFIG_ARM64=y", "CONFIG_ARCH_QCOM=y", "CONFIG_ARCH_KONA=y", *expected]:
        key, sep, value = item.partition("=")
        if not sep or values.get(key) != value:
            raise ValueError(f"Ожидалось {item}, в .config: {values.get(key, 'отсутствует')}")
    return hashlib.sha256(config.read_bytes()).hexdigest()


def versions(out, env):
    result = {}
    for name in TOOLS:
        path = shutil.which(name, path=env["PATH"])
        if name == "dtc" and not path and (out / "scripts/dtc/dtc").is_file():
            path = str(out / "scripts/dtc/dtc")
        if not path:
            result[name] = None
            continue
        flag = {"dtc": "-v", "zip": "-v", "openssl": "version", "perl": "-v"}.get(name, "--version")
        run = subprocess.run([path, flag], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, errors="replace", env=env)
        lines = [line.strip() for line in run.stdout.splitlines() if line.strip()]
        version = next((line for line in lines if re.search(r"(?<!\d)\d+\.\d+", line)
                        and "copyright" not in line.lower()), None)
        result[name] = {"path": path, "version": version, "exit": run.returncode}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(".kernel-index/build"))
    sub = parser.add_subparsers(dest="action", required=True)
    inspect = sub.add_parser("check")
    compile_cmd = sub.add_parser("build")
    for p in (inspect, compile_cmd):
        p.add_argument("--expect", action="append", default=[], metavar="CONFIG_KEY=value")
    compile_cmd.add_argument("-j", type=int, default=4)
    compile_cmd.add_argument("targets", nargs="+")
    artifacts = sub.add_parser("verify")
    for artifact in ("image", "dtb", "zip"):
        artifacts.add_argument("--" + artifact, type=Path)
    artifacts.add_argument("--variant", choices=["coloros", "miui", "aosp"])
    args = parser.parse_args()
    os.chdir(git("rev-parse", "--show-toplevel"))
    out = args.out.resolve()
    if args.action == "verify":
        verify(args, out)
        return
    if out == Path.cwd():
        raise ValueError("Укажи отдельный каталог Kbuild O=")
    if args.action == "build":
        allowed = r"(Image|dtbs|vmlinux|modules|[a-zA-Z0-9_+./-]+\.(o|dtb|dtbo))"
        if args.j < 1 or any(not re.fullmatch(allowed, t) or t.startswith(("-", "/"))
                             or ".." in Path(t).parts for t in args.targets):
            raise ValueError("Поддерживаются Image, dtbs, modules, vmlinux и относительные цели .o/.dtb/.dtbo")
    env = dict(os.environ, LC_ALL="C")
    if not shutil.which("bc") and Path(".kernel-index/usr/bin/bc").is_file():
        env["PATH"] = str(Path(".kernel-index/usr/bin").resolve()) + os.pathsep + env["PATH"]
    base = Path(".kernel-index/build-runs")
    base.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix=datetime.datetime.now().strftime("%Y%m%d-%H%M%S-"), dir=base))
    meta = dict(head=git("rev-parse", "HEAD"), submodules=git("submodule", "status", "--recursive"),
                output=str(out), tools=versions(out, env))
    print(f"Метаданные и лог: {run}", flush=True)
    try:
        meta["config_before"] = check_config(out, args.expect)
        print("SHA-256 .config", meta["config_before"])
        if args.action == "check":
            return
        cmd = ["make", f"O={out}", *FLAGS, f"-j{args.j}", *args.targets]
        meta["command"] = cmd
        log = run / "build.log"
        with log.open("wb") as stream:
            proc = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env,
                                  stdin=subprocess.DEVNULL)
        meta["make_exit"] = proc.returncode
        if proc.returncode:
            errors, tail = deque(maxlen=12), deque(maxlen=6)
            with log.open(errors="replace") as stream:
                for line in stream:
                    tail.append(line.rstrip()[:350])
                    if re.search(r"error:|fatal:|undefined reference|not found|No rule to make|\*\*\*", line, re.I):
                        errors.append(tail[-1])
            raise ValueError("\n".join(errors or tail))
        meta["config_after"] = check_config(out, args.expect)
        print("Kbuild завершён:", " ".join(args.targets))
    except (ValueError, OSError) as exc:
        meta["error"] = str(exc)
        raise
    finally:
        (run / "manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, EOFError, lzma.LZMAError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
