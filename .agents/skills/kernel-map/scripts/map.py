#!/usr/bin/env python3
"""Local incremental kernel navigation. Run from the repository root."""
import argparse
import fcntl
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from compdb import export
from inventory import c_source, crossref, git, inventory

INDEX = Path(".kernel-index")
RULES = {
    "include": r'^\s*(?:#\s*include|/include/)\s*[<"]',
    "kconfig": r'^\s*(?:menuconfig|config|source|depends on|select|imply|default|if)\s+',
    "kbuild": r'^\s*(?:[\w./$(){}-]+\s*[:+?]?=|ifn?eq\s*\()',
    "export": r'\bEXPORT_SYMBOL\w*\s*\(',
    "procfs": r'\bproc_(?:create\w*|mkdir\w*)\s*\(',
    "sysfs": r'\b(?:\w*ATTR\w*|sysfs_\w+|device_create_file)\s*\(',
    "ioctl": r'\b(?:compat_ioctl|unlocked_ioctl|\w+_ioctl|_IO[WR]*)\b',
    "netlink": r'\b(?:genl_\w+|genlmsg_\w+|netlink_\w+|NETLINK_\w+)\b',
    "trace": r'\b(?:TRACE_EVENT\w*|DEFINE_EVENT\w*|DECLARE_TRACE\w*|trace_\w+)\s*\(',
    "driver": r'\b(?:MODULE_(?:DEVICE_TABLE|SOFTDEP|ALIAS)|of_match_table|module_platform_driver|platform_driver_register|compatible)\b',
}
COMPILED = {k: re.compile(v) for k, v in RULES.items()}


def batch_tags(db, files):
    sources = [p for p in files if c_source(p)]
    if not sources:
        return
    args = ["ctags", "--options=NONE", "--sort=no", "--kinds-C=fpstugx",
            "--kinds-C++=fpstugxc", "--output-format=xref",
            "--_xformat=%F\t%n\t%K\t%N", "-f", "-", *sources]
    rows = subprocess.check_output(args, stderr=log).decode(errors="replace").splitlines()
    db.executemany("insert into tags values(?,?,?,?)",
                   (r.split("\t", 3) for r in rows if r.count("\t") == 3))


def facts(db, files, kinds):
    if not files:
        return
    args = ["rg", "--no-config", "--no-ignore", "--color=never", "--no-heading", "-Hn",
            "--null", "-e", "|".join(RULES[k] for k in kinds), "--", *files]
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=log)
    if result.returncode > 1:
        raise RuntimeError("rg: см. .kernel-index/update.log")
    records = []
    for row in result.stdout.split(b"\n"):
        if not row:
            continue
        path, data = row.split(b"\0", 1)
        num, line = data.split(b":", 1)
        value = line.decode(errors="replace").strip()
        for k in kinds:
            if COMPILED[k].search(value):
                records.append((os.fsdecode(path), int(num), k, value))
    db.executemany("insert into facts values(?,?,?,?)", records)


def digest(path):
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()


def update(db, build):
    db.executescript("""
        create table if not exists files(path text primary key, stamp integer);
        create table if not exists tags(path text, line integer, kind text, name text);
        create table if not exists facts(path text, line integer, kind text, value text);
        create table if not exists metadata(value text);
    """)
    old = dict(db.execute("select * from files"))
    current = {p: os.stat(p).st_ctime_ns for p in inventory()}
    changed = sorted(p for p in current if old.get(p) != current[p])
    deleted = old.keys() - current.keys()
    for path in list(deleted) + [p for p in changed if p in old]:
        for table in ("files", "tags", "facts"):
            db.execute(f"delete from {table} where path=?", (path,))
    db.executemany("insert into files values(?,?)", ((p, current[p]) for p in changed))
    for i in range(0, len(changed), 160):
        batch = changed[i:i + 160]
        batch_tags(db, batch)
        facts(db, [p for p in batch if c_source(p) or p.endswith((".dtsi", ".dts"))],
              [k for k in RULES if k not in ("kconfig", "kbuild")])
        facts(db, [p for p in batch if Path(p).name.startswith("Kconfig")], ["kconfig"])
        facts(db, [p for p in batch if Path(p).name.startswith(("Makefile", "Kbuild"))], ["kbuild"])
    for table, fields in [("tags", ["path", "name"]), ("facts", ["path", "kind"])]:
        for field in fields:
            db.execute(f"create index if not exists {table}_{field} on {table}({field})")
    outputs = [INDEX / ("cscope.out" + ext) for ext in ("", ".in", ".po")]
    pending = INDEX / "cscope.pending"
    changed_c = [p for p in changed if c_source(p)]
    removed_c = any(c_source(p) for p in deleted)
    if changed_c or removed_c or pending.exists() or not all(p.is_file() for p in outputs):
        # Cscope compares whole-second mtimes and can retain deleted files.
        # A prior interrupted transaction may also have published a different DB.
        force = (pending.exists() or removed_c or not all(p.is_file() for p in outputs)
                 or any(p not in old or int(os.stat(p).st_mtime) <= int(outputs[0].stat().st_mtime)
                        for p in changed_c))
        pending.touch()
        crossref(current, force=force)
    config = build / ".config"
    entries, commands = export(build, INDEX)
    if config.exists():
        (INDEX / "config.snapshot").write_bytes(config.read_bytes())
    elif (INDEX / "config.snapshot").exists():
        (INDEX / "config.snapshot").unlink()
    meta = dict(branch=git("rev-parse", "--abbrev-ref", "HEAD").decode().strip(),
                head=git("rev-parse", "HEAD").decode().strip(),
                submodules=git("submodule", "status", "--recursive").decode().splitlines(),
                gitlinks=git("submodule", "status", "--cached", "--recursive").decode().splitlines(),
                build=str(build.resolve()), config_sha256=digest(config),
                commands_sha256=digest(commands), translation_units=entries,
                files=len(current))
    db.execute("delete from metadata")
    db.execute("insert into metadata values(?)", (json.dumps(meta),))
    db.commit()
    pending.unlink(missing_ok=True)
    print(f"Файлов {len(current)}, добавлено/обновлено {len(changed)}, удалено {len(deleted)}.")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


