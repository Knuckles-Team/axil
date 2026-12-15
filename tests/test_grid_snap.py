"""Grid-snap cell assignment tests (AXIL-CLIENT-R025.2).

One placement per item, identical embeddings in consecutive cells,
determinism for the same input, and the typed refusal for every
malformed input.
"""

from __future__ import annotations

import math
from typing import cast

import pytest

from axil.utils.grid_snap import (
    GridSnapError,
    GridSnapItem,
    GridSnapPlacement,
    assign_grid_snap,
    grid_width,
)


def _fixture() -> list[GridSnapItem]:
    """The shared layout fixture: twins plus seven spread-out items."""
    return [
        GridSnapItem(id="twin-a", embedding=(1, 2, 3)),
        GridSnapItem(id="twin-b", embedding=(1, 2, 3)),
        GridSnapItem(id="far-1", embedding=(9, -4, 0.5)),
        GridSnapItem(id="far-2", embedding=(-7, 8, 2)),
        GridSnapItem(id="far-3", embedding=(3, 3, -9)),
        GridSnapItem(id="far-4", embedding=(-2, -8, 6)),
        GridSnapItem(id="far-5", embedding=(5, 1, -3)),
        GridSnapItem(id="far-6", embedding=(-9, 6, 1)),
        GridSnapItem(id="far-7", embedding=(0.25, -0.5, 7.5)),
    ]


@pytest.mark.spec("AXIL-CLIENT-R025.2")
def test_placement_is_a_deterministic_bijection_of_the_tidy_grid() -> None:
    """Prove one placement per item, row-major, stable across runs."""
    items = _fixture()
    placements = assign_grid_snap(items)

    # One placement per item, each in its own cell of the tidy grid.
    assert len(placements) == len(items)
    cells = [(placement.row, placement.column) for placement in placements]
    assert len(set(cells)) == len(cells)
    # Row-major prefix: with 9 items the grid is 3 columns wide.
    assert [placement.row * 3 + placement.column for placement in placements] == list(
        range(9)
    )
    assert {placement.id for placement in placements} == {item.id for item in items}

    # Determinism: the same input gives the same placement.
    assert assign_grid_snap(items) == placements

    # The width helper agrees with the assignment and clamps to the count.
    assert grid_width(9) == 3
    assert grid_width(0) == 0
    assert grid_width(9, columns=20) == 9


@pytest.mark.spec("AXIL-CLIENT-R025.2")
def test_identical_embeddings_occupy_consecutive_cells() -> None:
    """Prove the split never cuts a run of equal values apart."""
    items = _fixture()

    order = {p.id: i for i, p in enumerate(assign_grid_snap(items))}
    assert abs(order["twin-a"] - order["twin-b"]) == 1

    with_columns = assign_grid_snap(items, columns=4)
    assert assign_grid_snap(items, columns=4) == with_columns
    twin_order = {p.id: i for i, p in enumerate(with_columns)}
    assert abs(twin_order["twin-a"] - twin_order["twin-b"]) == 1
    # The requested columns are clamped to the item count, grid stays tidy.
    assert [p.column for p in with_columns] == [0, 1, 2, 3, 0, 1, 2, 3, 0]


@pytest.mark.spec("AXIL-CLIENT-R025.2")
def test_empty_single_and_typed_refusal_layouts() -> None:
    """Prove the degenerate layouts and the typed error for malformed input."""
    assert assign_grid_snap([]) == []
    assert assign_grid_snap([GridSnapItem(id="solo", embedding=(0,))]) == [
        GridSnapPlacement(id="solo", row=0, column=0)
    ]

    # Malformed input raises the typed error, never a partial grid.
    with pytest.raises(GridSnapError):
        assign_grid_snap(
            [
                GridSnapItem(id="a", embedding=(1, 2)),
                GridSnapItem(id="b", embedding=(1,)),
            ]
        )
    with pytest.raises(GridSnapError):
        assign_grid_snap([GridSnapItem(id="a", embedding=(math.nan,))])
    with pytest.raises(GridSnapError):
        assign_grid_snap([GridSnapItem(id="a", embedding=(math.inf,))])
    with pytest.raises(GridSnapError):
        assign_grid_snap(
            [
                GridSnapItem(id="dup", embedding=(1,)),
                GridSnapItem(id="dup", embedding=(2,)),
            ]
        )
    with pytest.raises(GridSnapError):
        assign_grid_snap([GridSnapItem(id="", embedding=(1,))])
    with pytest.raises(GridSnapError):
        assign_grid_snap([GridSnapItem(id="a", embedding=())])
    with pytest.raises(GridSnapError):
        assign_grid_snap(_fixture(), columns=0)
    with pytest.raises(GridSnapError):
        assign_grid_snap(_fixture(), columns=cast(int, 1.5))
    with pytest.raises(GridSnapError):
        assign_grid_snap(_fixture(), columns=-2)
