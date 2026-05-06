#!/usr/bin/env python3
"""
Manufacturing Knowledge Graph Data Generator
=============================================
Parameterized, repeatable generator for scaling the Manufacturing KG.

Usage:
    python manufacturing_kg_generator.py --scale medium --output ./generated_data
    python manufacturing_kg_generator.py --scale large --output ./generated_data
    python manufacturing_kg_generator.py --scale xlarge --output ./generated_data

Scale presets:
    medium: ~500 nodes, ~2000 edges (demo/testing)
    large:  ~5000 nodes, ~25000 edges (production-like)
    xlarge: ~50000 nodes, ~200000 edges (stress test)

Custom scale:
    python manufacturing_kg_generator.py --suppliers 50 --customers 100 --orders 500 --output ./generated_data
"""

import json
import os
import random
import uuid
import argparse
from datetime import datetime, timedelta, date
from typing import Dict, List, Any

random.seed(42)

# ==============================================================
# SCALE CONFIGURATION
# ==============================================================
SCALE_PRESETS = {
    "medium": {
        "suppliers": 15,
        "warehouses": 4,
        "customers": 30,
        "purchase_orders": 60,
        "inventory_lots": 80,
        "inbound_shipments": 50,
        "sales_orders": 100,
        "outbound_shipments": 80,
        "return_claims": 15,
        "invoices": 90,
        "telemetry_events_per_machine": 30,
        "maintenance_records_per_machine": 8,
        "quality_inspections_per_machine": 12,
        "energy_readings_per_machine": 30,
    },
    "large": {
        "suppliers": 80,
        "warehouses": 12,
        "customers": 200,
        "purchase_orders": 500,
        "inventory_lots": 600,
        "inbound_shipments": 400,
        "sales_orders": 800,
        "outbound_shipments": 700,
        "return_claims": 120,
        "invoices": 750,
        "telemetry_events_per_machine": 200,
        "maintenance_records_per_machine": 40,
        "quality_inspections_per_machine": 60,
        "energy_readings_per_machine": 200,
    },
    "xlarge": {
        "suppliers": 400,
        "warehouses": 30,
        "customers": 1500,
        "purchase_orders": 5000,
        "inventory_lots": 6000,
        "inbound_shipments": 4000,
        "sales_orders": 8000,
        "outbound_shipments": 7000,
        "return_claims": 1200,
        "invoices": 7500,
        "telemetry_events_per_machine": 1500,
        "maintenance_records_per_machine": 200,
        "quality_inspections_per_machine": 400,
        "energy_readings_per_machine": 1500,
    },
}

# ==============================================================
# REFERENCE DATA (existing entities from deployed KG)
# ==============================================================
MACHINES = [
    {"id": "M1", "name": "Hydraulic Shear", "type": "Shearing", "power_kw": 45},
    {"id": "M2", "name": "CNC Turret Punch", "type": "Punching", "power_kw": 55},
    {"id": "M3", "name": "Fiber Laser Cutter", "type": "Laser Cutting", "power_kw": 80},
    {"id": "M4", "name": "CNC Press Brake", "type": "Bending", "power_kw": 60},
    {"id": "M5", "name": "Robotic MIG Welder", "type": "Welding", "power_kw": 35},
    {"id": "M6", "name": "Powder Coat Line", "type": "Painting", "power_kw": 120},
    {"id": "M7", "name": "Assembly Cell", "type": "Assembly", "power_kw": 15},
]

MATERIALS = [
    {"id": "MAT1", "name": "Mild Steel", "grade": "A36/S235"},
    {"id": "MAT2", "name": "Stainless Steel", "grade": "304/316L"},
    {"id": "MAT3", "name": "Aluminum", "grade": "5052-H32/6061-T6"},
    {"id": "MAT4", "name": "Galvanized Steel", "grade": "DX51D/G90"},
]

PRODUCTS = [
    {"id": "P1", "name": "Automotive Body Panels", "category": "Automotive"},
    {"id": "P2", "name": "Structural Brackets", "category": "Construction"},
    {"id": "P3", "name": "HVAC Ductwork", "category": "HVAC"},
    {"id": "P4", "name": "Electronics Enclosures", "category": "Electronics"},
]

