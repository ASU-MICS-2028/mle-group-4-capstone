"""Step 2: ingestion keeps the right files and columns, fixes types, and never keeps personal data.
Uses tiny hand-written CSVs shaped like the real GridWatch files (no real data)."""
import json

import polars as pl
import pytest

from outage.config import get_paths
from outage.data.ingest import (ingest, ingest_file, list_source_files, normalise, plan_files,
                                read_raw_csv)
from outage.schemas import DEVICE_DAYS, READINGS, validate

HEADER = ("time,respondent_id,core_id,shield_id,site_latitude,site_longitude,voltage,frequency,site_id,"
          "district,region,experimental_group,receive_time,is_powered,was_moved,roll,pitch,state_of_charge,"
          "cell_voltage,millis,last_unplug_millis,last_plug_millis,cellular_rssi,cellular_quality,sd_present,"
          "firmware_version,particle_firmware_revision")
ROWS = [  # two devices at one site; one bad timestamp; NaN frequency; blank group
    "2019-06-15T00:02:00.000Z,R1,devA,sA,5.6,-0.2,230.5,50.1,101,Achimota,Accra West,Treatment,,true,false,,,84,4.0,1000,0,0,-70,30,true,6,x",
    "2019-06-15T00:00:00.000Z,R1,devA,sA,5.6,-0.2,229.0,NaN,101,Achimota,Accra West,Treatment,,true,false,,,84,4.0,900,0,0,-70,30,true,6,x",
    "2019-06-15T00:01:00.000Z,R2,devB,sB,5.6,-0.2,0.7,0,101,Achimota,Accra West,,,false,false,,,80,4.0,950,0,0,-70,30,true,6,x",
    "not-a-time,R2,devB,sB,5.6,-0.2,0.7,0,101,Achimota,Accra West,,,false,false,,,80,4.0,950,0,0,-70,30,true,6,x",
]


@pytest.fixture
def params():
    from outage.config import load_params

    return load_params()


def write_day(root, day, rows=ROWS):
    f = root / day[:4] / f"{day}.csv"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")
    return f


def test_list_source_files_uses_only_own_years_and_date_named_files(tmp_path):
    for day in ("2019-06-15", "2020-01-01", "2021-03-19"):
        write_day(tmp_path, day)
    (tmp_path / "2020" / "2019-06-15.csv").write_text(HEADER)  # a misplaced copy, like the old duplicates
    (tmp_path / "2020" / "notes.csv").write_text(HEADER)
    used, excluded = list_source_files(tmp_path, [2019, 2020], "*.csv")
    assert [f.name for f in used] == ["2019-06-15.csv", "2020-01-01.csv"]
    assert {f.name for f in excluded} == {"2021-03-19.csv", "2019-06-15.csv", "notes.csv"}


def test_plan_gives_each_date_to_one_source_only(tmp_path, params):
    a, b = tmp_path / "a", tmp_path / "b"
    write_day(a, "2021-01-08"), write_day(a, "2020-12-31")
    write_day(b, "2021-01-08"), write_day(b, "2021-01-09")
    params["ingest"]["source_priority"] = ["b", "a"]
    sources = {"a": {"path": a, "years": [2020, 2021]}, "b": {"path": b, "years": [2021]}}
    plan = plan_files(params, sources)
    assert [f.stem for f in plan["b"]["used"]] == ["2021-01-08", "2021-01-09"]
    assert [f.stem for f in plan["a"]["used"]] == ["2020-12-31"]
    assert [(f.stem, s) for f, s in plan["a"]["overlap_skipped"]] == [("2021-01-08", "b")]


def test_normalise_drops_personal_columns_and_fixes_types(tmp_path, params):
    f = write_day(tmp_path, "2019-06-15")
    df = normalise(read_raw_csv(f, params["ingest"]["column_map"]), params["ingest"]["column_map"])
    for personal in ("respondent_id", "site_latitude", "site_longitude"):
        assert personal not in df.columns
    assert df["ts"].dtype == pl.Datetime("us")
    assert df["is_powered"].to_list() == [True, True, False, False]
    assert df["frequency"].null_count() == 1           # "NaN" -> null
    assert df["experimental_group"].null_count() == 2  # "" -> null
    assert df["ts"].null_count() == 1                  # "not-a-time" -> null (counted, then dropped)


def test_columns_whose_type_changes_within_a_file_do_not_break_reading(tmp_path, params):
    # Found in the full run: respondent_id looked numeric in early rows, then contained letters.
    rows = [ROWS[0].replace(",R1,", f",{i},") for i in range(200)] + [ROWS[0].replace(",R1,", ",d0abc123,")]
    readings, _, stats = ingest_file(write_day(tmp_path, "2019-06-15", rows), params)
    assert stats["rows_out"] == 201 and "respondent_id" not in readings.columns


def test_mapping_a_personal_column_is_refused(params):
    bad = {**params["ingest"]["column_map"], "site_latitude": "lat"}
    with pytest.raises(ValueError, match="personal"):
        normalise(pl.DataFrame({"time": ["x"]}), bad, params["ingest"]["never_keep"])


def test_ingest_file_outputs_match_contracts_and_counts(tmp_path, params):
    readings, device_days, stats = ingest_file(write_day(tmp_path, "2019-06-15"), params)
    validate(readings, READINGS, "readings")
    validate(device_days, DEVICE_DAYS, "device_days")
    assert stats["rows_in"] == 4 and stats["rows_out"] == 3 and stats["unparsed_timestamps"] == 1
    assert readings.filter(pl.col("device_id") == "devA")["ts"].is_sorted()
    assert device_days.filter(pl.col("device_id") == "devA")["n_readings"].item() == 2
    assert stats["devices"] == 2 and stats["sites"] == 1


def test_ingest_writes_one_file_per_day_resumes_and_records_manifest(tmp_path, params):
    raw = tmp_path / "raw"
    for day in ("2019-06-15", "2019-06-16", "2019-06-17"):
        write_day(raw, day)
    params["paths"] = {"interim": str(tmp_path / "interim"), "processed": str(tmp_path / "p"),
                       "models": str(tmp_path / "m")}
    params["raw_sources"] = {"drive_2018_2020": {"path": str(raw), "years": [2019]},
                             "local_2021_2023": {"path": "", "years": [2021]}}
    paths = get_paths(params)

    m1 = ingest(params, paths, limit=2)["drive_2018_2020"]
    assert m1["files_ingested"] == 2 and not m1["complete"]
    m2 = ingest(params, paths)["drive_2018_2020"]                      # resumes: only the 3rd day is new
    assert m2["complete"] and m2["totals"]["rows_out"] == 9

    out = sorted(p.name for p in paths.readings_dir("drive_2018_2020").glob("*.parquet"))
    assert out == ["2019-06-15.parquet", "2019-06-16.parquet", "2019-06-17.parquet"]
    assert pl.read_parquet(paths.device_days_file("drive_2018_2020")).height == 6
    saved = json.loads(paths.manifest_file("drive_2018_2020").read_text())
    assert saved["ingest_fingerprint"] == m2["ingest_fingerprint"]
    log_lines = (paths.interim / "ingest_log_drive_2018_2020.jsonl").read_text().splitlines()
    assert len(log_lines) == 3                                          # each day ingested exactly once
