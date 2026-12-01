"""Export target C compilations recorded by this tree's Kbuild."""
import json
import re
import shlex
from pathlib import Path


def export(build, index):
    build = build.resolve()
    catalog = []
    for stamp in sorted(build.rglob(".*.o.cmd")):
        target = stamp.with_name(stamp.name[1:-4])
        if not target.is_file():
            continue
        with stamp.open(errors="replace") as stream:
            command = stream.readline().partition(" := ")[2]
        # Only consume the compiler invocation, never execute recorded shell code.
        args = shlex.split(re.split(r';\s| && ', command, maxsplit=1)[0])
        if not args or "-c" not in args:
            continue
        inputs = [x for x in args if x.endswith(".c") and (build / x).is_file()]
        if len(inputs) == 1:
            catalog.append(dict(directory=str(build), arguments=args,
                                file=str((build / inputs[0]).resolve()), output=str(target)))
    external = build / "compile_commands.json"
    if external.is_file():
        # Preserve the producer's command lines and working directories.
        catalog = json.loads(external.read_text())
    dest = index / "clangd"
    dest.mkdir(exist_ok=True)
    payload = json.dumps(catalog, ensure_ascii=False, indent=1)
    file = dest / "compile_commands.json"
    if not file.exists() or file.read_text() != payload:
        tmp = file.with_suffix(".tmp")
        tmp.write_text(payload)
        tmp.replace(file)
    return len(catalog), file
