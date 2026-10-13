"""Befehl «hochladen»: richtiger Aufruf von arduino-cli, und ohne «ja» wird nie hochgeladen."""

from pathlib import Path

from dartcontrol import cli, upload
from dartcontrol.config import SKETCH


def test_upload_command_compiles_the_repository_sketch_for_the_uno_r4():
    cmd = upload.upload_command(Path("arduino-cli.exe"), "COM3", Path("cfg.yaml"))
    assert cmd[:3] == ["arduino-cli.exe", "--config-file", "cfg.yaml"]
    assert cmd[3:6] == ["compile", "--fqbn", "arduino:renesas_uno:minima"]
    assert cmd[6:9] == ["--upload", "--port", "COM3"]
    assert cmd[-1] == str(SKETCH.parent)
    check = upload.upload_command(Path("arduino-cli.exe"), "", None, upload=False)
    assert "--upload" not in check and "--config-file" not in check


def test_builtin_libraries_are_passed_to_arduino_cli(tmp_path):
    env = upload.environment(tmp_path)
    assert env["ARDUINO_DIRECTORIES_BUILTIN_LIBRARIES"] == str(tmp_path)


def test_without_yes_nothing_is_uploaded(monkeypatch, tmp_path):
    ran = []
    monkeypatch.setattr(upload, "find_arduino_cli", lambda: tmp_path / "arduino-cli.exe")
    monkeypatch.setattr("dartcontrol.link.find_arduino_port", lambda: "COM3")
    monkeypatch.setattr("builtins.input", lambda prompt: "nein")
    monkeypatch.setattr("subprocess.run", lambda *a, **k: ran.append(a))
    assert cli.main(["hochladen"]) == 1
    assert ran == []
