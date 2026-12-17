"""`[name-bundles]`: the selection, how it mixes, and where the bundle files are."""

from pathlib import Path

from lemonaid import name_bundles_config
from lemonaid.brief import bundle_files
from lemonaid.config import get_config_path


def test_unset_selects_nothing():
    assert name_bundles_config.parse({}) == name_bundles_config.NameBundlesConfig()


def test_a_selection_is_trimmed_and_drops_repeats():
    parsed = name_bundles_config.parse({"choose_from": [" sea", "bakery", "sea"], "mix": "pure"})

    assert parsed.choose_from == ("sea", "bakery")
    assert parsed.mix == "pure"


def test_bad_values_warn_and_fall_back(capsys):
    parsed = name_bundles_config.parse({"choose_from": "sea", "mix": "blend", "dir": 3})

    assert parsed == name_bundles_config.NameBundlesConfig()
    err = capsys.readouterr().err
    assert "[name-bundles] choose_from must be a list of bundle names" in err
    assert '[name-bundles] mix must be "remix" or "pure", not \'blend\'' in err
    assert "[name-bundles] dir must be a folder" in err


def test_a_dir_naming_an_unknown_user_warns(capsys):
    assert name_bundles_config.parse({"dir": "~no-such-user-for-lemonaid/b"}).dir is None
    assert "[name-bundles] dir:" in capsys.readouterr().err


def test_a_value_that_is_not_a_table_warns_and_selects_nothing(capsys):
    assert name_bundles_config.parse(["sea"]) == name_bundles_config.NameBundlesConfig()
    assert "[name-bundles] must be a table" in capsys.readouterr().err


def test_a_bad_entry_is_skipped_with_a_warning(capsys):
    parsed = name_bundles_config.parse({"choose_from": ["sea", 7, ""]})

    assert parsed.choose_from == ("sea",)
    assert "choose_from: ignoring 7" in capsys.readouterr().err


def test_the_directory_is_beside_the_config_file_unless_set():
    beside = get_config_path().parent

    assert bundle_files.directory(name_bundles_config.parse({})) == beside / "bundles"
    assert bundle_files.directory(name_bundles_config.parse({"dir": "themes"})) == beside / "themes"
    assert bundle_files.directory(name_bundles_config.parse({"dir": "/srv/b"})) == Path("/srv/b")
    assert bundle_files.directory(name_bundles_config.parse({"dir": "~/b"})) == Path.home() / "b"
