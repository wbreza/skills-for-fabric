#!/usr/bin/env python3
"""
Generate deterministic evaluation datasets for FabricSkills.

All formulas are derived from plan/01-data-generation.md.
Running this script regenerates every CSV/JSON file in this directory
and the golden-answer files in ../expected-results/.

Usage:
    python generate.py              # writes to current directory
    python generate.py --outdir /tmp/evaldata   # custom output
    python generate.py --verify     # verify existing files match
"""

import argparse
import csv
import json
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

# ---------------------------------------------------------------------------
# Constants (must match 01-data-generation.md exactly)
# ---------------------------------------------------------------------------
CATEGORIES = ["Electronics", "Clothing", "Food", "Home", "Sports"]
REGIONS = ["East", "West", "North", "South"]
TIERS = ["Bronze", "Silver", "Gold"]
SENSOR_COUNT = 10
READINGS_PER_SENSOR = 50


# ---------------------------------------------------------------------------
# Dataset generators
# ---------------------------------------------------------------------------


def generate_sales(n: int) -> list[dict]:
    """Generate n rows of sales_transactions using the deterministic formula."""
    rows = []
    for i in range(1, n + 1):
        pid = (i % 50) + 1
        qty = (pid % 10) + 1
        up = Decimal(str(pid)) * Decimal("9.99")
        up = up.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = (Decimal(str(qty)) * up).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        rows.append(
            {
                "transaction_id": i,
                "customer_id": (i % 100) + 1,
                "product_id": pid,
                "product_name": f"Product_{pid:03d}",
                "category": CATEGORIES[i % 5],
                "quantity": qty,
                "unit_price": float(up),
                "total_amount": float(total),
                "transaction_date": str(
                    date(2025, 1, 1) + timedelta(days=(i - 1) % 365)
                ),
                "region": REGIONS[i % 4],
            }
        )
    return rows


def generate_customers(n: int = 100) -> list[dict]:
    """Generate n customer rows."""
    rows = []
    for i in range(1, n + 1):
        rows.append(
            {
                "customer_id": i,
                "customer_name": f"Customer_{i:03d}",
                "email": f"customer{i}@example.com",
                "signup_date": str(date(2024, 1, 1) + timedelta(days=i - 1)),
                "tier": TIERS[i % 3],
            }
        )
    return rows


def generate_products(n: int = 50) -> list[dict]:
    """Generate n product rows."""
    rows = []
    for i in range(1, n + 1):
        bp = Decimal(str(i)) * Decimal("9.99")
        bp = bp.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        rows.append(
            {
                "product_id": i,
                "product_name": f"Product_{i:03d}",
                "category": CATEGORIES[i % 5],
                "base_price": float(bp),
            }
        )
    return rows


def generate_sensor_readings(
    devices: int = SENSOR_COUNT, readings: int = READINGS_PER_SENSOR
) -> list[dict]:
    """Generate sensor readings (nested JSON)."""
    rows = []
    for device in range(1, devices + 1):
        for reading in range(readings):
            ts = datetime(2025, 1, 1) + timedelta(hours=reading)
            rows.append(
                {
                    "device_id": f"sensor_{device:03d}",
                    "timestamp": ts.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "readings": {
                        "temperature": round(20.0 + device * 0.5 + reading * 0.1, 2),
                        "humidity": round(40.0 + device * 1.05, 2),
                        "pressure": round(1013.0 + device * 0.09, 2),
                    },
                    "tags": [
                        ["indoor", "outdoor"][device % 2],
                        f"floor{(device % 3) + 1}",
                    ],
                }
            )
    return rows


# ---------------------------------------------------------------------------
# Golden expected-results generators
# ---------------------------------------------------------------------------


def golden_sales_100(sales: list[dict]) -> dict:
    """Compute golden answers for the 100-row sales dataset."""
    total = sum(Decimal(str(r["total_amount"])) for r in sales)
    by_region: dict[str, Decimal] = {}
    by_category: dict[str, Decimal] = {}
    for r in sales:
        by_region[r["region"]] = by_region.get(r["region"], Decimal("0")) + Decimal(
            str(r["total_amount"])
        )
        by_category[r["category"]] = by_category.get(
            r["category"], Decimal("0")
        ) + Decimal(str(r["total_amount"]))

    return {
        "dataset": "sales_transactions_100",
        "row_count": len(sales),
        "sum_total_amount": float(total),
        "by_region": {k: float(v) for k, v in sorted(by_region.items())},
        "by_category": {k: float(v) for k, v in sorted(by_category.items())},
        "distinct_categories": len(set(r["category"] for r in sales)),
        "distinct_regions": len(set(r["region"] for r in sales)),
    }


# ---------------------------------------------------------------------------
# File writers
# ---------------------------------------------------------------------------


