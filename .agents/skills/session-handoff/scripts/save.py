"""Write a compact task handoff from an explicit JSON summary on stdin."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def items(data, key):
    values = data.get(key)
    if not isinstance(values, list) or not all(isinstance(x, str) and x.strip() for x in values):
        raise ValueError(f"{key}: требуется список строк")
    return values


def save():
    os.chdir(git("rev-parse", "--show-toplevel"))
    data = json.load(sys.stdin)
    if not isinstance(data.get("task"), str) or not data["task"].strip():
        raise ValueError("Укажи task")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    lines = ["# Состояние проекта", "", f"Обновлено {stamp}", "", "## Последняя задача", "", data["task"],
             "", "## Git", "", f"- HEAD `{git('rev-parse', 'HEAD')}`, ветка `{git('rev-parse', '--abbrev-ref', 'HEAD')}`."]
    for flag, label in [([], "Рабочая ревизия"), (["--cached"], "Gitlink")]:
        for line in git("submodule", "status", *flag, "--recursive").splitlines():
            lines.append(f"- {label} `{line.strip()}`.")
    for key, title in [("result", "Результат"), ("files", "Файлы задачи"), ("tests", "Проверки"),
                       ("issues", "Известные ограничения"), ("next", "Следующие шаги")]:
        lines.extend(["", f"## {title}", ""])
        lines.extend("- " + x for x in (items(data, key) or ["Нет записей."]))
    path = Path("STATUS.md")
    lockdir = Path(".kernel-index/handoff")
    lockdir.mkdir(parents=True, exist_ok=True)
    with (lockdir / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if path.exists():
            old = path.read_bytes()
            archive = Path("docs/naze-sayurin/handoffs")
            archive.mkdir(parents=True, exist_ok=True)
            # Our own footer becomes relative to the archive upon moving the report.
            footer = "\n[Предыдущий STATUS](".encode()
            old = re.sub(re.escape(footer + b"docs/naze-sayurin/handoffs/")
                         + rb"([0-9a-f]{64}\.md)\)\n\Z",
                         lambda m: footer + m[1] + b")\n", old)
            previous = archive / (hashlib.sha256(old).hexdigest() + ".md")
            if not previous.exists() or previous.read_bytes() != old:
                with tempfile.NamedTemporaryFile(dir=archive, delete=False) as tmp:
                    tmp.write(old)
                os.replace(tmp.name, previous)
            lines.extend(["", f"[Предыдущий STATUS]({previous.as_posix()})"])
        with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as tmp:
            tmp.write("\n".join(lines) + "\n")
        os.replace(tmp.name, path)
    print(path.resolve())


if __name__ == "__main__":
    try:
        save()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
