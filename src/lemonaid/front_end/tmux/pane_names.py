"""The name of the lemon in each tmux pane, for the label client to show as a tab label.

A Claude or Codex hook records the pane its lemon runs in as `tmux_pane_identity`: the
pane ID and its tmux server's start time. tmux never reuses a pane ID within one server,
and the start time tells one server's panes from another's.
"""

import sqlite3
import typing as ty
from collections import abc
from pathlib import Path

from ... import brief
from ...inbox import db, ended
from ...log import get_logger

_log = get_logger("tmux.pane_names")

TIMEOUT_SECONDS = 1.0  # every tab label waits on this read

PaneIdentity = tuple[str, str]  # a pane ID and its server's start time, both as tmux prints them


def _pane(metadata: abc.Mapping[str, ty.Any]) -> PaneIdentity | None:
    match metadata.get("tmux_pane_identity"):
        case [str(pane_id), int(server_started)]:
            return pane_id, str(server_started)
        case _:
            return None


def _running(metadata: abc.Mapping[str, ty.Any]) -> bool:
    """Whether the row's session is not known to have stopped. A crashed lemon's row stays
    active for restore, and a plain session started in its pane has no row until its
    first prompt."""
    return metadata.get("exited_at") is None and not ended.cause(metadata)


def by_pane(
    rows: abc.Iterable[db.Notification], briefs: abc.Mapping[str, str]
) -> dict[PaneIdentity, str]:
    """The name of the lemon in each pane that *rows* record, given each channel's brief ID.

    Rows recording the same pane (a session cleared, or one started after another) give
    it to the one heard from last, as `own_pane.idle` does. If that one has no brief, or
    an older brief ID with no name, the pane has no name.
    """
    names: dict[PaneIdentity, str] = {}
    for row in sorted(rows, key=lambda r: max(r.created_at, r.turn_at or 0.0), reverse=True):
        pane = _pane(row.metadata) if _running(row.metadata) else None
        if pane is not None and pane not in names:
            names[pane] = brief.identity.brief_name(briefs.get(row.channel, ""))
    return {pane: name for pane, name in names.items() if name}


def read(db_path: Path | None = None) -> dict[PaneIdentity, str]:
    """`by_pane` of the inbox's tmux lemons, snoozed ones included; empty when the
    database can't be read, so every tab keeps its plain label."""
    try:
        with db.connect(db_path, timeout=TIMEOUT_SECONDS) as conn:
            rows = [
                *db.get_active(conn, switch_source="tmux"),
                *(row for row in db.get_snoozed(conn) if row.switch_source == "tmux"),
            ]
            return by_pane(rows, brief.identity.by_channel(conn))
    except sqlite3.Error as error:
        _log.warning("no lemon names for tab labels: %s", error)
        return {}
