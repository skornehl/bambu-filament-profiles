"""Entry point of the Windows exe.

A double click (no arguments) starts the companion app; with arguments the exe behaves like ``bfp.py``.
"""

import sys
from pathlib import Path

from bambu_filament_profiles import cli
from bambu_filament_profiles.install import default_data_dir

SOURCE_URL = "https://github.com/skornehl/bambu-filament-profiles"


def main(args: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        # Never crash on a character the console cannot show; show every line at once, also in a pipe.
        stream.reconfigure(errors="replace", line_buffering=True)
    if args == ["--licenses"]:
        print(Path(__file__).with_name("LICENSES.txt").read_text(encoding="utf-8"))
        return 0
    # There is no checkout next to the exe: your own values come from the data folder (manual/*.toml).
    cli.REPO_ROOT = default_data_dir()
    if args:
        return cli.main(args)
    print(f"BambuFilamentProfiles {cli.__version__} — AGPL-3.0-or-later — source: {SOURCE_URL}")
    print("Closing this window stops the app.\n")
    try:
        code = cli.main(["app"])
    except Exception as exc:  # the window would close before anyone could read the message
        print(f"Error: {exc!r}")
        code = 1
    if code:
        input("\nPress Enter to close this window.")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
