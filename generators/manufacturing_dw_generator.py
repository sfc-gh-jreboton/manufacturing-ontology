#!/usr/bin/env python3
"""
Manufacturing Star Schema Data Generator
=========================================
Generates dimension and fact table data for the manufacturing DW.
Designed to complement the Knowledge Graph (process mapping) with transactional data.

Usage:
    python manufacturing_dw_generator.py --scale moderate --output ./generated_dw_data
    python manufacturing_dw_generator.py --scale large --output ./generated_dw_data

The KG holds: WHAT CAN happen (process routes, machine capabilities, compatibility)
The DW holds: WHAT DID happen (telemetry, orders, production runs, quality)
"""

import json
import os
import random
import argparse
from datetime import datetime, timedelta, date
from typing import List, Dict

random.seed(42)

SCALE_PRESETS = {
    "moderate": {
        "telemetry_rows": 100000,
        "production_runs": 2000,
        "orders": 5000,
        "purchases": 1200,
        "quality_inspections": 3000,
        "customers": 50,
        "suppliers": 20,
        "date_range_days": 730,
    },
    "large": {
        "telemetry_rows": 1000000,
        "production_runs": 20000,
        "orders": 50000,
        "purchases": 12000,
        "quality_inspections": 30000,
        "customers": 300,
        "suppliers": 80,
        "date_range_days": 730,
    },
    "xlarge": {
        "telemetry_rows": 10000000,
        "production_runs": 200000,
        "orders": 500000,
        "purchases": 120000,
        "quality_inspections": 300000,
        "customers": 1500,
        "suppliers": 400,
        "date_range_days": 730,
    },
}

MACHINES = [
    {"sk": 1, "id": "M1", "name": "Hydraulic Shear", "type": "Shearing", "power_kw": 45, "capacity_tons": 20, "precision_mm": 0.5, "manufacturer": "Amada", "model": "HFA-1004"},
    {"sk": 2, "id": "M2", "name": "CNC Turret Punch", "type": "Punching", "power_kw": 55, "capacity_tons": 30, "precision_mm": 0.1, "manufacturer": "Trumpf", "model": "TruPunch 3000"},
    {"sk": 3, "id": "M3", "name": "Fiber Laser Cutter", "type": "Laser Cutting", "power_kw": 80, "capacity_tons": None, "precision_mm": 0.02, "manufacturer": "Trumpf", "model": "TruLaser 5030"},
    {"sk": 4, "id": "M4", "name": "CNC Press Brake", "type": "Bending", "power_kw": 60, "capacity_tons": 150, "precision_mm": 0.1, "manufacturer": "Amada", "model": "HG-2204"},
    {"sk": 5, "id": "M5", "name": "Robotic MIG Welder", "type": "Welding", "power_kw": 35, "capacity_tons": None, "precision_mm": 0.5, "manufacturer": "Lincoln Electric", "model": "Power Wave S500"},
    {"sk": 6, "id": "M6", "name": "Powder Coat Line", "type": "Painting", "power_kw": 120, "capacity_tons": None, "precision_mm": None, "manufacturer": "Nordson", "model": "Encore HD"},
    {"sk": 7, "id": "M7", "name": "Assembly Cell", "type": "Assembly", "power_kw": 15, "capacity_tons": None, "precision_mm": 0.5, "manufacturer": "FANUC", "model": "CRX-25iA"},
]

MATERIALS = [
    {"sk": 1, "id": "MAT1", "name": "Mild Steel", "grade": "A36/S235", "tensile": 400, "density": 7850, "cost_kg": 0.85},
    {"sk": 2, "id": "MAT2", "name": "Stainless Steel", "grade": "304/316L", "tensile": 515, "density": 8000, "cost_kg": 3.50},
    {"sk": 3, "id": "MAT3", "name": "Aluminum", "grade": "5052-H32/6061-T6", "tensile": 230, "density": 2700, "cost_kg": 2.80},
    {"sk": 4, "id": "MAT4", "name": "Galvanized Steel", "grade": "DX51D/G90", "tensile": 350, "density": 7850, "cost_kg": 1.10},
]