# ==============================================================
# SEED DATA GENERATORS
# ==============================================================
SUPPLIER_NAMES = [
    "ArcelorMittal", "Nippon Steel", "POSCO", "Nucor", "Thyssenkrupp",
    "Tata Steel", "JFE Steel", "Baosteel", "SSAB", "Voestalpine",
    "Salzgitter", "Outokumpu", "Acerinox", "Aperam", "Novelis",
    "Aleris", "Constellium", "Hindalco", "Alcoa", "Rio Tinto Alcan",
    "BlueScope", "Worthington Industries", "Steel Technologies", "Metals USA",
    "Olympic Steel", "Reliance Steel", "Service Center Metals", "Ryerson",
    "Kloeckner Metals", "Russel Metals", "Metal Supermarkets", "Alro Steel",
    "Continental Steel", "Precision Metals", "Pacific Metal Trading",
    "Global Steel Corp", "Atlantic Metal Supply", "Midwest Sheet Metal Co",
    "SteelMax Industries", "PrimeMetal Group", "AlloyTech Distributors",
    "FerroSource International", "SilverEdge Metals", "IronBridge Supply",
    "CopperRidge Materials", "TitanSheet Corp", "BrightAlloy Trading",
    "NorthStar Metals", "SummitSteel Distributors", "DeepCore Materials",
]

CUSTOMER_NAMES = [
    "Boeing", "Airbus", "General Motors", "Ford Motor Co", "Toyota",
    "Caterpillar", "John Deere", "Siemens", "ABB", "Schneider Electric",
    "Honeywell", "Johnson Controls", "Carrier Global", "Trane Technologies",
    "Daikin Industries", "Emerson Electric", "Rockwell Automation",
    "Parker Hannifin", "Eaton Corporation", "Illinois Tool Works",
    "Dover Corporation", "Roper Technologies", "Fortive Corporation",
    "Ametek Inc", "Hubbell Incorporated", "Lennox International",
    "Welbilt Inc", "Mueller Water", "Watts Water Technologies",
    "Rexnord Corporation", "Snap-on Tools", "Stanley Black & Decker",
    "Leggett & Platt", "Masonite International", "Ply Gem Industries",
    "Owens Corning", "Armstrong International", "Victaulic Company",
    "Pentair", "Graco Inc", "Nordson Corporation", "Lincoln Electric",
    "ESAB Corporation", "Miller Electric", "Hypertherm", "Trumpf",
    "Amada", "Mazak", "DMG Mori", "Haas Automation",
]

WAREHOUSE_NAMES = [
    "Raw Material Warehouse A", "Raw Material Warehouse B",
    "WIP Buffer Zone 1", "WIP Buffer Zone 2",
    "Finished Goods Warehouse", "Distribution Center East",
    "Distribution Center West", "Distribution Center Central",
    "Cold Storage Facility", "Hazmat Storage Area",
    "Overflow Storage Unit 1", "Overflow Storage Unit 2",
    "Cross-Dock Facility North", "Cross-Dock Facility South",
    "Bonded Warehouse International", "Returns Processing Center",
]

REGIONS = ["North America", "Europe", "Asia Pacific", "Latin America", "Middle East"]
COUNTRIES = {
    "North America": ["USA", "Canada", "Mexico"],
    "Europe": ["Germany", "France", "UK", "Italy", "Spain", "Sweden"],
    "Asia Pacific": ["Japan", "South Korea", "China", "India", "Australia"],
    "Latin America": ["Brazil", "Argentina", "Chile"],
    "Middle East": ["UAE", "Saudi Arabia", "Turkey"],
}

ERROR_CODES = ["E001-OverTemp", "E002-Vibration", "E003-PressureLow", "E004-ToolWear",
               "E005-AlignmentFault", "E006-LubricantLow", "E007-MotorOverload",
               "E008-SensorFault", "E009-CoolantFlow", "E010-SafetyTrip"]

MAINTENANCE_TYPES = ["Preventive", "Corrective", "Predictive", "Emergency", "Calibration"]
DEFECT_TYPES = ["Dimensional", "Surface Finish", "Burr", "Crack", "Weld Defect",
                "Paint Defect", "Assembly Error", "Material Defect"]

CARRIERS = ["FedEx Freight", "UPS Supply Chain", "XPO Logistics", "DHL Supply Chain",
            "Schneider National", "J.B. Hunt", "Old Dominion", "Estes Express"]


def random_date(start_date: date, end_date: date) -> str:
    delta = (end_date - start_date).days
    random_days = random.randint(0, max(delta, 1))
    return (start_date + timedelta(days=random_days)).isoformat()


def random_timestamp(start_date: date, end_date: date) -> str:
    delta = (end_date - start_date).days
    random_days = random.randint(0, max(delta, 1))
    random_secs = random.randint(0, 86399)
    dt = datetime.combine(start_date + timedelta(days=random_days), datetime.min.time()) + timedelta(seconds=random_secs)
    return dt.isoformat()


