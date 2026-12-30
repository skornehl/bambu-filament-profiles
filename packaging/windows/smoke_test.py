"""Start the built exe the way a user does and check that it works.

    python packaging/windows/smoke_test.py

Runs in throwaway data folders with only the Windows system folder on PATH: no Python, no Bambu Studio,
and no Git, so nothing is downloaded. The profiles are built from the test data of the repo.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import urllib.request
from contextlib import contextmanager
from pathlib import Path

from build import DIST, NAME, ROOT, package_version

EXE = DIST / f"{NAME}.exe"
TIMEOUT = 120


@contextmanager
def start(env: dict, *args: str):
    proc = subprocess.Popen([EXE, *args], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    # The exe runs as two processes (unpacker and program), so end the whole tree.
    kill = ["taskkill", "/T", "/F", "/PID", str(proc.pid)]
    watchdog = threading.Timer(TIMEOUT, subprocess.run, [kill])
    watchdog.start()
    try:
        yield proc
    finally:
        watchdog.cancel()
        if proc.poll() is None:
            subprocess.run(kill)


def run(env: dict, *args: str) -> str:
    with start(env, *args) as proc:
        output = proc.stdout.read().decode(errors="replace")
        code = proc.wait(TIMEOUT)
    if code:
        raise SystemExit(f"{args} failed with {code}:\n{output}")
    return output


def check(ok: bool, what: str) -> None:
    print(f"[{'ok' if ok else 'FAILED'}] {what}")
    if not ok:
        raise SystemExit(1)


def check_app(env: dict) -> None:
    """Double click: no arguments, the app starts and is stopped with its Quit button."""
    with start(env) as proc:
        output, url = "", None
        while not url and (line := proc.stdout.readline().decode(errors="replace")):
            output += line
            url = re.search(r"running at (http://127\.0\.0\.1:\d+/)", line)
        if not url:
            print(output)
        check(url is not None, "app starts without arguments")
        check("AGPL-3.0-or-later" in output and "source: https://" in output, "console shows license and source")
        with urllib.request.urlopen(url[1], timeout=30) as response:
            html = response.read().decode()
            check(response.status == 200 and "<title>" in html, "page is served")
        token = re.search(r'TOKEN = "([\w-]+)"', html)
        check(token is not None, "page has the session token")
        headers = {"X-BFP-Token": token[1], "Content-Type": "application/json"}
        with urllib.request.urlopen(urllib.request.Request(f"{url[1]}api/profiles", headers=headers), timeout=30) as response:
            check(len(json.load(response)) > 0, "app lists the profiles")
        urllib.request.urlopen(urllib.request.Request(f"{url[1]}api/shutdown", b"{}", headers), timeout=30).close()
        proc.stdout.read()
        check(proc.wait(TIMEOUT) == 0, "app stops cleanly")


def main() -> None:
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
    version = package_version()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        env = {
            **os.environ,
            "PATH": str(Path(os.environ["SYSTEMROOT"]) / "System32"),
            "APPDATA": str(Path(tmp) / "roaming"),
            "LOCALAPPDATA": str(Path(tmp) / "local"),
            "BROWSER": "cmd.exe /c rem %s",  # do not open a real browser
        }
        check(version in run(env, "--version"), f"version is {version}")
        texts = run(env, "--licenses")
        for text in ("GNU AFFERO GENERAL PUBLIC LICENSE", "PYTHON SOFTWARE FOUNDATION LICENSE", "expat", "HACL* Contributors", "Bootloader Exception"):
            check(text in texts, f"license texts contain {text!r}")
        run(env, "build", "--cache", str(ROOT / "tests" / "fixtures"))
        check("Geeetech / PLA / PLA" in run(env, "list"), "builds and lists profiles")
        check_app(env)


if __name__ == "__main__":
    main()
