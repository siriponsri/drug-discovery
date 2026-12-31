#!/usr/bin/env python3
"""Independent standard-library reference for sensitivity-v1 grid enumeration."""

from __future__ import annotations

from collections.abc import Sequence


OPTIONS: tuple[tuple[str, int, int, int], ...] = (
    ("A", 95, 80, 32),
    ("B", 75, 88, 18),
    ("C", 58, 72, 8),
)
EXPECTED_GRID_SIZE = 51 * 51 * 41


def reference() -> list[list[int]]:
    """Return per-day counts [soleA, soleB, soleC, tied].

    For each day, precompute each option's fit/readiness/capacity components.
    Then sort the three exact integer scores for every weight pair and count
    all options equal to the maximum as either a sole leader or a joint tie.
    """
    by_day: list[list[int]] = []
    for days_available in range(41):
        components: list[tuple[int, int, int]] = []
        for _, fit, readiness, required_days in OPTIONS:
            capacity = max(0, 100 - 5 * max(0, required_days - days_available))
            components.append((fit - capacity, readiness - capacity, capacity))

        counts = [0, 0, 0, 0]
        for fit_weight in range(51):
            for readiness_weight in range(51):
                # Integer numerator is the displayed score multiplied by 100.
                ranked: list[tuple[int, int]] = []
                for option_index, (fit_delta, readiness_delta, capacity) in enumerate(components):
                    score = (
                        fit_weight * fit_delta
                        + readiness_weight * readiness_delta
                        + 100 * capacity
                    )
                    ranked.append((score, option_index))
                ranked.sort()
                best_score = ranked[-1][0]
                leaders = [index for score, index in ranked if score == best_score]
                if len(leaders) == 1:
                    counts[leaders[0]] += 1
                else:
                    counts[3] += 1
        by_day.append(counts)
    return by_day


def _validate(rows: Sequence[Sequence[int]]) -> int:
    if len(rows) != 41 or any(len(row) != 4 for row in rows):
        raise ValueError("reference grid must have 41 day rows of four counts")
    total = sum(sum(row) for row in rows)
    if total != EXPECTED_GRID_SIZE:
        raise ValueError(f"grid size mismatch: expected {EXPECTED_GRID_SIZE}, got {total}")
    return total


def main() -> int:
    rows = reference()
    total = _validate(rows)
    totals = [sum(row[index] for row in rows) for index in range(4)]
    print(f"grid_size={total} (expected {EXPECTED_GRID_SIZE})")
    print(f"soleA={totals[0]} soleB={totals[1]} soleC={totals[2]} tied={totals[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
