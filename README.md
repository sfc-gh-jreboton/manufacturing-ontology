# Manufacturing Knowledge Graph + Star Schema

## Overview

This package deploys a **dual-layer manufacturing analytics platform** on Snowflake:

| Layer | Purpose | What It Holds |
|-------|---------|---------------|
| **Knowledge Graph** | Process knowledge — what CAN happen | Machine capabilities, process routes, material compatibility, step sequences |
| **Star Schema** | Transactional data — what DID happen | 1M+ telemetry readings, 50K orders, 20K production runs, quality inspections |

A Cortex Agent orchestrates both layers, routing questions to the appropriate tool.

## Architecture

```
┌────────────────────────────────────────────────────────┐
│  Cortex Agent (Snowflake Intelligence)                  │
│  MANUFACTURING_PROCESS_AGENT                            │
├────────────────────────┬───────────────────────────────┤
│  query_process_knowledge│  query_manufacturing_data     │
│  (Knowledge Graph)      │  (Star Schema)                │
├────────────────────────┼───────────────────────────────┤
│  KG_NODE / KG_EDGE      │  FACT_MACHINE_TELEMETRY       │
│  V_MACHINE              │  FACT_PRODUCTION_RUN          │
│  V_MATERIAL             │  FACT_ORDER                   │
│  V_PROCESS_ROUTE        │  FACT_PURCHASE                │
│  V_ROUTE_USES_MACHINE   │  FACT_QUALITY                 │
│  V_MACHINE_COMPATIBLE   │  DIM_MACHINE/MATERIAL/PRODUCT │
│  ...                    │  DIM_CUSTOMER/SUPPLIER/DATE   │
└────────────────────────┴───────────────────────────────┘
```

## Prerequisites

- Snowflake account with **ACCOUNTADMIN** role
- A warehouse (default: `COMPUTE_WH`) — update SQL if yours differs
- Python 3.10+ (for data generators)
- Access to Cortex Agent / Snowflake Intelligence (for agent deployment)

## Quick Start (15 minutes)

### Step 1: Create Schema & Tables

```sql
-- Open sql/01_create_schema.sql in a Snowflake worksheet and run it
```

### Step 2: Generate Data

```bash
cd generators/

# Generate Knowledge Graph data (process routes, compatibility)
python3 manufacturing_kg_generator.py --scale medium --output ../generated_data

# Generate Star Schema data (telemetry, orders, production)
# Choose your scale:
python3 manufacturing_dw_generator.py --scale moderate --output ../generated_dw_data  # 112K rows
python3 manufacturing_dw_generator.py --scale large --output ../generated_dw_data     # 1.1M rows (recommended)
python3 manufacturing_dw_generator.py --scale xlarge --output ../generated_dw_data    # 11M rows
```

### Step 3: Upload Data to Snowflake

In a Snowflake worksheet or SnowSQL:

```sql
USE DATABASE ONTOLOGY_DB;
USE SCHEMA MANUFACTURING_KG;

-- KG data
PUT file:///path/to/generated_data/kg_nodes.json @GENERATED_DATA AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_data/kg_edges.json @GENERATED_DATA AUTO_COMPRESS=FALSE OVERWRITE=TRUE;

-- DW data (all JSON files)
PUT file:///path/to/generated_dw_data/dim_date.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_machine.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_material.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_product.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_customer.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_supplier.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/dim_shift.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/fact_machine_telemetry.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/fact_production_run.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/fact_order.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/fact_purchase.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/generated_dw_data/fact_quality.json @DW_LOAD_STAGE AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
```

### Step 4: Load Data

```sql
-- Open sql/02_load_data.sql in a Snowflake worksheet and run it
```

### Step 5: Deploy Semantic Models

```sql
PUT file:///path/to/semantic_models/manufacturing_semantic_model.yml @ONTOLOGY_DB.MANUFACTURING_KG.SEMANTIC_MODELS AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
PUT file:///path/to/semantic_models/manufacturing_analytics_model.yml @ONTOLOGY_DB.MANUFACTURING_KG.SEMANTIC_MODELS AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
```

### Step 6: Deploy Agent

