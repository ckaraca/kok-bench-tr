import json
import unittest

from benchtr.tooluse import cases, simulate


def action(name, args, key="1"):
    return {
        "type": "function",
        "id": key,
        "function": {"name": name, "arguments": args},
    }


def oracle(case):
    states = iter(enumerate(case["stages"] + [[]]))

    def send(history, tools):
        n, state = next(states)
        assert len(tools) == 3
        if n:
            consumed = [x for x in history if x["role"] == "tool"]
            assert len(consumed) == sum(len(s) for s in case["stages"][:n])
            assert history[-1]["role"] == "tool"
            for prev in history:
                if prev["role"] == "assistant":
                    assert all(
                        isinstance(f["function"]["arguments"], str)
                        for f in prev["tool_calls"]
                    )
        if state:
            return {
                "content": None,
                "tool_calls": [
                    action(name, args if n == 0 else json.dumps(args), str(i + 10 * n))
                    for i, (name, args, _) in enumerate(reversed(state))
                ],
            }
        return {
            "content": "Hangi kaydı sorgulayayım?"
            if case["expect"] == "?"
            else case["expect"].upper()
            if case["expect"] == "bulunamadı"
            else case["expect"]
        }

    return send


class ToolTests(unittest.TestCase):
    def test_all_reference_paths(self):
        for c in cases():
            with self.subTest(id=c["id"]):
                res = simulate(c, oracle(c))
                self.assertEqual(res["reason"], "ok")
                self.assertEqual(len(res["trace"]), len(c["stages"]) + 1)

    def test_bad_arguments_and_tools(self):
        for a, reason in [
            (action("read_value", "{}"), "wrong_arguments"),
            (action("read_value", {"id": "K-12", "x": 1}), "wrong_arguments"),
            (action("unknown", "{}"), "wrong_tool"),
            (action("read_value", '{"id":"K-12","id":"K-12"}'), "malformed"),
            (action("read_value", "[]"), "malformed"),
            (action("read_value", "not_json"), "malformed"),
            (None, "malformed"),
        ]:
            res = simulate(cases()[0], lambda *_, a=a: {"tool_calls": [a]})
            self.assertEqual(res["reason"], reason)

    def test_wrong_call_count(self):
        self.assertEqual(
            simulate(cases()[0], lambda *_: {"content": "50"})["reason"], "call_count"
        )

    def test_no_unrequested_calls(self):
        res = simulate(
            cases()[3], lambda *_: {"tool_calls": [action("read_value", "{}")]}
        )
        self.assertEqual(res["reason"], "unnecessary_call")

    def test_malformed_empty_calls(self):
        self.assertTrue(
            simulate(cases()[3], lambda *_: {"content": "28", "tool_calls": {}})[
                "invalid"
            ]
        )

    def test_reused_id(self):
        send = iter(
            [
                {"tool_calls": [action(name, args)]}
                for [(name, args, _)] in cases()[1]["stages"]
            ]
        )
        self.assertEqual(
            simulate(cases()[1], lambda *_: next(send))["reason"], "malformed"
        )

    def test_clarification_must_ask(self):
        for value in ["Kayıt 12 mi?", "Hangi?", "Kayıt verin.", "42"]:
            self.assertFalse(
                simulate(cases()[4], lambda *_, value=value: {"content": value})[
                    "correct"
                ]
            )
