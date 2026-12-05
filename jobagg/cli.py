from __future__ import annotations

import argparse
import json
import sys

from jobagg.config import config_path_for_profile, load_config, resolve_output_dir
from jobagg.digest import run_digest
from jobagg.liveness import run_check_live
from jobagg.pipeline import run_collect, run_score, summarize_db


def _common_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--config", help="Path to search.yaml (overrides --profile config)", default=None)
    p.add_argument("--profile", help="Named profile: config/profiles/<name>.yaml + output subfolder", default=None)
    p.add_argument("--output-dir", help="Digest output directory", default=None)
    p.add_argument("--db", help="SQLite database path", default=None)
    return p


def _build_parser() -> argparse.ArgumentParser:
    common = _common_parser()
    parser = argparse.ArgumentParser(prog="jobagg", description="Remote IT job aggregator CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("collect", parents=[common], help="Fetch jobs from sources, enrich, score, store")
    sub.add_parser("score", parents=[common], help="Re-score jobs in database")
    p_check = sub.add_parser("check-live", parents=[common], help="HTTP liveness check for stored jobs")
    p_check.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Max URLs to check (default: all apply-candidate jobs)",
    )
    p_check.add_argument(
        "--all-jobs",
        action="store_true",
        help="Check every stored job instead of apply candidates only",
    )
    sub.add_parser("digest", parents=[common], help="Generate markdown/json digest and apply candidates")
    sub.add_parser("all", parents=[common], help="collect -> score -> check-live -> digest")
    sub.add_parser("summary", parents=[common], help="Print DB summary stats")
    return parser


def _config_path(args: argparse.Namespace) -> str | None:
    if args.config:
        return args.config
    if args.profile:
        return str(config_path_for_profile(args.profile))
    return None


def _digest_dir(args: argparse.Namespace) -> str:
    config = load_config(_config_path(args))
    return str(resolve_output_dir(config, args.output_dir, args.profile))


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    config_path = _config_path(args)
    digest_dir = _digest_dir(args)

    if args.command == "collect":
        stats = run_collect(config_path, args.db)
        print(json.dumps(stats, indent=2, ensure_ascii=False))
        return 0
    if args.command == "score":
        n = run_score(config_path, args.db)
        print(f"Rescored {n} jobs")
        return 0
    if args.command == "check-live":
        stats = run_check_live(
            args.db,
            limit=args.limit,
            apply_candidates_only=not args.all_jobs,
            config_path=config_path,
        )
        print(json.dumps(stats, indent=2))
        return 0
    if args.command == "digest":
        paths = run_digest(output_dir=digest_dir, db_path=args.db, config_path=config_path)
        print(json.dumps({k: str(v) for k, v in paths.items()}, indent=2))
        return 0
    if args.command == "summary":
        print(json.dumps(summarize_db(args.db), indent=2, ensure_ascii=False))
        return 0
    if args.command == "all":
        stats = run_collect(config_path, args.db)
        run_score(config_path, args.db)
        live_stats = run_check_live(args.db, limit=None, config_path=config_path)
        paths = run_digest(output_dir=digest_dir, db_path=args.db, config_path=config_path)
        out = {"collect": stats, "check_live": live_stats, "digest": {k: str(v) for k, v in paths.items()}}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())