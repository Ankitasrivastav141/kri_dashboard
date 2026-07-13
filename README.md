# Business KRI Dashboard

**Live App **- https://kridashboard-b5miwtjzznrwfghvbgyqyx.streamlit.app/

An interactive **Key Risk Indicator (KRI)** dashboard built with Streamlit and Plotly.
Unlike a KPI dashboard (which tracks performance), this dashboard tracks **risk exposure**
across revenue stability, customer churn, receivables/cash flow, profit margin stability,
and compliance incidents.

## KRIs Tracked

| KRI | What it measures | Why it matters |
|---|---|---|
| **Revenue Volatility** | Rolling 3-month std dev of month-over-month revenue % change | High volatility = unpredictable revenue, harder to plan/forecast |
| **Churn Rate** | % of customers lost vs. starting customer base | Rising churn signals retention/product-market risk |
| **Overdue Receivables %** | % of receivables that are overdue | Cash flow / collections risk |
| **Profit Margin Change** | Month-over-month change in profit margin (pp) | Sudden margin decline signals cost or pricing risk |
| **Compliance Incidents** | Count of compliance-related incidents per month | Regulatory/legal exposure |

Each KRI has an **adjustable threshold** in the sidebar so you can set your own risk appetite,
and each metric shows a 🟢/🔴 status badge when it breaches that threshold.

## Project Structure

```
kri_dashboard/
├── app.py                  # Main Streamlit app
├── generate_data.py        # Generates synthetic data (run first)
├── requirements.txt
├── .gitignore
├── README.md
└── data/
    └── business_data.csv   # Created by generate_data.py
```

## Setup (Windows / PowerShell)

```powershell
# 1. Create and activate a virtual environment
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\venv\Scripts\Activate.ps1

# You should see (venv) at the start of your prompt before continuing.

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate the synthetic dataset
python generate_data.py

# 4. Run the app
streamlit run app.py
```

## Deploying to Streamlit Community Cloud

1. Push this folder to a GitHub repo (include `data/business_data.csv` — either commit it,
   or add a step to run `generate_data.py` on startup by calling it at the top of `app.py`).
2. Go to [share.streamlit.io](https://share.streamlit.io), connect your GitHub repo.
3. Set the main file path to `app.py`.
4. Deploy.

> Note: If you don't want to commit the CSV, add this near the top of `app.py` instead of
> the `load_data` check:
> ```python
> import subprocess, os
> if not os.path.exists("data/business_data.csv"):
>     subprocess.run(["python", "generate_data.py"])
> ```

## Notes

- Data is synthetic (see `generate_data.py`) — swap in your real business data by matching
  the same column schema: `date, region, segment, revenue, profit, customers_start,
  customers_end, new_customers, churned_customers, receivables_total, overdue_receivables,
  compliance_incidents`.
- Thresholds are adjustable sliders in the sidebar, not hardcoded — set them to match your
  organization's actual risk appetite.
