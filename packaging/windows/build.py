"""Build BambuFilamentProfiles.exe with PyInstaller. Needs Windows, Git and internet access.

    python -m pip install --require-hashes -r packaging/windows/requirements.txt
    python packaging/windows/build.py

Writes to dist/windows: the exe, LICENSES.txt (also inside the exe) and SHA256SUMS.
"""

import hashlib
import os
import platform
import re
import subprocess
import sys
import textwrap
import tomllib
import urllib.request
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIST = ROOT / "dist" / "windows"
WORK = ROOT / "build" / "windows"
NAME = "BambuFilamentProfiles"
REPO_URL = "https://github.com/skornehl/bambu-filament-profiles"
#: Optional parts of the standard library that the tool never uses (no TLS: git does the downloads).
EXCLUDES = ("_ssl", "_hashlib", "_zstd")

VERSION_INFO = """\
VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'Bambu Filament Profiles'),
      StringStruct('FileVersion', '{version}'),
      StringStruct('InternalName', '{name}'),
      StringStruct('LegalCopyright', 'Copyright (C) 2026 Sebastian Kornehl, AGPL-3.0-or-later'),
      StringStruct('OriginalFilename', '{name}.exe'),
      StringStruct('ProductName', 'bambu-filament-profiles'),
      StringStruct('ProductVersion', '{version}+{commit:.7}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def package_version(tag: str = "") -> str:
    """The version of the package; stops if the places that name it (or the release tag) disagree."""
    init = (ROOT / "src" / "bambu_filament_profiles" / "__init__.py").read_text(encoding="utf-8")
    version = re.search(r'^__version__ = "(.+)"$', init, re.MULTILINE)[1]
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    if project != version:
        raise SystemExit(f"pyproject.toml says {project}, __init__.py says {version}")
    if tag and tag != f"v{version}":
        raise SystemExit(f"The tag {tag} does not match the package version {version}")
    return version


def version_info(version: str, commit: str) -> str:
    numbers = ([int(n) for n in re.findall(r"\d+", version)] + [0] * 4)[:4]
    return VERSION_INFO.format(numbers=tuple(numbers), version=version, name=NAME, commit=commit)


def python_source(version: str, path: str) -> str:
    """A file from the source code of the Python version that goes into the exe."""
    url = f"https://raw.githubusercontent.com/python/cpython/v{version}/{path}"
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read().decode("utf-8")


def licenses(version: str, commit: str) -> str:
    """The notice with the source link, followed by the license texts of everything inside the exe."""
    python = platform.python_version()
    pyinstaller = metadata.distribution("pyinstaller")
    copying = next(f for f in pyinstaller.files if f.name == "COPYING.txt")
    # Two parts that the LICENSE.txt of Python for Windows leaves out.
    python_docs = python_source(python, "Doc/license.rst")
    python_docs = python_docs[python_docs.index("Licenses and Acknowledgements for Incorporated Software") :]
    hacl = python_source(python, "Modules/_hacl/Hacl_Hash_MD5.c")
    hacl = hacl[: hacl.index("*/")].removeprefix("/*")
    if "Permission is hereby granted" not in hacl:
        raise SystemExit("The HACL* license is no longer at the top of Hacl_Hash_MD5.c")
    notice = (HERE / "NOTICE.txt").read_text(encoding="utf-8").format(
        version=version, source=f"{REPO_URL}/tree/{commit}", python=python, pyinstaller=pyinstaller.version
    )
    parts = [
        notice,
        (ROOT / "LICENSE").read_text(encoding="utf-8"),
        (Path(sys.base_prefix) / "LICENSE.txt").read_text(encoding="utf-8"),
        python_docs,
        f"HACL* (hash functions in Python)\n\n{textwrap.dedent(hacl).strip()}",
        copying.locate().read_text(encoding="utf-8"),
    ]
    return f"\n\n{'=' * 78}\n\n".join(part.strip() for part in parts) + "\n"


def main() -> None:
    import PyInstaller.__main__

    version = package_version(os.environ.get("RELEASE_TAG", ""))
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    DIST.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "version.txt").write_text(version_info(version, commit), encoding="utf-8")
    (DIST / "LICENSES.txt").write_text(licenses(version, commit), encoding="utf-8")
    web = ROOT / "src" / "bambu_filament_profiles" / "web"
    PyInstaller.__main__.run(
        [
            "--noconfirm", "--clean", "--onefile", "--console", "--noupx",
            "--name", NAME,
            "--version-file", str(WORK / "version.txt"),
            "--paths", str(ROOT / "src"),
            "--add-data", f"{web}{os.pathsep}bambu_filament_profiles/web",
            "--add-data", f"{DIST / 'LICENSES.txt'}{os.pathsep}.",
            *(arg for module in EXCLUDES for arg in ("--exclude-module", module)),
            "--distpath", str(DIST), "--workpath", str(WORK), "--specpath", str(WORK),
            str(HERE / "launcher.py"),
        ]
    )  # fmt: skip
    exe = DIST / f"{NAME}.exe"
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    (DIST / "SHA256SUMS").write_text(f"{digest}  {exe.name}\n", encoding="utf-8", newline="\n")
    print(f"{exe} ({exe.stat().st_size} bytes)\nSHA-256 {digest}")


if __name__ == "__main__":
    main()
