import ast
from importlib.metadata import distribution

from ssort._flake8 import SSortChecker


def test_flake8_registration():
    (plugin,) = [
        entry
        for entry in distribution("ssort").entry_points
        if entry.group == "flake8.extension" and entry.name == "SSO001"
    ]
    assert plugin.load() is SSortChecker
    assert SSortChecker.off_by_default


def test_flake8_sorted():
    text = "def base(): pass\n\ndef top(): return base()\n"
    lines = text.splitlines(keepends=True)
    checker = SSortChecker(ast.parse(text), "stdin", lines)
    assert list(checker.run()) == []


def test_flake8_first_changed_line():
    text = (
        "#!/usr/bin/env python3\n"
        "def top(): return base()\n"
        "def base(): pass\n"
    )
    lines = text.splitlines(keepends=True)
    checker = SSortChecker(ast.parse(text), "stdin", lines)
    assert list(checker.run()) == [
        (2, 0, "SSO001 ssort would change this file", SSortChecker),
    ]
    assert "".join(lines) == text
