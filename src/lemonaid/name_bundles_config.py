"""The `[name-bundles]` table: the word bundles new lemons' names are drawn from."""

import sys
import typing as ty
from dataclasses import dataclass
from pathlib import Path

Mix = ty.Literal["remix", "pure"]


@dataclass(frozen=True)
class NameBundlesConfig:
    choose_from: tuple[str, ...] = ()  # empty: no name comes from a bundle
    mix: Mix = "remix"  # remix: each half from any selected bundle; pure: both from one
    dir: Path | None = None  # None is `bundles/` beside the config file


def _warn(key: str, expected: str) -> None:
    print(f"Warning: [name-bundles] {key} must be {expected}", file=sys.stderr)


def _choose_from(raw: object) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        _warn("choose_from", f"a list of bundle names, not {raw!r}")
        return ()

    kept = []
    for item in raw:
        if isinstance(item, str) and item.strip():
            kept.append(item.strip())
        else:
            print(f"Warning: [name-bundles] choose_from: ignoring {item!r}", file=sys.stderr)
    return tuple(dict.fromkeys(kept))


def _mix(raw: object) -> Mix:
    if raw is None or raw == "remix":
        return "remix"
    if raw == "pure":
        return "pure"

    _warn("mix", f'"remix" or "pure", not {raw!r}; using "remix"')
    return "remix"


def _dir(raw: object) -> Path | None:
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        _warn("dir", f"a folder, not {raw!r}")
        return None

    try:
        return Path(raw).expanduser()
    except RuntimeError as e:
        print(f"Warning: [name-bundles] dir: {e}", file=sys.stderr)
        return None


def parse(data: object) -> NameBundlesConfig:
    if not isinstance(data, dict):
        print("Warning: [name-bundles] must be a table", file=sys.stderr)
        return NameBundlesConfig()

    return NameBundlesConfig(
        choose_from=_choose_from(data.get("choose_from")),
        mix=_mix(data.get("mix")),
        dir=_dir(data.get("dir")),
    )
