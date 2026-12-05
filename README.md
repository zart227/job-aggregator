# job-aggregator

Config-driven **remote IT job aggregator** for a Vietnam-based contractor profile: HTTP collectors (no accounts), unified vacancy schema, geo classification (6 classes), 0–100 scoring, SQLite deduplication, liveness checks, and daily Markdown/JSON digests.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Edit `config/search.yaml` for your stack, queries, sources, and digest thresholds. No code changes are needed to enable or disable technology categories or sources.

## CLI

```bash
jobagg collect          # fetch → enrich → score → SQLite
jobagg score            # re-score stored jobs
jobagg check-live       # HTTP liveness (optional --limit N)
jobagg digest           # writes data/digests/digest-YYYY-MM-DD.{md,json} + apply-candidates JSON
jobagg all              # full daily pipeline
jobagg summary          # counts and top scores
```

Options:

- `--config path/to/search.yaml`
- `--profile NAME` — optional `config/profiles/NAME.yaml` and digest subfolder `output_dir/NAME/`
- `--output-dir PATH` — override digest destination (see `digest.output_dir` in config)
- `--db path/to/jobs.db`

`apply-candidates-*.json` includes only jobs with score ≥ threshold **and** geo `worldwide` / `international_contractor` / Vietnam explicitly listed.

## Daily cron (example)

Run at 09:00 Asia/Ho_Chi_Minh (02:00 UTC):

```cron
0 2 * * * cd /path/to/job-aggregator && .venv/bin/jobagg all >> logs/daily.log 2>&1
```

## Architecture

- `config/search.yaml` — profile, technologies, queries, sources, scoring-related prefs
- `jobagg/` — normalize, geo, seniority, salary, scoring, SQLite store, digest, liveness
- `jobagg/sources/` — Himalayas, Remotive, RemoteOK, WWR RSS, Jobicy, Arbeitnow, Working Nomads, Jobspresso, Habr Career, Getmatch
- `jobagg/sources/json_import.py` — pluggable import from JSON files (LinkedIn / hh / Upwork later)

## Tests

```bash
pytest -q
```

Offline tests use fixtures only (no live HTTP in the test suite).

## Outputs

- SQLite: `data/jobs.db` (gitignored)
- Digests: `data/digests/`
- **Apply candidates**: `apply-candidates-YYYY-MM-DD.json` (score ≥ threshold from config) for a future browser-automation step — this repo does **not** submit applications.

## Privacy

Do not commit phone numbers, email addresses, or physical addresses. Candidate settings in `config/search.yaml` use role and preference fields only.