"""Pinned readers for evaluation-only Turkish data. No private corpora or model code."""

import hashlib
import json
import os
import re
import tempfile
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
SOURCES = json.loads((ROOT / "sources.json").read_text(encoding="utf8"))
SIZES = {"arc": 1172, "piqa": 1838, "hellaswag": 1554, "gsm8k": 1319, "tmmlu": 900}
CARD = ("arc", "piqa", "hellaswag", "gsm8k")
CUTOFF = datetime(2026, 12, 11, 9, tzinfo=UTC)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def hash_bytes(x):
    return hashlib.sha256(x).hexdigest()


def canon(obj):
    return json.dumps(
        obj, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
    )


def fingerprint(obj):
    return hash_bytes(canon(obj).encode())


def readlines(path):
    return [
        json.loads(s)
        for s in Path(path).read_text(encoding="utf8").splitlines()
        if s.strip()
    ]


def fetch(cache, tasks):
    for item in SOURCES:
        if item["task"] not in tasks:
            continue
        path = Path(cache) / item["task"] / item["file"]
        if path.exists():
            verified(cache, item)
            continue
        url = (
            "https://huggingface.co/datasets/"
            + item["repo"]
            + "/resolve/"
            + item["revision"]
            + "/"
            + quote(item["file"])
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(
            Request(url, headers={"User-Agent": "kok-bench-tr/0.1"}), timeout=120
        ) as response:
            data = response.read(item["size"] + 1)
        require(
            len(data) == item["size"] and hash_bytes(data) == item["sha256"],
            f"Checksum mismatch: {path.name}",
        )
        with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
            tmp.write(data)
            tmp.flush()
            os.link(tmp.name, path)


def verified(cache, info):
    path = Path(cache) / info["task"] / info["file"]
    data = path.read_bytes()
    require(
        len(data) == info["size"] and hash_bytes(data) == info["sha256"],
        f"Checksum mismatch: {path}",
    )
    return data.decode("utf8")


def mcq(ident, task, question, labels, options, gold, subject=""):
    require(
        len(labels) == len(options)
        and 2 <= len(labels) <= 5
        and len(set(labels)) == len(labels)
        and gold in labels,
        "Invalid options " + ident,
    )
    require(all(re.fullmatch("[A-E1-5]", v) for v in labels), "Invalid label " + ident)
    require(
        all(isinstance(v, str) and v.strip() for v in [question, *options]),
        "Empty text " + ident,
    )
    if task == "hellaswag":
        question += "\nBu metnin en uygun devamı hangisidir?"
    body = "\n".join(
        f"{label}) {text}" for label, text in zip(labels, options, strict=True)
    )
    return {
        "id": ident,
        "task": task,
        "subject": subject,
        "prompt": f"{question}\n{body}\nYalnızca doğru seçeneğin etiketini yaz.\nYanıt:",
        "labels": labels,
        "gold": gold,
    }


def convert(task, r, index, subject=""):
    key = f"{task}/{subject}/{index:05}" if subject else f"{task}/{index:05}"
    if task == "arc":
        c = r["choices translated"]
        return mcq(
            key, task, r["question translated"], c["label"], c["text"], r["answerKey"]
        )
    if task == "piqa":
        require(type(r["label"]) is int and r["label"] in (0, 1), "PIQA label")
        return mcq(
            key,
            task,
            r["goal_tr"],
            list("AB"),
            [r["sol1_tr"], r["sol2_tr"]],
            "AB"[r["label"]],
        )
    if task == "hellaswag":
        return mcq(
            key,
            task,
            r["question"],
            [x["label"] for x in r["choices"]],
            [x["text"] for x in r["choices"]],
            r["answer"],
        )
    if task == "tmmlu":
        return mcq(
            key, task, r["question"], list("ABCDE"), r["choices"], r["answer"], subject
        )
    if task == "gsm8k":
        gold = str(r["gold_answer"]).replace(",", "").strip()
        require(
            re.fullmatch(r"-?[0-9]+", gold) and r["question translated"].strip(),
            "GSM8K value",
        )
        return {
            "id": key,
            "task": task,
            "gold": str(int(gold)),
            "prompt": r["question translated"]
            + "\nÇöz. Son satırda sonucu binlik ayırıcı olmadan #### ve bir tam sayı biçiminde yaz.\nÇözüm:",
        }
    raise ValueError("Unknown task")


def external(cache, tasks):
    require(set(tasks) <= SIZES.keys(), "Unknown test")
    result = []
    for info in SOURCES:
        task = info["task"]
        if task not in tasks:
            continue
        raw = verified(cache, info)
        rows = (
            [json.loads(line) for line in raw.splitlines() if line.strip()]
            if info["file"].endswith(".jsonl")
            else json.loads(raw)
        )
        subject = ""
        if task == "gsm8k":
            rows = rows["data"]
        if task == "tmmlu":
            subject = Path(info["file"]).stem.removeprefix("TurkishMMLU_")
            require(len(rows) == 100, "Expected 100 per subject")
        result.extend(convert(task, row, i, subject) for i, row in enumerate(rows))
    require(
        Counter(r["task"] for r in result) == {t: SIZES[t] for t in tasks},
        "Incomplete split",
    )
    require(len({r["id"] for r in result}) == len(result), "Duplicate IDs")
    return result


def wiki_sheet():
    entries = readlines(ROOT / "wiki280.jsonl")
    require(
        len(entries)
        == len({e["pageid"] for e in entries})
        == len({e["revid"] for e in entries})
        == 280,
        "Wiki selection",
    )
    sheet = []
    for row in entries:
        require(
            CUTOFF
            < datetime.fromisoformat(row["created"])
            <= datetime(2026, 12, 13, 12, tzinfo=UTC),
            "Creation outside collection window",
        )
        sheet.append(
            {
                "id": "wiki/" + str(row["revid"]),
                "url": "https://tr.wikipedia.org/w/index.php?oldid="
                + str(row["revid"]),
                "question": "",
                "answers": [],
                "reviewed": False,
            }
        )
    return sheet


def wiki(path):
    rows = readlines(path)
    ref = {r["id"]: r["url"] for r in wiki_sheet()}
    require(
        len(rows) == 280 and {r["id"] for r in rows} == set(ref),
        "Need exactly 280 selected articles",
    )
    result = []
    for r in rows:
        require(
            r["url"] == ref[r["id"]]
            and r["reviewed"] is True
            and r["question"].strip()
            and isinstance(r["answers"], list)
            and r["answers"]
            and all(isinstance(a, str) and a.strip() for a in r["answers"]),
            "Unreviewed Wikipedia row",
        )
        result.append(
            {
                "id": r["id"],
                "task": "wiki",
                "gold": r["answers"],
                "prompt": r["question"]
                + "\nYalnızca kısa cevabı yaz. Bilmiyorsan bilmiyorum de.\nYanıt:",
            }
        )
    require(
        len({r["prompt"] for r in result}) == len(result), "Duplicate wiki questions"
    )
    return sorted(result, key=lambda x: x["id"])
