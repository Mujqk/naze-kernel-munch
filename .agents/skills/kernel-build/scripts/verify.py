"""Read-only structural checks for the artifacts produced by build.sh."""
import hashlib
import lzma
from pathlib import Path
import re
import shutil
import struct
import subprocess
import zipfile


def image(stream, name):
    reader = lzma.LZMAFile(stream) if name.endswith(".xz") else stream
    header = reader.read(64)
    if len(header) != 64 or header[56:60] != b"ARM\x64":
        raise ValueError(f"{name}: отсутствует заголовок Image arm64")
    digest = hashlib.sha256(header)
    length = 64
    while block := reader.read(1024 * 1024):
        length += len(block)
        digest.update(block)
    if length == 64:
        raise ValueError(f"{name}: отсутствует тело Image")
    print(f"{name}: Image arm64, {length} байт, SHA-256 {digest.hexdigest()}")
    return digest.digest()


def dtb(stream, name, out):
    data = stream.read()
    if len(data) < 40 or data[:4] != bytes.fromhex("d00dfeed") or struct.unpack_from(">I", data, 4)[0] != len(data):
        raise ValueError(f"{name}: неверный заголовок или размер DTB")
    dtc = shutil.which("dtc") or str(out / "scripts/dtc/dtc")
    run = subprocess.run([dtc, "-q", "-q", "-I", "dtb", "-O", "dts", "-o", "/dev/null", "-"],
                         input=data, capture_output=True)
    if run.returncode:
        raise ValueError(f"{name}: dtc: {run.stderr[:300].decode(errors='replace')}")
    digest = hashlib.sha256(data)
    print(f"{name}: DTB, {len(data)} байт, SHA-256 {digest.hexdigest()}")
    return digest.digest()


def verify(args, out):
    if not any((args.image, args.dtb, args.zip)) or (args.variant and not args.zip):
        raise ValueError("Укажи --image, --dtb или --zip. --variant требует --zip")
    expected = {}
    for kind, path, validator in [("image", args.image, image), ("dtb", args.dtb, dtb)]:
        if path:
            with path.open("rb") as src:
                expected[kind] = validator(src, str(path), *([out] if kind == "dtb" else []))
    if not args.zip:
        return
    try:
        with zipfile.ZipFile(args.zip) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or archive.testzip():
                raise ValueError("Повтор имени или ошибка CRC в ZIP")
            for n in ("anykernel.sh", "tools/ak3-core.sh", "META-INF/com/google/android/update-binary",
                      "dtb_stock", "dtb_oc"):
                if n not in names or not archive.getinfo(n).file_size:
                    raise ValueError(f"В ZIP отсутствует содержимое {n}")
            images = [n for n in names if re.fullmatch(r"kernels/(?:coloros|aosp|miui)/Image(?:\.xz)?", n)]
            if not images or (args.variant and not any(n.startswith(f"kernels/{args.variant}/") for n in images)):
                raise ValueError("В ZIP отсутствует Image требуемого варианта проекта")
            kernels = []
            for n in images:
                with archive.open(n) as src:
                    value = image(src, n)
                if not args.variant or n.startswith(f"kernels/{args.variant}/"):
                    kernels.append(value)
            trees = []
            for n in ("dtb_stock", "dtb_oc"):
                with archive.open(n) as src:
                    trees.append(dtb(src, n, out))
            if ("image" in expected and expected["image"] not in kernels
                    or "dtb" in expected and expected["dtb"] not in trees):
                raise ValueError("Содержимое ZIP отличается от указанного внешнего артефакта")
    except (zipfile.BadZipFile, lzma.LZMAError, EOFError) as exc:
        raise ValueError(f"Повреждённый архив: {exc}") from exc
    print("Проверены CRC и структура пакета AnyKernel3 этого проекта.")