# ==============================================================
# NODE GENERATORS
# ==============================================================
def generate_suppliers(count: int) -> List[Dict]:
    nodes = []
    for i in range(count):
        region = random.choice(REGIONS)
        country = random.choice(COUNTRIES[region])
        materials_supplied = random.sample([m["id"] for m in MATERIALS], random.randint(1, 3))
        nodes.append({
            "NODE_ID": f"SUP{i+1:04d}",
            "NODE_TYPE": "SUPPLIER",
            "NAME": SUPPLIER_NAMES[i % len(SUPPLIER_NAMES)] + (f" ({country})" if i >= len(SUPPLIER_NAMES) else ""),
            "PROPS": {
                "region": region,
                "country": country,
                "lead_time_days": random.randint(3, 45),
                "moq_tons": round(random.uniform(1, 50), 1),
                "quality_rating": round(random.uniform(3.0, 5.0), 2),
                "on_time_delivery_pct": round(random.uniform(85, 99.5), 1),
                "materials_supplied": materials_supplied,
                "payment_terms_days": random.choice([30, 45, 60, 90]),
                "certified_iso": random.choice([True, True, True, False]),
            }
        })
    return nodes


def generate_warehouses(count: int) -> List[Dict]:
    nodes = []
    wh_types = ["RAW_MATERIAL", "WIP", "FINISHED_GOODS", "DISTRIBUTION", "RETURNS"]
    for i in range(count):
        nodes.append({
            "NODE_ID": f"WH{i+1:04d}",
            "NODE_TYPE": "WAREHOUSE",
            "NAME": WAREHOUSE_NAMES[i % len(WAREHOUSE_NAMES)],
            "PROPS": {
                "warehouse_type": wh_types[i % len(wh_types)],
                "capacity_sqm": random.randint(500, 10000),
                "current_utilization_pct": round(random.uniform(40, 95), 1),
                "temperature_controlled": random.choice([True, False]),
                "location": random.choice(["Plant Floor", "Adjacent Yard", "Offsite 5km", "Offsite 20km"]),
            }
        })
    return nodes


def generate_customers(count: int) -> List[Dict]:
    nodes = []
    for i in range(count):
        region = random.choice(REGIONS)
        country = random.choice(COUNTRIES[region])
        products_ordered = random.sample([p["id"] for p in PRODUCTS], random.randint(1, 3))
        nodes.append({
            "NODE_ID": f"CUST{i+1:04d}",
            "NODE_TYPE": "CUSTOMER",
            "NAME": CUSTOMER_NAMES[i % len(CUSTOMER_NAMES)] + (f" - {country}" if i >= len(CUSTOMER_NAMES) else ""),
            "PROPS": {
                "region": region,
                "country": country,
                "industry": random.choice(["Automotive", "Construction", "HVAC", "Electronics", "Aerospace", "Defense"]),
                "customer_tier": random.choice(["Platinum", "Gold", "Silver", "Bronze"]),
                "annual_volume_units": random.randint(100, 50000),
                "products_ordered": products_ordered,
                "payment_terms_days": random.choice([30, 45, 60]),
                "credit_limit_usd": random.randint(50000, 5000000),
            }
        })
    return nodes


def generate_telemetry(machines: List[Dict], count_per_machine: int) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for machine in machines:
        for i in range(count_per_machine):
            ts = random_timestamp(start, end)
            is_alarm = random.random() < 0.08
            nodes.append({
                "NODE_ID": f"TEL_{machine['id']}_{i+1:05d}",
                "NODE_TYPE": "TELEMETRY_EVENT",
                "NAME": f"{machine['name']} - {'ALARM' if is_alarm else 'NORMAL'} - {ts[:10]}",
                "PROPS": {
                    "timestamp": ts,
                    "machine_id": machine["id"],
                    "oee_pct": round(random.uniform(60 if is_alarm else 75, 98), 1),
                    "cycle_count": random.randint(50, 500),
                    "temperature_c": round(random.uniform(25, 85 if not is_alarm else 120), 1),
                    "vibration_mm_s": round(random.uniform(0.5, 4.0 if not is_alarm else 12.0), 2),
                    "status": "ALARM" if is_alarm else random.choice(["RUNNING", "IDLE", "SETUP"]),
                    "error_code": random.choice(ERROR_CODES) if is_alarm else None,
                    "spindle_load_pct": round(random.uniform(20, 95), 1),
                }
            })
    return nodes