PRODUCTS = [
    {"sk": 1, "id": "P1", "name": "Automotive Body Panels", "category": "Automotive", "industry": "Automotive", "standard": "IATF 16949", "batch": 5000},
    {"sk": 2, "id": "P2", "name": "Structural Brackets", "category": "Construction", "industry": "Construction", "standard": "ISO 3834", "batch": 2000},
    {"sk": 3, "id": "P3", "name": "HVAC Ductwork", "category": "HVAC", "industry": "Building Services", "standard": "SMACNA", "batch": 500},
    {"sk": 4, "id": "P4", "name": "Electronics Enclosures", "category": "Electronics", "industry": "Electronics", "standard": "IEC 62368", "batch": 1000},
]

SHIFTS = [
    {"sk": 1, "name": "Day", "start": 6, "end": 14},
    {"sk": 2, "name": "Evening", "start": 14, "end": 22},
    {"sk": 3, "name": "Night", "start": 22, "end": 6},
]

CUSTOMER_NAMES = [
    "Boeing", "Airbus", "General Motors", "Ford Motor Co", "Toyota",
    "Caterpillar", "John Deere", "Siemens", "ABB", "Schneider Electric",
    "Honeywell", "Johnson Controls", "Carrier Global", "Trane Technologies",
    "Daikin Industries", "Emerson Electric", "Rockwell Automation",
    "Parker Hannifin", "Eaton Corporation", "Illinois Tool Works",
    "Dover Corporation", "Roper Technologies", "Fortive Corporation",
    "Ametek Inc", "Hubbell Incorporated", "Lennox International",
    "Mueller Water", "Watts Water", "Snap-on Tools", "Stanley Black Decker",
    "Leggett Platt", "Masonite International", "Owens Corning",
    "Armstrong International", "Victaulic Company", "Pentair",
    "Graco Inc", "Nordson Corporation", "Lincoln Electric", "Hypertherm",
    "Trumpf America", "Amada America", "Mazak Corp", "DMG Mori USA",
    "Haas Automation", "Kennametal", "Sandvik", "Walter Tools",
    "Mitutoyo", "Hexagon Manufacturing",
]

SUPPLIER_NAMES = [
    "ArcelorMittal", "Nippon Steel", "POSCO", "Nucor", "Thyssenkrupp",
    "Tata Steel", "JFE Steel", "Baosteel", "SSAB", "Voestalpine",
    "Outokumpu", "Acerinox", "Novelis", "Constellium", "Hindalco",
    "Alcoa", "BlueScope", "Worthington Industries", "Olympic Steel", "Ryerson",
]

REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America"]
COUNTRIES = {
    "North America": ["USA", "Canada", "Mexico"],
    "Europe": ["Germany", "France", "UK", "Italy"],
    "Asia Pacific": ["Japan", "South Korea", "China", "India"],
    "Latin America": ["Brazil", "Argentina"],
}

ERROR_CODES = ["E001-OverTemp", "E002-Vibration", "E003-PressureLow", "E004-ToolWear",
               "E005-Alignment", "E006-LubeLow", "E007-MotorOverload", "E008-Sensor",
               "E009-Coolant", "E010-Safety", None, None, None, None, None]

DEFECT_TYPES = ["Dimensional", "Surface Finish", "Burr", "Crack", "Weld Defect",
                "Paint Defect", "Assembly Error", "Material Defect"]

SCRAP_REASONS = ["Operator Error", "Tool Wear", "Material Defect", "Setup Error",
                 "Machine Fault", "Process Deviation", None, None, None]


def generate_date_dim(start: date, days: int) -> List[Dict]:
    rows = []
    for i in range(days):
        d = start + timedelta(days=i)
        fiscal_month = ((d.month + 2) % 12) + 1
        rows.append({
            "DATE_SK": int(d.strftime("%Y%m%d")),
            "FULL_DATE": d.isoformat(),
            "YEAR": d.year,
            "QUARTER": (d.month - 1) // 3 + 1,
            "MONTH": d.month,
            "WEEK": d.isocalendar()[1],
            "DAY_OF_WEEK": d.isoweekday(),
            "DAY_NAME": d.strftime("%A"),
            "MONTH_NAME": d.strftime("%B"),
            "IS_WEEKEND": d.isoweekday() > 5,
            "FISCAL_YEAR": d.year if d.month >= 10 else d.year - 1,
            "FISCAL_QUARTER": (fiscal_month - 1) // 3 + 1,
        })
    return rows


