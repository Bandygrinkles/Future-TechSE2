#!/usr/bin/env python3
"""Rebuilds the Future Tech Helper (FutureTechHelper.dll, see Program.cs) from Program.cs, with no .NET SDK: the helper
already here compiles Program.cs plus a small startup hook as a library, and that library, run inside the helper's own
process, compiles Program.cs as the new program. Only needed when Program.cs changes.

    python tools/Compiler/rebuild.py [--with <an existing helper .dll>]
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fttools import find_dotnet, find_game2  # noqa: E402

NAME = "FutureTechHelper"
HOOK = """using System;
using System.Reflection;
internal class StartupHook
{
    public static void Initialize()
    {
        var args = (Environment.GetEnvironmentVariable("FTHELPER_ARGS") ?? "").Split('\\n', StringSplitOptions.RemoveEmptyEntries);
        var main = typeof(Program).GetMethod("Main", BindingFlags.Static | BindingFlags.NonPublic | BindingFlags.Public);
        Environment.Exit((int)main.Invoke(null, new object[] { args }));
    }
}
"""
RUNTIMECONFIG = """{
  "runtimeOptions": {
    "tfm": "net9.0",
    "rollForward": "LatestMinor",
    "framework": {
      "name": "Microsoft.NETCore.App",
      "version": "9.0.0"
    },
    "configProperties": {
      "System.Reflection.Metadata.MetadataUpdater.IsSupported": false,
      "System.Runtime.Serialization.EnableUnsafeBinaryFormatterSerialization": false
    }
  }
}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--with", dest="helper", default=str(HERE / f"{NAME}.dll"), help="the helper that builds the new one")
    a = ap.parse_args()
    dotnet, game2 = find_dotnet(), find_game2()
    helper = Path(a.helper).resolve()
    if not helper.exists():
        sys.exit(f"no helper to build with: {helper}")
    roslyn = ["--game-ref", "Microsoft.CodeAnalysis", "--game-ref", "Microsoft.CodeAnalysis.CSharp"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        src = tmp / "boot"
        src.mkdir()
        shutil.copy2(HERE / "Program.cs", src / "Program.cs")
        (src / "StartupHook.cs").write_text(HOOK, encoding="utf-8")
        boot = tmp / "FutureTechHelperBoot.dll"
        if subprocess.run([dotnet, str(helper), "--game2", str(game2), "--src", str(src), "--out", str(boot),
                           "--name", "FutureTechHelperBoot"] + roslyn).returncode:
            sys.exit("the startup hook didn't build")
        # (Program.cs alone, in a folder of its own: --src takes every .cs under it)
        only = tmp / "src"
        only.mkdir()
        shutil.copy2(HERE / "Program.cs", only / "Program.cs")
        out = tmp / f"{NAME}.dll"
        args = ["--game2", str(game2), "--src", str(only), "--out", str(out), "--name", NAME, "--version", "1.0.0", "--exe",
                "--pathmap", f"{only}=tools/Compiler"] + roslyn
        env = dict(os.environ, DOTNET_STARTUP_HOOKS=str(boot), FTHELPER_ARGS="\n".join(args))
        if subprocess.run([dotnet, str(helper)], env=env).returncode or not out.exists():
            sys.exit(f"{NAME} didn't build")
        shutil.copy2(out, HERE / f"{NAME}.dll")
    (HERE / f"{NAME}.runtimeconfig.json").write_text(RUNTIMECONFIG, encoding="utf-8")
    print(f"rebuilt {HERE / (NAME + '.dll')}")


if __name__ == "__main__":
    main()
