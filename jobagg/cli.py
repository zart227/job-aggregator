from __future__ import annotations

import argparse
import json
import sys

from jobagg.digest import run_digest
from jobagg.liveness import run_check_live
from jobagg.pipeline import run_collect, run_score, summarize_db


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="jobagg", description="Remote IT job aggregator CLI")
    parser.add_argument("--config", help="Path to search.yaml", default=None)
    parser.add_argument("--db", help="SQLite database path", default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("collect", help="Fetch jobs from sources, enrich, score, store")
    sub.add_parser("score", help="Re-score jobs in database")
    p_check = sub.add_parser("check-live", help="HTTP liveness check for stored jobs")
    p_check.add_argument("--limit", type=int, default=None)
    sub.add_parser("digest", help="Generate markdown/json digest and apply candidates")
    sub.add_parser("all", help="collect -> score -> check-live -> digest")
    sub.add_parser("summary", help="Print DB summary stats")

    args = parser.parse_args(argv)

    if args.command == "collect":
        stats = run_collect(args.config, args.db)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return 0
    if args.command == "score":
        n = run_score(args.config, args.db)
        print(f"Rescored {n} jobs")
        return 0
    if args.command == "check-live":
        stats = run_check_live(args.db, limit=args.limit)
        print(json.dumps(stats, indent=2))
        return 0
    if args.command == "digest":
        paths = run_digest(db_path=args.db)
        print(json.dumps({k: str(v) for k, v in paths.items()}, indent=2))
        return 0
    if args.command == "summary":
        print(json.dumps(summarize_db(args.db), indent=2, ensure_ascii=False))
        return 0
    if args.command == "all":
        stats = run_collect(args.config, args.db)
        run_score(args.config, args.db)
        live_stats = run_check_live(args.db, limit=50)
        paths = run_digest(db_path=args.db)
        out = {"collect": stats, "check_live": live_stats, "digest": {k: str(v) for k, v in paths.items()}}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())