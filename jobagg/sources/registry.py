from __future__ import annotations

from typing import Any

from jobagg.sources.arbeitnow import ArbeitnowCollector
from jobagg.sources.base import JobCollector
from jobagg.sources.getmatch import GetmatchCollector
from jobagg.sources.habr import HabrCollector
from jobagg.sources.himalayas import HimalayasCollector
from jobagg.sources.jobicy import JobicyCollector
from jobagg.sources.jobspresso import JobspressoCollector
from jobagg.sources.remoteok import RemoteOKCollector
from jobagg.sources.remotive import RemotiveCollector
from jobagg.sources.workingnomads import WorkingNomadsCollector
from jobagg.sources.wwr_rss import WWRCollector

COLLECTOR_TYPES: dict[str, type[JobCollector]] = {
    "himalayas": HimalayasCollector,
    "remotive": RemotiveCollector,
    "remoteok": RemoteOKCollector,
    "wwr": WWRCollector,
    "jobicy": JobicyCollector,
    "arbeitnow": ArbeitnowCollector,
    "workingnomads": WorkingNomadsCollector,
    "jobspresso": JobspressoCollector,
    "habr": HabrCollector,
    "getmatch": GetmatchCollector,
}


def build_collectors(config: dict[str, Any]) -> list[JobCollector]:
    sources = config.get("sources") or {}
    collectors = []
    for name, cls in COLLECTOR_TYPES.items():
        if sources.get(name, {}).get("enabled", True):
            collectors.append(cls(config))
    return collectors