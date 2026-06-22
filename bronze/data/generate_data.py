"""
generate_data.py
----------------
Generates realistic simulated data for a legal services analytics platform.
Produces 4 CSV files: clients, cases, billing, marketing_campaigns

Usage:
    pip install faker pandas numpy
    python generate_data.py
"""

import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
import random
import os

fake = Faker()
np.random.seed(42)
random.seed(42)

# ── CONFIG ──────────────────────────────────────────────────
N_CLIENTS           = 500
N_CASES             = 1200
N_BILLING_RECORDS   = 3000
N_CAMPAIGNS         = 80
START_DATE          = datetime(2022, 1, 1)
END_DATE            = datetime(2024, 12, 31)

PRACTICE_AREAS = [
    "Corporate Law", "Litigation", "Real Estate",
    "Employment Law", "Intellectual Property", "Family Law"
]

CASE_STATUSES = ["Open", "Closed - Won", "Closed - Settled", "Closed - Lost", "On Hold"]

MARKETING_CHANNELS = ["LinkedIn", "Google Ads", "Referral", "Email Campaign",
                      "Webinar", "Cold Outreach", "Conference"]

ATTORNEYS = [fake.name() for _ in range(20)]

# ── HELPER ──────────────────────────────────────────────────
def random_date(start, end):
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))

def random_date_str(start, end):
    return random_date(start, end).strftime("%Y-%m-%d")


# ── 1. CLIENTS ───────────────────────────────────────────────
print("Generating clients...")
clients = []
for i in range(1, N_CLIENTS + 1):
    joined = random_date(START_DATE, END_DATE)
    churned = random.random() < 0.22  # ~22% churn rate
    churn_date = (joined + timedelta(days=random.randint(90, 600))).strftime("%Y-%m-%d") if churned else None
    clients.append({
        "client_id":        f"CLT-{i:04d}",
        "company_name":     fake.company(),
        "industry":         random.choice(["Technology", "Healthcare", "Finance",
                                           "Real Estate", "Retail", "Manufacturing"]),
        "company_size":     random.choice(["1-10", "11-50", "51-200", "201-500", "500+"]),
        "state":            fake.state_abbr(),
        "joined_date":      joined.strftime("%Y-%m-%d"),
        "is_active":        0 if churned else 1,
        "churn_date":       churn_date,
        "primary_contact":  fake.name(),
        "email":            fake.company_email(),
        "phone":            fake.phone_number(),
        "referral_source":  random.choice(MARKETING_CHANNELS),
        "annual_revenue_est": random.choice([50000, 100000, 250000, 500000, 1000000, 2500000]),
    })

clients_df = pd.DataFrame(clients)
clients_df.to_csv("clients.csv", index=False)
print(f"  → {len(clients_df)} clients saved to clients.csv")


# ── 2. CASES ─────────────────────────────────────────────────
print("Generating cases...")
client_ids = clients_df["client_id"].tolist()
cases = []
for i in range(1, N_CASES + 1):
    opened = random_date(START_DATE, END_DATE)
    status = random.choices(CASE_STATUSES, weights=[30, 25, 20, 10, 15])[0]
    closed = None
    if "Closed" in status:
        closed = (opened + timedelta(days=random.randint(30, 730))).strftime("%Y-%m-%d")
    complexity = random.choice(["Low", "Medium", "High", "Very High"])
    complexity_mult = {"Low": 1, "Medium": 1.5, "High": 2.5, "Very High": 4}[complexity]

    cases.append({
        "case_id":          f"CASE-{i:05d}",
        "client_id":        random.choice(client_ids),
        "practice_area":    random.choice(PRACTICE_AREAS),
        "case_type":        fake.bs().title()[:40],
        "lead_attorney":    random.choice(ATTORNEYS),
        "status":           status,
        "complexity":       complexity,
        "opened_date":      opened.strftime("%Y-%m-%d"),
        "closed_date":      closed,
        "estimated_hours":  round(random.uniform(10, 200) * complexity_mult, 1),
        "priority":         random.choice(["Low", "Normal", "High", "Urgent"]),
        "jurisdiction":     fake.state(),
    })

