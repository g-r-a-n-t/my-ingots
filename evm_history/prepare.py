"""Materialize pinned FeVM and the historical execution patch outside tracked sources."""
import argparse
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "cd560c0baf8b02faab49af7c2118cfa7d9d50c4c"
PATCHED_TREE = "5e3853889bc13e03de6b99124d9024893b2ef429"
UPSTREAM = "https://github.com/fe-lang/fevm.git"
DEST = HERE.parent / "target" / "fevm"


def sources(root):
    return {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, help="use an existing FeVM clone for offline setup")
    args = parser.parse_args()
    source = args.repo.resolve(strict=True) if args.repo else UPSTREAM
    DEST.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        def git(*args):
            return subprocess.run(["git", *args], cwd=tmp, check=True, stdout=subprocess.PIPE, text=True).stdout.strip()

        # No working tree checkout, local branches or user modifications involved.
        git("init", "--quiet", "--object-format=sha1")
        git("fetch", "--quiet", "--no-tags", "--depth=1", source, BASE)
        git("read-tree", BASE)
        git("apply", "--cached", "--whitespace=error", HERE / "fevm.patch")
        if git("write-tree") != PATCHED_TREE:
            raise SystemExit("The patched FeVM source tree does not match the recorded revision.")
        tree = Path(tmp) / "source"
        git("checkout-index", "--all", f"--prefix={tree}/")
        if DEST.exists():
            if sources(tree) != sources(DEST):
                raise SystemExit(f"Preserving changed {DEST}. Move it aside before preparing again.")
        else:
            tree.rename(DEST)
    print(f"FeVM {BASE} with historical rules ready at {DEST}")


if __name__ == "__main__":
    main()
