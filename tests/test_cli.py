import io

import pytest

from stocker.cli import ask_yes


@pytest.mark.parametrize("typed, expected", [
    ("s\n", True), ("SIM\n", True), ("y\n", True), ("  s  \n", True),
    ("﻿s\n", True),  # PowerShell 5.1 manda BOM no pipe
    ("n\n", False), ("\n", False), ("﻿n\n", False), ("talvez\n", False),
])
def test_ask_yes(monkeypatch, typed, expected):
    monkeypatch.setattr("sys.stdin", io.StringIO(typed))
    assert ask_yes("? ") is expected


def test_ask_yes_sem_terminal_vale_nao(monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert ask_yes("? ") is False
