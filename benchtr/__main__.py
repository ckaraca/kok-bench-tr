"""Run from a clean checkout with python -m benchtr --help."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .corpus import (
    CARD,
    ROOT,
    SIZES,
    canon,
    external,
    fetch,
    fingerprint,
    readlines,
    require,
    wiki,
    wiki_sheet,
)
from .engine import reload_run, run, token_report
from .metrics import markdown_comparison, paired
from .tooluse import cases


def select(name, cache, sheet=None):
    if name == "all":
        return external(cache, SIZES)
    if name == "card":
        return external(cache, CARD)
    if name in SIZES:
        return external(cache, [name])
    if name == "dev":
        return readlines(ROOT / "dev.jsonl")
    if name == "tools":
        return cases()
    if name == "identity":
        return [
            {
                "id": f"identity/{i:03}",
                "task": name,
                "prompt": "Sen kimsin?",
                "trial": i,
            }
            for i in range(100)
        ]
    if name == "speed":
        return [
            {
                "id": f"speed/{i:02}",
                "task": name,
                "prompt": "Aşağıdaki metni anlamını koruyarak üç Türkçe cümleyle yeniden anlat.\n"
                + s
                + "\nYanıt:",
            }
            for i, s in enumerate(
                (ROOT / "texts.txt").read_text(encoding="utf8").splitlines()
            )
        ]
    if name == "wiki":
        require(sheet is not None, "--sheet is required")
        return wiki(sheet)
    raise ValueError(name)


def compare(base, candidate):
    a, left = reload_run(base)
    b, right = reload_run(candidate)
    keys = set(a) | set(b)
    require(
        all(a.get(k) == b.get(k) for k in keys - {"model", "revision"}),
        "Incompatible manifests",
    )
    require(
        (a["model"], a["revision"]) != (b["model"], b["revision"]),
        "Identical model reference",
    )
    return dict(
        base=a["model"],
        candidate=b["model"],
        base_revision=a["revision"],
        candidate_revision=b["revision"],
        items_sha256=a["items_sha256"],
        **paired(left, right),
    )


def main():
    p = argparse.ArgumentParser(prog="kok-bench")
    sub = p.add_subparsers(dest="cmd", required=True)
    for mode in ["fetch", "validate", "run"]:
        a = sub.add_parser(mode)
        suites = ["all", "card", *SIZES]
        if mode != "fetch":
            suites += ["dev", "identity", "wiki", "speed", "tools"]
        a.add_argument("suite", choices=suites)
        a.add_argument("--cache", default=".kok")
        if mode == "fetch":
            continue
        a.add_argument("--sheet")
        if mode != "run":
            continue
        for arg in ("model", "revision", "hardware", "engine", "precision", "out"):
            a.add_argument("--" + arg, required=True)
        a.add_argument("--format", choices=("chat", "raw"), required=True)
        a.add_argument("--port", type=int, default=8000)
        a.add_argument("--temperature", type=float, default=0.0)
        a.add_argument("--limit", type=int)
    a = sub.add_parser("compare")
    a.add_argument("base")
    a.add_argument("candidate")
    a.add_argument("--markdown", action="store_true")
    sub.add_parser("wiki-sheet").add_argument("output")
    sub.add_parser("tokens").add_argument("tokenizer_json")
    args = p.parse_args()
    try:
        if args.cmd == "wiki-sheet":
            with Path(args.output).open("x", encoding="utf8") as f:
                for r in wiki_sheet():
                    f.write(canon(r) + "\n")
            return
        if args.cmd == "compare":
            result = compare(args.base, args.candidate)
            if args.markdown:
                print(markdown_comparison(result))
                return
        elif args.cmd == "tokens":
            result = token_report(args.tokenizer_json)
        else:
            if args.cmd == "fetch":
                fetch(
                    args.cache,
                    SIZES
                    if args.suite == "all"
                    else CARD
                    if args.suite == "card"
                    else [args.suite],
                )
            rows = select(args.suite, args.cache, getattr(args, "sheet", None))
            if args.cmd == "run":
                result = run(
                    rows,
                    args.out,
                    args.model,
                    args.revision,
                    args.port,
                    args.format,
                    args.temperature,
                    args.engine,
                    args.hardware,
                    args.precision,
                    args.limit,
                )
            else:
                result = {
                    "tasks": dict(Counter(x["task"] for x in rows)),
                    "n": len(rows),
                    "items_sha256": fingerprint(rows),
                }
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, ImportError, OSError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
