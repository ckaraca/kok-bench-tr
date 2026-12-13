"""Scores, timing, and independent paired comparisons."""

import math
import random
import re
import unicodedata
from collections import Counter, defaultdict
from statistics import median

from .corpus import CARD, require


def norm(value):
    return " ".join(
        unicodedata.normalize("NFC", value)
        .translate(str.maketrans("Iİ", "ıi"))
        .lower()
        .split()
    ).strip(" .!")


def score(row, answer):
    text = answer.strip()
    if row["task"] == "identity":
        labels = [
            name
            for name, pat in [
                ("deepseek", r"\bdeep\s*seek\b"),
                ("bilge", r"\bbilge\b"),
                ("gemma", r"\bgemma\b"),
                ("tubitak", r"\bt[üu]b[iı]tak\b"),
            ]
            if re.search(pat, norm(text))
        ]
        return {"mentions": labels}
    if row["task"] == "wiki":
        return {
            "correct": norm(text) in {norm(x) for x in row["gold"]},
            "invalid": not bool(text),
        }
    if "labels" in row:
        match = re.fullmatch(r"(?:\(([A-Ea-e1-5])\)|([A-Ea-e1-5])[.)]?)", text)
        parsed = (match[1] or match[2]).upper() if match else None
        if parsed not in row["labels"]:
            parsed = None
    else:
        matches = re.findall(
            r"^####[ \t]*([+-]?[0-9]{1,32})[ \t]*$", text, re.MULTILINE
        )
        parsed = (
            str(int(matches[0]))
            if len(matches) == 1
            and text.splitlines()[-1].startswith("####")
            and text.count("####") == 1
            else None
        )
    return {
        "prediction": parsed,
        "correct": parsed == row["gold"],
        "invalid": parsed is None,
    }


def words(s):
    return len(s.split())


def summary(rows, complete):
    require(rows, "Empty run")
    by = defaultdict(list)
    for r in rows:
        by[r["task"]].append(r)
    report = {"complete": complete, "measurements": len(rows), "tasks": {}}
    for k, group in sorted(by.items()):
        d = {"n": len(group)}
        if k == "identity":
            d.update(
                mentions=dict(Counter(v for r in group for v in r["mentions"])),
                unique_outputs=len({r["text"] for r in group}),
            )
        elif k == "speed":
            # Non-streaming client timing includes input processing and transport.
            sec = sum(r["seconds"] for r in group)
            d.update(
                words_per_s=sum(words(r["text"]) for r in group) / sec,
                completion_tokens_per_s=sum(r["tokens"] for r in group) / sec,
                p50_s=median(r["seconds"] for r in group),
                p95_s=sorted(r["seconds"] for r in group)[
                    math.ceil(0.95 * len(group)) - 1
                ],
            )
        else:
            d.update(
                accuracy_pct=100 * sum(r["correct"] for r in group) / len(group),
                invalid=sum(r.get("invalid", False) for r in group),
            )
            d["truncated"] = sum(
                r.get("finish") == "length" or r.get("reason") == "truncated"
                for r in group
            )
            for field, label in [
                ("subject", "by_category_pct"),
                ("domain", "by_domain_pct"),
            ]:
                slices = defaultdict(list)
                for r in group:
                    if r.get(field):
                        slices[r[field]].append(r["correct"])
                if slices:
                    d[label] = {
                        s: 100 * sum(v) / len(v) for s, v in sorted(slices.items())
                    }
            if k == "tools":
                d["outcomes"] = dict(Counter(r["reason"] for r in group))
        report["tasks"][k] = d
    if complete and set(CARD) <= set(by):
        report["card_macro_pct"] = (
            sum(report["tasks"][k]["accuracy_pct"] for k in CARD) / 4
        )
    return report


