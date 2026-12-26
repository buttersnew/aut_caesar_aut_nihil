"""Test runner for the module system. See tests/README.md.

  python tests/check.py                      compile + static checks, compared with the last commit
  python tests/check.py compile              sandbox compile only
  python tests/check.py explain <block>      chances of every condition in a block (script name or file:line)
  python tests/check.py findings             all current findings (not only new ones)
  python tests/check.py engine campaign      headless campaign run on a savegame copy (WSE2)
  python tests/check.py engine battle        automatic quick battle in the game client (WSE2)
  python tests/check.py profile <file>       read a WSE profiler recording
  python tests/check.py record               play normally with the profiler on, then read the recording
  python tests/check.py selftest             tests of this framework
"""
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mstest.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
