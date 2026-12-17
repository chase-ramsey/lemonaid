"""Name bundles: named sets of five- and three-letter words, and the names drawn from them.

A bundle file holds one word a line. Under `remix` each half of a name comes from any
selected bundle with words of its length, each such bundle equally likely, then any
word in it; under `pure` one bundle gives both halves. Reading the files is
`bundle_files`'s job.
"""

import random
from collections import abc

from .. import name_bundles_config
from . import name_words

_DRAWS = 20

# The bundles one name's two halves may come from.
_Group = tuple[name_words.Words, ...]


def parse(text: str) -> name_words.Words:
    """A bundle file's words; a line that isn't one five- or three-letter word is malformed.

    Blank lines are ignored, case too, and a repeated word counts once.
    """
    return name_words.by_length(line.strip() for line in text.splitlines() if line.strip())


def _missing(bundle: name_words.Words) -> list[str]:
    """The lengths, "five" and "three", *bundle* has no words of."""
    return [
        length for length, words in (("five", bundle.fives), ("three", bundle.threes)) if not words
    ]


def _groups(selected: abc.Sequence[name_words.Words], mix: name_bundles_config.Mix) -> list[_Group]:
    """Under `remix` all of *selected* together, under `pure` each bundle alone; a group
    that can't fill both halves is left out."""
    if mix == "pure":
        return [(bundle,) for bundle in selected if not _missing(bundle)]

    if any(b.fives for b in selected) and any(b.threes for b in selected):
        return [tuple(selected)]

    return []


def makes_names(selected: abc.Sequence[name_words.Words], mix: name_bundles_config.Mix) -> bool:
    return bool(_groups(selected, mix))


def _draw(group: _Group, rng: random.Random) -> str:
    fives = rng.choice([bundle for bundle in group if bundle.fives]).fives
    threes = rng.choice([bundle for bundle in group if bundle.threes]).threes
    return name_words.name(rng.choice(fives), rng.choice(threes))


def _search(group: _Group, held: abc.Container[str], rng: random.Random) -> str:
    """A free name *group* makes, trying its five-letter words in random order; "" if none."""
    fives = sorted({five for bundle in group for five in bundle.fives})
    threes = sorted({three for bundle in group for three in bundle.threes})
    rng.shuffle(fives)
    for five in fives:
        if free_threes := [t for t in threes if name_words.name(five, t).lower() not in held]:
            return name_words.name(five, rng.choice(free_threes))

    return ""


def free(
    selected: abc.Sequence[name_words.Words],
    mix: name_bundles_config.Mix,
    held: abc.Container[str],
    rng: random.Random,
) -> str:
    """A name *selected* makes that isn't in *held* (lowercased names), or "" when none is free.

    Draws keep the odds *mix* sets. Once several in a row are held, the groups are
    searched in random order instead, so the last free name is still found.
    """
    groups = _groups(selected, mix)
    if not groups:
        return ""

    for _ in range(_DRAWS):
        name = _draw(rng.choice(groups), rng)
        if name.lower() not in held:
            return name

    rng.shuffle(groups)
    return next((name for group in groups if (name := _search(group, held, rng))), "")


def problems(
    selected: abc.Mapping[str, name_words.Words], mix: name_bundles_config.Mix
) -> list[str]:
    """Each bundle in *selected* that lacks words of a length a half needs, and what that costs."""
    found = []
    for name, bundle in selected.items():
        missing = _missing(bundle)
        if len(missing) == 2:
            found.append(f"bundle {name} has no five- or three-letter words; skipping it")
        elif missing and mix == "pure":
            found.append(f"bundle {name} has no {missing[0]}-letter words; skipping it")
        elif missing:
            found.append(
                f"bundle {name} has no {missing[0]}-letter words; skipping it for that half"
            )

    return found
