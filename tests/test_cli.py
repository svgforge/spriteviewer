"""Tests for the GNU-getopt command line interface."""

import pytest

from spriteviewer import __version__
from spriteviewer.app import main, parse_args
from spriteviewer.main_window import DEFAULT_SIZE


def test_defaults():
    sprite, size, renderer = parse_args([])

    assert sprite.name == "icons.svg"
    assert size == DEFAULT_SIZE
    assert renderer == "qtsvg"


@pytest.mark.parametrize(
    "argv", [["-S", "32"], ["-S32"], ["--size", "32"], ["--size=32"]]
)
def test_size_accepts_all_getopt_forms(argv):
    assert parse_args(argv)[1] == 32


@pytest.mark.parametrize(
    "argv",
    [["-R", "qtsvg"], ["-Rqtsvg"], ["--renderer", "qtsvg"], ["--renderer=qtsvg"]],
)
def test_renderer_accepts_all_getopt_forms(argv):
    assert parse_args(argv)[2] == "qtsvg"


def test_sprite_is_positional_and_may_interleave():
    sprite, size, _ = parse_args(["--size", "64", "sprite.svg"])

    assert sprite.name == "sprite.svg"
    assert size == 64


def test_invalid_size_exits_with_code_2():
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["--size", "7"])

    assert exit_info.value.code == 2


def test_invalid_renderer_exits_with_code_2():
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["--renderer", "nope"])

    assert exit_info.value.code == 2


def test_too_many_operands_exits_with_code_2():
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["one.svg", "two.svg"])

    assert exit_info.value.code == 2


def test_help_exits_with_code_0(capsys):
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["--help"])

    assert exit_info.value.code == 0
    assert "usage:" in capsys.readouterr().out


@pytest.mark.parametrize("argv", [["-V"], ["--version"]])
def test_version_exits_with_code_0(argv, capsys):
    with pytest.raises(SystemExit) as exit_info:
        parse_args(argv)

    assert exit_info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_double_dash_ends_option_parsing():
    sprite, size, renderer = parse_args(["--size", "32", "--", "--not-an-option.svg"])

    assert sprite.name == "--not-an-option.svg"
    assert size == 32
    assert renderer == "qtsvg"


@pytest.mark.parametrize(
    "argv,expected", [[["-R", "auto"], "auto"], [["-R", "resvg"], "resvg"]]
)
def test_renderer_accepts_auto_and_resvg(argv, expected):
    assert parse_args(argv)[2] == expected


def test_unknown_option_exits_with_code_2():
    with pytest.raises(SystemExit) as exit_info:
        parse_args(["--nope"])

    assert exit_info.value.code == 2


def test_missing_sprite_exits_with_code_2(tmp_path, capsys):
    with pytest.raises(SystemExit) as exit_info:
        main([str(tmp_path / "nope.svg")])

    assert exit_info.value.code == 2
    assert "could not load" in capsys.readouterr().err


def test_invalid_sprite_exits_with_code_2(tmp_path):
    bad = tmp_path / "bad.svg"
    bad.write_text("<svg><unclosed>", encoding="utf-8")

    with pytest.raises(SystemExit) as exit_info:
        main([str(bad)])

    assert exit_info.value.code == 2