def query(db, a):
    limit = min(100, max(1, a.limit))
    area = a.path
    if a.mode == "config":
        snapshot = INDEX / "config.snapshot"
        if not snapshot.exists():
            raise SystemExit("Нет снимка .config")
        option = "CONFIG_" + a.term.removeprefix("CONFIG_")
        for line in snapshot.read_text().splitlines():
            if line.startswith(option + "=") or line == f"# {option} is not set":
                print(line)
                return
        print(f"{option}: отсутствует в снимке")
        return
    if a.mode == "deps":
        option = a.term.removeprefix("CONFIG_")
        for path, line in db.execute("select path,line from facts where kind='kconfig' and value in (?,?) and substr(path,1,length(?))=? limit ?",
                                     ("config " + option, "menuconfig " + option, area, area, limit)):
            print(f"{path}:{line} {option}")
            for n, value in enumerate(Path(path).read_text(errors="replace").splitlines()[line:], line + 1):
                if value and not value[0].isspace() and not value.startswith("#"):
                    break
                if re.match(r"\s+(?:depends on|select|imply|default)\s", value):
                    print(f"{path}:{n} {value.strip()}")
                    limit -= 1
                    if not limit:
                        return
            limit -= 1
            if not limit:
                return
        pattern = re.compile(r"\bCONFIG_" + re.escape(option) + r"\b")
        for path, line, value in db.execute("select path,line,value from facts where kind='kbuild' and instr(value,?) and substr(path,1,length(?))=? order by path,line",
                                            ("CONFIG_" + option, area, area)):
            if pattern.search(value):
                print(f"{path}:{line} {value[:360]}")
                limit -= 1
                if not limit:
                    break
        return
    if a.mode in ("refs", "callers", "calls"):
        flag = {"refs": "0", "callers": "3", "calls": "2"}[a.mode]
        if not re.fullmatch(r"[A-Za-z_]\w*", a.term):
            raise SystemExit("Укажите точное имя C-символа")
        proc = subprocess.Popen(["cscope", "-dL", "-f", str(INDEX / "cscope.out"),
                                 "-" + flag, a.term], stdout=subprocess.PIPE, text=True, errors="replace")
        with proc:
            for row in proc.stdout:
                if row.startswith(area):
                    print(row.rstrip()[:500])
                    limit -= 1
                    if not limit:
                        proc.stdout.close()
                        break
        return
    extra = " and substr(path,1,length(?))=?"
    args = (a.term, area, area, limit)
    if a.mode == "symbol":
        sql = "select path,line,kind,name from tags where name=?"
    elif a.mode == "file":
        sql = "select path from files where instr(path,?)"
    else:
        sql = "select path,line,kind,value from facts where kind=? and instr(value,?)"
        args = (a.mode, *args)
    for row in db.execute(sql + extra + " order by path,line limit ?"
                          if a.mode != "file" else sql + extra + " order by path limit ?", args):
        print("\t".join(map(str, row))[:500])


if __name__ == "__main__":
    os.chdir(os.fsdecode(git("rev-parse", "--show-toplevel").strip()))
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="action", required=True)
    upd = subs.add_parser("update")
    upd.add_argument("--build", type=Path, help="каталог O= с .config и compile_commands.json")
    subs.add_parser("status")
    q = subs.add_parser("query")
    q.add_argument("mode", choices=["symbol", "file", "callers", "calls", "refs", "config", "deps", *RULES])
    q.add_argument("term")
    q.add_argument("--path", default="", help="префикс пути")
    q.add_argument("--limit", type=int, default=12)
    a = parser.parse_args()
    INDEX.mkdir(exist_ok=True)
    with (INDEX / "lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX if a.action == "update" else fcntl.LOCK_SH)
        db = sqlite3.connect(INDEX / "map.sqlite")
        if a.action == "update":
            previous = db.execute("select name from sqlite_master where name='metadata'").fetchone()
            entry = db.execute("select value from metadata").fetchone() if previous else None
            default = Path(json.loads(entry[0])["build"]) if entry else Path("out")
            with (INDEX / "update.log").open("w") as log:
                update(db, a.build or default)
        elif not db.execute("select name from sqlite_master where name='metadata'").fetchone() or not db.execute("select 1 from metadata").fetchone():
            sys.exit("Сначала запустите update")
        elif a.action == "status":
            print(json.dumps(json.loads(db.execute("select value from metadata").fetchone()[0]), indent=2))
        elif (INDEX / "cscope.pending").exists():
            sys.exit("Обновление было прервано. Повторите update")
        else:
            query(db, a)
