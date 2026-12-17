"""Name bundles: parsing a bundle file, and drawing free names from a selection."""

import random

from lemonaid.brief import bundles, name_words

_SEA = name_words.Words(("coral", "shell", "tidal"), ("eel", "cod", "ray"))
_BAKERY = name_words.Words(("bread", "crust", "flour"), ("bun", "pie", "jam"))


def _bundle_of(name: str) -> str:
    """Which of `sea` and `bakery` each half of *name* is from, such as "sea+bakery"."""
    five, three = name[:5].lower(), name[5:].lower()
    of_five = "sea" if five in _SEA.fives else "bakery"
    of_three = "sea" if three in _SEA.threes else "bakery"
    return f"{of_five}+{of_three}"


def test_a_bundle_is_one_word_a_line_and_other_lines_are_skipped():
    words = bundles.parse("Coral\r\neel\n\n  shell \nsea eel\nnaïve\ncoral\nreef-y\n")

    assert words == name_words.Words(
        fives=("coral", "shell"), threes=("eel",), malformed=("sea eel", "naïve", "reef-y")
    )


def test_one_bundle_makes_names_from_its_own_words():
    sea = bundles.parse("coral\neel\n")

    assert bundles.free([sea], "remix", set(), random.Random(0)) == "CoralEel"


def test_remix_pairs_every_bundle_with_every_other():
    rng = random.Random(4)
    drawn = {_bundle_of(bundles.free([_SEA, _BAKERY], "remix", set(), rng)) for _ in range(400)}

    assert drawn == {"sea+sea", "sea+bakery", "bakery+sea", "bakery+bakery"}


def test_pure_takes_both_halves_from_one_bundle():
    rng = random.Random(4)
    drawn = {_bundle_of(bundles.free([_SEA, _BAKERY], "pure", set(), rng)) for _ in range(400)}

    assert drawn == {"sea+sea", "bakery+bakery"}


def test_the_last_free_name_is_found():
    every = {f"{f}{t}" for f in _SEA.fives for t in _SEA.threes}
    held = every - {"tidalcod"}

    assert bundles.free([_SEA], "remix", held, random.Random(0)) == "TidalCod"


def test_no_name_is_free_when_every_one_is_held():
    held = {f"{f}{t}" for f in _SEA.fives for t in _SEA.threes}

    assert bundles.free([_SEA], "remix", held, random.Random(0)) == ""
    assert bundles.makes_names([_SEA], "remix")


def test_under_remix_a_bundle_of_one_length_still_fills_its_half():
    fives_only = name_words.Words(fives=("crust",))
    threes_only = name_words.Words(threes=("eel",))

    assert bundles.free([fives_only, threes_only], "remix", set(), random.Random(0)) == "CrustEel"
    assert bundles.problems({"crusts": fives_only}, "remix") == [
        "bundle crusts has no three-letter words; skipping it for that half"
    ]


def test_under_pure_a_bundle_of_one_length_is_skipped():
    fives_only = name_words.Words(fives=("crust",))
    threes_only = name_words.Words(threes=("eel",))

    assert not bundles.makes_names([fives_only, threes_only], "pure")
    assert bundles.free([fives_only, threes_only], "pure", set(), random.Random(0)) == ""
    assert bundles.problems({"crusts": fives_only, "empty": name_words.NONE}, "pure") == [
        "bundle crusts has no three-letter words; skipping it",
        "bundle empty has no five- or three-letter words; skipping it",
    ]


def test_no_bundles_make_no_names():
    assert not bundles.makes_names([], "remix")
    assert bundles.free([], "remix", set(), random.Random(0)) == ""
