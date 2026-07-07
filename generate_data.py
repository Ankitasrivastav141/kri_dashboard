"""
generate_data.py
Generates synthetic business data used to compute Key Risk Indicators (KRIs).
Run this once to create data/business_data.csv before launching app.py
"""

import pandas as pd
import numpy as np
import os

np.random.seed(42)

# ---- Config ----
START_DATE = "2023-01-01"
PERIODS = 24  # 24 months of data
REGIONS = ["North", "South", "East", "West"]
SEGMENTS = ["Enterprise", "SMB", "Consumer"]

os.makedirs("data", exist_ok=True)

dates = pd.date_range(start=START_DATE, periods=PERIODS, freq="MS")

rows = []
for date in dates:
    for region in REGIONS:
        for segment in SEGMENTS:
            base_revenue = np.random.normal(120000, 25000)
            # Inject rising volatility in later months to make risk visible
            month_index = (date.year - 2023) * 12 + date.month
            volatility_factor = 1 + (month_index / PERIODS) * 0.4
            revenue = max(base_revenue * volatility_factor * np.random.uniform(0.7, 1.3), 5000)

            cogs_ratio = np.random.uniform(0.55, 0.75)
            profit = revenue * (1 - cogs_ratio)

            customers_start = np.random.randint(200, 600)
            churn_rate = np.clip(np.random.normal(0.05 + month_index * 0.001, 0.02), 0.01, 0.35)
            new_customers = np.random.randint(5, 50)
            churned_customers = int(customers_start * churn_rate)
            customers_end = customers_start - churned_customers + new_customers

            receivables_total = revenue * np.random.uniform(0.15, 0.35)
            overdue_ratio = np.clip(np.random.normal(0.1 + month_index * 0.002, 0.04), 0.0, 0.6)
            overdue_receivables = receivables_total * overdue_ratio

            compliance_incidents = np.random.poisson(0.3 if month_index < 12 else 0.6)

            rows.append({
                "date": date,
                "region": region,
                "segment": segment,
                "revenue": round(revenue, 2),
                "profit": round(profit, 2),
                "customers_start": customers_start,
                "customers_end": customers_end,
                "new_customers": new_customers,
                "churned_customers": churned_customers,
                "churn_rate": round(churn_rate, 4),
                "receivables_total": round(receivables_total, 2),
                "overdue_receivables": round(overdue_receivables, 2),
                "compliance_incidents": compliance_incidents,
            })

df = pd.DataFrame(rows)
df.to_csv("data/business_data.csv", index=False)
print(f"Generated {len(df)} rows -> data/business_data.csv")
