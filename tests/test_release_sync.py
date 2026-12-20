"""Offline unit tests for src/check_release_sync.py."""
from src.check_release_sync import next_safe_id_number


def test_next_safe_id_number_empty():
    assert next_safe_id_number("CHT-TEST-", []) == 1


def test_next_safe_id_number_ignores_other_prefixes():
    ids = ["CHT-MENA-1728", "CHT-FR-1414", "CHT-UK-508", "CHT-UK-1412", "CHT-UK-abc"]
    assert next_safe_id_number("CHT-UK-", ids) == 1413
    assert next_safe_id_number("CHT-FR-", ids) == 1415
    assert next_safe_id_number("CHT-MENA-", ids) == 1729
    assert next_safe_id_number("CHT-PL-", ids) == 1


def test_next_safe_id_number_handles_leading_zeros():
    ids = ["CHT-ES-001", "CHT-ES-099", "CHT-ES-112"]
    assert next_safe_id_number("CHT-ES-", ids) == 113
