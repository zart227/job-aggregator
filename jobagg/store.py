from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from jobagg.config import load_config
from jobagg.dedup import dedup_key
from jobagg.models import Job, utc_now_iso


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dedup_key TEXT UNIQUE NOT NULL,
    company TEXT NOT NULL,
    title TEXT NOT NULL,
    original_url TEXT NOT NULL,
    employer_url TEXT,
    publish_date TEXT,
    employer_country TEXT,
    remote_geography TEXT,
    geo_class TEXT,
    geo_detail TEXT,
    vietnam_listed INTEGER,
    workable_from_vietnam INTEGER,
    stack_json TEXT,
    tech_category TEXT,
    level TEXT,
    required_experience TEXT,
    salary TEXT,
    salary_currency TEXT,
    salary_gross_net TEXT,
    employment_type TEXT,
    hours_per_week TEXT,
    english_requirement TEXT,
    work_permit_required INTEGER,
    contractor_possible INTEGER,
    responsibilities TEXT,
    key_requirements TEXT,
    description_text TEXT,
    fit_reason TEXT,
    score INTEGER,
    score_bucket TEXT,
    last_checked_at TEXT,
    is_live INTEGER,
    sources_json TEXT,
    source_ids_json TEXT,
    expiry_date TEXT,
    source_type TEXT DEFAULT 'job_board',
    first_seen_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_score ON jobs(score DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_geo ON jobs(geo_class);
CREATE INDEX IF NOT EXISTS idx_jobs_publish ON jobs(publish_date);
"""


def _bool_to_int(v: bool | None) -> int | None:
    if v is None:
        return None
    return 1 if v else 0


class JobStore:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self._migrate_schema()

    def _migrate_schema(self) -> None:
        cols = {row[1] for row in self.conn.execute("PRAGMA table_info(jobs)")}
        if "source_type" not in cols:
            self.conn.execute(
                "ALTER TABLE jobs ADD COLUMN source_type TEXT DEFAULT 'job_board'"
            )
        if "source_remote" not in cols:
            self.conn.execute("ALTER TABLE jobs ADD COLUMN source_remote INTEGER")
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def upsert_job(self, job: Job) -> None:
        url = job.employer_url or job.original_url
        key = dedup_key(job.company, job.title, url)
        now = utc_now_iso()
        data = job.to_dict()
        existing = self.conn.execute(
            "SELECT sources_json, source_ids_json, first_seen_at FROM jobs WHERE dedup_key = ?",
            (key,),
        ).fetchone()
        sources = list(job.sources)
        sids = dict(job.source_ids)
        first_seen = now
        if existing:
            first_seen = existing["first_seen_at"]
            old_sources = json.loads(existing["sources_json"] or "[]")
            sources = list(dict.fromkeys(old_sources + sources))
            old_sids = json.loads(existing["source_ids_json"] or "{}")
            old_sids.update(sids)
            sids = old_sids

        self.conn.execute(
            """
            INSERT INTO jobs (
                dedup_key, company, title, original_url, employer_url, publish_date,
                employer_country, remote_geography, geo_class, geo_detail, vietnam_listed,
                workable_from_vietnam, stack_json, tech_category, level, required_experience,
                salary, salary_currency, salary_gross_net, employment_type, hours_per_week,
                english_requirement, work_permit_required, contractor_possible,
                responsibilities, key_requirements, description_text, fit_reason,
                score, score_bucket, last_checked_at, is_live, sources_json, source_ids_json,
                expiry_date, source_type, source_remote, first_seen_at, updated_at
            ) VALUES (
                ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
            )
            ON CONFLICT(dedup_key) DO UPDATE SET
                company=excluded.company,
                title=excluded.title,
                original_url=excluded.original_url,
                employer_url=excluded.employer_url,
                publish_date=excluded.publish_date,
                employer_country=excluded.employer_country,
                remote_geography=excluded.remote_geography,
                geo_class=excluded.geo_class,
                geo_detail=excluded.geo_detail,
                vietnam_listed=excluded.vietnam_listed,
                workable_from_vietnam=excluded.workable_from_vietnam,
                stack_json=excluded.stack_json,
                tech_category=excluded.tech_category,
                level=excluded.level,
                required_experience=excluded.required_experience,
                salary=excluded.salary,
                salary_currency=excluded.salary_currency,
                salary_gross_net=excluded.salary_gross_net,
                employment_type=excluded.employment_type,
                hours_per_week=excluded.hours_per_week,
                english_requirement=excluded.english_requirement,
                work_permit_required=excluded.work_permit_required,
                contractor_possible=excluded.contractor_possible,
                responsibilities=excluded.responsibilities,
                key_requirements=excluded.key_requirements,
                description_text=excluded.description_text,
                fit_reason=excluded.fit_reason,
                score=excluded.score,
                score_bucket=excluded.score_bucket,
                last_checked_at=excluded.last_checked_at,
                is_live=excluded.is_live,
                sources_json=excluded.sources_json,
                source_ids_json=excluded.source_ids_json,
                expiry_date=excluded.expiry_date,
                source_type=excluded.source_type,
                source_remote=excluded.source_remote,
                updated_at=excluded.updated_at
            """,
            (
                key,
                job.company,
                job.title,
                job.original_url,
                job.employer_url,
                job.publish_date,
                job.employer_country,
                job.remote_geography,
                job.geo_class,
                job.geo_detail,
                _bool_to_int(job.vietnam_listed),
                _bool_to_int(job.workable_from_vietnam) if job.workable_from_vietnam is not None else None,
                json.dumps(job.stack),
                job.tech_category,
                job.level,
                job.required_experience,
                job.salary,
                job.salary_currency,
                job.salary_gross_net,
                job.employment_type,
                job.hours_per_week,
                job.english_requirement,
                _bool_to_int(job.work_permit_required),
                _bool_to_int(job.contractor_possible),
                job.responsibilities,
                job.key_requirements,
                job.description_text,
                job.fit_reason,
                job.score,
                job.score_bucket,
                job.last_checked_at,
                _bool_to_int(job.is_live),
                json.dumps(sources),
                json.dumps(sids),
                job.expiry_date,
                job.source_type or "job_board",
                _bool_to_int(job.source_remote),
                first_seen,
                now,
            ),
        )
        self.conn.commit()

    def list_jobs(self, *, live_only: bool = False, min_score: int | None = None) -> list[Job]:
        q = "SELECT * FROM jobs WHERE 1=1"
        params: list[Any] = []
        if live_only:
            q += " AND (is_live IS NULL OR is_live = 1)"
        if min_score is not None:
            q += " AND score >= ?"
            params.append(min_score)
        q += " ORDER BY score DESC, publish_date DESC"
        rows = self.conn.execute(q, params).fetchall()
        return [self._row_to_job(r) for r in rows]

    def _row_to_job(self, row: sqlite3.Row) -> Job:
        return Job(
            company=row["company"],
            title=row["title"],
            original_url=row["original_url"],
            employer_url=row["employer_url"] or "",
            publish_date=row["publish_date"],
            employer_country=row["employer_country"],
            remote_geography=row["remote_geography"],
            geo_class=row["geo_class"] or "unknown",
            geo_detail=row["geo_detail"] or "",
            vietnam_listed=bool(row["vietnam_listed"]) if row["vietnam_listed"] is not None else False,
            workable_from_vietnam=(
                bool(row["workable_from_vietnam"]) if row["workable_from_vietnam"] is not None else None
            ),
            stack=json.loads(row["stack_json"] or "[]"),
            tech_category=row["tech_category"],
            level=row["level"],
            required_experience=row["required_experience"],
            salary=row["salary"] or "Не раскрыта",
            salary_currency=row["salary_currency"],
            salary_gross_net=row["salary_gross_net"],
            employment_type=row["employment_type"],
            hours_per_week=row["hours_per_week"],
            english_requirement=row["english_requirement"],
            work_permit_required=(
                bool(row["work_permit_required"]) if row["work_permit_required"] is not None else None
            ),
            contractor_possible=(
                bool(row["contractor_possible"]) if row["contractor_possible"] is not None else None
            ),
            responsibilities=row["responsibilities"] or "",
            key_requirements=row["key_requirements"] or "",
            description_text=row["description_text"] or "",
            fit_reason=row["fit_reason"] or "",
            score=row["score"],
            score_bucket=row["score_bucket"],
            last_checked_at=row["last_checked_at"],
            is_live=bool(row["is_live"]) if row["is_live"] is not None else None,
            sources=json.loads(row["sources_json"] or "[]"),
            source_ids=json.loads(row["source_ids_json"] or "{}"),
            expiry_date=row["expiry_date"],
            source_type=row["source_type"] if "source_type" in row.keys() else "job_board",
            source_remote=(
                bool(row["source_remote"])
                if "source_remote" in row.keys() and row["source_remote"] is not None
                else None
            ),
        )

    def update_liveness(self, dedup_key_val: str, is_live: bool, checked_at: str) -> None:
        self.conn.execute(
            "UPDATE jobs SET is_live = ?, last_checked_at = ?, updated_at = ? WHERE dedup_key = ?",
            (1 if is_live else 0, checked_at, checked_at, dedup_key_val),
        )
        self.conn.commit()


def default_db_path(config: dict[str, Any] | None = None) -> Path:
    config = config or load_config()
    rel = config.get("storage", {}).get("sqlite_path", "data/jobs.db")
    return Path(__file__).resolve().parent.parent / rel


def is_fresh_publish(publish_date: str | int | float | None, max_days: int) -> bool:
    if publish_date is None or publish_date == "":
        return True
    if isinstance(publish_date, (int, float)):
        # Unix epoch seconds or milliseconds
        ts = float(publish_date)
        if ts > 1e12:
            ts /= 1000.0
        dt = datetime.fromtimestamp(ts, tz=timezone.utc).replace(tzinfo=None)
        return dt >= _utc_naive_now() - timedelta(days=max_days)
    try:
        text = str(publish_date)
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
    except ValueError:
        return True
    return dt >= _utc_naive_now() - timedelta(days=max_days)


def _utc_naive_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def is_expired(expiry_date: str | None) -> bool:
    if not expiry_date:
        return False
    try:
        dt = datetime.fromisoformat(str(expiry_date).replace("Z", "+00:00"))
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
    except ValueError:
        return False
    return dt < _utc_naive_now()