"""CONCEPT:MERISTEM-GBOT.cockpit.through-gbot
Grid-snap cell assignment for the embedding gallery (AXIL-CLIENT-R025.2).

A pure layout module: every embedding-bearing item gets exactly one
cell of a tidy grid through a tie-aware median split of the embedding
space, so items that encode alike sit next to each other. The module
implements the arbora-city grid-snap contract; that module is not
published yet, so this repository carries the contract implementation
and cuts the import over to the published package when it arrives —
a hard cutover, no shim. The module imports nothing from Qt, httpx or
the gateway.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class GridSnapItem:
    """One item to place: a stable id and its embedding vector."""

    id: str
    embedding: Sequence[float]


@dataclass(frozen=True)
class GridSnapPlacement:
    """One placed item: its id and its cell in the tidy grid."""

    id: str
    row: int
    column: int


class GridSnapError(ValueError):
    """The typed error the module raises for malformed input.

    Every message carries the ``Grid snap refused`` prefix, matching the
    arbora-city grid-snap contract, so a caller can recognise a refusal
    from the error alone.
    """

    def __init__(self, message: str) -> None:
        super().__init__(f"Grid snap refused: {message}")


def grid_width(count: int, columns: int | None = None) -> int:
    """The grid width for ``count`` items, clamped to the item count."""
    if count <= 0:
        return 0
    if columns is None:
        return math.ceil(math.sqrt(count))
    if isinstance(columns, bool) or not isinstance(columns, int) or columns < 1:
        raise GridSnapError(f"columns must be a positive integer, got {columns!r}")
    return min(columns, count)


def _validate(items: Sequence[GridSnapItem]) -> int:
    """Check every item and answer the shared embedding dimension."""
    if len(items) == 0:
        return 0
    dimension = -1
    seen: set[str] = set()
    for index, item in enumerate(items):
        if not isinstance(item.id, str) or item.id == "":
            raise GridSnapError(f"item {index} has an empty or missing id")
        if item.id in seen:
            raise GridSnapError(f"duplicate id {item.id}")
        seen.add(item.id)
        embedding = item.embedding
        if len(embedding) == 0:
            raise GridSnapError(f"item {item.id} has no embedding")
        if dimension == -1:
            dimension = len(embedding)
        elif len(embedding) != dimension:
            raise GridSnapError(
                f"item {item.id} has {len(embedding)} dimensions, expected {dimension}"
            )
        for value in embedding:
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise GridSnapError(
                    f"item {item.id} carries a non-finite embedding value"
                )
    return dimension


def _order_group(
    indices: list[int], items: Sequence[GridSnapItem], dimension: int
) -> list[int]:
    """Order one group by a tie-aware median split of the embedding space.

    The dimension with the greatest spread is picked (ties go to the
    lowest dimension index), the group is sorted by it stably and split
    at the median. A split never cuts through a run of equal values, so
    identical embeddings stay together and end up consecutive. A group
    whose embeddings are all identical is returned as-is.
    """
    if len(indices) <= 1:
        return indices
    best_dim = 0
    best_spread = -1.0
    for d in range(dimension):
        values = [items[index].embedding[d] for index in indices]
        spread = max(values) - min(values)
        if spread > best_spread:
            best_spread = spread
            best_dim = d
    if best_spread == 0:
        return indices  # every embedding in the group is identical on every dimension
    ordered = sorted(indices, key=lambda index: items[index].embedding[best_dim])
    cut = math.ceil(len(ordered) / 2)
    # Never separate a run of equal values: move the cut to the edge of
    # the run it lands in, choosing the edge closer to the median so the
    # halves stay balanced.
    if 0 < cut < len(ordered):
        pivot = items[ordered[cut]].embedding[best_dim]
        if items[ordered[cut - 1]].embedding[best_dim] == pivot:
            start = cut
            while start > 0 and items[ordered[start - 1]].embedding[best_dim] == pivot:
                start -= 1
            end = cut
            while (
                end < len(ordered) - 1
                and items[ordered[end + 1]].embedding[best_dim] == pivot
            ):
                end += 1
            cut = start if cut - start <= end + 1 - cut else end + 1
    if cut == 0 or cut == len(ordered):
        return indices  # the whole group is one equal run
    return _order_group(ordered[:cut], items, dimension) + _order_group(
        ordered[cut:], items, dimension
    )


def assign_grid_snap(
    items: Sequence[GridSnapItem], columns: int | None = None
) -> list[GridSnapPlacement]:
    """Assign every item to exactly one cell of a tidy grid.

    The placements fill the grid row-major (one item per cell, no two
    items share a cell) and identical embeddings occupy consecutive
    cells. Raises :class:`GridSnapError` for malformed input.
    """
    dimension = _validate(items)
    width = grid_width(len(items), columns)
    if len(items) == 0:
        return []
    ordered = _order_group(list(range(len(items))), items, dimension)
    return [
        GridSnapPlacement(
            id=items[index].id,
            row=position // width,
            column=position % width,
        )
        for position, index in enumerate(ordered)
    ]
