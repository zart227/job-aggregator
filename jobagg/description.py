from __future__ import annotations

import re

from jobagg.models import Job

BOILERPLATE_MARKERS = re.compile(
    r"(?:^|\n)\s*(?:#{1,3}\s*)?"
    r"(?:about us|about the company|who we are|benefits|what we offer|our mission|"
    r"life at|why join us|equal opportunity|diversity(?: and inclusion)?|"
    r"how to apply|perks|what you'll get|we are|our team)\b",
    re.I | re.M,
)


def strip_boilerplate(text: str) -> str:
    if not text:
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    m = BOILERPLATE_MARKERS.search(text)
    if m:
        text = text[: m.start()]
    text = re.sub(r"\s+", " ", text).strip()
    return text


def job_stack_text(job: Job) -> str:
    """Title + requirements + job-relevant description (boilerplate trimmed)."""
    parts = [job.title or "", job.key_requirements or "", job.responsibilities or ""]
    head = " ".join(p.strip() for p in parts if p and p.strip())
    body = strip_boilerplate(job.description_text or "")
    if head and body:
        return f"{head} {body}"
    return head or body