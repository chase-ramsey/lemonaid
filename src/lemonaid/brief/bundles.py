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
_Pool = tuple[name_words.Words, ...]


def parse(text: str) -> name_words.Words:
    """A bundle file's words; a line that isn't one five- or three-letter word is malformed.

    Blank lines are skipped, case is ignored, and a repeated word counts once.
    """
    return name_words.by_length(line.strip() for line in text.splitlines() if line.strip())


def _missing(bundle: name_words.Words) -> list[str]:
    """The lengths, "five" and "three", *bundle* has no words of."""
    return [
        length for length, words in (("five", bundle.fives), ("three", bundle.threes)) if not words
    ]


def _pools(selected: abc.Sequence[name_words.Words], mix: name_bundles_config.Mix) -> list[_Pool]:
    """Under `remix` all of *selected* together, under `pure` each bundle alone; a pool
    that can't fill both halves is left out."""
    if mix == "pure":
        return [(bundle,) for bundle in selected if not _missing(bundle)]

    if any(b.fives for b in selected) and any(b.threes for b in selected):
        return [tuple(selected)]

    return []


def makes_names(selected: abc.Sequence[name_words.Words], mix: name_bundles_config.Mix) -> bool:
    return bool(_pools(selected, mix))


def makes(selected: abc.Sequence[name_words.Words], name: str) -> bool:
    """Whether some selected bundle has *name*'s five-letter half and some its three-letter half."""
    five, three = name[:5].lower(), name[5:].lower()
    return any(five in b.fives for b in selected) and any(three in b.threes for b in selected)


def _draw(pool: _Pool, rng: random.Random) -> str:
    fives = rng.choice([bundle for bundle in pool if bundle.fives]).fives
    threes = rng.choice([bundle for bundle in pool if bundle.threes]).threes
    return name_words.name(rng.choice(fives), rng.choice(threes))


def _search(pool: _Pool, held: abc.Container[str], rng: random.Random) -> str:
    """A free name *pool* makes, trying its five-letter words in random order; "" if none."""
    fives = sorted({five for bundle in pool for five in bundle.fives})
    threes = sorted({three for bundle in pool for three in bundle.threes})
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

    Draws keep the odds *mix* sets. Once several in a row are held, the pools are
    searched in random order instead, so the last free name is still found.
    """
    pools = _pools(selected, mix)
    if not pools:
        return ""

    for _ in range(_DRAWS):
        name = _draw(rng.choice(pools), rng)
        if name.lower() not in held:
            return name

    rng.shuffle(pools)
    return next((name for pool in pools if (name := _search(pool, held, rng))), "")


def problems(
    selected: abc.Mapping[str, name_words.Words], mix: name_bundles_config.Mix
) -> list[str]:
    """A warning for each bundle in *selected* that lacks words of a length, saying what is skipped."""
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
