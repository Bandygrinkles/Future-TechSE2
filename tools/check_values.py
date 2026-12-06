#!/usr/bin/env python3
"""Compares a built mod's numbers with the game's own allowed ranges (tools/CheckValues): the game quietly changes one outside
them as it loads the mod (a 0 where it wants more than 0 becomes 1), and the SDK's builder doesn't say. Exit code 3 if any are.

    python tools/check_values.py <a built mod's Content folder>...
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from modtools import COMPILER, ROOT, Fail, compile_cs, find_dotnet, find_game2, run_main, tool_cache  # noqa: E402
except ImportError:
    from fttools import COMPILER, ROOT, Fail, compile_cs, find_dotnet, find_game2, run_main, tool_cache  # noqa: E402


def check(contents) -> int:
    game2, dotnet, out = find_game2(), find_dotnet(), tool_cache() / "check_values" / "CheckValues.dll"
    out.parent.mkdir(parents=True, exist_ok=True)
    if not compile_cs(dotnet, game2, ROOT / "tools" / "CheckValues", out, "CheckValues"):
        raise Fail("could not build tools/CheckValues")
    env = dict(os.environ, DOTNET_STARTUP_HOOKS=str(out), CHECK_GAME2=str(game2),
               CHECK_ROOTS="|".join(str(Path(c).resolve()) for c in contents))
    return subprocess.run([dotnet, str(COMPILER)], env=env).returncode


def main():
    if len(sys.argv) < 2:
        raise Fail(__doc__)
    return check(sys.argv[1:])


if __name__ == "__main__":
    run_main(main)
