-- =====================================================
-- DEPLOY SEMANTIC MODELS AND CORTEX AGENT
-- Run AFTER data is loaded
-- =====================================================

USE ROLE ACCOUNTADMIN;
USE DATABASE ONTOLOGY_DB;
USE SCHEMA MANUFACTURING_KG;

-- =====================================================
-- Upload semantic models (run in SnowSQL or Snowsight):
-- PUT file:///path/to/semantic_models/manufacturing_semantic_model.yml @SEMANTIC_MODELS AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- PUT file:///path/to/semantic_models/manufacturing_analytics_model.yml @SEMANTIC_MODELS AUTO_COMPRESS=FALSE OVERWRITE=TRUE;
-- =====================================================

-- Verify uploads
LIST @SEMANTIC_MODELS;

-- =====================================================
-- CREATE CORTEX AGENT
-- Requires SNOWFLAKE_INTELLIGENCE database to exist.
-- If it doesn't exist, create the agent in ONTOLOGY_DB.MANUFACTURING_KG instead.
-- =====================================================

-- Option A: Deploy to Snowflake Intelligence (visible in SI UI)
CREATE OR REPLACE AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.MANUFACTURING_PROCESS_AGENT FROM SPECIFICATION '{"models":{"orchestration":"auto"},"instructions":{"response":"Provide clear, actionable answers about manufacturing operations. Use tables for comparisons. Always specify units (mm, sec, kg, kW, %). When discussing trends, include time periods.","orchestration":"You are a manufacturing operations analyst for a sheet metal processing facility with 7 machines (Shearing, Punching, Laser Cutting, Bending, Welding, Painting, Assembly), 4 materials (Mild Steel, Stainless Steel, Aluminum, Galvanized Steel), and 4 product categories (Automotive, Construction, HVAC, Electronics).\n\nYou have 2 tools:\n\n1. **query_process_knowledge** - Use for questions about HOW things work: process routes, machine sequences, material compatibility, which machines are needed for a product, what materials a machine can handle. This queries the Knowledge Graph.\n\n2. **query_manufacturing_data** - Use for questions about WHAT HAPPENED: OEE metrics, production yields, order volumes, supplier delivery performance, quality defect rates, energy consumption, scrap analysis. This queries transactional fact/dimension tables.\n\nRouting rules:\n- Process/capability questions → query_process_knowledge\n- Performance/metrics/trends questions → query_manufacturing_data\n- Questions combining both (e.g., why is scrap high on a route) → use both tools"},"tools":[{"tool_spec":{"type":"cortex_analyst_text_to_sql","name":"query_process_knowledge","description":"Query the manufacturing knowledge graph for process mapping. Use for: which machines are needed for a product, what process routes exist, machine-material compatibility, step sequences, route comparisons by yield/complexity. Does NOT have transactional data."}},{"tool_spec":{"type":"cortex_analyst_text_to_sql","name":"query_manufacturing_data","description":"Query manufacturing transactional data (star schema). Use for: OEE by machine, scrap rates, production yields, customer order values, supplier on-time delivery, quality defect analysis, energy consumption trends, downtime analysis."}}],"tool_resources":{"query_process_knowledge":{"semantic_model_file":"@ONTOLOGY_DB.MANUFACTURING_KG.SEMANTIC_MODELS/manufacturing_semantic_model.yml","execution_environment":{"type":"warehouse","warehouse":"COMPUTE_WH","query_timeout":299}},"query_manufacturing_data":{"semantic_model_file":"@ONTOLOGY_DB.MANUFACTURING_KG.SEMANTIC_MODELS/manufacturing_analytics_model.yml","execution_environment":{"type":"warehouse","warehouse":"COMPUTE_WH","query_timeout":299}}}}';

-- Option B: Deploy to ONTOLOGY_DB (if no access to SNOWFLAKE_INTELLIGENCE)
-- CREATE OR REPLACE AGENT ONTOLOGY_DB.MANUFACTURING_KG.MANUFACTURING_PROCESS_AGENT FROM SPECIFICATION '<same JSON as above>';

-- =====================================================
-- VERIFY AGENT
-- =====================================================
DESCRIBE AGENT SNOWFLAKE_INTELLIGENCE.AGENTS.MANUFACTURING_PROCESS_AGENT;
