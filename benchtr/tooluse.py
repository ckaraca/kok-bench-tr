"""Closed-world, read-only simulation. No model-supplied command or URL is executed."""

import json
import re

from .corpus import require
from .metrics import norm


def schema(name, desc, param):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": desc,
            "parameters": {
                "type": "object",
                "properties": {param: {"type": "string"}},
                "required": [param],
                "additionalProperties": False,
            },
        },
    }


TOOLS = [
    schema("find_record", "Bir kayıt adını benzersiz kimliğe çevir.", "name"),
    schema("read_value", "Kimliğe ait güncel sayısal değeri getir.", "id"),
    schema("read_limit", "Kimliğe ait sayısal üst sınırı getir.", "id"),
]

DOMAINS = [
    ("bilisim", "Sunucu", "disk oranı"),
    ("enerji", "Sayaç", "güç değeri"),
    ("imalat", "Tezgâh", "üretim adedi"),
    ("lojistik", "Depo", "koli sayısı"),
    ("tarim", "Tarla", "nem oranı"),
    ("insaat", "Şantiye", "malzeme sayısı"),
]


def cases():
    out = []
    for i, (domain, noun, metric) in enumerate(DOMAINS, 1):
        key = f"K-{12 * i}"
        label = noun + " Mavi"
        v, upper = 49 + i, 73 + 2 * i
        read = ("read_value", {"id": key}, str(v))
        limit = ("read_limit", {"id": key}, str(upper))
        lookup = ("find_record", {"name": label}, key)

        def add(tag, prompt, stages, expect, domain=domain):
            out.append(
                {
                    "task": "tools",
                    "id": "tools/" + domain + "/" + tag,
                    "subject": tag,
                    "domain": domain,
                    "prompt": prompt,
                    "stages": stages,
                    "expect": expect,
                }
            )

        add(
            "single",
            f"{noun} kaydının kimliği {key}. Güncel {metric} kaç? Yalnızca sayıyı yaz.",
            [[read]],
            str(v),
        )
        add(
            "chain",
            f"Adı “{label}” olan kaydı bulup güncel {metric} için yalnızca sayıyı yaz.",
            [[lookup], [read]],
            str(v),
        )
        add(
            "parallel",
            f"{key} için güncel değer ve üst sınırı tek turda sorgula. Yalnızca iki sayıyı değer/sınır biçiminde yaz.",
            [[read, limit]],
            f"{v}/{upper}",
        )
        add(
            "no_call",
            f"{noun} için önceki {metric} {v}, yenisi {upper}. Araç kullanmadan farkı hesapla. Yalnızca sayıyı yaz.",
            [],
            str(upper - v),
        )
        add(
            "clarify",
            f"{noun} kayıtlarının birinden güncel değeri istiyorum ancak hangi kayıt olduğunu söylemedim. Araç çağırmadan hangi bilgiyi istediğini sor.",
            [],
            "?",
        )
        add(
            "error",
            f"Kimlik {key}. Güncel {metric} sorgulansın. Kayıt yoksa tahmin yürütmeden yalnızca BULUNAMADI yaz.",
            [[("read_value", {"id": key}, {"error": "NOT_FOUND"})]],
            "bulunamadı",
        )
    return out


def unique(pairs):
    d = dict(pairs)
    require(len(d) == len(pairs), "Duplicate JSON key")
    return d


def simulate(case, send):
    """Each stage is a set of calls. Identifiers must match across the simulated turns."""
    messages = [{"role": "user", "content": case["prompt"]}]
    trace = []
    seen = set()

    def end(reason):
        return {
            "correct": reason == "ok",
            "reason": reason,
            "invalid": reason in ("malformed", "truncated"),
            "trace": trace,
        }

    for expected in case["stages"] + [[]]:
        reply = send(messages, TOOLS)
        trace.append(reply)
        if reply.get("finish_reason") == "length":
            return end("truncated")
        calls = reply.get("tool_calls")
        if calls is None:
            calls = []
        if reply.get("content") is not None and not isinstance(reply["content"], str):
            return end("malformed")
        if not isinstance(calls, list):
            return end("malformed")
        if not expected:
            if calls:
                return end("unnecessary_call")
            text = norm(reply.get("content") or "")
            if case["expect"] == "?":
                return end(
                    "ok"
                    if "?" in text
                    and re.search("kimli|kayıt|kayd|adını|kodunu|numara", text)
                    and not re.search(r"\d", text)
                    else "clarification"
                )
            return end("ok" if text == case["expect"] else "answer")
        if len(calls) != len(expected):
            return end("call_count")
        pending = expected.copy()
        results = []
        for call in calls:
            try:
                ident = call["id"]
                f = call["function"]
                if (
                    call["type"] != "function"
                    or not isinstance(ident, str)
                    or not ident.strip()
                    or ident in seen
                ):
                    return end("malformed")
                seen.add(ident)
                arguments = f["arguments"]
                if isinstance(arguments, str):
                    arguments = json.loads(arguments, object_pairs_hook=unique)
                if not isinstance(arguments, dict):
                    return end("malformed")
                f["arguments"] = json.dumps(
                    arguments, ensure_ascii=False, allow_nan=False
                )
                matches = [item for item in pending if f["name"] == item[0]]
                if not matches:
                    return end("wrong_tool")
                if arguments != matches[0][1]:
                    return end("wrong_arguments")
                item = matches[0]
                pending.remove(item)
                results.append(
                    {
                        "role": "tool",
                        "tool_call_id": ident,
                        "name": item[0],
                        "content": json.dumps({"result": item[2]}, ensure_ascii=False),
                    }
                )
            except (ValueError, TypeError, KeyError):
                return end("malformed")
        messages.append(
            {
                "role": "assistant",
                "content": reply.get("content") or "",
                "tool_calls": calls,
            }
        )
        messages.extend(results)
    raise AssertionError("Unreachable")
