"""`lemonaid brief bundles` lists each bundle with its word, name and skipped-line counts."""

import argparse
import json
from pathlib import Path

from lemonaid.brief import bundles_cli, cli
from lemonaid.config import get_config_path


def _folder() -> Path:
    folder = get_config_path().parent / "bundles"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _sea(fives: int, threes: int, skipped: int = 0) -> str:
    five = [f"{chr(97 + i // 26)}{chr(97 + i % 26)}xyz" for i in range(fives)]
    three = [f"{chr(97 + i // 26)}{chr(97 + i % 26)}q" for i in range(threes)]
    return "\n".join([*five, *three, *(["sea eel"] * skipped)]) + "\n"


def _listed(capsys) -> tuple[dict, str]:
    """`lemonaid brief bundles --json`, run through the brief parser."""
    parser = argparse.ArgumentParser()
    cli.setup_parser(parser.add_subparsers())
    args = parser.parse_args(["brief", "bundles", "--json"])
    args.func(args)
    captured = capsys.readouterr()
    return json.loads(captured.out), captured.err


def test_a_bundle_shows_its_counts_and_names(capsys):
    (_folder() / "sea.txt").write_text(_sea(50, 20, skipped=2))

    bundles_cli.cmd(argparse.Namespace(json=False))
    out = capsys.readouterr().out

    assert out.splitlines() == [
        "Bundle               5-letter  3-letter   Names  Skipped",
        "wordybin (built in)       512       128  65,536        0",
        "sea                        50        20   1,000        2",
    ]


def test_only_txt_files_are_bundles(capsys):
    folder = _folder()
    (folder / "sea.txt").write_text(_sea(2, 1))
    (folder / "README.md").write_text("# Bundles\n")
    (folder / ".git").mkdir()
    (folder / ".git" / "HEAD.txt").write_text("ref\n")
    (folder / "notes.txt").mkdir()

    result, _ = _listed(capsys)

    assert [b["name"] for b in result["bundles"]] == ["wordybin", "sea"]
    assert result["bundles"][1] == {
        "name": "sea",
        "fives": 2,
        "threes": 1,
        "names": 2,
        "skipped": 0,
        "built_in": False,
    }
    assert result["dir"] == str(folder)


def test_a_wordybin_file_is_listed_once_as_the_built_in_one(capsys):
    (_folder() / "wordybin.txt").write_text("coral\neel\n")

    result, err = _listed(capsys)

    assert [(b["name"], b["names"]) for b in result["bundles"]] == [("wordybin", 65_536)]
    assert "wordybin.txt is ignored" in err


def test_without_a_bundle_folder_only_wordybin_is_listed(capsys):
    result, err = _listed(capsys)

    assert [b["name"] for b in result["bundles"]] == ["wordybin"]
    assert "No bundle folder at " in err


def test_a_folder_that_can_t_be_read_still_lists_wordybin(capsys):
    folder = _folder()
    (folder / "sea.txt").write_text(_sea(2, 1))
    folder.chmod(0)
    try:
        result, _ = _listed(capsys)
    finally:
        folder.chmod(0o700)

    assert [b["name"] for b in result["bundles"]] == ["wordybin"]
