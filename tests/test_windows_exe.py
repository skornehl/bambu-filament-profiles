"""Starter and build script of the Windows exe (the exe itself is tested by the "Windows exe" workflow)."""

import importlib.util
from pathlib import Path

import pytest

from bambu_filament_profiles import __version__, cli
from bambu_filament_profiles.install import default_data_dir

FOLDER = Path(__file__).parents[1] / "packaging" / "windows"


def load(name):
    spec = importlib.util.spec_from_file_location(f"windows_{name}", FOLDER / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def launcher(monkeypatch):
    monkeypatch.setattr(cli, "REPO_ROOT", cli.REPO_ROOT)  # the starter changes it
    return load("launcher")


def test_double_click_starts_the_app(launcher, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cli, "main", lambda args: calls.append(args) or 0)
    assert launcher.main([]) == 0
    assert calls == [["app"]] and cli.REPO_ROOT == default_data_dir()
    assert f"{__version__} — AGPL-3.0-or-later — source: https://" in capsys.readouterr().out


@pytest.mark.parametrize("crash", [False, True])
def test_window_stays_open_after_an_error(launcher, monkeypatch, capsys, crash):
    prompts = []
    monkeypatch.setattr(cli, "main", lambda args: 1 / 0 if crash else 1)
    monkeypatch.setattr("builtins.input", prompts.append)
    assert launcher.main([]) == 1
    assert len(prompts) == 1 and ("ZeroDivisionError" in capsys.readouterr().out) == crash


def test_arguments_go_to_the_command_line(launcher, capsys):
    with pytest.raises(SystemExit) as exc:
        launcher.main(["--version"])
    assert exc.value.code == 0 and __version__ in capsys.readouterr().out


def test_licenses_are_printed(launcher, monkeypatch, tmp_path, capsys):
    (tmp_path / "LICENSES.txt").write_text("the license texts", encoding="utf-8")
    monkeypatch.setattr(launcher, "__file__", str(tmp_path / "launcher.py"))
    assert launcher.main(["--licenses"]) == 0
    assert "the license texts" in capsys.readouterr().out


def test_version_is_the_same_everywhere():
    build = load("build")
    assert build.package_version() == build.package_version(f"v{__version__}") == __version__
    with pytest.raises(SystemExit, match="does not match"):
        build.package_version("v999.0.0")


def test_version_info():
    text = load("build").version_info("1.2.3", "0123456789abcdef")
    assert "filevers=(1, 2, 3, 0)" in text and "'1.2.3+0123456'" in text
    compile(text, "version.txt", "eval")
