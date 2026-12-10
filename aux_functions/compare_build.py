"""Proves that a change did not alter what the compiler produces.

Compiles a git commit and the working tree in separate sandboxes (nothing is written to the repository,
the game folder or the live module) and compares every exported file and every generated ID file byte for byte.
Used to verify formatting runs: the output of both builds has to be identical.

  python aux_functions/compare_build.py              compare HEAD with the working tree
  python aux_functions/compare_build.py <git-ref>    compare that commit with the working tree
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))

from mstest import compiling, sandbox  # noqa: E402


def collect(box):
    files = {}
    for path in sorted(box.export.rglob("*")):
        if path.is_file():
            files["export/" + path.relative_to(box.export).as_posix()] = path.read_bytes()
    for path in sorted((box.ms / "IDs").glob("ID_*.py")):
        files["IDs/" + path.name] = path.read_bytes()
    return files


def main(argv):
    ref = argv[0] if argv else "HEAD"
    print("compiling %s ..." % ref, flush=True)
    before_box = sandbox.from_commit(ref)
    before = compiling.compile_sandbox(before_box)
    print("compiling working tree ...", flush=True)
    after_box = sandbox.from_working_tree("compare")
    after = compiling.compile_sandbox(after_box)
    for name, result in (("reference", before), ("working tree", after)):
        if not result["successful"]:
            print("FAILED: the %s does not compile:" % name)
            for message in result["messages"][:5]:
                print("  ", message["text"][:300])
            return 2
    old, new = collect(before_box), collect(after_box)
    problems = []
    for name in sorted(set(old) | set(new)):
        if name not in old:
            problems.append("only in working tree: " + name)
        elif name not in new:
            problems.append("only in reference: " + name)
        elif old[name] != new[name]:
            problems.append("differs: %s (%d vs %d bytes)" % (name, len(old[name]), len(new[name])))
    messages = lambda r: sorted(compiling.normalise(m["text"]) for m in r["messages"])  # noqa: E731
    if messages(before) != messages(after):
        problems.append("compiler messages differ (%d vs %d)" % (len(messages(before)), len(messages(after))))
    if problems:
        print("BUILD DIFFERS")
        for line in problems[:40]:
            print("  " + line)
        return 1
    print("BUILD IDENTICAL: %d exported/generated files, %d compiler messages, all equal." % (len(old), len(messages(after))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
