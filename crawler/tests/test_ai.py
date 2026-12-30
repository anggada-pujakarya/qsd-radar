"""How the crawler behaves when the free AI models are busy, too slow or retired."""
import json
import unittest
from unittest import mock

from crawler import ai


class Answer:
    def __init__(self, code, body=None):
        self.status_code, self.ok, self.text = code, code == 200, ""
        self.body = body

    def json(self):
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(self.body)}]}}]}


class Busy(unittest.TestCase):
    def run_with(self, answers):
        sent = []

        def post(url, headers, timeout, json):
            sent.append((url.rsplit("/", 1)[1].split(":")[0], json["generationConfig"].get("thinkingConfig")))
            a = answers.pop(0)
            if isinstance(a, Exception):
                raise a
            return a
        with mock.patch.object(ai, "_models", {True: ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"], False: []}), mock.patch.object(ai, "_strikes", {}) as strikes, \
                mock.patch.object(ai, "SPACING", 0), mock.patch.object(ai, "session", return_value=mock.Mock(post=post)), mock.patch.object(ai, "_head", return_value={}), mock.patch("builtins.print"):
            return ai.ask("x", {}), sent, dict(strikes)

    def test_next_model_when_one_is_busy_or_silent(self):
        got, sent, strikes = self.run_with([Answer(503), Answer(200, {"a": 1})])
        self.assertEqual((got, [m for m, _ in sent], strikes), ({"a": 1}, ["gemini-3.5-flash-lite", "gemini-2.5-flash-lite"], {"gemini-3.5-flash-lite": 1}))
        self.assertEqual([t for _, t in sent], [{"thinkingLevel": "low"}, {"thinkingBudget": 0}])
        got, _, strikes = self.run_with([TimeoutError(), Answer(200, {"a": 1})])
        self.assertEqual((got, strikes), ({"a": 1}, {"gemini-3.5-flash-lite": 2}))

    def test_a_setting_a_model_does_not_know_is_left_out(self):
        got, sent, strikes = self.run_with([Answer(400), Answer(200, {"a": 1})])
        self.assertEqual((got, sent, strikes), ({"a": 1}, [("gemini-3.5-flash-lite", {"thinkingLevel": "low"}), ("gemini-3.5-flash-lite", None)], {}))


if __name__ == "__main__":
    unittest.main()
