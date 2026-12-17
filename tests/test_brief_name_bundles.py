"""`[name-bundles] choose_from` names every new lemon, after name words and before `[brief] name`."""

import argparse
import contextlib
import json
from pathlib import Path

import pytest

from lemonaid.brief import identity, name_words, store, write_cli
from lemonaid.config import get_config_path
from lemonaid.inbox import db

_PARENT = "hq.BlessBar"


def _config(text: str) -> None:
    get_config_path().write_text(text)


def _bundle(name: str, text: str, folder: str = "bundles") -> Path:
    path = get_config_path().parent / folder / f"{name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def _run(capsys, *argv: str) -> dict:
    """The command's JSON result, with its stderr under "stderr"."""
    parser = argparse.ArgumentParser()
    write_cli.add_parsers(parser.add_subparsers())
    args = parser.parse_args([*argv, "--json"])
    with contextlib.suppress(SystemExit):
        args.func(args)

    captured = capsys.readouterr()
    return {**json.loads(captured.out), "stderr": captured.err}


def _child(capsys, title: str, *argv: str) -> dict:
    result = _run(capsys, "new", "--child", "--parent", _PARENT, *argv, title)
    return {**result, "name": identity.brief_name(result["lemon_id"])}


@pytest.fixture(autouse=True)
def parent():
    path = store.briefs_dir() / "2026-09-01-hq.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# hq\n\nLemon-ID: {_PARENT}\n")
    with db.connect() as conn:
        identity.ensure(conn, path)
    return path


def test_unset_or_empty_changes_nothing(capsys):
    _bundle("sea", "coral\neel\n")
    _config("[brief]\nname = 'echo Marvin'\n")
    unset = _child(capsys, "One")
    _config("[brief]\nname = 'echo Robot'\n[name-bundles]\nchoose_from = []\n")
    empty = _child(capsys, "Two")

    assert (unset["name"], empty["name"]) == ("Marvin", "Robot")
    assert "Warning" not in unset["stderr"] + empty["stderr"]


def test_a_brief_attach_names_its_first_id_from_the_selection(capsys):
    _bundle("sea", "coral\neel\n")
    _config('[name-bundles]\nchoose_from = ["sea"]\n')
    path = store.briefs_dir() / "2026-09-02-tide.md"
    path.write_text("# tide\n\nStatus: working\n")
    with db.connect() as conn:
        db.add(conn, "claude:tide", "", metadata={})

    result = _run(capsys, "attach", "--channel", "claude:tide", str(path))

    assert result["lemon_id"] == "CoralEel.tide"
    assert identity.from_path(path) == "CoralEel.tide"


def test_wordybin_is_built_in_and_a_file_of_that_name_is_ignored(capsys):
    _bundle("wordybin", "coral\neel\n")
    _config('[name-bundles]\nchoose_from = ["wordybin"]\n')
    every = name_words.wordybin_words()

    names = [_child(capsys, f"Task {i}")["name"] for i in range(5)]

    assert all(n[:5].lower() in every.fives and n[5:].lower() in every.threes for n in names)
    assert "CoralEel" not in names


def test_a_relative_dir_is_found_from_the_config_file(capsys):
    _bundle("sea", "coral\neel\n", folder="themes")
    _config('[name-bundles]\ndir = "themes"\nchoose_from = ["sea"]\n')

    assert _child(capsys, "One")["name"] == "CoralEel"


def test_the_parent_s_name_words_come_before_the_selection(parent, capsys):
    parent.write_text(f"# hq\n\nLemon-ID: {_PARENT}\nName words: spark tea\n")
    _bundle("sea", "coral\neel\n")
    _config('[name-bundles]\nchoose_from = ["sea"]\n')

    assert _child(capsys, "One")["name"] == "SparkTea"


def test_when_the_name_words_run_out_the_selection_names_the_lemon(capsys):
    _bundle("sea", "coral\neel\n")
    _config('[name-bundles]\nchoose_from = ["sea"]\n')
    _child(capsys, "One", "--name-words", "spark,tea")

    second = _child(capsys, "Two", "--name-words", "spark,tea")

    assert second["name"] == "CoralEel"
    assert "Every name the name words make is taken; named CoralEel" in second["stderr"]


def test_when_every_name_is_taken_the_next_source_names_the_lemon(capsys):
    _bundle("sea", "coral\neel\n")
    _config('[brief]\nname = "echo Marvin"\n[name-bundles]\nchoose_from = ["sea"]\n')
    first = _child(capsys, "One")

    second = _child(capsys, "Two")

    assert (first["name"], second["name"]) == ("CoralEel", "Marvin")
    assert "every name [name-bundles] choose_from makes is held" in second["stderr"]


def test_a_byte_order_mark_is_ignored_and_bad_bytes_spoil_only_their_line(capsys):
    _bundle("sea", "")
    (get_config_path().parent / "bundles" / "sea.txt").write_bytes(
        b"\xef\xbb\xbfcoral\ncr\xffst\neel\n"
    )
    _config('[name-bundles]\nchoose_from = ["sea"]\n')

    assert _child(capsys, "One")["name"] == "CoralEel"


def test_a_missing_or_unreadable_bundle_is_skipped_with_a_warning(capsys):
    _bundle("sea", "coral\neel\n")
    _bundle("locked", "crust\nbun\n").chmod(0)
    _config('[name-bundles]\nchoose_from = ["sea", "typo", "locked"]\n')

    result = _child(capsys, "One")

    assert result["name"] == "CoralEel"
    assert "[name-bundles] choose_from: no bundle typo in " in result["stderr"]
    assert "[name-bundles] choose_from: can't read bundle locked" in result["stderr"]


def test_a_txt_link_that_can_t_be_checked_is_left_out(capsys):
    _bundle("sea", "coral\neel\n")
    locked = get_config_path().parent / "locked"
    locked.mkdir()
    (get_config_path().parent / "bundles" / "stray.txt").symlink_to(locked / "inner.txt")
    locked.chmod(0)
    _config('[name-bundles]\nchoose_from = ["sea"]\n')

    try:
        assert _child(capsys, "One")["name"] == "CoralEel"
    finally:
        locked.chmod(0o700)


def test_a_selection_that_can_fill_no_half_gives_way_to_the_next_source(capsys):
    _bundle("fives", "coral\nshell\n")
    _config('[brief]\nname = "echo Marvin"\n[name-bundles]\nchoose_from = ["fives"]\n')

    result = _child(capsys, "One")

    assert result["name"] == "Marvin"
    assert "bundle fives has no three-letter words" in result["stderr"]
    assert "[name-bundles] choose_from makes no name" in result["stderr"]


def test_pure_never_mixes_bundles(capsys):
    _bundle("sea", "coral\neel\n")
    _bundle("bakery", "crust\nbun\n")
    _config('[name-bundles]\nmix = "pure"\nchoose_from = ["sea", "bakery"]\n')

    names = {_child(capsys, f"Task {i}")["name"] for i in range(2)}

    assert names == {"CoralEel", "CrustBun"}
