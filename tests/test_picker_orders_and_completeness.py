# Copyright (c) 2026 Henry J Grech-Cini
# SPDX-License-Identifier: Apache-2.0
"""SR-0101 and SR-0102 — the selection screen's further orders and their
direction, and whether each graph is all ratified or what percentage is left.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from test_back_to_the_list import Screen, chooser, no_curses  # noqa: F401 - fixtures
from throughline_ratify import core, tui


def _graph(rel, name=None, ratified=None, gradable=None, **over):
    return core.Candidate(root=Path("/") / rel, name=name or rel, rel=rel,
                          ratified=ratified, gradable=gradable, **over)


def _order(candidates, sort, descending=None):
    return [c.rel for c in core.sort_candidates(candidates, sort, descending)]


def _picker(candidates, keys=(), width=120):
    screen = Screen([*keys, ord("q")], width=width)
    picker = tui._Picker(screen, candidates)
    picker.choose()
    return screen, picker


# --------------------------------------------------------------------------- #
# SR-0101 — by name, by number of items, and either way round
# --------------------------------------------------------------------------- #

def test_by_name_ignores_case_and_the_path():
    graphs = [_graph("a", "zeta"), _graph("b", "Beta"), _graph("c", "alpha")]
    assert _order(graphs, "name") == ["c", "b", "a"]
    assert _order(graphs, "name", descending=True) == ["a", "b", "c"]


def test_by_items_puts_the_largest_graph_first():
    graphs = [_graph("a", ratified=0, gradable=5), _graph("b", ratified=40, gradable=41),
              _graph("c", ratified=0, gradable=0)]
    assert _order(graphs, "items") == ["b", "a", "c"]
    assert _order(graphs, "items", descending=False) == ["c", "a", "b"]


@pytest.mark.parametrize("sort", core.PICKER_SORTS[1:])
@pytest.mark.parametrize("descending", [True, False])
def test_ties_are_by_path_in_either_direction(sort, descending):
    tied = [_graph(rel, "same", 1, 2, modified=5.0) for rel in ("c", "a", "b")]
    assert _order(tied, sort, descending) == ["a", "b", "c"]


@pytest.mark.parametrize("sort", ["outstanding", "items", "recent"])
@pytest.mark.parametrize("descending", [True, False])
def test_a_graph_with_no_figure_comes_last_in_either_direction(sort, descending):
    broken = _graph("a", error="unreadable")
    graphs = [broken, _graph("b", ratified=2, gradable=2, modified=1.0),
              _graph("c", ratified=0, gradable=9, modified=2.0)]
    assert _order(graphs, sort, descending)[-1] == "a"


def test_reversing_turns_the_list_round_and_keeps_the_highlight(no_curses):
    graphs = [_graph(rel, ratified=1, gradable=1) for rel in ("a", "b", "c")]
    screen, picker = _picker(graphs, [ord("I")])
    assert [c.rel for c in picker.candidates] == ["c", "b", "a"]
    assert picker.candidates[picker.pos].rel == "a"
    assert "sort:path↓" in screen.painted()


def test_each_order_starts_in_its_own_direction(no_curses):
    graphs = [_graph("a", ratified=1, gradable=1)]
    named = []
    for presses in range(len(core.PICKER_SORTS)):
        # Reversed first: choosing the next order does not carry that over.
        screen, picker = _picker(graphs, [ord("I")] * bool(presses) + [ord("s")] * presses)
        arrow = "↓" if picker.descending else "↑"
        assert f"sort:{picker.sort}{arrow}" in screen.painted()
        named.append(picker.sort + arrow)
    assert named == ["path↑", "outstanding↓", "recent↓", "name↑", "items↓"]


def test_the_direction_survives_a_change_on_disk_and_a_reload(multi_project, no_curses):
    found = core.describe_candidates(core.discover_projects(multi_project))
    picker = tui._Picker(Screen([]), found, reload=lambda: list(found))
    picker.reverse()
    picker.reload_from_disk()
    assert [c.rel for c in picker.candidates] == ["beta", "alpha"]
    (multi_project / "alpha" / "requirements" / "FR-0001.yml").touch()
    picker.idle()
    assert "changed on disk" in picker.note
    assert [c.rel for c in picker.candidates] == ["beta", "alpha"]


def test_the_direction_is_kept_for_the_sitting(chooser):
    projects, choose = chooser
    choose(projects, [ord("I"), ord("\n")])
    _, screen = choose(projects, [ord("q")])
    assert "sort:path↓" in screen.painted()


@pytest.mark.parametrize("width, offered", [(120, "I reverse"), (80, "s/I sort")])
def test_the_footer_names_the_reverse_key(no_curses, width, offered):
    screen, _ = _picker([_graph("a")], width=width)
    footer = screen.rows[screen.h - 1]
    assert offered in footer and "q leave without opening" in footer
    assert len(footer) < width


# --------------------------------------------------------------------------- #
# SR-0102 — all ratified, or the percentage still to be
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("ratified, gradable, left", [
    (32, 32, 0), (27, 28, 4), (38, 41, 7), (0, 5, 100),
    (299, 300, 1), (1, 300, 99),      # neither rounds to finished nor untouched
    (0, 0, None), (None, None, None),
])
def test_the_percentage_left(ratified, gradable, left):
    assert _graph("a", ratified=ratified, gradable=gradable).percent_left == left


def test_only_a_graph_that_is_all_ratified_is_ticked(no_curses):
    screen, _ = _picker([
        _graph("done", ratified=32, gradable=32), _graph("part", ratified=38, gradable=41),
        _graph("void", ratified=0, gradable=0), _graph("broken", error="unreadable")])
    rows = {rel: next(r for r in screen.rows.values() if r.endswith(f"  {rel}"))
            for rel in ("done", "part", "void", "broken")}
    assert "✓ 32/32 ratified  all done" in rows["done"]
    assert "38/41 ratified  7% left" in rows["part"]
    assert "0/0 ratified    no items" in rows["void"]
    assert "⚠ cannot be read" in rows["broken"]
    assert [rel for rel, row in rows.items() if "✓" in row] == ["done"]
