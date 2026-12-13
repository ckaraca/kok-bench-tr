import json
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from benchtr.__main__ import compare, select
from benchtr.corpus import readlines
from benchtr.engine import complete, measure, reload_run, run
from benchtr.metrics import markdown_comparison


def fake(port, body, chat):
    return {"content": "B"}, {"completion_tokens": 1}, "stop"


class EngineTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.opts = {
            "port": 8000,
            "fmt": "raw",
            "temperature": 0.0,
            "engine": "test",
            "hardware": "cpu",
            "precision": "test",
            "limit": None,
            "call": fake,
        }

    def submit(self, name="a", suite="dev", **kwargs):
        return run(
            select(suite, None), self.root / name, name, "v1", **(self.opts | kwargs)
        )

    def test_short_response_at_limit_not_accepted(self):
        def cutoff(*args):
            return {"content": "B"}, {}, "length"

        report = self.submit(call=cutoff)
        self.assertEqual(report["tasks"]["dev"]["accuracy_pct"], 0.0)
        self.assertEqual(report["tasks"]["dev"]["truncated"], 6)

    def test_markdown(self):
        self.submit()
        self.submit("b")
        md = markdown_comparison(compare(self.root / "a", self.root / "b"))
        self.assertIn("| dev | 6 |", md)
        self.assertIn("Holm", md)
        self.assertIn("SHA-256", md)

    def test_two_runs_and_pairing(self):
        self.submit()
        self.submit("b")
        res = compare(self.root / "a", self.root / "b")
        self.assertEqual(res["tasks"]["dev"]["delta_pp"], 0.0)
        self.assertEqual(res["tasks"]["dev"]["n"], 6)
        with self.assertRaises(ValueError):
            compare(self.root / "a", self.root / "a")
        with self.assertRaises(FileExistsError):
            self.submit()

    def test_corruption(self):
        self.submit()
        path = self.root / "a/predictions.jsonl"
        path.write_text(path.read_text().replace('"seed":42', '"seed":99'))
        with self.assertRaisesRegex(ValueError, "modified"):
            reload_run(self.root / "a")

    def test_modified_report(self):
        self.submit()
        path = self.root / "a/report.json"
        path.write_text(
            path.read_text().replace('"measurements":6', '"measurements":7')
        )
        with self.assertRaisesRegex(ValueError, "Inconsistent"):
            reload_run(self.root / "a")

    def test_configuration_mismatch(self):
        self.submit()
        self.submit("b", fmt="chat")
        with self.assertRaisesRegex(ValueError, "Incompatible"):
            compare(self.root / "a", self.root / "b")

    def test_incomplete(self):
        def fail(*_):
            raise OSError("test")

        with self.assertRaises(OSError):
            self.submit(call=fail)
        self.assertFalse((self.root / "a/report.json").exists())

    def test_limited_probes(self):
        report = self.submit(limit=2)
        self.assertFalse(report["complete"])
        with self.assertRaisesRegex(ValueError, "limited"):
            reload_run(self.root / "a")

    def test_bad_settings(self):
        for opt in [
            {"limit": 0},
            {"port": 0},
            {"temperature": 0.5},
            {"engine": ""},
            {"suite": "tools"},
            {"port": 65536},
        ]:
            with self.assertRaises(ValueError):
                self.submit(**opt)

    def test_identity_seeds(self):
        self.submit(suite="identity")
        self.submit("b", "identity", temperature=0.7)
        for name, seeds in [("a", [42] * 100), ("b", list(range(42, 142)))]:
            self.assertEqual(
                [r["seed"] for r in readlines(self.root / name / "predictions.jsonl")],
                seeds,
            )

    def test_warmup_excluded(self):
        calls = []

        def answer(*args):
            calls.append(args)
            return fake(*args)

        report = self.submit(suite="speed", call=answer)
        self.assertEqual(len(calls), 31)
        self.assertEqual(report["measurements"], 30)

    def test_no_reference_in_request(self):
        def capture(port, body, chat):
            self.assertNotIn("SECRET", json.dumps(body))
            self.assertEqual(body["seed"], 42)
            self.assertEqual(body["stop"], ["\n"])
            self.assertEqual(body["repetition_penalty"], 1.0)
            if chat:
                self.assertEqual(
                    body["chat_template_kwargs"], {"enable_thinking": False}
                )
            return fake(port, body, chat)

        for f in ("chat", "raw"):
            measure(
                {
                    "task": "arc",
                    "id": "a",
                    "prompt": "Q",
                    "labels": ["A", "B"],
                    "gold": "SECRET",
                },
                {"model": "x", "format": f, "seed": 42, "temperature": 0.0},
                8000,
                capture,
            )

    def test_actual_http_roundtrip(self):
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                p = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if p["model"] == "error":
                    self.send_error(503)
                    return
                self.send_response(200)
                self.end_headers()
                item = {"finish_reason": "stop"}
                if self.path == "/v1/completions":
                    item["text"] = "A"
                elif self.path == "/v1/chat/completions":
                    item["message"] = {"role": "assistant", "content": "B"}
                self.wfile.write(
                    json.dumps({"model": "ok", "choices": [item]}).encode()
                )

        with HTTPServer(("127.0.0.1", 0), Handler) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                for chat, value in [(True, "B"), (False, "A")]:
                    msg, _, finish = complete(server.server_port, {"model": "ok"}, chat)
                    self.assertEqual(msg["content"], value)
                    self.assertEqual(finish, "stop")
                for bad in ["bad", "error"]:
                    with self.assertRaises(ValueError):
                        complete(server.server_port, {"model": bad}, False)
            finally:
                server.shutdown()
                t.join()
