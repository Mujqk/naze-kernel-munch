"""Git working-tree inventory, including initialized nested submodules."""
import os
import subprocess
from pathlib import Path


def git(*args, cwd="."):
    return subprocess.check_output(["git", "-C", cwd, *args])


def inventory(directory=Path(".")):
    tracked = git("ls-files", "--cached", "--others", "--exclude-standard", "-z", cwd=directory)
    for item in set(tracked.rstrip(b"\0").split(b"\0")):
        if not item:
            continue
        path = directory / os.fsdecode(item)
        if path.is_symlink():
            continue
        if path.is_file():
            yield str(path)
        elif (path / ".git").exists():
            yield from inventory(path)


def c_source(path):
    return Path(path).suffix in {".c", ".h", ".S", ".s", ".cpp", ".cc", ".hpp"}


def crossref(paths, force=False):
    directory = Path(".kernel-index")
    listing = directory / "cscope.files"
    names = []
    for path in sorted(paths):
        if c_source(path):
            if "\n" in path or "\r" in path:
                raise ValueError(f"Unsupported cscope filename {path!r}")
            names.append('"' + path.replace('\\', '\\\\').replace('"', '\\"') + '"')
    listing.write_text("\n".join(names) + "\n")
    args = ["cscope", "-b", "-k", "-q", "-i", str(listing), "-f", str(directory / "cscope.out")]
    if force:
        args.append("-u")
    with (directory / "cscope.log").open("w") as log:
        subprocess.run(args, stderr=log, check=True)