cases_df = pd.DataFrame(cases)
cases_df.to_csv("cases.csv", index=False)
print(f"  → {len(cases_df)} cases saved to cases.csv")


# ── 3. BILLING ───────────────────────────────────────────────
print("Generating billing records...")
case_ids = cases_df["case_id"].tolist()
billing = []
for i in range(1, N_BILLING_RECORDS + 1):
    bill_date = random_date(START_DATE, END_DATE)
    hours = round(random.uniform(0.5, 12.0), 1)
    rate  = random.choice([250, 300, 350, 400, 450, 500, 600])
    amount = round(hours * rate, 2)
    paid   = random.random() < 0.88
    billing.append({
        "billing_id":       f"BILL-{i:06d}",
        "case_id":          random.choice(case_ids),
        "attorney":         random.choice(ATTORNEYS),
        "billing_date":     bill_date.strftime("%Y-%m-%d"),
        "service_type":     random.choice(["Consultation", "Document Review", "Court Appearance",
                                            "Research", "Drafting", "Negotiation", "Filing"]),
        "hours_billed":     hours,
        "hourly_rate":      rate,
        "amount":           amount,
        "is_paid":          1 if paid else 0,
        "payment_date":     (bill_date + timedelta(days=random.randint(1, 90))).strftime("%Y-%m-%d") if paid else None,
        "invoice_number":   f"INV-{i:06d}",
    })

billing_df = pd.DataFrame(billing)
billing_df.to_csv("billing.csv", index=False)
print(f"  → {len(billing_df)} billing records saved to billing.csv")


# ── 4. MARKETING CAMPAIGNS ───────────────────────────────────
print("Generating marketing campaigns...")
campaigns = []
for i in range(1, N_CAMPAIGNS + 1):
    start = random_date(START_DATE, END_DATE - timedelta(days=30))
    duration = random.randint(7, 90)
    end = start + timedelta(days=duration)
    budget = random.choice([2000, 5000, 10000, 15000, 25000, 50000])
    leads  = int(budget / random.uniform(20, 80))
    converted = int(leads * random.uniform(0.05, 0.35))
    revenue_generated = converted * random.randint(5000, 50000)
    campaigns.append({
        "campaign_id":          f"CAMP-{i:04d}",
        "campaign_name":        f"{random.choice(PRACTICE_AREAS)} - {fake.catch_phrase()[:30]}",
        "channel":              random.choice(MARKETING_CHANNELS),
        "target_practice_area": random.choice(PRACTICE_AREAS),
        "start_date":           start.strftime("%Y-%m-%d"),
        "end_date":             end.strftime("%Y-%m-%d"),
        "budget_usd":           budget,
        "leads_generated":      leads,
        "leads_converted":      converted,
        "conversion_rate":      round(converted / leads, 4) if leads > 0 else 0,
        "revenue_generated":    revenue_generated,
        "roi":                  round((revenue_generated - budget) / budget, 4),
        "cost_per_lead":        round(budget / leads, 2) if leads > 0 else 0,
        "status":               "Completed" if end < END_DATE else "Active",
    })

campaigns_df = pd.DataFrame(campaigns)
campaigns_df.to_csv("marketing_campaigns.csv", index=False)
print(f"  → {len(campaigns_df)} campaigns saved to marketing_campaigns.csv")


# ── SUMMARY ──────────────────────────────────────────────────
print("\n✅ All data generated successfully!")
print(f"   Clients:    {len(clients_df):,}")
print(f"   Cases:      {len(cases_df):,}")
print(f"   Billing:    {len(billing_df):,}")
print(f"   Campaigns:  {len(campaigns_df):,}")
print(f"\n   Total churn rate: {clients_df['is_active'].eq(0).mean():.1%}")
print(f"   Total billing revenue: ${billing_df['amount'].sum():,.0f}")
print(f"   Paid invoices: {billing_df['is_paid'].mean():.1%}")
