#!/usr/bin/env python3
"""
kernel_plants_since.py: the planted breaks of tools/kernel_crate_plants.sh that are new or changed since a commit or a tag, one name a line.

    python3 -I tools/kernel_plants_since.py kernel-v0.18.0

A break is the same one where its name, its file, the text it takes out and the text it puts in are the same. `PLANTS_SINCE=<ref> bash
tools/kernel_crate_plants.sh` runs only these (with PLANTS_SHARD=k/n, one part of them): what a release has to show again.
"""
import os
import shlex
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = "tools/kernel_crate_plants.sh"


def breaks(text):
    """{name: (kind, file, old, new)} of the script's text: every `plant` and `plant_run` line with its four arguments."""
    words, out, i = shlex.split(text[text.index("\nplant "):], comments=True, posix=True), {}, 0
    while i < len(words):
        if words[i] in ("plant", "plant_run") and i + 4 < len(words):
            out[words[i + 1]] = (words[i], *words[i + 2:i + 5])
            i += 5
        else:
            i += 1
    return out


def main():
    ref = sys.argv[1]
    got = subprocess.run(["git", "-C", ROOT, "show", "%s:%s" % (ref, LIST)], capture_output=True, text=True)
    if got.returncode:
        print("kernel_plants_since: no %s at %s: %s" % (LIST, ref, got.stderr.strip()), file=sys.stderr)
        return 1
    now, then = breaks(open(os.path.join(ROOT, LIST), encoding="utf-8").read()), breaks(got.stdout)
    for name in now:
        if now[name] != then.get(name):
            print(name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
