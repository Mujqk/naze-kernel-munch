"""Build the pinned munch kernel in a new workspace, then verify the r2 package."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from package import package, verify

here = Path(__file__).resolve().parent
root = here.parents[2]
lock = json.loads((here / "lock.json").read_text())


def run(*args, **options):
    subprocess.run(args, check=True, **options)


def pinned_checkout(dest, source, revision):
    # NoMount and BBG both embed remote metadata. The original CI-input
    # checkouts were fetched by URL without configuring an origin remote.
    run("git", "init", "-q", dest)
    run("git", "-C", dest, "fetch", "-q", "--depth=1", source, revision)
    run("git", "-C", dest, "checkout", "-q", "--detach", revision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path, help="new output directory")
    parser.add_argument("toolchain", type=Path, help="extracted Neutron 06092026")
    parser.add_argument("--nomount", default="https://github.com/maxsteeel/nomount.git")
    parser.add_argument("--baseband", default="https://github.com/vc-teahouse/Baseband-guard.git")
    parser.add_argument("--anykernel", default="https://github.com/kvsnr113/AnyKernel3.git")
    parser.add_argument("-j", type=int, default=10)
    args = parser.parse_args()
    work = args.work.resolve()
    src, out, payload = (work / x for x in ("ki", "out", "artifacts"))
    clang_bin = args.toolchain.resolve() / "bin"
    for tool in ("clang", "ld.lld"):
        version = subprocess.check_output([clang_bin / tool, "--version"], text=True)
        if lock["llvm_revision"] not in version:
            raise SystemExit(f"Unexpected {tool} revision")
    work.mkdir(parents=True, exist_ok=False)
    out.mkdir()
    payload.mkdir()
    run("git", "clone", "-q", "--shared", "--no-checkout", root, src)
    run("git", "-C", src, "checkout", "-q", "--detach", lock["kernel_source"])
    ksu = src / "KernelSU"
    run("git", "clone", "-q", "--shared", "--no-checkout", root / "KernelSU", ksu)
    run("git", "-C", ksu, "checkout", "-q", "--detach", lock["bakasu_ci"])
    patch = src / ".github/ci-patches/bakasu.patch"
    verify(patch, lock["bakasu_patch_sha256"])
    run("git", "-C", ksu, "apply", "--whitespace=nowarn", patch)
    pinned_checkout(src / "NoMount", args.nomount, lock["nomount"])
    pinned_checkout(src / "Baseband-guard", args.baseband, lock["baseband_guard"])
    ak3 = work / "AnyKernel3"
    pinned_checkout(ak3, args.anykernel, lock["anykernel3"])
    shutil.copyfile(here / "munch.config", out / ".config")
    env = dict(os.environ, LC_ALL="C", PATH=f"{clang_bin}:{os.environ['PATH']}",
               KBUILD_BUILD_TIMESTAMP=lock["build_timestamp"], KBUILD_BUILD_VERSION="1",
               KBUILD_BUILD_HOST=lock["build_host"], KBUILD_BUILD_USER=lock["build_user"])
    flags = ["ARCH=arm64", "SUBARCH=arm64", "CC=clang", "LD=ld.lld", "AR=llvm-ar",
             "NM=llvm-nm", "OBJCOPY=llvm-objcopy", "OBJDUMP=llvm-objdump",
             "READELF=llvm-readelf", "STRIP=llvm-strip", f"HOSTCC={src}/tools/hostcc",
             "HOSTLD=/usr/bin/ld.bfd", "CROSS_COMPILE=aarch64-linux-gnu-",
             "CROSS_COMPILE_ARM32=arm-linux-gnueabi-", "CROSS_COMPILE_COMPAT=arm-linux-gnueabi-",
             "CLANG_TRIPLE=aarch64-linux-gnu-", "LOCALVERSION=", "LLVM=1", "LLVM_IAS=1",
             "KCFLAGS=-O2", f"KAFLAGS=-fmacro-prefix-map={src}={lock['original_source']}"]

    def make(*targets):
        run("make", "-C", src, f"O={out}", *flags, f"-j{args.j}", *targets, env=env)

    headers = src / "security/selinux"
    run("gcc", "-Iinclude/uapi", "-Iinclude", "-Isecurity/selinux/include",
        "scripts/selinux/genheaders/genheaders.c", "-o", out / "genheaders", cwd=src)
    run(out / "genheaders", headers / "flask.h", headers / "av_permissions.h")
    make("olddefconfig")
    verify(out / ".config", lock["image_config_sha256"])
    make("init/")
    make("KBUILD_BUILD_TIMESTAMP=" + lock["initramfs_timestamp"], "usr/")
    make("Image", "modules", "dtbs", "dtbo.img")
    boot = out / "arch/arm64/boot"
    trees = boot / "dts/vendor/qcom"
    shutil.copyfile(boot / "Image", payload / "Image")
    shutil.copyfile(trees / "kona-v2.1.dtb", payload / "dtb_oc")
    dts = src / "arch/arm64/boot/dts"
    shutil.copyfile(dts / "gpu_profiles/kona-v2-gpu-stock.dtsi", dts / "vendor/qcom/kona-v2-gpu.dtsi")
    make("dtbs", "dtbo.img")
    shutil.copyfile(trees / "kona-v2.1.dtb", payload / "dtb_stock")
    shutil.copyfile(trees / "munch-sm8250-overlay.dtbo", payload / "munch-sm8250-overlay.dtbo")
    shutil.copyfile(boot / "dtbo.img", payload / "dtbo.img")
    package(ak3, payload)


if __name__ == "__main__":
    main()
