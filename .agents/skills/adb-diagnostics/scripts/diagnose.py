"""Read-only, bounded probes with a fixed allowlist of kernel data."""
import argparse
from collections import Counter
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

# Each field has a fixed path and a grammar for the entire expected value.
FIELDS = {
    "thermal": [("capacity_pct", "/sys/class/power_supply/battery/capacity", r"(?:100|[1-9]?[0-9])"),
                ("battery_deci_c", "/sys/class/power_supply/battery/temp", r"-?[0-9]{1,4}")],
    "cpufreq": [("policy0_khz", "/sys/devices/system/cpu/cpufreq/policy0/scaling_cur_freq", r"[0-9]+")],
    "zram": [("disksize", "/sys/block/zram0/disksize", r"[0-9]+"),
             ("mm_stat", "/sys/block/zram0/mm_stat", r"[ \t]*[0-9]+(?:[ \t]+[0-9]+)+[ \t]*")],
    "mglru": [("enabled", "/sys/kernel/mm/lru_gen/enabled", r"(?:0x)?[0-9a-fA-F]{1,8}")],
}
# Anchored printk messages from this tree. Arbitrary kernel/app text stays on device.
EVENTS = {
    "zram": r"ExtM: (?:Mark IDLE finished\. Mark [0-9]+ pages|Flush finished\. Mode [0-9]+, flush [0-9]+ pages|Cannot change disksize for initialized device)",
    "mglru": r"lru_gen: failed to create sysfs group",
    "cpufreq": r"cpufreq: Registered transition notifiers:",
}
DEVICES = {"munch", "munchin", "alioth", "aliothin", "apollo", "apolloin", "lmi"}


def adb(args):
    return subprocess.run(["adb", *args], capture_output=True, timeout=15)


def transports():
    response = adb(["devices", "-l"])
    if response.returncode:
        raise ValueError("ADB недоступен. Проверь локальный сервер и USB-разрешение")
    ids = []
    for line in response.stdout.decode(errors="replace").splitlines():
        match = re.match(r"^\S+\s+device\s+.*\btransport_id:([0-9]+)\b", line)
        if match:
            ids.append(int(match[1]))
    return ids


class RootAccessError(RuntimeError):
    pass


def remote(device, *args, root=False):
    command = shlex.join(args)
    if root:
        guarded = '[ "$(id -u)" = 0 ] || exit 79; exec ' + command
        command = shlex.join(("su", "-c", guarded))
    result = adb(["-t", str(device), "shell", command])
    if root and result.returncode == 79:
        raise RootAccessError("Проверка UID 0 внутри su -c не пройдена")
    if result.returncode:
        raise ValueError("чтение недоступно")
    return result.stdout


def product(device):
    code = remote(device, "getprop", "ro.product.device").decode(errors="replace").strip()
    return code if code in DEVICES else "другая модель"


def session(ids, args):
    if args.transport is None and len(ids) != 1:
        raise ValueError("Требуется один доступный transport или выбор через devices и --transport")
    device = args.transport if args.transport is not None else ids[0]
    if device not in ids:
        raise ValueError("Выбранный transport недоступен")
    if args.root:
        if remote(device, "id", "-u", root=True).splitlines() != [b"0"]:
            raise RootAccessError("su -c не подтвердил UID 0")
        print("su -c: UID 0")
    print("Устройство:", product(device))
    parent = Path(".kernel-index/adb")
    parent.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=parent))
    counts, issues = Counter(), []
    for group in dict.fromkeys(args.groups):
        for label, path, grammar in FIELDS[group]:
            try:
                raw = remote(device, "cat", path, root=args.root)
                if len(raw) > 512 or not re.fullmatch(grammar, raw.decode("ascii").rstrip("\r\n")):
                    raise ValueError("неожиданный формат")
                (run / f"{group}-{label}.raw").write_bytes(raw)
                counts[f"{group}.{label} = {raw.decode().strip()}"] += 1
            except (UnicodeError, ValueError, subprocess.TimeoutExpired):
                issues.append(f"{group}.{label}: недоступно или неожиданный формат")
        if args.events and group in EVENTS:
            try:
                # logcat uses an ECMAScript regular expression. Bound the time window
                # by the number of recent buffer entries; zero matches is valid.
                raw = remote(device, "logcat", "-b", "kernel", "-d", "-t", "300", "-v", "raw",
                             "--regex", "^" + EVENTS[group] + "$", root=args.root)
                messages = []
                for line in raw.splitlines(keepends=True):
                    value = line.rstrip(b"\r\n").decode("ascii", errors="replace")
                    if re.fullmatch(EVENTS[group], value):
                        messages.append(line)
                    elif value and not value.startswith("--------- beginning of "):
                        raise ValueError("неожиданный ответ logcat")
                (run / f"{group}-events.raw").write_bytes(b"".join(messages))
                counts.update(f"{group}: {m.decode().strip()}" for m in messages)
                if not messages:
                    counts[f"{group}: совпадений в выборке нет"] += 1
            except (ValueError, subprocess.TimeoutExpired):
                issues.append(f"{group}.events: буфер недоступен или неожиданный ответ logcat")
    summary = [f"{n} × {msg}" for msg, n in counts.most_common(12)] + issues
    (run / "summary.txt").write_text("\n".join(summary) + "\n")
    print(f"Локальный каталог: {run}", *summary, sep="\n")
    return 1 if issues else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("devices")
    p = sub.add_parser("collect")
    p.add_argument("groups", nargs="+", choices=FIELDS)
    p.add_argument("--root", action="store_true", help="читать через su -c с проверкой UID 0")
    p.add_argument("--events", action="store_true")
    p.add_argument("--transport", type=int)
    args = parser.parse_args()
    ids = transports()
    if args.action == "devices":
        for device in ids:
            print(f"transport {device}: {product(device)}")
        if not ids:
            print("Доступных авторизованных устройств нет")
        return 0
    os.chdir(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], text=True).strip())
    return session(ids, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RootAccessError, subprocess.TimeoutExpired) as exc:
        # ADB stderr and subprocess exceptions may contain identifiers.
        sys.exit(str(exc) if isinstance(exc, (ValueError, RootAccessError)) else "Не удалось выполнить локальную команду ADB/Git")
