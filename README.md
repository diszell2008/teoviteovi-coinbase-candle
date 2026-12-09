# TeoViTeoVi Coinbase BTC/USD candle integration

A GenLayer Intelligent Contract imports a historical one-minute BTC/USD close from the public Coinbase Exchange API without an API key. It stores the result in whole USD cents keyed by the Unix timestamp that opens the candle.

The contract builds the URL for the requested minute, calls the API inside GenLayer's nondeterministic block, selects the exact candle, and asks validators to agree on the normalized price with strict equality. Historical candles reduce disagreements caused by validators reading a changing spot price at different times. An already imported candle is reused. A provider outage, missing candle, invalid response, or consensus disagreement can prevent an import. This demo uses a single data provider.

## Reproduce the evidence locally

Requires Python 3.12+, pytest, and curl for the live test.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
LIVE_COINBASE=1 python -m pytest -q -s
```

The local test harness replaces GenLayer storage and consensus with an in-memory map and a single function call. The live test uses real HTTPS and calls the actual contract methods to import and read back the result. The other tests exercise a captured response, duplicate imports, HTTP errors, missing candles, invalid JSON, excess price precision, and invalid input.

- [Recorded Coinbase response](evidence/coinbase-response.json)
- [Recorded live test output](evidence/test-run.txt)
- [Coinbase Exchange API specification](https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/products/get-product-candles)

The sample timestamp is `1796688000` (2026-12-08 00:00 UTC). The API returned a close of USD 47,430.35. The local import and readback returned `4743035` cents.

## Try it in GenLayer Studio

1. Create a contract in [GenLayer Studio](https://studio.genlayer.com/) and paste [the source](contracts/coinbase_candle.py), including the dependency line.
2. Deploy with no constructor arguments.
3. Call `import_close(1796688000)` and wait for it to settle.
4. Call `get_close_cents(1796688000)`. The expected value is `4743035` if the provider still returns the recorded historical candle.

The evidence in this repository covers the live public API call and local contract logic. The Studio workflow has not been verified, and there is no deployment receipt. GenLayer Direct Mode was attempted, but SDK initialization failed before executing the contract. The local harness tests do not establish distributed consensus or validator-side API availability.
