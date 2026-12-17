"""Bundle files: each `<name>.txt` in the bundle directory, and the built-in `wordybin`."""

import dataclasses
from pathlib import Path

from .. import name_bundles_config
from ..config import get_config_path
from . import bundles, name_words

BUILT_IN = "wordybin"  # WordyBin's own lists; a `wordybin.txt` is ignored


@dataclasses.dataclass(frozen=True)
class Found:
    bundles: dict[str, name_words.Words]  # in the order asked for
    problems: tuple[str, ...] = ()  # each bundle asked for that is missing or unreadable


def directory(settings: name_bundles_config.NameBundlesConfig) -> Path:
    """`[name-bundles] dir`, a relative one from the config file's folder; else `bundles/` there."""
    return get_config_path().parent / (settings.dir or "bundles")


def _is_file(entry: Path) -> bool:
    try:
        return entry.is_file()
    except OSError:  # Python before 3.14 raises for a link into a folder it can't read
        return False


def bundle_names(folder: Path) -> list[str]:
    """`wordybin`, then the name of each `<name>.txt` file in *folder*, sorted."""
    try:
        entries = list(folder.iterdir())
    except OSError:
        entries = []

    files = sorted(
        entry.stem
        for entry in entries
        if entry.suffix == ".txt" and not entry.name.startswith(".") and _is_file(entry)
    )
    return [BUILT_IN, *(name for name in files if name != BUILT_IN)]


def read(folder: Path, wanted: tuple[str, ...]) -> Found:
    """The bundles named *wanted* in *folder*. A name must match a file exactly, so none
    can reach outside it. Bytes that aren't UTF-8 spoil only their own lines."""
    available = set(bundle_names(folder))
    found: dict[str, name_words.Words] = {}
    problems = []
    for name in wanted:
        if name not in available:
            problems.append(f"no bundle {name} in {folder}")
        elif name == BUILT_IN:
            found[name] = name_words.wordybin_words()
        else:
            try:
                text = (folder / f"{name}.txt").read_text(encoding="utf-8-sig", errors="replace")
            except OSError as e:
                problems.append(f"can't read bundle {name}: {e.strerror or e}")
                continue

            found[name] = bundles.parse(text)

    return Found(found, tuple(problems))
