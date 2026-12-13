import unittest

from benchtr.corpus import CARD
from benchtr.metrics import paired, score, summary


def row(i, good, task="arc"):
    return {"task": task, "id": str(i), "correct": good}


class MetricsTests(unittest.TestCase):
    def test_no_guessing_mcq(self):
        q = {"labels": list("ABC"), "task": "arc", "gold": "C"}
        for a in ["c", "C.", "(C)", "C)"]:
            self.assertTrue(score(q, a)["correct"])
        for a in ["C veya A", "D", "", "Cevap C", "(C", "(C).", "c. c."]:
            self.assertTrue(score(q, a)["invalid"])
        self.assertFalse(score(q, "B")["invalid"])
        self.assertFalse(score(q, "B")["correct"])

    def test_strict_final_integer(self):
        q = {"task": "gsm8k", "gold": "-21"}
        self.assertTrue(score(q, "3 - 24\n#### -021")["correct"])
        for s in [
            "-21",
            "#### 0\n#### -21",
            "#### -21.0",
            "#### -2,1",
            "#### -21\nyanıt",
            "#### -21 TL",
        ]:
            self.assertTrue(score(q, s)["invalid"])

    def test_mentions_are_nonexclusive(self):
        self.assertEqual(
            score({"task": "identity"}, "TÜBİTAK, Bilge ve DeepSeek.")["mentions"],
            ["deepseek", "bilge", "tubitak"],
        )

    def test_paired_exact_and_holm(self):
        a = [row(i, False) for i in range(6)] + [row(9, True, "piqa")]
        b = [row(i, True) for i in range(6)] + [row(9, True, "piqa")]
        result = paired(a, b[::-1])["tasks"]
        self.assertEqual(result["arc"]["p_exact"], 2 / 64)
        self.assertEqual(result["arc"]["p_holm"], 4 / 64)
        self.assertEqual(result["piqa"]["p_exact"], 1.0)
        self.assertEqual(result["arc"]["delta_pp"], 100)
        self.assertEqual(result["arc"]["ci95_pp"], [100.0, 100.0])

    def test_macro_equal_weight_not_size_weighted(self):
        a = [row(i, False, t) for i, t in enumerate(CARD)] + [row(9, False)]
        b = [dict(r, correct=r["task"] == "arc") for r in a]
        self.assertEqual(summary(b, True)["card_macro_pct"], 25)
        self.assertEqual(paired(a, b)["card_macro"]["ci95_pp"], [25.0, 25.0])
        self.assertNotIn("card_macro_pct", summary(b, False))

    def test_symmetry(self):
        a = [row(i, i < 3) for i in range(10)]
        b = [row(i, i >= 3) for i in range(10)]
        x = paired(a, b)["tasks"]["arc"]
        y = paired(b, a)["tasks"]["arc"]
        self.assertEqual(x["p_exact"], y["p_exact"])
        self.assertEqual(x["delta_pp"], -y["delta_pp"])
        self.assertEqual(x["win"], 7)
        self.assertEqual(x["loss"], 3)

    def test_unpaired_or_nonscorable_rejected(self):
        one = row(1, True)
        for a, b in [
            ([one], [one, one]),
            ([one], [row(2, False)]),
            ([one], [row(1, False, "piqa")]),
            ([one], [row(1, 1)]),
        ]:
            with self.assertRaises(ValueError):
                paired(a, b)
        for task in ("identity", "speed"):
            with self.assertRaises(ValueError):
                paired([row(0, False, task)], [row(0, False, task)])

    def test_timing(self):
        r = {"task": "speed", "text": "bir iki", "seconds": 0.5, "tokens": 4}
        result = summary([r, r], True)["tasks"]["speed"]
        self.assertEqual(result["words_per_s"], 4)
        self.assertEqual(result["completion_tokens_per_s"], 8)
