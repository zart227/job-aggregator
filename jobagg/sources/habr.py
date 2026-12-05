from __future__ import annotations

from jobagg.models import Job
from jobagg.sources.base import JobCollector


def _salary_str(value) -> str:
    if not value:
        return "Не раскрыта"
    if isinstance(value, dict):
        return value.get("title") or value.get("from") or str(value)
    return str(value)


class HabrCollector(JobCollector):
    name = "habr"
    API = "https://career.habr.com/api/frontend/vacancies"

    def collect(self) -> list[Job]:
        cfg = self.config.get("sources", {}).get("habr", {})
        max_pages = int(cfg.get("max_pages", 2))
        queries = ["python", "laravel", "django", "fastapi", "remote"]
        jobs: list[Job] = []
        seen: set[str] = set()
        for q in queries[:4]:
            for page in range(1, max_pages + 1):
                params = {"q": q, "remote": "true", "page": page}
                resp = self.session.get(self.API, params=params, timeout=30)
                resp.raise_for_status()
                payload = resp.json()
                vacancies = payload.get("list") or payload.get("vacancies") or payload.get("data") or []
                if not vacancies:
                    break
                for raw in vacancies:
                    vid = str(raw.get("id") or raw.get("slug") or "")
                    if vid in seen:
                        continue
                    seen.add(vid)
                    url = raw.get("url") or f"https://career.habr.com/vacancies/{vid}"
                    company_obj = raw.get("company")
                    company = (
                        company_obj.get("title")
                        if isinstance(company_obj, dict)
                        else company_obj or raw.get("companyName")
                    )
                    pub = raw.get("published_at")
                    if not pub and isinstance(raw.get("publishedDate"), dict):
                        pub = raw["publishedDate"].get("date")
                    jobs.append(
                        Job(
                            company=company or "Unknown",
                            title=raw.get("title") or "",
                            original_url=url,
                            employer_url=url,
                            publish_date=pub,
                            remote_geography="remote" if raw.get("remoteWork") or raw.get("remote_work") else "",
                            salary=_salary_str(raw.get("salary")),
                            description_text=raw.get("description") or raw.get("snippet") or "",
                            sources=[self.name],
                            source_ids={self.name: vid},
                        )
                    )
        return jobs