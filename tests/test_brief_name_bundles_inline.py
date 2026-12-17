"""`--name-bundles` names one brief from the bundles it lists, ahead of name words and `choose_from`."""

import argparse
import contextlib
import json

import pytest

from lemonaid.brief import attached, identity, store, write_cli
from lemonaid.config import get_config_path
from lemonaid.inbox import db

_PARENT = "hq.BlessBar"


def _bundle(name: str, text: str) -> None:
    path = get_config_path().parent / "bundles" / f"{name}.txt"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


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
    return {**result, "name": identity.brief_name(result.get("lemon_id") or "")}


@pytest.fixture(autouse=True)
def parent():
    path = store.briefs_dir() / "2026-09-01-hq.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# hq\n\nLemon-ID: {_PARENT}\nName words: spark tea\n")
    with db.connect() as conn:
        identity.ensure(conn, path)
    _bundle("woodland", "badger\nhazel\nowl\n")
    _bundle("sea", "coral\neel\n")
    get_config_path().write_text('[name-bundles]\nchoose_from = ["sea"]\n')
    return path


def test_the_flag_beats_the_parent_s_name_words_and_choose_from(capsys):
    result = _child(capsys, "One", "--name-bundles", "woodland")

    assert result["name"] == "HazelOwl"
    assert "name words" not in result["stderr"]


def test_without_the_flag_the_parent_s_name_words_still_come_first(capsys):
    assert _child(capsys, "One")["name"] == "SparkTea"


def test_when_the_bundles_run_out_the_parent_s_name_words_name_the_child(capsys):
    _child(capsys, "One", "--name-bundles", "woodland")

    second = _child(capsys, "Two", "--name-bundles", "woodland")

    assert second["name"] == "SparkTea"
    assert "every name --name-bundles makes is held" in second["stderr"]
    assert "Named SparkTea from the name words" in second["stderr"]


def test_when_the_bundles_and_name_words_run_out_choose_from_names_it(parent, capsys):
    parent.write_text(f"# hq\n\nLemon-ID: {_PARENT}\n")
    get_config_path().write_text(
        '[brief]\nname = "echo Marvin"\n[name-bundles]\nchoose_from = ["sea"]\n'
    )
    _child(capsys, "One", "--name-bundles", "woodland")

    second = _child(capsys, "Two", "--name-bundles", "woodland")

    assert second["name"] == "CoralEel"
    assert "every name --name-bundles makes is held" in second["stderr"]


def test_a_bundle_that_can_t_fill_a_half_warns_and_the_name_words_name_it(capsys):
    _bundle("fives", "hazel\ncoral\n")

    result = _child(capsys, "One", "--name-bundles", "fives")

    assert result["name"] == "SparkTea"
    assert "--name-bundles makes no name" in result["stderr"]


def test_an_empty_selection_is_an_error(capsys):
    result = _child(capsys, "One", "--name-bundles", "")

    assert result["error"] == "--name-bundles names no bundle"


def test_a_bundle_that_does_not_exist_fails_and_writes_nothing(capsys):
    result = _child(capsys, "One", "--name-bundles", "woodland,woodlnd")

    assert "has no woodlnd; the bundles are wordybin, sea, woodland" in result["error"]
    assert not list(store.briefs_dir().glob("*-one.md"))


def test_the_flag_can_t_be_combined_with_name_words(capsys):
    result = _child(capsys, "One", "--name-bundles", "woodland", "--name-words", "spark,tea")

    assert result["error"] == "--name-bundles and --name-words can't be used together"
    assert not list(store.briefs_dir().glob("*-one.md"))


def _attached_lemon(channel: str) -> None:
    with db.connect() as conn:
        db.add(conn, channel, "", metadata={})


def test_a_brief_made_for_a_running_lemon_takes_the_flag(capsys):
    _attached_lemon("claude:hut")

    result = _run(capsys, "new", "--channel", "claude:hut", "--name-bundles", "woodland", "Hut")

    assert result["lemon_id"] == "HazelOwl.hut"


def test_a_reroll_takes_the_flag(capsys):
    _attached_lemon("claude:hut")
    path = store.briefs_dir() / "2026-09-02-hut.md"
    path.write_text("# hut\n\nBrief-ID: CarryLeg.hut\n")
    with db.connect() as conn:
        identity.ensure(conn, path)
        attached.attach(conn, "claude:hut", path)

    result = _run(capsys, "id", "--channel", "claude:hut", "--reroll", "--name-bundles", "woodland")

    assert result["lemon_id"] == "HazelOwl.hut"


@pytest.mark.parametrize("argv", [["--set", "QuickOdd"], []])
def test_on_id_the_flag_needs_reroll_and_not_set(capsys, argv):
    _attached_lemon("claude:hut")
    path = store.briefs_dir() / "2026-09-02-hut.md"
    path.write_text("# hut\n\nBrief-ID: CarryLeg.hut\n")
    with db.connect() as conn:
        identity.ensure(conn, path)
        attached.attach(conn, "claude:hut", path)

    result = _run(capsys, "id", "--channel", "claude:hut", "--name-bundles", "woodland", *argv)

    assert result["error"] == "--name-bundles goes with --reroll, not --set"
    assert identity.from_path(path) == "CarryLeg.hut"
