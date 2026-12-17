# Minor

#### Added

- **Lemon names can come from themed word bundles.** List bundles in `[name-bundles] choose_from`: each `<name>.txt` in `bundles/` beside `config.toml` holds one five- or three-letter word a line, and `wordybin` is built in. `mix = "pure"` keeps both halves of a name from one bundle. Name words still come first, and nothing changes while `choose_from` is unset. See `docs/config.md`.
