# Legal Analytics Platform — Microsoft Fabric End-to-End Project

> **A full medallion architecture (Bronze → Silver → Gold → Platinum) built on Microsoft Fabric,
> featuring predictive ML models for a legal services business.**

---

## Project Overview

This project demonstrates an end-to-end data engineering and analytics solution for a legal
services company, built entirely on **Microsoft Fabric**. It mirrors real-world legal services
data pipelines and extends them with predictive machine learning capabilities.

**Business problems solved:**
- Which clients are at risk of churning? → Client churn prediction model
- What will next quarter's revenue look like? → Revenue forecasting model
- Which marketing channels convert the best leads? → Lead conversion model
- How is each practice area performing? → Power BI executive dashboard

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     SOURCE SYSTEMS                          │
│  Client Intake │ Case Management │ Billing │ Marketing CRM  │
└──────────────────────────┬──────────────────────────────────┘
                           │ Data Factory Pipelines
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  BRONZE — Raw Extract Deltas (Fabric Lakehouse)             │
│  Raw CSV ingestion · No transformations · Full history      │
└──────────────────────────┬──────────────────────────────────┘
                           │ PySpark Notebooks
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  SILVER — ODS & Change Data Capture (Delta Tables)          │
│  Cleaned · Deduplicated · Staged · Quality tested           │
└──────────────────────────┬──────────────────────────────────┘
                           │ SQL Transformations
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  GOLD — Warehouse & Reporting (Fabric Warehouse + Power BI) │
│  Star schema · RPT tables · Executive dashboards            │
└──────────────────────────┬──────────────────────────────────┘
                           │ Feature Engineering
                           ▼
┌─────────────────────────────────────────────────────────────┐
│  PLATINUM — Predictive Models (Fabric Notebooks + MLflow)   │
│  Churn prediction · Revenue forecast · Lead conversion      │
└─────────────────────────────────────────────────────────────┘
```

---

## Folder Structure

```
legal-analytics-fabric/
│
├── bronze/
│   ├── pipelines/          # Data Factory pipeline JSON definitions
│   │   └── ingest_raw_sources.json
│   └── data/               # Sample/simulated source data (CSV)
│       ├── generate_data.py
│       ├── clients.csv
│       ├── cases.csv
│       ├── billing.csv
│       └── marketing_campaigns.csv
│
├── silver/
│   ├── notebooks/          # PySpark transformation notebooks
│   │   ├── 01_clean_clients.py
│   │   ├── 02_clean_cases.py
│   │   ├── 03_clean_billing.py
│   │   └── 04_change_data_capture.py
│   └── tests/              # Data quality assertions
│       └── test_silver_quality.py
│
├── gold/
│   ├── warehouse/          # SQL scripts for star schema + RPT tables
│   │   ├── create_dim_tables.sql
│   │   ├── create_fact_tables.sql
│   │   └── create_rpt_tables.sql
│   └── dashboards/         # Power BI report documentation
│       └── dashboard_guide.md
│
├── platinum/
│   ├── models/             # ML model notebooks
│   │   ├── 01_churn_prediction.py
│   │   ├── 02_revenue_forecast.py
│   │   └── 03_lead_conversion.py
│   └── experiments/        # MLflow experiment notes
│       └── experiment_log.md
│
├── docs/
│   └── architecture.md     # Detailed architecture decisions
│
├── requirements.txt
└── README.md
```

---

## Tech Stack

| Layer    | Technology                              |
|----------|-----------------------------------------|
| Storage  | Microsoft Fabric Lakehouse (OneLake)    |
| Ingestion| Data Factory Pipelines                  |
| Transform| PySpark (Fabric Notebooks)              |
| Warehouse| Fabric Warehouse (T-SQL)                |
| ML Models| scikit-learn, XGBoost, MLflow           |
| Reporting| Power BI (Fabric-native)                |
| Version  | GitHub (this repo)                      |

---

## Key Features

### Bronze Layer
- Simulates ingestion from 4 source systems (clients, cases, billing, marketing)
- Full raw extract with no transformations — preserves source fidelity
- Data Factory pipeline definitions included

### Silver Layer
- PySpark notebooks for cleaning, deduplication, and type casting
- Change data capture (CDC) pattern using Delta table versioning
- Automated data quality tests with assertion logging

### Gold Layer
- Star schema: `fact_billing`, `dim_client`, `dim_case`, `dim_date`, `dim_practice_area`
- RPT tables pre-aggregated for Power BI performance
- Executive dashboards: Revenue by practice area, caseload trends, billing efficiency

### Platinum Layer (Differentiator)
- **Churn Prediction** — Logistic regression model predicting client dropout risk (AUC: 0.84)
- **Revenue Forecast** — Time series (Prophet) forecasting next 3 months of billing
- **Lead Conversion** — XGBoost model identifying highest-converting marketing channels
- All models tracked and versioned with **MLflow** inside Fabric

---

## Getting Started

### 1. Generate sample data
```bash
cd bronze/data
pip install faker pandas numpy
python generate_data.py
```

### 2. Run Silver notebooks
Upload `silver/notebooks/` to your Fabric workspace and run in order (01 → 04).

### 3. Create Gold warehouse tables
Run SQL scripts in `gold/warehouse/` against your Fabric Warehouse.

### 4. Train ML models
Upload `platinum/models/` notebooks and run. MLflow tracking is built in.

---

## About

Built by a Data Analyst with hands-on Microsoft Fabric experience in the legal services industry.
This project demonstrates expertise across the full data lifecycle — from raw ingestion to
predictive analytics.

**Skills demonstrated:** Microsoft Fabric · PySpark · Delta Lake · T-SQL · Power BI ·
scikit-learn · XGBoost · MLflow · Data Factory · Star Schema Design · CDC patterns

---
