# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

import json
from datetime import datetime, UTC
from genlayer import TreeMap, gl, u256


def candle_url(start: int) -> str:
    if not 1230768000 <= start <= 4102444680 or start % 60:
        raise ValueError("Expected a minute-aligned Unix timestamp from 2009 through 2099")
    first = datetime.fromtimestamp(start, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    last = datetime.fromtimestamp(start + 120, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        "https://api.exchange.coinbase.com/products/BTC-USD/candles"
        f"?granularity=60&start={first}&end={last}"
    )


def parse_close_cents(body: bytes, start: int) -> int:
    rows = json.loads(body, parse_float=str)
    if not isinstance(rows, list):
        raise ValueError("Expected a candle array")
    matching = [
        row for row in rows
        if isinstance(row, list) and len(row) == 6 and row[0] == start
    ]
    if len(matching) != 1:
        raise ValueError("Expected exactly one candle for the requested minute")
    whole, _, fraction = str(matching[0][4]).partition(".")
    if not whole.isascii() or not whole.isdecimal() or len(whole) > 12:
        raise ValueError("Invalid candle close")
    if fraction and (not fraction.isascii() or not fraction.isdecimal() or len(fraction) > 2):
        raise ValueError("Expected a USD close with at most two decimal places")
    cents = int(whole) * 100 + int(fraction.ljust(2, "0"))
    if cents <= 0:
        raise ValueError("Expected a positive candle close")
    return cents


class CoinbaseCandle(gl.Contract):
    close_by_minute: TreeMap[u256, u256]

    def __init__(self):
        pass

    @gl.public.write
    def import_close(self, minute: u256) -> None:
        if minute in self.close_by_minute:
            return
        start = int(minute)
        url = candle_url(start)

        def fetch_close():
            response = gl.nondet.web.get(url)
            if response.status != 200:
                raise ValueError("Coinbase request failed")
            return parse_close_cents(response.body, start)

        self.close_by_minute[minute] = u256(gl.eq_principle.strict_eq(fetch_close))

    @gl.public.view
    def get_close_cents(self, minute: u256) -> u256:
        return self.close_by_minute.get(minute, u256(0))
