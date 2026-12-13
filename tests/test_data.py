import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from benchtr import corpus as c
from benchtr.__main__ import select
from benchtr.metrics import score


class DataTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_locked_sources(self):
        self.assertEqual(len(c.SOURCES), 13)
        for r in c.SOURCES:
            self.assertRegex(r["sha256"], "^[a-f0-9]{64}$")
            self.assertRegex(r["revision"], "^[a-f0-9]{40}$")
            self.assertNotIn("..", Path(r["file"]).parts)
            self.assertFalse(Path(r["file"]).is_absolute())
        self.assertEqual(sum(c.SIZES.values()), 6783)
        self.assertEqual(sum(c.SIZES[t] for t in c.CARD), 5883)

    def test_cache_corruption_fails_closed(self):
        item = {"task": "piqa", "file": "tmp", "size": 2, "sha256": c.hash_bytes(b"{}")}
        (self.root / "piqa").mkdir()
        target = self.root / "piqa/tmp"
        target.write_bytes(b"{}")
        self.assertEqual(c.verified(self.root, item), "{}")
        target.write_bytes(b"[]")
        with self.assertRaisesRegex(ValueError, "Checksum"):
            c.verified(self.root, item)

    def test_unsafe_download_not_saved(self):
        with patch("benchtr.corpus.urlopen") as call:
            call.return_value.__enter__.return_value.read.return_value = b"error"
            with self.assertRaisesRegex(ValueError, "Checksum"):
                c.fetch(self.root, ["arc"])
        self.assertEqual(list((self.root / "arc").iterdir()), [])

    def test_arc_original_labels_and_no_answer_key(self):
        row = c.convert(
            "arc",
            {
                "choices translated": {
                    "label": ["1", "2", "3"],
                    "text": ["a", "b", "c"],
                },
                "question translated": "Soru",
                "answerKey": "2",
                "question": "SECRET",
            },
            7,
        )
        self.assertEqual(row["gold"], "2")
        self.assertNotIn("SECRET", row["prompt"])
        self.assertNotIn("answerKey", row["prompt"])
        self.assertTrue(score(row, "(2)")["correct"])
        self.assertTrue(score(row, "B")["invalid"])

    def test_piqa_zero_indexed(self):
        data = {"goal_tr": "Amaç", "sol1_tr": "x", "sol2_tr": "y", "label": 0}
        self.assertEqual(c.convert("piqa", data, 0)["gold"], "A")
        data["label"] = 1
        self.assertEqual(c.convert("piqa", data, 0)["gold"], "B")
        data["label"] = True
        with self.assertRaises(ValueError):
            c.convert("piqa", data, 0)

    def test_hellaswag_label_not_position(self):
        data = {
            "question": "Soru",
            "choices": [{"label": "B", "text": "b"}, {"label": "A", "text": "a"}],
            "answer": "B",
        }
        row = c.convert("hellaswag", data, 1)
        self.assertIn("B) b", row["prompt"])
        self.assertTrue(score(row, "B")["correct"])
        data["choices"][0]["label"] = "A"
        with self.assertRaises(ValueError):
            c.convert("hellaswag", data, 1)

    def test_tmmlu(self):
        data = {"question": "Soru", "choices": list("abcde"), "answer": "E"}
        row = c.convert("tmmlu", data, 7, "History")
        self.assertEqual(row["subject"], "History")
        self.assertEqual(row["id"], "tmmlu/History/00007")
        self.assertTrue(score(row, "e.")["correct"])

    def test_gsm8k_key_never_in_prompt(self):
        row = c.convert(
            "gsm8k",
            {
                "question translated": "Soru",
                "gold_answer": "1,251",
                "solution": "SECRET",
            },
            1,
        )
        self.assertEqual(row["gold"], "1251")
        self.assertNotIn("1251", row["prompt"])
        self.assertNotIn("SECRET", row["prompt"])

    def test_wiki_requires_review(self):
        rows = c.wiki_sheet()
        path = self.root / "sample.jsonl"

        def save():
            path.write_text("".join(c.canon(r) + "\n" for r in rows), encoding="utf8")

        save()
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            c.wiki(path)
        for i, r in enumerate(rows):
            r.update(question=f"Soru {i}", answers=["İZMİR"], reviewed=True)
        save()
        self.assertTrue(score(c.wiki(path)[0], "izmir.")["correct"])
        rows[0]["url"] = rows[1]["url"]
        save()
        with self.assertRaises(ValueError):
            c.wiki(path)

    def test_builtin_suites(self):
        for key, n in {"dev": 6, "tools": 36, "speed": 30, "identity": 100}.items():
            rows = select(key, None)
            self.assertEqual(len(rows), n)
            self.assertEqual(len({r["id"] for r in rows}), n)
        self.assertEqual(
            set(Counter(r["domain"] for r in select("tools", None)).values()), {6}
        )

    def test_tokenizer_results(self):
        data = (c.ROOT / "texts.txt").read_bytes()
        lines = data.decode().splitlines()
        self.assertEqual(len(lines), 30)
        for row in json.loads((c.ROOT.parent / "docs/tokenizer.json").read_text()):
            self.assertEqual(row["corpus_sha256"], c.hash_bytes(data))
            self.assertEqual(len(row["tokens_per_line"]), len(lines))
            self.assertEqual(sum(row["tokens_per_line"]), row["tokens"])
            self.assertAlmostEqual(
                row["tokens_per_word"],
                row["tokens"] / sum(len(line.split()) for line in lines),
            )
