"""Befehlszeile: Ergebnisordner öffnen (oder mit --nicht-oeffnen eben nicht)."""

import argparse
import sys

import pytest

from dartcontrol import cli


@pytest.mark.skipif(sys.platform != "win32", reason="Explorer gibt es nur unter Windows")
def test_result_folder_opens_unless_switched_off(tmp_path, monkeypatch):
    opened = []
    monkeypatch.setattr(cli.os, "startfile", opened.append)
    cli._open_folder(tmp_path, argparse.Namespace(nicht_oeffnen=True))
    assert opened == []
    cli._open_folder(tmp_path, argparse.Namespace(nicht_oeffnen=False))
    cli._open_folder(tmp_path, argparse.Namespace())          # z. B. nach «maschine»: Standard öffnen
    assert opened == [tmp_path, tmp_path]


def test_commands_know_the_switch(monkeypatch):
    seen = []
    for name in ("cmd_auswertung", "cmd_simulation", "cmd_trichter"):
        monkeypatch.setattr(cli, name, lambda args: seen.append(args.nicht_oeffnen) or 0)
    for command in ("auswertung", "simulation", "trichter"):
        assert cli.main([command, "--nicht-oeffnen"]) == 0
    assert seen == [True, True, True]


@pytest.mark.parametrize("command, refused", [
    ("w 0", True), ("w 29", True), ("w 121", True), ("w 150", True), ("w 200", True), ("w", True), ("w abc", True),
    ("w 30", False), ("w 35", False), ("w 65", False), ("w 120", False),
    ("r", False), ("pa 5.5", False), ("s", False),
])
def test_console_refuses_servo_angles_against_the_wall(command, refused):
    assert (cli.servo_command_problem(command) is not None) == refused
