"""Serial OpenAI-compatible client restricted to loopback. No API keys or redirects."""

import json
import platform
import time
from http.client import HTTPConnection
from pathlib import Path

from . import __version__
from .corpus import ROOT, canon, fingerprint, hash_bytes, readlines, require
from .metrics import score, summary, words
from .tooluse import simulate


def token_report(tokenizer_json):
    from tokenizers import Tokenizer
    from tokenizers import __version__ as tok_version

    data = (ROOT / "texts.txt").read_bytes()
    lines = data.decode("utf8").splitlines()
    tok = Tokenizer.from_file(str(tokenizer_json))
    tok.no_truncation()
    tok.no_padding()
    lengths = []
    for s in lines:
        ids = tok.encode(s, add_special_tokens=False).ids
        require(tok.decode(ids, skip_special_tokens=False) == s, "Lossy tokenizer")
        lengths.append(len(ids))
    total = sum(words(s) for s in lines)
    return {
        "corpus_sha256": hash_bytes(data),
        "tokenizer_sha256": hash_bytes(Path(tokenizer_json).read_bytes()),
        "library": tok_version,
        "sentences": len(lines),
        "words": total,
        "tokens": sum(lengths),
        "tokens_per_word": sum(lengths) / total,
        "utf8_bytes_per_token": sum(len(s.encode()) for s in lines) / sum(lengths),
        "tokens_per_line": lengths,
    }


def complete(port, body, chat):
    con = HTTPConnection("127.0.0.1", port, timeout=300)
    try:
        con.request(
            "POST",
            "/v1/" + ("chat/completions" if chat else "completions"),
            body=canon(body).encode(),
            headers={"Content-Type": "application/json"},
        )
        res = con.getresponse()
        if res.status != 200:
            raise ValueError(f"Local vLLM HTTP {res.status}. No row dropped.")
        result = json.loads(res.read())
    finally:
        con.close()
    require(result.get("model") == body["model"], "Server model alias changed")
    require(len(result["choices"]) == 1, "Expected one response")
    choice = result["choices"][0]
    require(
        choice["finish_reason"] in ("stop", "length", "tool_calls"),
        "Unexpected finish state",
    )
    msg = choice["message"] if chat else {"content": choice["text"]}
    require(
        isinstance(msg, dict)
        and (msg.get("content") is None or isinstance(msg["content"], str)),
        "Unexpected response",
    )
    return msg, result.get("usage", {}), choice["finish_reason"]


def measure(row, cfg, port, call=complete):
    task = row["task"]
    chat = cfg["format"] == "chat"
    seed = cfg["seed"]
    if task == "identity" and cfg["temperature"] > 0:
        seed += row["trial"]
    params = {
        "model": cfg["model"],
        "temperature": cfg["temperature"] if task == "identity" else 0,
        "seed": seed,
        "repetition_penalty": 1.0,
        "top_p": 1.0,
        "top_k": -1,
        "max_tokens": {
            "gsm8k": 512,
            "identity": 64,
            "speed": 128,
            "wiki": 96,
            "tools": 256,
        }.get(task, 128 if task == "dev" and "labels" not in row else 12),
    }
    if "labels" in row:
        params["stop"] = ["\n"]
    if chat:
        params["chat_template_kwargs"] = {"enable_thinking": False}
    result = {
        "id": row["id"],
        "task": task,
        "subject": row.get("subject", ""),
        "domain": row.get("domain", ""),
        "seed": seed,
    }
    start = time.perf_counter()
    if task == "tools":
        require(chat, "Tools require chat")

        def send(history, schemas):
            msg, _, finish = call(
                port,
                dict(params, messages=history, tools=schemas, tool_choice="auto"),
                True,
            )
            return dict(msg, finish_reason=finish)

        result.update(simulate(row, send))
    else:
        if chat:
            params["messages"] = [{"role": "user", "content": row["prompt"]}]
        else:
            params["prompt"] = row["prompt"]
        msg, usage, finish = call(port, params, chat)
        require(not msg.get("tool_calls"), "Unexpected tool call")
        answer = msg.get("content") or ""
        result.update(text=answer, finish=finish, tokens=usage.get("completion_tokens"))
        if task == "speed":
            require(
                type(result["tokens"]) is int
                and result["tokens"] > 0
                and answer.strip(),
                "Missing usage or empty response",
            )
        else:
            result.update(score(row, answer))
            if finish == "length" and "correct" in result:
                result.update(invalid=True, correct=False)
    result["seconds"] = time.perf_counter() - start
    return result


