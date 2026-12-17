"""`lemonaid brief bundles`: the name bundles there are to select, and how many names each makes."""

import argparse
import dataclasses
import json
import sys
from collections import abc
from pathlib import Path

from ..config import load_config
from . import bundle_files, name_words


@dataclasses.dataclass(frozen=True)
class Row:
    name: str
    fives: int
    threes: int
    names: int  # the names this bundle makes on its own
    skipped: int  # non-blank lines that aren't one five- or three-letter word
    built_in: bool


def rows(found: abc.Mapping[str, name_words.Words]) -> list[Row]:
    return [
        Row(
            name,
            len(words.fives),
            len(words.threes),
            len(words.fives) * len(words.threes),
            len(words.malformed),
            name == bundle_files.BUILT_IN,
        )
        for name, words in found.items()
    ]


def table(listed: abc.Sequence[Row]) -> str:
    header = ("Bundle", "5-letter", "3-letter", "Names", "Skipped")
    body = [
        (
            f"{row.name} (built in)" if row.built_in else row.name,
            *(f"{n:,}" for n in (row.fives, row.threes, row.names, row.skipped)),
        )
        for row in listed
    ]
    widths = [max(len(line[i]) for line in (header, *body)) for i in range(len(header))]
    return "\n".join(
        "  ".join(
            cell.ljust(width) if i == 0 else cell.rjust(width)
            for i, (cell, width) in enumerate(zip(line, widths, strict=True))
        ).rstrip()
        for line in (header, *body)
    )


def _notes(folder: Path, problems: abc.Sequence[str]) -> list[str]:
    notes = [f"Warning: {problem}" for problem in problems]
    try:
        exists = folder.is_dir()
        shadowed = exists and (folder / f"{bundle_files.BUILT_IN}.txt").is_file()
    except OSError as e:  # Python before 3.14 raises for a folder it can't read
        return [*notes, f"Can't read the bundle folder {folder}: {e.strerror or e}"]

    if not exists:
        notes.append(f"No bundle folder at {folder}; only the built-in bundle is listed")
    elif shadowed:
        notes.append(f"{bundle_files.BUILT_IN}.txt is ignored: {bundle_files.BUILT_IN} is built in")
    return notes


def cmd(args: argparse.Namespace) -> None:
    folder = bundle_files.directory(load_config().name_bundles)
    found = bundle_files.read(folder, tuple(bundle_files.bundle_names(folder)))
    listed = rows(found.bundles)
    for note in _notes(folder, found.problems):
        print(note, file=sys.stderr)

    if args.json:
        bundles = [dataclasses.asdict(row) for row in listed]
        print(json.dumps({"dir": str(folder), "bundles": bundles, "error": None}))
        return

    print(table(listed))


def add_parser(brief_subparsers: argparse._SubParsersAction) -> None:
    parser = brief_subparsers.add_parser(
        "bundles",
        help="The name bundles you can select, with their word and name counts",
        description="The name bundles in [name-bundles] dir, and the built-in wordybin",
    )
    parser.add_argument("--json", action="store_true", help="Print the result as JSON")
    parser.set_defaults(func=cmd)