```sql
-- Open sql/03_deploy_agent.sql in a Snowflake worksheet and run it
-- NOTE: Update warehouse name if yours is not COMPUTE_WH
```

### Step 7: Test

Open Snowflake Intelligence and ask:
- "What is the average OEE by machine?"
- "Which machines are needed to produce HVAC Ductwork?"
- "What are the top defect types by root cause?"

## Customization

### Change Warehouse Name

Search and replace `COMPUTE_WH` with your warehouse name in:
- `sql/03_deploy_agent.sql`

### Scale Data Up/Down

```bash
# Moderate: ~112K rows (quick demo)
python3 manufacturing_dw_generator.py --scale moderate

# Large: ~1.1M rows (enterprise demo)
python3 manufacturing_dw_generator.py --scale large

# XLarge: ~11M rows (performance testing)
python3 manufacturing_dw_generator.py --scale xlarge

# Custom:
python3 manufacturing_dw_generator.py --scale large --customers 500 --orders 100000
```

### Add Your Own Process Routes

Edit `manufacturing_kg_generator.py` and modify:
- `MACHINES` list — add/change machines
- `MATERIALS` list — add material types
- `PRODUCTS` list — add product categories
- Then re-run and reload

## File Structure

```
manufacturing_package/
├── README.md                          ← You are here
├── sql/
│   ├── 01_create_schema.sql           ← Run first: creates all tables/views
│   ├── 02_load_data.sql               ← Run second: loads generated data
│   └── 03_deploy_agent.sql            ← Run third: deploys semantic models + agent
├── semantic_models/
│   ├── manufacturing_semantic_model.yml       ← KG process knowledge model
│   └── manufacturing_analytics_model.yml      ← Star schema analytics model
└── generators/
    ├── manufacturing_kg_generator.py          ← Generates KG nodes/edges
    └── manufacturing_dw_generator.py          ← Generates fact/dim data
```

## Example Questions by Complexity

| Tier | Example | Tools Used |
|------|---------|-----------|
| Simple | "What's the average OEE by machine?" | DW only |
| Simple | "What materials can the Laser Cutter handle?" | KG only |
| Medium | "Which machines in HVAC routes have the highest scrap?" | KG + DW |
| Complex | "Our top customers order Electronics Enclosures — which route machines need maintenance focus?" | KG + DW |
| Expert | "If the Press Brake goes down, which products and customers are at risk?" | KG traversal + DW revenue impact |

## Data Model Details

### Knowledge Graph (51 nodes, 154 edges)

| Node Type | Count | Description |
|-----------|-------|-------------|
| MACHINE | 7 | Shearing, Punching, Laser, Bending, Welding, Painting, Assembly |
| MATERIAL | 4 | Mild Steel, Stainless Steel, Aluminum, Galvanized Steel |
| PRODUCT | 4 | Automotive, Construction, HVAC, Electronics |
| PROCESS_ROUTE | 10 | Material→Product combinations with step sequences |
| PROCESS_STEP | 26 | Individual operations within routes |

| Edge Type | Count | Description |
|-----------|-------|-------------|
| ROUTE_USES_MACHINE | 44 | Which machines a route uses (ordered) |
| COMPATIBLE_WITH | 27 | Machine-material compatibility |
| SUPPLIES_MATERIAL | 29 | Supplier-material relationships |
| STEP_PERFORMED_BY | 19 | Step-to-machine mapping |
| NEXT_STEP | 15 | Step sequencing |
| ROUTE_PROCESSES_MATERIAL | 10 | Route-material links |
| ROUTE_PRODUCES | 10 | Route-product links |

### Star Schema (1.1M+ rows at large scale)

| Fact Table | Rows (large) | Grain |
|-----------|------|-------|
| FACT_MACHINE_TELEMETRY | 1,000,000 | 1 row per 5-min reading per machine |
| FACT_ORDER | 50,000 | 1 row per order line item |
| FACT_QUALITY | 30,000 | 1 row per inspection |
| FACT_PRODUCTION_RUN | 20,000 | 1 row per production batch |
| FACT_PURCHASE | 12,000 | 1 row per PO |