def record(path, obj):
    with Path(path).open("x", encoding="utf8") as f:
        f.write(canon(obj) + "\n")


def run(
    rows,
    out,
    model,
    revision,
    port,
    fmt,
    temperature,
    engine,
    hardware,
    precision,
    limit,
    call=complete,
):
    require(
        rows and len({r["id"] for r in rows}) == len(rows), "Empty or duplicate rows"
    )
    tasks = sorted({r["task"] for r in rows})
    require(
        len(tasks) == 1
        or not set(tasks) & {"tools", "speed", "identity", "dev", "wiki"},
        "Mixed protocols",
    )
    require(
        0 <= temperature <= 2 and (temperature == 0 or tasks == ["identity"]),
        "Only identity permits sampling",
    )
    require(
        fmt in ("raw", "chat") and (tasks != ["tools"] or fmt == "chat"),
        "Tools require chat",
    )
    require(type(port) is int and 1 <= port <= 65535, "Invalid loopback port")
    require(
        all(
            isinstance(k, str) and k.strip()
            for k in (model, revision, engine, hardware, precision)
        ),
        "Missing run metadata",
    )
    require(limit is None or 0 < limit <= len(rows), "Invalid limit")
    require(limit is None or len(tasks) == 1, "Run a single task for a limited probe")
    limited = limit is not None and limit != len(rows)
    rows = rows[:limit]
    # Persist prompts by hash only. Test answers never go to the server.
    cfg = {
        "version": __version__,
        "model": model,
        "revision": revision,
        "format": fmt,
        "seed": 42,
        "temperature": temperature,
        "repetition_penalty": 1.0,
        "top_p": 1.0,
        "top_k": -1,
        "tasks": tasks,
        "n": len(rows),
        "items_sha256": fingerprint(rows),
        "engine": engine,
        "hardware": hardware,
        "precision": precision,
        "limited": limited,
        "python": platform.python_version(),
        "code_sha256": fingerprint(
            {f.name: hash_bytes(f.read_bytes()) for f in sorted(ROOT.glob("*.py"))}
        ),
    }
    out = Path(out)
    out.mkdir(exist_ok=False, parents=True)
    record(out / "manifest.json", cfg)
    if tasks == ["speed"]:
        measure(rows[0], cfg, port, call)
    results = []
    with (out / "predictions.jsonl").open("x", encoding="utf8") as stream:
        for row in rows:
            result = measure(row, cfg, port, call)
            stream.write(canon(result) + "\n")
            stream.flush()
            results.append(result)
    report = summary(results, not limited)
    report.update(
        manifest_sha256=fingerprint(cfg), predictions_sha256=fingerprint(results)
    )
    record(out / "report.json", report)
    return report


def reload_run(out):
    out = Path(out)
    cfg = json.loads((out / "manifest.json").read_text(encoding="utf8"))
    pred = readlines(out / "predictions.jsonl")
    report = json.loads((out / "report.json").read_text(encoding="utf8"))
    require(
        len(pred) == cfg["n"]
        and report["predictions_sha256"] == fingerprint(pred)
        and report["manifest_sha256"] == fingerprint(cfg),
        "Run incomplete or modified",
    )
    require(not cfg["limited"], "Do not compare limited probes")
    expected = summary(pred, True)
    require(all(report.get(k) == v for k, v in expected.items()), "Inconsistent report")
    return cfg, pred
