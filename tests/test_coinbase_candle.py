from pathlib import Path
from types import SimpleNamespace
import subprocess
import os
import re

import pytest

MINUTE = 1796688000
URL = (
    "https://api.exchange.coinbase.com/products/BTC-USD/candles"
    "?granularity=60&start=2026-12-08T00:00:00Z&end=2026-12-08T00:02:00Z"
)
PATTERN = re.compile(re.escape(URL))
RESPONSE = (Path(__file__).resolve().parents[1] / "evidence/coinbase-response.json").read_text()


def mock_response(routes, status, body):
    routes[PATTERN] = SimpleNamespace(status=status, body=body.encode())


def test_import_captured_coinbase_response(harness):
    feed, routes, _ = harness
    assert feed.get_close_cents(MINUTE) == 0
    mock_response(routes, 200, RESPONSE)
    feed.import_close(MINUTE)
    assert feed.get_close_cents(MINUTE) == 4743035
    routes.clear()
    feed.import_close(MINUTE)
    assert feed.get_close_cents(MINUTE) == 4743035


@pytest.mark.parametrize(("status", "body", "error"), [
    (429, '{"message":"rate limited"}', "Coinbase request failed"),
    (200, "[]", "exactly one candle"),
    (200, "not JSON", "Expecting value"),
    (200, '[[1796688000,1,2,1,1.123,5]]', "at most two decimal places"),
])
def test_bad_response_never_writes(harness, status, body, error):
    feed, routes, _ = harness
    mock_response(routes, status, body)
    with pytest.raises(ValueError, match=error):
        feed.import_close(MINUTE)
    assert feed.get_close_cents(MINUTE) == 0


def test_rejects_unaligned_timestamp(harness):
    feed, _, _ = harness
    with pytest.raises(ValueError, match="minute-aligned"):
        feed.import_close(MINUTE + 1)

@pytest.mark.skipif(os.environ.get("LIVE_COINBASE") != "1", reason="Enable with LIVE_COINBASE=1")
def test_live_coinbase_roundtrip(harness):
    feed, _, gl = harness

    def fetch(url):
        assert url == URL
        result = subprocess.check_output([
            "curl", "--fail", "--silent", "--show-error", "--max-time", "15",
            "--write-out", "\n%{http_code}", url,
        ])
        body, _, status = result.rpartition(b"\n")
        return SimpleNamespace(status=int(status), body=body)

    gl.nondet.web.get = fetch
    feed.import_close(MINUTE)
    close = feed.get_close_cents(MINUTE)
    print(f"Coinbase BTC-USD close for {MINUTE}: {close} cents")
    assert close == 4743035
