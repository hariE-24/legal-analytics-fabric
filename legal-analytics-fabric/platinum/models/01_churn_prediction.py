# Fabric Notebook — Platinum Layer: Client Churn Prediction
# ─────────────────────────────────────────────────────────────
# Business goal:  Identify clients at risk of churning so the
#                 business can proactively retain them.
#
# Model:          Logistic Regression (interpretable + fast)
# Target:         is_active = 0 (churned)
# MLflow:         Experiment tracked in Fabric ML Experiments
# ─────────────────────────────────────────────────────────────

# ── IMPORTS ──────────────────────────────────────────────────
import mlflow
import mlflow.sklearn
import pandas as pd
import numpy as np
from pyspark.sql import SparkSession
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.metrics import (
    roc_auc_score, classification_report,
    confusion_matrix, f1_score
)
import warnings
warnings.filterwarnings("ignore")

spark = SparkSession.builder.appName("churn_prediction").getOrCreate()

EXPERIMENT_NAME = "legal-analytics-churn-prediction"
mlflow.set_experiment(EXPERIMENT_NAME)


# ── STEP 1: LOAD DATA FROM GOLD LAYER ────────────────────────
print("Loading data from Gold layer...")

# Pull enriched client data joined with billing summary
query = """
    SELECT
        c.client_id,
        c.industry,
        c.company_size,
        c.state,
        c.referral_source,
        c.client_tenure_band,
        c.annual_revenue_est,
        c.is_active,                           -- TARGET
        COUNT(DISTINCT ca.case_id)              AS total_cases,
        SUM(b.amount)                           AS total_billed,
        AVG(b.amount)                           AS avg_invoice_amount,
        SUM(b.is_paid) / COUNT(b.billing_id)    AS payment_rate,
        COUNT(DISTINCT ca.practice_area)        AS practice_areas_used,
        MAX(CASE WHEN ca.complexity = 'High' OR ca.complexity = 'Very High'
                 THEN 1 ELSE 0 END)             AS has_complex_case,
        c.days_as_client
    FROM dim_client c
    LEFT JOIN dim_case ca ON c.client_id = ca.client_id
    LEFT JOIN fact_billing b ON ca.case_id = b.case_id
    GROUP BY
        c.client_id, c.industry, c.company_size, c.state,
        c.referral_source, c.client_tenure_band,
        c.annual_revenue_est, c.is_active, c.days_as_client
"""

df = spark.sql(query).toPandas()
print(f"  Dataset shape: {df.shape}")
print(f"  Churn rate: {(df['is_active'] == 0).mean():.1%}")


# ── STEP 2: FEATURE ENGINEERING ──────────────────────────────
print("\nEngineering features...")

# Fill nulls for clients with no cases/billing yet
df["total_cases"].fillna(0, inplace=True)
df["total_billed"].fillna(0, inplace=True)
df["avg_invoice_amount"].fillna(0, inplace=True)
df["payment_rate"].fillna(1.0, inplace=True)
df["practice_areas_used"].fillna(0, inplace=True)
df["has_complex_case"].fillna(0, inplace=True)

# Encode categorical features
cat_cols = ["industry", "company_size", "state", "referral_source", "client_tenure_band"]
le = LabelEncoder()
for col in cat_cols:
    df[col + "_enc"] = le.fit_transform(df[col].astype(str))

# Feature set
FEATURES = [
    "industry_enc", "company_size_enc", "state_enc",
    "referral_source_enc", "client_tenure_band_enc",
    "annual_revenue_est", "total_cases", "total_billed",
    "avg_invoice_amount", "payment_rate",
    "practice_areas_used", "has_complex_case", "days_as_client"
]

X = df[FEATURES].fillna(0)
y = (df["is_active"] == 0).astype(int)   # 1 = churned

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

scaler = StandardScaler()
X_train_sc = scaler.fit_transform(X_train)
X_test_sc  = scaler.transform(X_test)

print(f"  Train: {X_train.shape[0]:,} | Test: {X_test.shape[0]:,}")


# ── STEP 3: TRAIN + LOG WITH MLFLOW ──────────────────────────
print("\nTraining Logistic Regression model...")

with mlflow.start_run(run_name="logistic_regression_v1"):

    # Hyperparameters
    C = 0.5
    max_iter = 500

    mlflow.log_params({"model": "LogisticRegression", "C": C, "max_iter": max_iter,
                       "features": len(FEATURES), "train_size": len(X_train)})

    # Train
    model = LogisticRegression(C=C, max_iter=max_iter, class_weight="balanced", random_state=42)
    model.fit(X_train_sc, y_train)

    # Evaluate
    y_pred      = model.predict(X_test_sc)
    y_prob      = model.predict_proba(X_test_sc)[:, 1]
    auc         = roc_auc_score(y_test, y_prob)
    f1          = f1_score(y_test, y_pred)

    mlflow.log_metrics({"auc": round(auc, 4), "f1_score": round(f1, 4)})
    mlflow.sklearn.log_model(model, "churn_model")

    print(f"\n  ✅ AUC:      {auc:.4f}")
    print(f"  ✅ F1 Score: {f1:.4f}")
    print(f"\n{classification_report(y_test, y_pred, target_names=['Active', 'Churned'])}")


# ── STEP 4: SCORE ALL CLIENTS + SAVE PREDICTIONS ─────────────
print("\nScoring all clients...")

X_all_sc = scaler.transform(X.fillna(0))
df["churn_probability"]  = model.predict_proba(X_all_sc)[:, 1].round(4)
df["churn_risk_segment"] = pd.cut(
    df["churn_probability"],
    bins=[0, 0.30, 0.60, 1.0],
    labels=["Low Risk", "Medium Risk", "High Risk"]
)

# Save predictions as Delta table for Power BI
predictions_spark = spark.createDataFrame(
    df[["client_id", "churn_probability", "churn_risk_segment"]]
)
predictions_spark.write.format("delta").mode("overwrite").saveAsTable("rpt_churn_predictions")

# Summary
risk_summary = df["churn_risk_segment"].value_counts()
print("\nChurn risk distribution:")
for segment, count in risk_summary.items():
    print(f"  {segment}: {count:,} clients")

print("\n✅ Predictions saved to rpt_churn_predictions")
print("   → Connect Power BI to this table for the Churn Risk dashboard")