def generate_customers(count: int) -> List[Dict]:
    rows = []
    for i in range(count):
        region = random.choice(REGIONS)
        country = random.choice(COUNTRIES[region])
        rows.append({
            "CUSTOMER_SK": i + 1,
            "CUSTOMER_NAME": CUSTOMER_NAMES[i % len(CUSTOMER_NAMES)] + (f" - {country}" if i >= len(CUSTOMER_NAMES) else ""),
            "REGION": region,
            "COUNTRY": country,
            "INDUSTRY": random.choice(["Automotive", "Construction", "HVAC", "Electronics", "Aerospace"]),
            "CUSTOMER_TIER": random.choice(["Platinum", "Gold", "Silver", "Bronze"]),
            "CREDIT_LIMIT_USD": random.choice([100000, 250000, 500000, 1000000, 5000000]),
            "PAYMENT_TERMS_DAYS": random.choice([30, 45, 60]),
        })
    return rows


def generate_suppliers(count: int) -> List[Dict]:
    rows = []
    for i in range(count):
        region = random.choice(REGIONS)
        country = random.choice(COUNTRIES[region])
        rows.append({
            "SUPPLIER_SK": i + 1,
            "SUPPLIER_NAME": SUPPLIER_NAMES[i % len(SUPPLIER_NAMES)],
            "REGION": region,
            "COUNTRY": country,
            "LEAD_TIME_DAYS": random.randint(5, 45),
            "QUALITY_RATING": round(random.uniform(3.5, 5.0), 2),
            "ON_TIME_DELIVERY_PCT": round(random.uniform(82, 99), 1),
            "CERTIFIED_ISO": random.random() > 0.15,
        })
    return rows


def generate_telemetry(count: int, start: date, days: int) -> List[Dict]:
    rows = []
    for i in range(count):
        machine = random.choice(MACHINES)
        d = start + timedelta(days=random.randint(0, days - 1))
        hour = random.randint(0, 23)
        minute = random.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
        ts = datetime(d.year, d.month, d.day, hour, minute)
        shift_sk = 1 if 6 <= hour < 14 else (2 if 14 <= hour < 22 else 3)

        is_alarm = random.random() < 0.05
        avail = round(random.uniform(70 if is_alarm else 88, 100), 1)
        perf = round(random.uniform(65 if is_alarm else 85, 100), 1)
        qual = round(random.uniform(80 if is_alarm else 95, 100), 1)
        oee = round(avail * perf * qual / 10000, 1)
        cycles = random.randint(10 if is_alarm else 50, 200)
        good = int(cycles * qual / 100)

        rows.append({
            "DATE_SK": int(d.strftime("%Y%m%d")),
            "MACHINE_SK": machine["sk"],
            "SHIFT_SK": shift_sk,
            "TIMESTAMP": ts.isoformat(),
            "OEE_PCT": oee,
            "AVAILABILITY_PCT": avail,
            "PERFORMANCE_PCT": perf,
            "QUALITY_PCT": qual,
            "CYCLE_COUNT": cycles,
            "GOOD_PARTS": good,
            "REJECT_PARTS": cycles - good,
            "TEMPERATURE_C": round(random.uniform(30, 110 if is_alarm else 75), 1),
            "VIBRATION_MM_S": round(random.uniform(0.5, 10 if is_alarm else 3.5), 2),
            "SPINDLE_LOAD_PCT": round(random.uniform(20, 95), 1),
            "KWH_CONSUMED": round(machine["power_kw"] * random.uniform(0.05, 0.15), 2),
            "COMPRESSED_AIR_M3": round(random.uniform(0, 8), 1),
            "STATUS": "ALARM" if is_alarm else random.choice(["RUNNING", "RUNNING", "RUNNING", "IDLE", "SETUP"]),
            "ERROR_CODE": random.choice(ERROR_CODES[:10]) if is_alarm else None,
            "DOWNTIME_MINUTES": random.randint(5, 120) if is_alarm else 0,
        })
    return rows


