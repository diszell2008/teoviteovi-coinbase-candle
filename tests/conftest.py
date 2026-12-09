"""Minimal local harness for exercising contract code outside GenVM."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def harness(monkeypatch):
    import sys

    state = {}
    routes = {}
    def web_get(url):
        for pattern, response in routes.items():
            if pattern.fullmatch(url):
                return response
        raise AssertionError(f"Unexpected web request: {url}")

    public = SimpleNamespace(view=lambda fn: fn, write=lambda fn: fn)
    gl = SimpleNamespace(
        Contract=object, public=public,
        nondet=SimpleNamespace(web=SimpleNamespace(get=web_get)),
        eq_principle=SimpleNamespace(strict_eq=lambda fn: fn()),
    )
    monkeypatch.setitem(sys.modules, "genlayer", SimpleNamespace(gl=gl, u256=int, TreeMap=dict))
    source = Path(__file__).resolve().parents[1] / "contracts/coinbase_candle.py"
    spec = importlib.util.spec_from_file_location("coinbase_candle", source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    contract = module.CoinbaseCandle()
    contract.close_by_minute = state
    return contract, routes, gl
