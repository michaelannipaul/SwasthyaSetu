"""Live Geniffy integration smoke test; requires backend/.env credentials."""

import os

import pytest

from memory import MemoryServiceError, run_geniffy_smoke_test


def test_geniffy_round_trip_and_cleanup():
    if not os.getenv("GENIFFY_API_KEY"):
        pytest.skip("Set GENIFFY_API_KEY in backend/.env to run the live Geniffy test.")
    try:
        briefing = run_geniffy_smoke_test()
    except MemoryServiceError as exc:
        pytest.fail(str(exc))
    assert "penicillin" in briefing.lower()
    assert "cbc" in briefing.lower()


if __name__ == "__main__":
    if not os.getenv("GENIFFY_API_KEY"):
        raise SystemExit("Set GENIFFY_API_KEY in backend/.env before running this live test.")
    print(run_geniffy_smoke_test())