def generate_production_runs(count: int, start: date, days: int) -> List[Dict]:
    rows = []
    for i in range(count):
        machine = random.choice(MACHINES)
        material = random.choice(MATERIALS)
        product = random.choice(PRODUCTS)
        d = start + timedelta(days=random.randint(0, days - 1))
        hour = random.randint(6, 20)
        run_start = datetime(d.year, d.month, d.day, hour, 0)
        run_min = random.randint(30, 480)
        run_end = run_start + timedelta(minutes=run_min)
        shift_sk = 1 if 6 <= hour < 14 else (2 if 14 <= hour < 22 else 3)

        planned = random.randint(50, 500)
        scrap_rate = random.uniform(0.01, 0.12)
        actual = int(planned * random.uniform(0.85, 1.05))
        scrap = int(actual * scrap_rate)
        rework = int(scrap * random.uniform(0, 0.4))
        good = actual - scrap

        rows.append({
            "DATE_SK": int(d.strftime("%Y%m%d")),
            "MACHINE_SK": machine["sk"],
            "MATERIAL_SK": material["sk"],
            "PRODUCT_SK": product["sk"],
            "SHIFT_SK": shift_sk,
            "RUN_START": run_start.isoformat(),
            "RUN_END": run_end.isoformat(),
            "BATCH_ID": f"B{random.randint(100000, 999999)}",
            "PLANNED_QTY": planned,
            "ACTUAL_QTY": actual,
            "GOOD_QTY": good,
            "SCRAP_QTY": scrap,
            "REWORK_QTY": rework,
            "CYCLE_TIME_SEC": round(random.uniform(5, 60), 1),
            "SETUP_TIME_MIN": round(random.uniform(5, 45), 1),
            "RUN_TIME_MIN": run_min,
            "DOWNTIME_MIN": round(random.uniform(0, 60), 1),
            "SCRAP_REASON": random.choice(SCRAP_REASONS),
            "OPERATOR_ID": f"OP-{random.randint(1, 30):03d}",
        })
    return rows


def generate_orders(count: int, customers: List[Dict], start: date, days: int) -> List[Dict]:
    rows = []
    order_num = 100000
    for i in range(count):
        customer = random.choice(customers)
        product = random.choice(PRODUCTS)
        d = start + timedelta(days=random.randint(0, days - 1))
        ship_d = d + timedelta(days=random.randint(3, 30))
        promised = d + timedelta(days=random.randint(7, 21))
        on_time = ship_d <= promised
        qty = random.randint(10, 2000)
        unit_price = round(random.uniform(15, 500), 2)
        discount = random.choice([0, 0, 0, 5, 10, 15])
        line_total = round(qty * unit_price * (1 - discount / 100), 2)
        is_return = random.random() < 0.04

        if i % 3 == 0:
            order_num += 1

        rows.append({
            "ORDER_DATE_SK": int(d.strftime("%Y%m%d")),
            "SHIP_DATE_SK": int(ship_d.strftime("%Y%m%d")),
            "CUSTOMER_SK": customer["CUSTOMER_SK"],
            "PRODUCT_SK": product["sk"],
            "ORDER_NUMBER": f"SO-{order_num}",
            "LINE_ITEM": (i % 3) + 1,
            "QUANTITY": qty,
            "UNIT_PRICE_USD": unit_price,
            "LINE_TOTAL_USD": line_total,
            "DISCOUNT_PCT": discount,
            "FREIGHT_COST_USD": round(random.uniform(50, 2000), 2),
            "STATUS": random.choice(["Open", "In Production", "Shipped", "Delivered", "Closed"]),
            "PRIORITY": random.choice(["Standard", "Standard", "Rush", "Critical"]),
            "PROMISED_DATE": promised.isoformat(),
            "ACTUAL_SHIP_DATE": ship_d.isoformat(),
            "ON_TIME_FLAG": on_time,
            "RETURN_FLAG": is_return,
            "RETURN_REASON": random.choice(["Defective", "Wrong Item", "Damaged", "Quality"]) if is_return else None,
        })
    return rows


def generate_purchases(count: int, suppliers: List[Dict], start: date, days: int) -> List[Dict]:
    rows = []
    for i in range(count):
        supplier = random.choice(suppliers)
        material = random.choice(MATERIALS)
        d = start + timedelta(days=random.randint(0, days - 1))
        lead = supplier["LEAD_TIME_DAYS"] + random.randint(-5, 10)
        recv_d = d + timedelta(days=max(lead, 1))
        qty = round(random.uniform(5, 100), 1)
        price = round(material["cost_kg"] * 1000 * random.uniform(0.9, 1.3), 2)
        on_time = random.random() > 0.1

        rows.append({
            "ORDER_DATE_SK": int(d.strftime("%Y%m%d")),
            "RECEIVE_DATE_SK": int(recv_d.strftime("%Y%m%d")),
            "SUPPLIER_SK": supplier["SUPPLIER_SK"],
            "MATERIAL_SK": material["sk"],
            "PO_NUMBER": f"PO-{2024 + i // (count // 2)}-{i+1:05d}",
            "QUANTITY_TONS": qty,
            "UNIT_PRICE_PER_TON": price,
            "TOTAL_VALUE_USD": round(qty * price, 2),
            "FREIGHT_COST_USD": round(random.uniform(500, 5000), 2),
            "STATUS": random.choice(["Received", "Received", "Received", "In Transit", "Inspecting"]),
            "QUALITY_RESULT": random.choice(["Pass", "Pass", "Pass", "Pass", "Conditional", "Fail"]),
            "ON_TIME_FLAG": on_time,
            "LEAD_TIME_ACTUAL_DAYS": lead,
        })
    return rows


