"""Install larger small-text fonts in a verified local Zero Lab client."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

import config

CLIENT_SHA256 = "5768ca40841accc22043dd4f237c603084d79f0ef7bac050f37caf13549a1cc9"
PLUGIN = "Plugins/labText.dll"


def install(target):
    target = target.resolve()
    sources = {config.path("client_source").resolve(), config.path("zero_global_grf").resolve().parent}
    if any(target == source or source in target.parents for source in sources):
        raise ValueError("select an isolated lab client copy")
    with (target / "Ragnarok.exe").open("rb") as exe:
        if hashlib.file_digest(exe, "sha256").hexdigest() != CLIENT_SHA256:
            raise ValueError("this executable does not match the supported lab client")

    plugins_file = target / "plugins.json"
    registry = json.loads(plugins_file.read_text(encoding="utf-8"))
    compiler = config.path("perl_root") / "c/bin/gcc.exe"
    env = dict(os.environ, PATH=f"{compiler.parent}{os.pathsep}{os.environ['PATH']}")
    source = Path(__file__).with_suffix(".c")
    with tempfile.TemporaryDirectory(prefix=".lab-text-", dir=target) as staging:
        staging = Path(staging)
        dll = staging / "labText.dll"
        build = subprocess.run([str(compiler), "-std=gnu99", "-O2", "-Wall", "-Wextra",
                                "-shared", str(source), "-o", str(dll), "-lgdi32"],
                               env=env, text=True, capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
        if build.returncode:
            raise RuntimeError(build.stderr.strip() or f"compiler exit status {build.returncode}")
        dll.replace(target / PLUGIN)
        if PLUGIN not in registry["plugins"]:
            registry["plugins"].append(PLUGIN)
            staged_registry = staging / "plugins.json"
            staged_registry.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")
            staged_registry.replace(plugins_file)
    print("Larger small-text fonts installed in", target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", type=Path, default=config.CLIENT)
    install(parser.parse_args().target)