def generate_maintenance(machines: List[Dict], count_per_machine: int) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for machine in machines:
        for i in range(count_per_machine):
            mtype = random.choice(MAINTENANCE_TYPES)
            duration_hrs = round(random.uniform(0.5, 24 if mtype == "Emergency" else 8), 1)
            nodes.append({
                "NODE_ID": f"MAINT_{machine['id']}_{i+1:04d}",
                "NODE_TYPE": "MAINTENANCE_RECORD",
                "NAME": f"{machine['name']} - {mtype} - {random_date(start, end)}",
                "PROPS": {
                    "maintenance_type": mtype,
                    "machine_id": machine["id"],
                    "scheduled_date": random_date(start, end),
                    "completed_date": random_date(start, end),
                    "duration_hours": duration_hrs,
                    "cost_usd": round(random.uniform(200, 15000), 2),
                    "technician": f"Tech-{random.randint(1,20):03d}",
                    "parts_replaced": random.randint(0, 5),
                    "downtime_hours": duration_hrs + round(random.uniform(0, 4), 1),
                    "root_cause": random.choice(["Wear", "Electrical", "Hydraulic", "Software", "Operator Error", "Age", None]),
                }
            })
    return nodes


def generate_quality_inspections(machines: List[Dict], count_per_machine: int) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for machine in machines:
        for i in range(count_per_machine):
            passed = random.random() > 0.12
            nodes.append({
                "NODE_ID": f"QI_{machine['id']}_{i+1:04d}",
                "NODE_TYPE": "QUALITY_INSPECTION",
                "NAME": f"{machine['name']} - QC - {'PASS' if passed else 'FAIL'}",
                "PROPS": {
                    "inspection_date": random_date(start, end),
                    "machine_id": machine["id"],
                    "result": "PASS" if passed else "FAIL",
                    "defect_type": None if passed else random.choice(DEFECT_TYPES),
                    "measurement_mm": round(random.uniform(-0.5, 0.5), 3),
                    "tolerance_mm": 0.1,
                    "batch_id": f"B{random.randint(1000,9999)}",
                    "inspector": f"QC-{random.randint(1,10):03d}",
                    "material_id": random.choice([m["id"] for m in MATERIALS]),
                    "scrap_qty": 0 if passed else random.randint(1, 20),
                }
            })
    return nodes


def generate_energy_readings(machines: List[Dict], count_per_machine: int) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for machine in machines:
        for i in range(count_per_machine):
            ts = random_timestamp(start, end)
            base_kwh = machine["power_kw"] * random.uniform(0.3, 1.0)
            nodes.append({
                "NODE_ID": f"NRG_{machine['id']}_{i+1:05d}",
                "NODE_TYPE": "ENERGY_READING",
                "NAME": f"{machine['name']} - Energy - {ts[:10]}",
                "PROPS": {
                    "timestamp": ts,
                    "machine_id": machine["id"],
                    "kwh_consumed": round(base_kwh, 2),
                    "peak_kw": round(machine["power_kw"] * random.uniform(0.8, 1.2), 1),
                    "power_factor": round(random.uniform(0.85, 0.99), 3),
                    "compressed_air_m3": round(random.uniform(0, 50), 1),
                    "water_liters": round(random.uniform(0, 200), 1),
                    "cost_usd": round(base_kwh * 0.12, 2),
                    "shift": random.choice(["Day", "Evening", "Night"]),
                }
            })
    return nodes