def generate_quality(count: int, start: date, days: int) -> List[Dict]:
    rows = []
    for i in range(count):
        machine = random.choice(MACHINES)
        material = random.choice(MATERIALS)
        product = random.choice(PRODUCTS)
        d = start + timedelta(days=random.randint(0, days - 1))
        passed = random.random() > 0.1
        measurement = round(random.gauss(0, 0.15), 3)
        tol = 0.1 if machine["precision_mm"] and machine["precision_mm"] <= 0.1 else 0.5

        rows.append({
            "DATE_SK": int(d.strftime("%Y%m%d")),
            "MACHINE_SK": machine["sk"],
            "MATERIAL_SK": material["sk"],
            "PRODUCT_SK": product["sk"],
            "INSPECTION_TYPE": random.choice(["In-Process", "Final", "Receiving", "First Article"]),
            "RESULT": "PASS" if passed else "FAIL",
            "DEFECT_TYPE": None if passed else random.choice(DEFECT_TYPES),
            "MEASUREMENT_MM": measurement,
            "TOLERANCE_MM": tol,
            "IN_SPEC": abs(measurement) <= tol,
            "BATCH_ID": f"B{random.randint(100000, 999999)}",
            "SCRAP_QTY": 0 if passed else random.randint(1, 20),
            "REWORK_QTY": 0 if passed else random.randint(0, 5),
            "ROOT_CAUSE": None if passed else random.choice(["Tool Wear", "Setup", "Material", "Operator", "Machine"]),
            "CORRECTIVE_ACTION": None if passed else random.choice(["Tool Change", "Recalibrate", "Retrain", "Adjust Parameters", "Replace Material"]),
        })
    return rows


def save_as_sql_inserts(data: Dict[str, List[Dict]], output_dir: str):
    """Save as JSON files + a master SQL loader script."""
    os.makedirs(output_dir, exist_ok=True)

    for table_name, rows in data.items():
        path = os.path.join(output_dir, f"{table_name.lower()}.json")
        with open(path, "w") as f:
            json.dump(rows, f, default=str)
        print(f"  {table_name}: {len(rows):,} rows → {path}")

    loader_path = os.path.join(output_dir, "load_star_schema.sql")
    with open(loader_path, "w") as f:
        f.write("-- Manufacturing DW Star Schema Loader\n")
        f.write("-- Generated by manufacturing_dw_generator.py\n\n")
        f.write("USE DATABASE ONTOLOGY_DB;\nUSE SCHEMA MANUFACTURING_KG;\n\n")
        f.write("CREATE OR REPLACE STAGE DW_LOAD_STAGE FILE_FORMAT = (TYPE='JSON' STRIP_OUTER_ARRAY=TRUE);\n\n")
        f.write("-- Upload all JSON files first:\n")
        for table_name in data.keys():
            f.write(f"-- PUT file://{os.path.abspath(output_dir)}/{table_name.lower()}.json @DW_LOAD_STAGE;\n")
        f.write("\n")

        for table_name, rows in data.items():
            if not rows:
                continue
            cols = list(rows[0].keys())
            col_selects = []
            for col in cols:
                sample_val = rows[0][col]
                if isinstance(sample_val, bool) or col.endswith("_FLAG") or col in ("IS_WEEKEND", "CERTIFIED_ISO", "IN_SPEC"):
                    col_selects.append(f"$1:{col}::BOOLEAN")
                elif isinstance(sample_val, int) or col.endswith("_SK"):
                    col_selects.append(f"$1:{col}::INTEGER")
                elif isinstance(sample_val, float):
                    col_selects.append(f"$1:{col}::FLOAT")
                else:
                    col_selects.append(f"$1:{col}::STRING")

            f.write(f"-- Load {table_name}\n")
            f.write(f"COPY INTO {table_name} ({', '.join(cols)})\nFROM (\n")
            f.write(f"    SELECT {', '.join(col_selects)}\n")
            f.write(f"    FROM @DW_LOAD_STAGE/{table_name.lower()}.json\n);\n\n")

    print(f"\n  SQL loader: {loader_path}")


