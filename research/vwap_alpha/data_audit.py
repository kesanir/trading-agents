"""Inventory local NQ/ES one-minute OHLCV data files."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd

SUPPORTED = {".csv", ".parquet", ".pq", ".feather"}

def _load(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".csv": return pd.read_csv(path)
    if path.suffix.lower() in {".parquet", ".pq"}: return pd.read_parquet(path)
    if path.suffix.lower() == ".feather": return pd.read_feather(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")

def audit_file(path: Path) -> dict:
    frame = _load(path)
    if frame.empty: return {"file": str(path), "rows": 0, "status": "EMPTY"}
    cols = {str(c).lower(): c for c in frame.columns}
    ts_col = next((cols[k] for k in ("timestamp", "ts_event", "datetime", "time", "date") if k in cols), None)
    if ts_col is None:
        if isinstance(frame.index, pd.DatetimeIndex): timestamps = pd.Series(pd.to_datetime(frame.index, utc=True))
        else: return {"file": str(path), "rows": int(len(frame)), "status": "MISSING_TIMESTAMP", "columns": list(map(str, frame.columns))}
    else: timestamps = pd.to_datetime(frame[ts_col], errors="coerce", utc=True)
    valid = timestamps.dropna().sort_values()
    if valid.empty: return {"file": str(path), "rows": int(len(frame)), "status": "NO_VALID_TIMESTAMPS"}
    diffs = valid.diff().dropna().dt.total_seconds()
    positive = diffs[diffs > 0]
    symbol_col = cols.get("symbol") or cols.get("ticker") or cols.get("instrument_id")
    symbols = sorted(frame[symbol_col].dropna().astype(str).unique().tolist()) if symbol_col else []
    missing = [k for k in ("open", "high", "low", "close", "volume") if k not in cols]
    median_gap = float(positive.median()) if not positive.empty else None
    return {
        "file": str(path), "rows": int(len(frame)), "status": "OK" if not missing else "MISSING_OHLCV",
        "first_timestamp_utc": valid.iloc[0].isoformat(), "last_timestamp_utc": valid.iloc[-1].isoformat(),
        "calendar_days": int(valid.dt.date.nunique()), "symbols": symbols,
        "columns": list(map(str, frame.columns)), "missing_ohlcv": missing,
        "null_timestamps": int(timestamps.isna().sum()), "duplicate_timestamps": int(timestamps.duplicated().sum()),
        "median_gap_seconds": median_gap,
        "p95_gap_seconds": float(positive.quantile(.95)) if not positive.empty else None,
        "likely_one_minute": bool(median_gap is not None and 45 <= median_gap <= 75),
    }

def discover(paths: list[Path], recursive: bool) -> list[Path]:
    found = []
    for item in paths:
        if item.is_file() and item.suffix.lower() in SUPPORTED: found.append(item)
        elif item.is_dir():
            iterator = item.rglob("*") if recursive else item.glob("*")
            found.extend(p for p in iterator if p.is_file() and p.suffix.lower() in SUPPORTED)
    return sorted(set(p.resolve() for p in found))

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paths", nargs="+", type=Path, required=True)
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--output", type=Path, default=Path("vwap_data_audit.json"))
    args = parser.parse_args()
    files = discover(args.paths, args.recursive)
    if not files:
        print("No supported CSV/Parquet/Feather files found.")
        return 2
    results = []
    for path in files:
        try: results.append(audit_file(path))
        except Exception as exc: results.append({"file": str(path), "status": "READ_ERROR", "error": str(exc)})
    report = {"files_scanned": len(files), "results": results,
              "nq_es_candidates": [r for r in results if any(s.upper().startswith(("NQ", "ES")) for s in r.get("symbols", [])) or any(t in r["file"].upper() for t in ("NQ", "ES"))]}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nAudit written to: {args.output.resolve()}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
