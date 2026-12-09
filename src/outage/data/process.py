"""Combining ingested sources from several machines (D-008). Not needed until 2021-2023 arrives.

Steps 4 and 5 already read every source ingested on THIS machine (interim/readings/source=*/,
via ingest.ingested_day_files). What is still missing is reading a colleague's upload from another
folder (e.g. Drive: ics553/ingested/local_2021_2023/), listed in params.yaml ingest.extra_ingested_dirs.

Rules for when it is built:
    - day files from all sources are read together in date order (each date comes from one source);
    - device-day tables are merged (a device whose site or district changes is reported, not silently picked);
    - duplicate (device_id, ts) readings are removed by clean.py;
    - a source whose manifest has a different ingest_fingerprint is refused.
"""
from __future__ import annotations


def ingested_sources(params: dict, paths) -> dict:
    """Return {source_name: readings folder} from local interim and extra_ingested_dirs,
    after checking each source's manifest fingerprint is compatible.

    TODO(B, when the 2021-2023 upload exists): then make ingested_day_files and the
    device_days loaders in events.py / aggregate.py use it.
    """
    raise NotImplementedError
