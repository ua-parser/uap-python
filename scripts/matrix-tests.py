import itertools
import json

# fmt: off
PYTHON_VERSIONS = [
    "pypy-3.11", "pypy-3.12",
    "graalpy-25",
    "3.14t", "3.15t",
    "3.10", "3.11", "3.12", "3.13", "3.14", "3.15",
]
matrix = [
    d
    for d in map(dict, itertools.product(
        (("arch", a) for a in ["x86_64", "aarch64"]),
        (("platform", p) for p in ["linux", "windows", "macos"]),
    ))
]
# fmt: on

RUNNERS = {
    ("linux", "x86_64"): "ubuntu-latest",
    ("linux", "aarch64"): "ubuntu-24.04-arm",
    ("musllinux", "x86_64"): "ubuntu-latest",
    ("musllinux", "aarch64"): "ubuntu-24.04-arm",
    ("macos", "x86_64"): "macos-15-intel",
    ("macos", "aarch64"): "macos-latest",
    ("windows", "x86_64"): "windows-latest",
    ("windows", "aarch64"): "windows-11-arm",
}
for job in matrix:
    job["opts"] = ""
    job["runner"] = RUNNERS[job["platform"], job["arch"]]
    job['python-version'] = '\n'.join(
        v for v in PYTHON_VERSIONS
        # on windows, only cpython has arm builds (?)
        if (v.startswith("3.") and v != "3.10")
            or job["platform"] != "windows"
            or job["arch"] != "aarch64"
    )
print(json.dumps({"include": matrix}))
