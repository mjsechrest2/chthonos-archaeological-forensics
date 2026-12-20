"""Offline unit tests for src/core/novelty.py."""

from __future__ import annotations

import pytest

from src.core.novelty import (
    DIRECT_HIT_LE_150M,
    DISTANT_500_1000M,
    NEARBY_150_500M,
    NO_HIT_GT_1000M,
    classify_novelty_distance,
    haversine_m,
    summarize_novelty_results,
)


class TestClassifyNoveltyDistance:
    def test_none_is_no_hit(self) -> None:
        assert classify_novelty_distance(None) == NO_HIT_GT_1000M

    def test_direct_hit_boundaries(self) -> None:
        assert classify_novelty_distance(0.0) == DIRECT_HIT_LE_150M
        assert classify_novelty_distance(75.3) == DIRECT_HIT_LE_150M
        assert classify_novelty_distance(150.0) == DIRECT_HIT_LE_150M

    def test_nearby_boundaries(self) -> None:
        assert classify_novelty_distance(150.1) == NEARBY_150_500M
        assert classify_novelty_distance(350.0) == NEARBY_150_500M
        assert classify_novelty_distance(500.0) == NEARBY_150_500M

    def test_distant_boundaries(self) -> None:
        assert classify_novelty_distance(500.1) == DISTANT_500_1000M
        assert classify_novelty_distance(750.0) == DISTANT_500_1000M
        assert classify_novelty_distance(1000.0) == DISTANT_500_1000M

    def test_gt_1000_is_no_hit(self) -> None:
        assert classify_novelty_distance(1000.1) == NO_HIT_GT_1000M
        assert classify_novelty_distance(5000.0) == NO_HIT_GT_1000M


class TestHaversineM:
    def test_identical_points_zero(self) -> None:
        assert haversine_m(32.110853, 37.087347, 32.110853, 37.087347) == 0.0

    def test_known_one_degree_latitude(self) -> None:
        dist = haversine_m(0.0, 0.0, 1.0, 0.0)
        assert dist == pytest.approx(111_194.9, rel=1e-3)

    def test_symmetry(self) -> None:
        d1 = haversine_m(32.46183, 37.415155, 32.485065, 37.311574)
        d2 = haversine_m(32.485065, 37.311574, 32.46183, 37.415155)
        assert d1 == pytest.approx(d2, abs=1e-9)

    def test_short_distance_known_example(self) -> None:
        # From v40_literature_crossmatch.json: CHT-NL-003 -> Ugchelse Bos = 237.5 m
        dist = haversine_m(52.16954, 5.878102, 52.17166, 5.87852)
        assert dist == pytest.approx(237.5, abs=0.5)


class TestSummarizeNoveltyResults:
    def test_empty_records(self) -> None:
        summary = summarize_novelty_results([])
        assert summary == {
            "total_sites": 0,
            "direct_hits_le_150m": 0,
            "nearby_context_150_500m": 0,
            "context_500_1000m": 0,
            "no_hit_gt_1000m": 0,
            "completely_unrecorded_gt_500m": 0,
            "pct_unrecorded_gt_500m": 0.0,
            "pct_direct_le_150m": 0.0,
        }

    def test_mixed_records_using_classification_and_fallback(self) -> None:
        records = [
            {"classification": DIRECT_HIT_LE_150M, "nearest_hit_m": 42.0},
            {"nearest_hit_m": 250.0},
            {"classification": DISTANT_500_1000M, "nearest_hit_m": 720.0},
            {"nearest_hit_m": None},
            {"nearest_hit_m": 1200.0},
        ]
        summary = summarize_novelty_results(records)
        assert summary["total_sites"] == 5
        assert summary["direct_hits_le_150m"] == 1
        assert summary["nearby_context_150_500m"] == 1
        assert summary["context_500_1000m"] == 1
        assert summary["no_hit_gt_1000m"] == 2
        assert summary["completely_unrecorded_gt_500m"] == 3
        assert summary["pct_unrecorded_gt_500m"] == 60.0
        assert summary["pct_direct_le_150m"] == 20.0
