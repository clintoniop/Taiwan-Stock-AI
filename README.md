# Daily Report · Taiwan equities

**English** · [繁體中文](README.zh-TW.md)

Watch TWSE and TPEx stocks on a local dashboard, save exchange data, and compare how several language models describe **the same timestamped snapshot**. Send the report to Telegram only when you ask. Python 3.10+; no Python packages, brokerage account, or AI key needed for market data.

This is a standalone public adaptation of Daily Report. It contains four components, not a trading engine. It does not place orders or include a portfolio, proprietary strategy, historical dataset or credentials.

## Run locally

```sh
git clone https://github.com/clintoniop/daily-report-oss.git
cd daily-report-oss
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

### 1 · Data collection

Use up to 20 comma-separated codes, `tse_` by default and `otc_` for TPEx. Keep leading zeros. `serve` fetches automatically even with no browser open; `collect` runs once. Both replace `output/latest.json` atomically. Use your scheduler to run `collect` or `report` periodically. `history` writes `output/tse_2330-202607.json` for the example above. `--out` changes the directory.

[Exchange MIS](https://mis.twse.com.tw/) snapshots include Taipei source time, price, reference, change, open, high, low, lots and depth. [TWSE STOCK_DAY](https://www.twse.com.tw/en/trading/historical/stock-day.html) uses **shares**, not lots. These external services can change, throttle requests or delay data. Check the source terms before use, especially before sending or redistributing data.

### 2 · Dashboard

One polling loop serves all local tabs. Weekdays 08:59–13:31 Taipei: every 15 seconds by default (minimum 10); otherwise at least five minutes apart. The browser reads local state every three seconds. This is polling, not a tick feed. The time of retrieval is not the time of a trade.

- **Recent**: regular-session price with source time at most 90 seconds old. **Stale**: older intraday observation.
- **Snapshot**: past date or after the regular close. **Missing**: no eligible price; a bid never replaces a trade. An outage is flagged separately.
- The latest file is not an archive. Do not expose the loopback server to the internet.

### 3 · Telegram

Create a bot with **@BotFather**, start a chat with it, and set `DR_TELEGRAM_TOKEN` and `DR_TELEGRAM_CHAT` (destination chat ID) as environment variables in your shell or secret manager. No `.env` file is loaded. Run `python app.py report --telegram` to send **once**. Each successful chunk returns a message ID. If a later chunk fails, earlier chunks may already have arrived. Never commit secrets or paste them in issues.

### 4 · Compare models

Copy [`models.example.json`](models.example.json) to `models.json`. Set the model IDs and full Chat Completions URLs for your own compatible servers. For HTTPS providers add `"key_env": "MY_PROVIDER_KEY"` to each entry and set that environment variable. Use a unique `label` if two endpoints have the same model ID. Only loopback allows plain HTTP. **Inspect the configuration before running it:** it selects which server receives your snapshot and the named key.

```sh
python app.py report --models models.json --lang en
```

One to eight models receive the same JSON and prompt. Their responses are printed separately; add `--telegram` to include them in the push. Remote inference may cost money. No automatic fallback or trading action. Exit status: `0` success, `1` execution failure, `2` partial/failed analysis or invalid arguments. AI text can be incorrect; verify against the source.

## Contributing

Run the offline tests before submitting a change. For feed issues include the venue, Taipei timestamp and expected behavior, not account data or raw credentials. Keep reports reproducible and distinguish source time from fetch time.