def generate_purchase_orders(count: int, suppliers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        supplier = random.choice(suppliers)
        mat = random.choice(MATERIALS)
        qty_tons = round(random.uniform(5, 200), 1)
        price_per_ton = round(random.uniform(800, 4500), 2)
        nodes.append({
            "NODE_ID": f"PO{i+1:05d}",
            "NODE_TYPE": "PURCHASE_ORDER",
            "NAME": f"PO-{2024 + i // (count//2)}-{i+1:05d}",
            "PROPS": {
                "order_date": random_date(start, end),
                "delivery_date": random_date(start, end),
                "supplier_id": supplier["NODE_ID"],
                "material_id": mat["id"],
                "quantity_tons": qty_tons,
                "unit_price_per_ton": price_per_ton,
                "total_value_usd": round(qty_tons * price_per_ton, 2),
                "status": random.choice(["Open", "In Transit", "Received", "Closed", "Closed"]),
                "quality_grade_required": mat["grade"],
                "incoterm": random.choice(["FOB", "CIF", "DDP", "EXW"]),
            }
        })
    return nodes


def generate_inventory_lots(count: int, warehouses: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 6, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        mat = random.choice(MATERIALS)
        wh = random.choice(warehouses)
        qty = round(random.uniform(0.5, 50), 1)
        nodes.append({
            "NODE_ID": f"LOT{i+1:05d}",
            "NODE_TYPE": "INVENTORY_LOT",
            "NAME": f"Lot-{mat['name'][:3].upper()}-{i+1:05d}",
            "PROPS": {
                "material_id": mat["id"],
                "warehouse_id": wh["NODE_ID"],
                "quantity_tons": qty,
                "received_date": random_date(start, end),
                "expiry_date": None,
                "thickness_mm": round(random.uniform(0.5, 12.0), 1),
                "width_mm": random.choice([600, 800, 1000, 1200, 1500]),
                "heat_number": f"H{random.randint(100000, 999999)}",
                "status": random.choice(["Available", "Reserved", "In-Use", "Quarantine"]),
                "cost_per_ton": round(random.uniform(800, 4500), 2),
            }
        })
    return nodes


def generate_inbound_shipments(count: int, suppliers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        supplier = random.choice(suppliers)
        nodes.append({
            "NODE_ID": f"INSHP{i+1:05d}",
            "NODE_TYPE": "INBOUND_SHIPMENT",
            "NAME": f"Inbound-{i+1:05d}",
            "PROPS": {
                "ship_date": random_date(start, end),
                "received_date": random_date(start, end),
                "supplier_id": supplier["NODE_ID"],
                "carrier": random.choice(CARRIERS),
                "weight_tons": round(random.uniform(5, 100), 1),
                "freight_cost_usd": round(random.uniform(500, 8000), 2),
                "status": random.choice(["In Transit", "Received", "Inspecting", "Accepted", "Rejected"]),
                "damage_flag": random.random() < 0.03,
                "on_time": random.random() > 0.1,
            }
        })
    return nodes


def generate_sales_orders(count: int, customers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 1, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        customer = random.choice(customers)
        product = random.choice(PRODUCTS)
        qty = random.randint(10, 5000)
        unit_price = round(random.uniform(15, 500), 2)
        nodes.append({
            "NODE_ID": f"SO{i+1:05d}",
            "NODE_TYPE": "SALES_ORDER",
            "NAME": f"SO-{2024 + i // (count//2)}-{i+1:05d}",
            "PROPS": {
                "order_date": random_date(start, end),
                "requested_date": random_date(start, end),
                "customer_id": customer["NODE_ID"],
                "product_id": product["id"],
                "quantity": qty,
                "unit_price_usd": unit_price,
                "total_value_usd": round(qty * unit_price, 2),
                "status": random.choice(["Open", "In Production", "Shipped", "Delivered", "Closed"]),
                "priority": random.choice(["Standard", "Rush", "Critical"]),
                "promise_date": random_date(start, end),
            }
        })
    return nodes


def generate_outbound_shipments(count: int, customers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 3, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        customer = random.choice(customers)
        nodes.append({
            "NODE_ID": f"OUTSHP{i+1:05d}",
            "NODE_TYPE": "OUTBOUND_SHIPMENT",
            "NAME": f"Outbound-{i+1:05d}",
            "PROPS": {
                "ship_date": random_date(start, end),
                "delivery_date": random_date(start, end),
                "customer_id": customer["NODE_ID"],
                "carrier": random.choice(CARRIERS),
                "weight_kg": round(random.uniform(50, 5000), 1),
                "freight_cost_usd": round(random.uniform(200, 5000), 2),
                "status": random.choice(["Packed", "Shipped", "In Transit", "Delivered"]),
                "on_time": random.random() > 0.08,
                "damage_flag": random.random() < 0.02,
            }
        })
    return nodes


def generate_return_claims(count: int, customers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 3, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        customer = random.choice(customers)
        product = random.choice(PRODUCTS)
        nodes.append({
            "NODE_ID": f"RET{i+1:04d}",
            "NODE_TYPE": "RETURN_CLAIM",
            "NAME": f"Return-{i+1:04d}",
            "PROPS": {
                "claim_date": random_date(start, end),
                "customer_id": customer["NODE_ID"],
                "product_id": product["id"],
                "reason": random.choice(["Defective", "Wrong Item", "Damaged in Transit", "Quality Issue", "Customer Change"]),
                "quantity": random.randint(1, 100),
                "claim_value_usd": round(random.uniform(100, 25000), 2),
                "status": random.choice(["Open", "Investigating", "Approved", "Rejected", "Credited"]),
                "root_cause_machine_id": random.choice([m["id"] for m in MACHINES]) if random.random() > 0.4 else None,
            }
        })
    return nodes


def generate_invoices(count: int, customers: List[Dict]) -> List[Dict]:
    nodes = []
    start = date(2024, 2, 1)
    end = date(2025, 12, 31)
    for i in range(count):
        customer = random.choice(customers)
        product = random.choice(PRODUCTS)
        amount = round(random.uniform(1000, 500000), 2)
        nodes.append({
            "NODE_ID": f"INV{i+1:05d}",
            "NODE_TYPE": "INVOICE",
            "NAME": f"INV-{2024 + i // (count//2)}-{i+1:05d}",
            "PROPS": {
                "invoice_date": random_date(start, end),
                "due_date": random_date(start, end),
                "customer_id": customer["NODE_ID"],
                "product_id": product["id"],
                "amount_usd": amount,
                "tax_usd": round(amount * 0.08, 2),
                "total_usd": round(amount * 1.08, 2),
                "status": random.choice(["Issued", "Sent", "Paid", "Overdue", "Partial"]),
                "payment_date": random_date(start, end) if random.random() > 0.2 else None,
                "currency": random.choice(["USD", "EUR", "GBP", "JPY"]),
            }
        })
    return nodes


# ==============================================================
# EDGE GENERATORS
# ==============================================================
def generate_edges(all_nodes: Dict[str, List[Dict]]) -> List[Dict]:
    edges = []
    edge_counter = 0

    def add_edge(src, dst, etype, props=None):
        nonlocal edge_counter
        edge_counter += 1
        edges.append({
            "EDGE_ID": f"E{edge_counter:06d}",
            "SRC_ID": src,
            "DST_ID": dst,
            "EDGE_TYPE": etype,
            "WEIGHT": 1.0,
            "PROPS": props or {},
            "EFFECTIVE_START": None,
            "EFFECTIVE_END": None,
        })

    # Machine → Telemetry
    for node in all_nodes.get("TELEMETRY_EVENT", []):
        add_edge(node["PROPS"]["machine_id"], node["NODE_ID"], "GENERATES_TELEMETRY",
                 {"timestamp": node["PROPS"]["timestamp"]})

    # Machine → Maintenance
    for node in all_nodes.get("MAINTENANCE_RECORD", []):
        add_edge(node["PROPS"]["machine_id"], node["NODE_ID"], "HAS_MAINTENANCE",
                 {"maintenance_type": node["PROPS"]["maintenance_type"]})

    # Machine → Quality Inspection
    for node in all_nodes.get("QUALITY_INSPECTION", []):
        add_edge(node["PROPS"]["machine_id"], node["NODE_ID"], "PRODUCES_QUALITY_EVENT",
                 {"result": node["PROPS"]["result"]})

    # Machine → Energy
    for node in all_nodes.get("ENERGY_READING", []):
        add_edge(node["PROPS"]["machine_id"], node["NODE_ID"], "CONSUMES_ENERGY",
                 {"kwh": node["PROPS"]["kwh_consumed"]})

    # Supplier → Material (SUPPLIES_MATERIAL)
    for node in all_nodes.get("SUPPLIER", []):
        for mat_id in node["PROPS"].get("materials_supplied", []):
            add_edge(node["NODE_ID"], mat_id, "SUPPLIES_MATERIAL",
                     {"lead_time_days": node["PROPS"]["lead_time_days"]})

    # PO → Supplier (ORDERED_FROM)
    for node in all_nodes.get("PURCHASE_ORDER", []):
        add_edge(node["NODE_ID"], node["PROPS"]["supplier_id"], "ORDERED_FROM",
                 {"total_value_usd": node["PROPS"]["total_value_usd"]})
        add_edge(node["NODE_ID"], node["PROPS"]["material_id"], "ORDERS_MATERIAL",
                 {"quantity_tons": node["PROPS"]["quantity_tons"]})

    # Inventory → Warehouse (STORED_IN)
    for node in all_nodes.get("INVENTORY_LOT", []):
        add_edge(node["NODE_ID"], node["PROPS"]["warehouse_id"], "STORED_IN",
                 {"quantity_tons": node["PROPS"]["quantity_tons"]})
        add_edge(node["NODE_ID"], node["PROPS"]["material_id"], "LOT_OF_MATERIAL",
                 {"heat_number": node["PROPS"]["heat_number"]})

    # Inbound Shipment → Supplier
    for node in all_nodes.get("INBOUND_SHIPMENT", []):
        add_edge(node["NODE_ID"], node["PROPS"]["supplier_id"], "SHIPPED_BY_SUPPLIER",
                 {"carrier": node["PROPS"]["carrier"]})

    # Customer → Sales Order (PLACES_ORDER)
    for node in all_nodes.get("SALES_ORDER", []):
        add_edge(node["PROPS"]["customer_id"], node["NODE_ID"], "PLACES_ORDER",
                 {"total_value_usd": node["PROPS"]["total_value_usd"]})
        add_edge(node["NODE_ID"], node["PROPS"]["product_id"], "ORDERS_PRODUCT",
                 {"quantity": node["PROPS"]["quantity"]})

    # Outbound Shipment → Customer
    for node in all_nodes.get("OUTBOUND_SHIPMENT", []):
        add_edge(node["NODE_ID"], node["PROPS"]["customer_id"], "SHIPS_TO_CUSTOMER",
                 {"carrier": node["PROPS"]["carrier"]})

    # Return Claim → Customer, Product
    for node in all_nodes.get("RETURN_CLAIM", []):
        add_edge(node["PROPS"]["customer_id"], node["NODE_ID"], "FILES_RETURN",
                 {"reason": node["PROPS"]["reason"]})
        add_edge(node["NODE_ID"], node["PROPS"]["product_id"], "RETURNS_PRODUCT",
                 {"quantity": node["PROPS"]["quantity"]})
        if node["PROPS"].get("root_cause_machine_id"):
            add_edge(node["NODE_ID"], node["PROPS"]["root_cause_machine_id"], "ROOT_CAUSE_MACHINE",
                     {"reason": node["PROPS"]["reason"]})

    # Invoice → Customer, Product
    for node in all_nodes.get("INVOICE", []):
        add_edge(node["NODE_ID"], node["PROPS"]["customer_id"], "INVOICED_TO",
                 {"amount_usd": node["PROPS"]["amount_usd"]})
        add_edge(node["NODE_ID"], node["PROPS"]["product_id"], "INVOICED_FOR_PRODUCT",
                 {"amount_usd": node["PROPS"]["amount_usd"]})

    return edges


# ==============================================================
# MAIN GENERATOR
# ==============================================================
def generate_data(config: Dict) -> Dict[str, Any]:
    print(f"Generating data with config: {config}")

    all_nodes = {}

    # Upstream
    suppliers = generate_suppliers(config["suppliers"])
    all_nodes["SUPPLIER"] = suppliers
    print(f"  Suppliers: {len(suppliers)}")

    warehouses = generate_warehouses(config["warehouses"])
    all_nodes["WAREHOUSE"] = warehouses
    print(f"  Warehouses: {len(warehouses)}")

    purchase_orders = generate_purchase_orders(config["purchase_orders"], suppliers)
    all_nodes["PURCHASE_ORDER"] = purchase_orders
    print(f"  Purchase Orders: {len(purchase_orders)}")

    inventory_lots = generate_inventory_lots(config["inventory_lots"], warehouses)
    all_nodes["INVENTORY_LOT"] = inventory_lots
    print(f"  Inventory Lots: {len(inventory_lots)}")

    inbound_shipments = generate_inbound_shipments(config["inbound_shipments"], suppliers)
    all_nodes["INBOUND_SHIPMENT"] = inbound_shipments
    print(f"  Inbound Shipments: {len(inbound_shipments)}")

    # Downstream
    customers = generate_customers(config["customers"])
    all_nodes["CUSTOMER"] = customers
    print(f"  Customers: {len(customers)}")

    sales_orders = generate_sales_orders(config["sales_orders"], customers)
    all_nodes["SALES_ORDER"] = sales_orders
    print(f"  Sales Orders: {len(sales_orders)}")

    outbound_shipments = generate_outbound_shipments(config["outbound_shipments"], customers)
    all_nodes["OUTBOUND_SHIPMENT"] = outbound_shipments
    print(f"  Outbound Shipments: {len(outbound_shipments)}")

    return_claims = generate_return_claims(config["return_claims"], customers)
    all_nodes["RETURN_CLAIM"] = return_claims
    print(f"  Return Claims: {len(return_claims)}")

    invoices = generate_invoices(config["invoices"], customers)
    all_nodes["INVOICE"] = invoices
    print(f"  Invoices: {len(invoices)}")

    # Machine Data
    telemetry = generate_telemetry(MACHINES, config["telemetry_events_per_machine"])
    all_nodes["TELEMETRY_EVENT"] = telemetry
    print(f"  Telemetry Events: {len(telemetry)}")

    maintenance = generate_maintenance(MACHINES, config["maintenance_records_per_machine"])
    all_nodes["MAINTENANCE_RECORD"] = maintenance
    print(f"  Maintenance Records: {len(maintenance)}")

    quality = generate_quality_inspections(MACHINES, config["quality_inspections_per_machine"])
    all_nodes["QUALITY_INSPECTION"] = quality
    print(f"  Quality Inspections: {len(quality)}")

    energy = generate_energy_readings(MACHINES, config["energy_readings_per_machine"])
    all_nodes["ENERGY_READING"] = energy
    print(f"  Energy Readings: {len(energy)}")

    # Generate edges
    print("\nGenerating edges...")
    edges = generate_edges(all_nodes)
    print(f"  Total edges: {len(edges)}")

    # Flatten nodes
    flat_nodes = []
    for node_list in all_nodes.values():
        flat_nodes.extend(node_list)

    total_nodes = len(flat_nodes)
    print(f"\n{'='*50}")
    print(f"TOTAL NODES: {total_nodes}")
    print(f"TOTAL EDGES: {len(edges)}")
    print(f"{'='*50}")

    return {"nodes": flat_nodes, "edges": edges}


def save_data(data: Dict, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)

    nodes_path = os.path.join(output_dir, "kg_nodes.json")
    edges_path = os.path.join(output_dir, "kg_edges.json")

    with open(nodes_path, "w") as f:
        json.dump(data["nodes"], f, indent=2, default=str)
    print(f"Saved {len(data['nodes'])} nodes to {nodes_path}")

    with open(edges_path, "w") as f:
        json.dump(data["edges"], f, indent=2, default=str)
    print(f"Saved {len(data['edges'])} edges to {edges_path}")

    # Also save as SQL-ready format (for COPY INTO)
    sql_path = os.path.join(output_dir, "load_data.sql")
    with open(sql_path, "w") as f:
        f.write("-- Generated SQL to load data into ONTOLOGY_DB.MANUFACTURING_KG\n")
        f.write("-- Run after uploading kg_nodes.json and kg_edges.json to a stage\n\n")
        f.write("USE DATABASE ONTOLOGY_DB;\nUSE SCHEMA MANUFACTURING_KG;\n\n")
        f.write("CREATE OR REPLACE STAGE GENERATED_DATA FILE_FORMAT = (TYPE = 'JSON');\n\n")
        f.write("-- Upload files:\n")
        f.write(f"-- PUT file://{os.path.abspath(nodes_path)} @GENERATED_DATA;\n")
        f.write(f"-- PUT file://{os.path.abspath(edges_path)} @GENERATED_DATA;\n\n")
        f.write("-- Load nodes:\n")
        f.write("COPY INTO KG_NODE (NODE_ID, NODE_TYPE, NAME, PROPS)\n")
        f.write("FROM (\n")
        f.write("    SELECT $1:NODE_ID::STRING, $1:NODE_TYPE::STRING, $1:NAME::STRING, $1:PROPS::VARIANT\n")
        f.write("    FROM @GENERATED_DATA/kg_nodes.json\n")
        f.write(");\n\n")
        f.write("-- Load edges:\n")
        f.write("COPY INTO KG_EDGE (EDGE_ID, SRC_ID, DST_ID, EDGE_TYPE, WEIGHT, PROPS, EFFECTIVE_START, EFFECTIVE_END)\n")
        f.write("FROM (\n")
        f.write("    SELECT $1:EDGE_ID::STRING, $1:SRC_ID::STRING, $1:DST_ID::STRING, $1:EDGE_TYPE::STRING,\n")
        f.write("           $1:WEIGHT::FLOAT, $1:PROPS::VARIANT,\n")
        f.write("           TRY_TO_DATE($1:EFFECTIVE_START::STRING),\n")
        f.write("           TRY_TO_DATE($1:EFFECTIVE_END::STRING)\n")
        f.write("    FROM @GENERATED_DATA/kg_edges.json\n")
        f.write(");\n\n")
        f.write("-- Verify:\n")
        f.write("SELECT NODE_TYPE, COUNT(*) FROM KG_NODE GROUP BY NODE_TYPE ORDER BY NODE_TYPE;\n")
        f.write("SELECT EDGE_TYPE, COUNT(*) FROM KG_EDGE GROUP BY EDGE_TYPE ORDER BY EDGE_TYPE;\n")
    print(f"Saved load SQL to {sql_path}")


def main():
    parser = argparse.ArgumentParser(description="Manufacturing KG Data Generator")
    parser.add_argument("--scale", choices=["medium", "large", "xlarge"], default="medium",
                        help="Scale preset (default: medium)")
    parser.add_argument("--output", default="./generated_data",
                        help="Output directory (default: ./generated_data)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    # Custom overrides
    parser.add_argument("--suppliers", type=int, help="Override supplier count")
    parser.add_argument("--customers", type=int, help="Override customer count")
    parser.add_argument("--orders", type=int, help="Override sales order count")

    args = parser.parse_args()
    random.seed(args.seed)

    config = SCALE_PRESETS[args.scale].copy()

    # Apply overrides
    if args.suppliers:
        config["suppliers"] = args.suppliers
    if args.customers:
        config["customers"] = args.customers
    if args.orders:
        config["sales_orders"] = args.orders

    data = generate_data(config)
    save_data(data, args.output)
    print("\nDone! Next steps:")
    print(f"  1. Review generated data in {args.output}/")
    print(f"  2. Upload to Snowflake: PUT file://{os.path.abspath(args.output)}/kg_nodes.json @GENERATED_DATA")
    print(f"  3. Run: {args.output}/load_data.sql")


if __name__ == "__main__":
    main()
