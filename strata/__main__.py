import argparse
import json
from itertools import islice
from pathlib import Path
from .engine import Model, evaluate, history


def render(data):
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    return Path(__file__).with_name("report.html").read_text(encoding="utf8").replace(
        "__DATA__", payload)


def main():
    p = argparse.ArgumentParser(description="Analyze local Git change patterns.")
    p.add_argument("repo", nargs="?", default=".")
    for name, default in [("limit", 3000), ("cap", 40), ("minimum", 2),
                          ("top", 100), ("holdout", 0)]:
        p.add_argument("--" + name, type=int, default=default)
    p.add_argument("--changed", nargs="+", help="repository-relative paths")
    p.add_argument("--html", type=Path)
    p.add_argument("--json", type=Path)
    args = p.parse_args()
    if min(args.limit, args.cap, args.minimum, args.top) < 1 or not 0 <= args.holdout < args.limit:
        p.error("positive limits required and 0 <= holdout < limit")
    if args.html and args.json and args.html.resolve() == args.json.resolve():
        p.error("choose distinct output paths")
    try:
        commits = history(args.repo, args.limit)
        held = list(islice(commits, args.holdout))
        model = Model(args.cap, args.minimum)
        for author, files in commits:
            model.add(author, files)
        if not model.count:
            p.error("no training commits left, reduce --holdout")
        data = model.report(args.top)
        if held:
            data["test"] = evaluate(model, held)
        if args.changed:
            data["suggested"] = model.suggest(args.changed)
        raw = json.dumps(data, indent=2)
        if args.json:
            args.json.write_text(raw + "\n", encoding="utf8")
        if args.html:
            args.html.write_text(render(data), encoding="utf8")
        if not args.json and not args.html:
            print(raw)
    except (OSError, ValueError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