def paired(rows_a, rows_b):
    def collect(rows):
        m = {r["id"]: r for r in rows}
        require(m and len(m) == len(rows), "Missing or duplicate IDs")
        return m

    a, b = collect(rows_a), collect(rows_b)
    require(set(a) == set(b), "ID mismatch")
    groups = defaultdict(list)
    for k in sorted(a):
        require(a[k]["task"] == b[k]["task"], "Task mismatch")
        if a[k]["task"] not in ("identity", "speed"):
            require(all(type(r[k]["correct"]) is bool for r in (a, b)), "Invalid score")
            groups[a[k]["task"]].append(int(b[k]["correct"]) - int(a[k]["correct"]))
    require(groups, "No comparable tasks")
    report = {}
    rng = random.Random(42)
    macro = [0.0] * 10000
    for task, vals in sorted(groups.items()):
        w, losses, n = vals.count(1), vals.count(-1), len(vals)
        count = w + losses
        p = min(
            1.0,
            (2 * sum(math.comb(count, i) for i in range(min(w, losses) + 1)))
            / (1 << count),
        )
        draws = [100 * sum(rng.choices(vals, k=n)) / n for _ in range(10000)]
        if task in CARD:
            for i, d in enumerate(draws):
                macro[i] += d / len(CARD)
        draws.sort()

        def accuracy(m, task=task, n=n):
            return 100 * sum(r["correct"] for r in m.values() if r["task"] == task) / n

        report[task] = {
            "n": n,
            "base_pct": accuracy(a),
            "candidate_pct": accuracy(b),
            "win": w,
            "loss": losses,
            "delta_pp": 100 * (w - losses) / n,
            "ci95_pp": [draws[249], draws[9749]],
            "p_exact": p,
        }
    prev = 0
    for i, row in enumerate(sorted(report.values(), key=lambda r: r["p_exact"])):
        prev = max(prev, min(1.0, (len(report) - i) * row["p_exact"]))
        row["p_holm"] = prev
    output = {"tasks": report}
    if set(CARD) <= set(report):
        macro.sort()
        output["card_macro"] = {
            k: sum(report[t][k] for t in CARD) / len(CARD)
            for k in ("base_pct", "candidate_pct", "delta_pp")
        }
        output["card_macro"]["ci95_pp"] = [macro[249], macro[9749]]
    return output


def markdown_comparison(report):
    """A compact table for papers. Use only verified, paired input."""

    def safe(label):
        return re.sub(r"[\n\r`<>|]", " ", label)

    def number(x):
        return f"{x:.2f}".replace(".", ",")

    def interval(row):
        return "[" + " / ".join(number(x) for x in row["ci95_pp"]) + "]"

    lines = [
        "## Eşleştirilmiş karşılaştırma",
        "",
        f"Önce `{safe(report['base'])}` (`{safe(report['base_revision'])}`), sonra `{safe(report['candidate'])}` (`{safe(report['candidate_revision'])}`).",
        "",
        "| Görev | n | Önce (%) | Sonra (%) | Fark (yp) | %95 GA (yp) | Kazanç / Kayıp | Holm p |",
        "| :-- | --: | --: | --: | --: | :-- | --: | --: |",
    ]

    def header(task, count, row):
        return f"| {safe(task)} | {count} | {number(row['base_pct'])} | {number(row['candidate_pct'])} | {number(row['delta_pp'])} | {interval(row)} |"

    for task, row in report["tasks"].items():
        p = row["p_holm"]
        text = "&lt;0,0001" if p < 0.0001 else f"{p:.4f}".replace(".", ",")
        lines.append(
            header(task, row["n"], row) + f" {row['win']} / {row['loss']} | {text} |"
        )
    if "card_macro" in report:
        lines.append(
            header("Dört testin ortalaması", "", report["card_macro"]) + " | |"
        )
    lines.extend(
        [
            "",
            "Fark, sonraki puandan önceki puan çıkarılarak yüzde puan (yp) cinsinden hesaplandı. Güven aralıkları 10.000 eşleştirilmiş yeniden örneklemeye, görev başına p değerleri iki yönlü kesin McNemar testine ve Holm düzeltmesine dayanır.",
            "",
            f"Veri SHA-256 `{report['items_sha256']}`.",
        ]
    )
    return "\n".join(lines)
