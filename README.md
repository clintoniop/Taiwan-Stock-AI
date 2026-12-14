# Taiwan Stock AI

**English** · [繁體中文](README.zh-TW.md)　|　[Latest release](https://github.com/clintoniop/Taiwan-Stock-AI/releases/latest) · [MIT license](LICENSE)

[![Tests](https://github.com/clintoniop/Taiwan-Stock-AI/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/clintoniop/Taiwan-Stock-AI/actions/workflows/test.yml)

Track TWSE and TPEx quotes and five levels of market depth in your browser. Compare model responses to **the same snapshot and prompt**, without the market moving between requests.

**Python 3.10+ is all you need for the dashboard.** No extra packages, brokerage account or AI key. Model analysis and Telegram delivery are opt-in. The app cannot place orders.

![Taiwan equities dashboard with six quotes, day ranges and five levels of bids and asks](docs/dashboard-en.png)

*Actual after-hours view. The fetch time at the top differs from each quote’s exchange timestamp.*

## Quick start

```sh
git clone https://github.com/clintoniop/Taiwan-Stock-AI.git
cd Taiwan-Stock-AI
python app.py
```

Open **http://127.0.0.1:8848/**. Click a column header to sort and a symbol for five levels of bids and asks. The language switch persists in your browser. The exchange supplies company names in Chinese. Red means up; green means down. Stop with Ctrl+C.

| Task | Command |
| --- | --- |
| Watch a custom list | `python app.py serve --symbols 2330,0050,otc_6488 --interval 15 --lang en` |
| Save the latest snapshot | `python app.py collect` |
| Download one month of daily bars (listed only; current month by default) | `python app.py history --symbols 2330 --month 202607` |
| Print a report | `python app.py report --lang en` |
| Run offline tests | `python -m unittest discover -s tests -v` |

## Architecture

![Quote snapshots feed the dashboard and reports; daily bars are saved separately. Models and Telegram are optional.](docs/architecture.svg)

`serve` polls the exchange and serves the dashboard locally. `report` fetches a fresh snapshot of its own. Only `--models` sends that snapshot to configured model endpoints; only `--telegram` sends the report to a chat. Use either flag or both.

### 1 · Data collection

Use up to 20 comma-separated codes, `tse_` by default and `otc_` for TPEx. Keep leading zeros. `serve` fetches automatically even with no browser open; `collect` runs once. Both replace `output/latest.json` atomically. Use your scheduler to run `collect` or `report` periodically. `history` writes `output/tse_2330-202607.json` for the example above. `--out` changes the directory.

[Exchange MIS](https://mis.twse.com.tw/) snapshots include Taipei source time, price, reference, change, open, high, low, lots and depth. [TWSE STOCK_DAY](https://www.twse.com.tw/en/trading/historical/stock-day.html) uses **shares**, not lots. These external services can change, throttle requests or delay data. Check the source terms before use, especially before sending or redistributing data.

### 2 · Dashboard

One polling loop serves all local tabs. Weekdays 08:59–13:31 Taipei: every 15 seconds by default (minimum 10); otherwise at least five minutes apart. The browser reads local state every three seconds. This is polling, not a tick feed. The time of retrieval is not the time of a trade.

- **Recent**: regular-session price with source time at most 90 seconds old. **Stale**: older intraday observation.
- **Snapshot**: past date or after the regular close. **Missing**: no eligible price; a bid never replaces a trade. An outage is flagged separately.
- The latest file is not an archive. Do not expose the loopback server to the internet.

### 3 · Compare models

Copy [`models.example.json`](models.example.json) to `models.json`. Set the model IDs and full Chat Completions URLs for your own compatible servers. For HTTPS providers add `"key_env": "MY_PROVIDER_KEY"` to each entry and set that environment variable. Use a unique `label` if two endpoints have the same model ID. Only loopback allows plain HTTP. **Inspect the configuration before running it:** it selects which server receives your snapshot and the named key.

```sh
python app.py report --models models.json --lang en
```

One to eight models receive the same JSON and prompt. Their responses are printed separately; add `--telegram` to include them in the push. Remote inference may cost money. No automatic fallback or trading action. Exit status: `0` success, `1` execution failure, `2` partial/failed analysis or invalid arguments. AI text can be incorrect; verify against the source.

### 4 · Telegram

Create a bot with **@BotFather**, start a chat with it, and set `DR_TELEGRAM_TOKEN` and `DR_TELEGRAM_CHAT` (destination chat ID) as environment variables in your shell or secret manager. No `.env` file is loaded. Run `python app.py report --telegram` to send **once**. Each successful chunk returns a message ID. If a later chunk fails, earlier chunks may already have arrived. Never commit secrets or paste them in issues.

## Contributing

Run the offline tests before submitting a change. For feed issues include the venue, Taipei timestamp and expected behavior, not account data or raw credentials. Keep reports reproducible and distinguish source time from fetch time.

## License

The code is available under the [MIT license](LICENSE). The license does not grant rights to redistribute third-party market data.
