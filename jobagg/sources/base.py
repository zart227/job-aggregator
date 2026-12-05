from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

import requests

from jobagg.models import Job

logger = logging.getLogger(__name__)


class JobCollector(ABC):
    name: str = "base"

    def __init__(self, config: dict[str, Any], session: requests.Session | None = None):
        self.config = config
        self.session = session or requests.Session()
        self.session.headers.setdefault(
            "User-Agent", "job-aggregator/0.1 (+https://github.com/job-aggregator)"
        )

    @abstractmethod
    def collect(self) -> list[Job]:
        ...

    def safe_collect(self) -> tuple[list[Job], str | None]:
        try:
            return self.collect(), None
        except Exception as exc:
            logger.exception("Collector %s failed", self.name)
            return [], str(exc)