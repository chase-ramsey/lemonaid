"""`--name-bundles`: the bundles one brief's name is drawn from, in place of `choose_from`."""

import argparse

from ..config import load_config
from . import bundle_files, bundles, identity


def add_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--name-bundles",
        metavar="BUNDLES",
        help="Draw the name from these bundles instead of [name-bundles] choose_from (sea,bakery)",
    )


def given(args: argparse.Namespace) -> tuple[str, ...]:
    """The `--name-bundles` in *args*; raises ValueError when it names no bundle, names
    one that doesn't exist, or comes with `--name-words`."""
    if args.name_bundles is None:
        return ()

    if args.name_words:
        raise ValueError("--name-bundles and --name-words can't be used together")

    selection = tuple(dict.fromkeys(n.strip() for n in args.name_bundles.split(",") if n.strip()))
    if not selection:
        raise ValueError("--name-bundles names no bundle")

    folder = bundle_files.directory(load_config().name_bundles)
    available = bundle_files.bundle_names(folder)
    if missing := [name for name in selection if name not in available]:
        raise ValueError(
            f"--name-bundles: {folder} has no {', '.join(missing)};"
            f" the bundles are {', '.join(available)}"
        )

    return selection


def made(selection: tuple[str, ...], lemon_id: str) -> bool:
    """Whether the bundles *selection* names could have made *lemon_id*'s name."""
    if not selection:
        return False

    found = bundle_files.read(bundle_files.directory(load_config().name_bundles), selection)
    name = identity.brief_name(lemon_id).lower()
    return bundles.makes(list(found.bundles.values()), name)
