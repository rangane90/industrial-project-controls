"""Reproduce the audited P06 case using an explicitly pinned derived workbook."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE_URL = "https://zenodo.org/records/23033890/files/code.zip?download=1"
ARCHIVE_SHA256 = "b26ad8a762d0612cf388ed131e9b43f9037b6733fe8be5a2f681dfcec8c3cdae"
WORKBOOK_SHA256 = "ce93d2779e0646d860e02898ae384300c3188a0d4550c3feee9aa667156e0f0a"
MEMBER = "code/evm_monthly_summary.xlsx"
HEADER = ("project_code", "project_name", "BAC", "period_start", "PV_cum", "EV_cum",
          "AC_cum", "PV_inc", "EV_inc", "AC_inc", "CPI", "SPI")
PROJECT = "P06"
MAX_ARCHIVE = 250_000


def verify_hash(data, sha, name):
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"{name}: SHA-256 mismatch")


def read_workbook(data):
    verify_hash(data, ARCHIVE_SHA256, "Zenodo archive")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        raw = archive.read(MEMBER)
    verify_hash(raw, WORKBOOK_SHA256, MEMBER)
    from openpyxl import load_workbook
    book = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    try:
        if book.sheetnames != ["Sheet1"]:
            raise ValueError("Unexpected workbook sheet layout")
        return list(book["Sheet1"].values)
    finally:
        book.close()


def as_decimal(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"Expected a numeric cell, got {value!r}")
    dec = Decimal(str(value))
    if not dec.is_finite():
        raise ValueError("Non-finite number")
    return dec


def ratio(a, b):
    return a / b if b else None


def audit_rows(table):
    if not table or table[0] != HEADER:
        raise ValueError("Unexpected workbook header")
    rows = [r for r in table[1:] if r[0] == PROJECT]
    if not rows:
        raise ValueError("No matching project rows")
    prior = [Decimal(0)] * 3
    dataset, periods = [], set()
    max_delta_error = max_ratio_error = Decimal(0)
    bac = as_decimal(rows[0][2])
    if bac <= 0:
        raise ValueError("BAC must be positive")
    name = rows[0][1]
    for code, title, raw_bac, period, *numeric in rows:
        if title != name or as_decimal(raw_bac) != bac:
            raise ValueError("Inconsistent project name or BAC")
        if not isinstance(period, datetime) or period.day != 1:
            raise ValueError("Expected first-day monthly label")
        key = period.strftime("%Y-%m")
        if key in periods or (dataset and key < dataset[-1]["period"]):
            raise ValueError(f"Duplicate or unsorted month: {key}")
        periods.add(key)
        pv, ev, ac, dpv, dev, dac, cpi_src, spi_src = map(as_decimal, numeric)
        if min(pv, ev, ac) < 0:
            raise ValueError(f"Negative cumulative values: {key}")
        cpi, spi = ratio(ev, ac), ratio(ev, pv)
        for series, inc, old in zip((pv, ev, ac), (dpv, dev, dac), prior):
            error = abs(series - old - inc)
            if error > Decimal("0.01"):
                raise ValueError(f"{key}: increments do not reconcile to cumulative values")
            max_delta_error = max(max_delta_error, error)
        for actual, expected in ((cpi, cpi_src), (spi, spi_src)):
            if actual is None or abs(actual - expected) > Decimal("0.000001"):
                raise ValueError(f"{key}: provided ratio did not reconcile")
            max_ratio_error = max(max_ratio_error, abs(actual - expected))
        dataset.append(dict(period=key, pv=float(pv), ev=float(ev), ac=float(ac),
                            cpi=float(cpi), spi=float(spi), spendGap=float(ac-pv),
                            costVariance=float(ev-ac), scheduleVariance=float(ev-pv)))
        prior = [pv, ev, ac]
    if abs(prior[0] - bac) > Decimal("0.01"):
        raise ValueError("Final cumulative PV does not reconcile to panel BAC")
    return {"project": PROJECT, "name": name, "bac": float(bac), "months": dataset,
            "audit": {"sourcePanelRows": len(table)-1, "projectRows": len(dataset),
                      "maxIncrementDifference": float(max_delta_error),
                      "maxRatioDifference": float(max_ratio_error),
                      "finalPvMinusBac": float(prior[0]-bac)}}


def render(d, template):
    placeholder = "__PROJECT_DATA__"
    if template.count(placeholder) != 1:
        raise ValueError("Expected exactly one dataset placeholder")
    raw = json.dumps(d, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return template.replace(placeholder, raw.replace("<", "\\u003c"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Local copy of code.zip")
    parser.add_argument("--download", action="store_true", help="Download the pinned Zenodo archive")
    parser.add_argument("--output", type=Path, default=HERE / "index.html")
    args = parser.parse_args()
    if args.download == bool(args.archive):
        parser.error("Choose either --archive or --download")
    if args.archive:
        data = args.archive.read_bytes()
    else:
        with urllib.request.urlopen(SOURCE_URL, timeout=30) as response:
            data = response.read(MAX_ARCHIVE + 1)
    if len(data) > MAX_ARCHIVE:
        raise ValueError("Archive is unexpectedly large")
    report = audit_rows(read_workbook(data))
    months = report["months"]
    if report["audit"]["sourcePanelRows"] != 76 or len(months) != 14:
        raise ValueError("Unexpected panel size")
    args.output.write_text(render(report, (HERE / "template.html").read_text(encoding="utf-8")),
                           encoding="utf-8", newline="\n")
    print(json.dumps({"project": report["project"], "may2012": next(x for x in months if x["period"] == "2012-05"),
                      "audit": report["audit"]}, indent=2))


if __name__ == "__main__":
    main()