def main():
    parser = argparse.ArgumentParser(description="Manufacturing DW Star Schema Generator")
    parser.add_argument("--scale", choices=["moderate", "large", "xlarge"], default="moderate")
    parser.add_argument("--output", default="./generated_dw_data")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    random.seed(args.seed)
    config = SCALE_PRESETS[args.scale]
    start = date(2024, 1, 1)
    days = config["date_range_days"]

    print(f"Generating star schema data at '{args.scale}' scale...")
    print(f"Date range: {start} to {start + timedelta(days=days)}\n")

    # Dimensions
    date_dim = generate_date_dim(start, days)
    customers = generate_customers(config["customers"])
    suppliers = generate_suppliers(config["suppliers"])

    dim_machines = [{"MACHINE_SK": m["sk"], "MACHINE_ID": m["id"], "MACHINE_NAME": m["name"],
                     "MACHINE_TYPE": m["type"], "CAPACITY_TONS": m["capacity_tons"],
                     "PRECISION_MM": m["precision_mm"], "POWER_KW": m["power_kw"],
                     "INSTALL_DATE": "2020-01-15", "MANUFACTURER": m["manufacturer"],
                     "MODEL_NUMBER": m["model"]} for m in MACHINES]

    dim_materials = [{"MATERIAL_SK": m["sk"], "MATERIAL_ID": m["id"], "MATERIAL_NAME": m["name"],
                      "MATERIAL_GRADE": m["grade"], "THICKNESS_RANGE_MM": "0.5-12.0",
                      "TENSILE_STRENGTH_MPA": m["tensile"], "DENSITY_KG_M3": m["density"],
                      "COST_PER_KG": m["cost_kg"]} for m in MATERIALS]

    dim_products = [{"PRODUCT_SK": p["sk"], "PRODUCT_ID": p["id"], "PRODUCT_NAME": p["name"],
                     "END_USE_CATEGORY": p["category"], "INDUSTRY": p["industry"],
                     "QUALITY_STANDARD": p["standard"], "TYPICAL_BATCH_SIZE": p["batch"]} for p in PRODUCTS]

    dim_shifts = [{"SHIFT_SK": s["sk"], "SHIFT_NAME": s["name"], "START_HOUR": s["start"],
                   "END_HOUR": s["end"]} for s in SHIFTS]

    # Facts
    print("Generating facts...")
    telemetry = generate_telemetry(config["telemetry_rows"], start, days)
    print(f"  Telemetry: {len(telemetry):,} rows")

    prod_runs = generate_production_runs(config["production_runs"], start, days)
    print(f"  Production Runs: {len(prod_runs):,} rows")

    orders = generate_orders(config["orders"], customers, start, days)
    print(f"  Orders: {len(orders):,} rows")

    purchases = generate_purchases(config["purchases"], suppliers, start, days)
    print(f"  Purchases: {len(purchases):,} rows")

    quality = generate_quality(config["quality_inspections"], start, days)
    print(f"  Quality: {len(quality):,} rows")

    all_data = {
        "DIM_DATE": date_dim,
        "DIM_MACHINE": dim_machines,
        "DIM_MATERIAL": dim_materials,
        "DIM_PRODUCT": dim_products,
        "DIM_CUSTOMER": customers,
        "DIM_SUPPLIER": suppliers,
        "DIM_SHIFT": dim_shifts,
        "FACT_MACHINE_TELEMETRY": telemetry,
        "FACT_PRODUCTION_RUN": prod_runs,
        "FACT_ORDER": orders,
        "FACT_PURCHASE": purchases,
        "FACT_QUALITY": quality,
    }

    total_rows = sum(len(v) for v in all_data.values())
    print(f"\n{'='*50}")
    print(f"TOTAL ROWS: {total_rows:,}")
    print(f"{'='*50}\n")

    print("Saving files...")
    save_as_sql_inserts(all_data, args.output)

    print(f"\nDone! To load into Snowflake:")
    print(f"  1. Upload JSON files: PUT file://{os.path.abspath(args.output)}/*.json @DW_LOAD_STAGE")
    print(f"  2. Run: {args.output}/load_star_schema.sql")
    print(f"\nTo scale up: python3 manufacturing_dw_generator.py --scale large")


if __name__ == "__main__":
    main()
