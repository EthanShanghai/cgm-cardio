#!/usr/bin/env python3
"""Download selected BUT CGM files from PhysioNet without the full 60 GB archive."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import time
from urllib.request import Request, urlopen

BASE = "https://physionet.org/files/but-cgm/1.0.0"
DEFAULT_IDS = [f"{i:03d}001" for i in range(101, 161)]
REPEATED = ["154002", "154003", "154004", "155002", "155003"]


def download(url: str, destination: Path, retries: int = 3) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        return
    temporary = destination.with_name(destination.name + ".part")
    for attempt in range(retries):
        try:
            request = Request(url, headers={"User-Agent": "cgm-cardio/0.1 research downloader"})
            with urlopen(request, timeout=120) as response, temporary.open("wb") as handle:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
            temporary.replace(destination)
            return
        except Exception:
            if attempt == retries - 1:
                if temporary.exists():
                    temporary.unlink()
                raise
            time.sleep(2 ** attempt)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("data/raw/but_cgm"))
    parser.add_argument("--ids", nargs="*", default=DEFAULT_IDS + REPEATED, help="6-digit measurement IDs")
    parser.add_argument("--with-hr", action="store_true", help="Also download daily HR CSVs (no large ECG H5 files)")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    jobs = []
    for measurement_id in args.ids:
        cgm_url = f"{BASE}/{measurement_id}/{measurement_id}_CGM.csv?download"
        cgm_path = args.root / measurement_id / f"{measurement_id}_CGM.csv"
        jobs.append((cgm_url, cgm_path))

    errors = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(download, url, path): path for url, path in jobs}
        for future in as_completed(futures):
            try:
                future.result()
            except Exception as exc:
                errors.append((futures[future], str(exc)))
    print(f"Downloaded/verified {len(jobs) - len(errors)} CGM files")
    if errors:
        print(f"CGM download failures: {len(errors)}")
        for path, message in errors:
            print(f"  {path}: {message}")
        if len(errors) == len(jobs):
            raise SystemExit(1)

    if args.with_hr:
        # Dates come from downloaded CGM timestamps, avoiding directory scraping.
        import csv
        hr_jobs = []
        for measurement_id in args.ids:
            cgm_path = args.root / measurement_id / f"{measurement_id}_CGM.csv"
            with cgm_path.open(encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle, delimiter=";")
                dates = sorted({row["Timestamp"][:10] for row in reader if row.get("Timestamp")})
            for date in dates:
                name = f"{measurement_id}_{date}_HR.csv"
                hr_jobs.append((f"{BASE}/{measurement_id}/{name}?download", args.root / measurement_id / name))
        errors = []
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = {pool.submit(download, url, path): path for url, path in hr_jobs}
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception as exc:
                    errors.append((futures[future], str(exc)))
        print(f"Downloaded/verified {len(hr_jobs) - len(errors)} HR files")
        if errors:
            print(f"HR download failures: {len(errors)}")
            for path, message in errors:
                print(f"  {path}: {message}")


if __name__ == "__main__":
    main()
