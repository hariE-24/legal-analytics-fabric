-- ============================================================
-- Gold Layer: Dimension Tables (Star Schema)
-- Run in: Microsoft Fabric Warehouse (T-SQL)
-- ============================================================

-- ── DIM_CLIENT ───────────────────────────────────────────────
CREATE TABLE dim_client (
    client_key          INT IDENTITY(1,1) PRIMARY KEY,
    client_id           VARCHAR(20)     NOT NULL,
    company_name        NVARCHAR(200),
    industry            VARCHAR(100),
    company_size        VARCHAR(20),
    state               CHAR(2),
    referral_source     VARCHAR(100),
    client_tenure_band  VARCHAR(30),
    is_active           TINYINT,
    joined_date         DATE,
    churn_date          DATE,
    annual_revenue_est  DECIMAL(15,2),
    -- SCD Type 1: overwrite on change
    silver_load_ts      DATETIME2,
    dw_insert_ts        DATETIME2       DEFAULT GETDATE()
);

INSERT INTO dim_client (
    client_id, company_name, industry, company_size, state,
    referral_source, client_tenure_band, is_active,
    joined_date, churn_date, annual_revenue_est, silver_load_ts
)
SELECT
    client_id, company_name, industry, company_size, state,
    referral_source, client_tenure_band, is_active,
    joined_date, churn_date, annual_revenue_est, silver_load_ts
FROM silver_clients;


-- ── DIM_CASE ─────────────────────────────────────────────────
CREATE TABLE dim_case (
    case_key            INT IDENTITY(1,1) PRIMARY KEY,
    case_id             VARCHAR(20)     NOT NULL,
    client_id           VARCHAR(20),
    practice_area       VARCHAR(100),
    case_type           NVARCHAR(200),
    lead_attorney       NVARCHAR(100),
    status              VARCHAR(50),
    complexity          VARCHAR(20),
    priority            VARCHAR(20),
    jurisdiction        VARCHAR(100),
    opened_date         DATE,
    closed_date         DATE,
    estimated_hours     DECIMAL(10,1),
    is_closed           AS (CASE WHEN closed_date IS NOT NULL THEN 1 ELSE 0 END),
    dw_insert_ts        DATETIME2       DEFAULT GETDATE()
);

INSERT INTO dim_case (
    case_id, client_id, practice_area, case_type, lead_attorney,
    status, complexity, priority, jurisdiction,
    opened_date, closed_date, estimated_hours
)
SELECT
    case_id, client_id, practice_area, case_type, lead_attorney,
    status, complexity, priority, jurisdiction,
    opened_date, closed_date, estimated_hours
FROM silver_cases;


-- ── DIM_DATE ─────────────────────────────────────────────────
-- Standard date dimension: 2020-2030
CREATE TABLE dim_date (
    date_key        INT             PRIMARY KEY,  -- YYYYMMDD format
    full_date       DATE            NOT NULL,
    year            SMALLINT,
    quarter         TINYINT,
    month           TINYINT,
    month_name      VARCHAR(12),
    week_of_year    TINYINT,
    day_of_week     TINYINT,
    day_name        VARCHAR(12),
    is_weekend      TINYINT,
    is_holiday      TINYINT         DEFAULT 0,
    fiscal_year     SMALLINT,       -- adjust if company uses non-calendar FY
    fiscal_quarter  TINYINT
);

-- Populate dim_date using a number series (2020-2030)
WITH date_series AS (
    SELECT CAST(DATEADD(DAY, n, '2020-01-01') AS DATE) AS full_date
    FROM (SELECT TOP 3653 ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) - 1 AS n
          FROM sys.all_columns) nums
)
INSERT INTO dim_date
SELECT
    CAST(FORMAT(full_date, 'yyyyMMdd') AS INT)  AS date_key,
    full_date,
    YEAR(full_date)                              AS year,
    DATEPART(QUARTER, full_date)                 AS quarter,
    MONTH(full_date)                             AS month,
    DATENAME(MONTH, full_date)                   AS month_name,
    DATEPART(WEEK, full_date)                    AS week_of_year,
    DATEPART(WEEKDAY, full_date)                 AS day_of_week,
    DATENAME(WEEKDAY, full_date)                 AS day_name,
    CASE WHEN DATEPART(WEEKDAY, full_date) IN (1,7) THEN 1 ELSE 0 END AS is_weekend,
    0                                            AS is_holiday,
    YEAR(full_date)                              AS fiscal_year,
    DATEPART(QUARTER, full_date)                 AS fiscal_quarter
FROM date_series;


-- ── DIM_PRACTICE_AREA ────────────────────────────────────────
CREATE TABLE dim_practice_area (
    practice_area_key   INT IDENTITY(1,1) PRIMARY KEY,
    practice_area       VARCHAR(100)    NOT NULL,
    department          VARCHAR(100),
    billing_tier        VARCHAR(20),    -- Standard / Premium / Partner
    avg_hourly_rate     DECIMAL(10,2)
);

INSERT INTO dim_practice_area (practice_area, department, billing_tier, avg_hourly_rate)
VALUES
    ('Corporate Law',           'Business',     'Premium',   450.00),
    ('Litigation',              'Disputes',     'Premium',   400.00),
    ('Real Estate',             'Property',     'Standard',  350.00),
    ('Employment Law',          'Business',     'Standard',  325.00),
    ('Intellectual Property',   'Business',     'Partner',   500.00),
    ('Family Law',              'Personal',     'Standard',  300.00);


-- ── DIM_ATTORNEY ────────────────────────────────────────────
CREATE TABLE dim_attorney (
    attorney_key        INT IDENTITY(1,1) PRIMARY KEY,
    attorney_name       NVARCHAR(100)   NOT NULL,
    title               VARCHAR(50),    -- Associate / Senior Associate / Partner
    practice_area       VARCHAR(100),
    hourly_rate         DECIMAL(10,2),
    years_experience    TINYINT
);