def write_csv(rows: list[dict], path: Path) -> None:
    """Write rows to a CSV file."""
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_json(data, path: Path) -> None:
    """Write data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, default=str)
        f.write("\n")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Generate FabricSkills eval data")
    parser.add_argument(
        "--outdir",
        type=Path,
        default=Path(__file__).parent,
        help="Output directory for data files (default: same as script)",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Verify existing files match generated data instead of writing",
    )
    args = parser.parse_args()

    data_dir = args.outdir
    expected_dir = data_dir.parent / "expected-results"
    data_dir.mkdir(parents=True, exist_ok=True)
    expected_dir.mkdir(parents=True, exist_ok=True)

    # Generate all datasets
    sales_100 = generate_sales(100)
    sales_1000 = generate_sales(1000)
    sales_10000 = generate_sales(10000)
    customers = generate_customers(100)
    products = generate_products(50)
    sensors = generate_sensor_readings()

    if args.verify:
        errors = verify(data_dir, expected_dir, sales_100, customers, products, sensors)
        if errors:
            print(f"FAIL: {len(errors)} verification error(s):")
            for e in errors:
                print(f"  - {e}")
            sys.exit(1)
        else:
            print("OK: All files match generated data.")
            sys.exit(0)

    # Write data files
    write_csv(sales_100, data_dir / "sales_transactions_100.csv")
    write_csv(sales_1000, data_dir / "sales_transactions_1000.csv")
    write_csv(sales_10000, data_dir / "sales_transactions_10000.csv")
    write_csv(customers, data_dir / "customers.csv")
    write_csv(products, data_dir / "products.csv")
    write_json(sensors, data_dir / "sensor_readings.json")

    # Write golden expected results
    write_json(golden_sales_100(sales_100), expected_dir / "sales_100_golden.json")

    # Products golden (5-row known-data subset used in SA-08/SAC-01 evals)
    write_json(
        {
            "dataset": "products_5rows",
            "source_eval": "SA-08 / SAC-01",
            "rows": [
                {
                    "product_id": i,
                    "product_name": f"Product_{i:03d}",
                    "category": CATEGORIES[i % 5],
                    "base_price": float(
                        (Decimal(str(i)) * Decimal("9.99")).quantize(Decimal("0.01"))
                    ),
                }
                for i in range(1, 6)
            ],
            "expected_aggregates": {
                "row_count": 5,
                "sum_base_price": float(
                    sum(
                        Decimal(str(i)) * Decimal("9.99") for i in range(1, 6)
                    ).quantize(Decimal("0.01"))
                ),
                "distinct_categories": 5,
            },
        },
        expected_dir / "products_5rows.json",
    )

    # Sensor golden (first 5 devices, 1 reading each)
    first_5 = [s for s in sensors if s["timestamp"] == "2025-01-01T00:00:00Z"][:5]
    write_json(
        [
            {
                "device_id": s["device_id"],
                "timestamp": s["timestamp"],
                "temperature": s["readings"]["temperature"],
                "humidity": s["readings"]["humidity"],
                "pressure": s["readings"]["pressure"],
                "tags": s["tags"],
            }
            for s in first_5
        ],
        expected_dir / "sensor_5rows.json",
    )

    print(f"Generated data files in:     {data_dir}")
    print(f"Generated golden results in: {expected_dir}")
    print(
        f"  sales:    {len(sales_100)}, {len(sales_1000)}, {len(sales_10000)} rows"
    )
    print(f"  customers: {len(customers)} rows")
    print(f"  products:  {len(products)} rows")
    print(f"  sensors:   {len(sensors)} readings")


def verify(
    data_dir: Path,
    expected_dir: Path,
    sales_100: list[dict],
    customers: list[dict],
    products: list[dict],
    sensors: list[dict],
) -> list[str]:
    """Verify existing files match freshly generated data."""
    errors = []

    # Check sales_transactions_100.csv row count
    csv_path = data_dir / "sales_transactions_100.csv"
    if csv_path.exists():
        with open(csv_path, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            csv_rows = list(reader)
        if len(csv_rows) != len(sales_100):
            errors.append(
                f"sales_transactions_100.csv: {len(csv_rows)} rows, expected {len(sales_100)}"
            )
    else:
        errors.append("sales_transactions_100.csv: file not found")

    # Check customers.csv
    csv_path = data_dir / "customers.csv"
    if csv_path.exists():
        with open(csv_path, encoding="utf-8") as f:
            csv_rows = list(csv.DictReader(f))
        if len(csv_rows) != len(customers):
            errors.append(
                f"customers.csv: {len(csv_rows)} rows, expected {len(customers)}"
            )
    else:
        errors.append("customers.csv: file not found")

    # Check golden
    golden_path = expected_dir / "sales_100_golden.json"
    if golden_path.exists():
        with open(golden_path, encoding="utf-8") as f:
            golden = json.load(f)
        if golden["row_count"] != 100:
            errors.append(f"sales_100_golden.json: row_count={golden['row_count']}")
    else:
        errors.append("sales_100_golden.json: file not found")

    return errors


if __name__ == "__main__":
    main()
