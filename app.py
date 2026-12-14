"""Taiwan Stock AI · Taiwan equities | 台股日報"""

import argparse
import json
import os
import sys
import tempfile
import time
from datetime import datetime
from http.client import HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from delivery import analyze, report, telegram
from market import TW, collect, history, symbols

DEFAULT = "2330,0050,2317,2454,2308,otc_6488"
ERRORS = (
    OSError,
    HTTPException,
    ValueError,
    RuntimeError,
    KeyError,
    TypeError,
    AttributeError,
    IndexError,
)


def save(path, data):
    content = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        tmp.write(content.encode())
    try:
        name.replace(path)
    finally:
        name.unlink(missing_ok=True)


def server(port, state, lang):
    page = Path(__file__).with_name("dashboard.html").read_text(encoding="utf-8")
    page = page.replace('data-default="en"', f'data-default="{lang}"').encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host") not in (
                f"127.0.0.1:{http.server_port}",
                f"localhost:{http.server_port}",
            ):
                return self.send_error(403)
            if self.path == "/":
                mime, body = "text/html", page
            elif self.path == "/quotes":
                mime, body = "application/json", json.dumps(state).encode()
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; connect-src 'self'; "
                "style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'",
            )
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    http = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    return http


def watch(args):
    state = {"data": None, "error": False}

    def poll():
        while True:
            try:
                data = collect(args.symbols)
                save(args.out / "latest.json", data)
                state.update(data=data, error=False)
            except ERRORS as exc:
                state["error"] = True
                print("Refresh failed / 更新失敗:", type(exc).__name__, file=sys.stderr)
            now = datetime.now(TW)
            active = now.weekday() < 5 and "08:59" <= now.strftime("%H:%M") <= "13:31"
            time.sleep(args.interval if active else max(300, args.interval))

    with server(args.port, state, args.lang) as http:
        Thread(target=poll, daemon=True).start()
        print(f"http://127.0.0.1:{http.server_port}/", flush=True)
        http.serve_forever()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("serve", "collect", "report", "history"),
        nargs="?",
        default="serve",
    )
    parser.add_argument("--symbols", type=symbols, default=DEFAULT)
    parser.add_argument("--lang", choices=("en", "zh"), default="en")
    parser.add_argument("--out", type=Path, default=Path("output"))
    parser.add_argument("--interval", type=int, default=15, help="seconds, minimum 10")
    parser.add_argument("--port", type=int, default=8848)
    parser.add_argument("--month", default=datetime.now(TW).strftime("%Y%m"))
    parser.add_argument(
        "--models", type=Path, help="trusted local JSON file, report only"
    )
    parser.add_argument("--telegram", action="store_true", help="send this report once")
    args = parser.parse_args(argv)
    if args.action != "report" and (args.telegram or args.models):
        parser.error("--telegram and --models require report / 請使用 report")
    if args.interval < 10 or not 1 <= args.port <= 65535:
        parser.error("interval >= 10, port 1–65535")
    try:
        if args.action == "serve":
            watch(args)
            return 0
        if args.action == "history":
            if len(args.symbols) != 1:
                parser.error("history: --symbols 2330")
            key = args.symbols[0]
            save(args.out / f"{key}-{args.month}.json", history(key, args.month))
            return 0
        data = collect(args.symbols)
        save(args.out / "latest.json", data)
        if args.action == "collect":
            return 0
        notes = {}
        if args.models:
            config = json.loads(args.models.read_text(encoding="utf-8-sig"))
            notes = analyze(data, config, args.lang)
        text = report(data, notes, args.lang)
        print(text)
        if args.telegram:
            ids = telegram(
                text, os.environ["DR_TELEGRAM_TOKEN"], os.environ["DR_TELEGRAM_CHAT"]
            )
            print("Telegram message IDs:", ids)
        return 2 if None in notes.values() else 0
    except ERRORS as exc:
        # Exceptions may contain a bot URL, key or private provider response.
        print(
            "Failed / 執行失敗:", type(exc).__name__, "—", args.action, file=sys.stderr
        )
        return 1
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    configure = getattr(sys.stdout, "reconfigure", None)
    if callable(configure):
        configure(encoding="utf-8")
    raise SystemExit(main())
