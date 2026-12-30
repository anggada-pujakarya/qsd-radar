"""Talks to the Apps Script engine, which owns the private Sheet and Drive folder."""
import json
import os
import time

import requests


class Engine:
    def __init__(self):
        self.url, self.key = os.environ["ENGINE_URL"].strip(), os.environ["CRAWLER_KEY"].strip()

    def call(self, action: str, tries: int = 3, **body) -> dict:
        data = json.dumps({"action": action, "key": self.key, **body}, ensure_ascii=False).encode()
        err = ""
        for i in range(tries):
            try:
                r = requests.post(self.url, data=data, headers={"Content-Type": "text/plain;charset=utf-8"}, timeout=330)
                got = r.json()
                if got.get("ok"):
                    return got
                err = got.get("error", "unknown error")
                if err in ("UNAUTHORIZED", "BAD_REQUEST"):
                    break
            except requests.RequestException as e:
                err = type(e).__name__  # never print the address: this log is public
            except ValueError:
                err = f"the engine answered HTTP {r.status_code} with a page, not data. Check that the web app is deployed for 'Anyone'"
            time.sleep(8 * (i + 1))
        raise SystemExit(f"Engine problem during {action}: {err}")
