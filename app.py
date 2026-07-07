"""
app.py
Business Key Risk Indicator (KRI) Dashboard
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import os

st.set_page_config(page_title="Business KRI Dashboard", layout="wide", page_icon="⚠️")

# ---------------------------------------------------------------
# Load data
# ---------------------------------------------------------------
DATA_PATH = "data/business_data.csv"

@st.cache_data
def load_data(path):
    if not os.path.exists(path):
        st.error(
            "Data file not found. Run `python generate_data.py` first to create "
            "data/business_data.csv, then rerun this app."
        )
        st.stop()
    df = pd.read_csv(path, parse_dates=["date"])
    return df

df = load_data(DATA_PATH)

# ---------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------
st.sidebar.header("Filters")

min_date, max_date = df["date"].min(), df["date"].max()
date_range = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

regions = st.sidebar.multiselect(
    "Region", options=sorted(df["region"].unique()), default=sorted(df["region"].unique())
)
segments = st.sidebar.multiselect(
    "Segment", options=sorted(df["segment"].unique()), default=sorted(df["segment"].unique())
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

mask = (
    (df["date"] >= pd.to_datetime(start_date))
    & (df["date"] <= pd.to_datetime(end_date))
    & (df["region"].isin(regions))
    & (df["segment"].isin(segments))
)
fdf = df.loc[mask].copy()

if fdf.empty:
    st.warning("No data matches the selected filters. Adjust the filters in the sidebar.")
    st.stop()

# ---------------------------------------------------------------
# Risk threshold settings (adjustable so users can define their own risk appetite)
# ---------------------------------------------------------------
st.sidebar.header("Risk Thresholds")
revenue_vol_threshold = st.sidebar.slider("Revenue volatility alert (%)", 5, 50, 20)
churn_threshold = st.sidebar.slider("Churn rate alert (%)", 5, 50, 15)
overdue_threshold = st.sidebar.slider("Overdue receivables alert (%)", 5, 50, 20)
margin_decline_threshold = st.sidebar.slider("Margin decline alert (pp)", 1, 20, 5)

# ---------------------------------------------------------------
# Title
# ---------------------------------------------------------------
st.title("⚠️ Business Key Risk Indicator (KRI) Dashboard")
st.caption(
    "Monitoring exposure across revenue volatility, customer churn, receivables risk, "
    "margin stability, and compliance incidents."
)

# ---------------------------------------------------------------
# Aggregate monthly series (across current filters)
# ---------------------------------------------------------------
monthly = (
    fdf.groupby(pd.Grouper(key="date", freq="ME"))
    .agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
        customers_start=("customers_start", "sum"),
        customers_end=("customers_end", "sum"),
        churned_customers=("churned_customers", "sum"),
        new_customers=("new_customers", "sum"),
        receivables_total=("receivables_total", "sum"),
        overdue_receivables=("overdue_receivables", "sum"),
        compliance_incidents=("compliance_incidents", "sum"),
    )
    .reset_index()
)

monthly["profit_margin"] = (monthly["profit"] / monthly["revenue"]) * 100
monthly["churn_rate"] = (monthly["churned_customers"] / monthly["customers_start"].replace(0, pd.NA)) * 100
monthly["overdue_pct"] = (monthly["overdue_receivables"] / monthly["receivables_total"].replace(0, pd.NA)) * 100
monthly["revenue_pct_change"] = monthly["revenue"].pct_change() * 100
monthly["revenue_volatility"] = monthly["revenue_pct_change"].rolling(3).std()
monthly["margin_change"] = monthly["profit_margin"].diff()

# ---------------------------------------------------------------
# Current period KRI values (latest month in range)
# ---------------------------------------------------------------
latest = monthly.iloc[-1]
prev = monthly.iloc[-2] if len(monthly) > 1 else latest

def risk_delta(value, prior, higher_is_worse=True):
    if pd.isna(prior) or prior == 0:
        return None
    change = value - prior
    return change

def status_badge(is_breach):
    return "🔴 Elevated Risk" if is_breach else "🟢 Within Appetite"

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    vol_value = latest["revenue_volatility"] if not pd.isna(latest["revenue_volatility"]) else 0
    breach = vol_value > revenue_vol_threshold
    st.metric(
        "Revenue Volatility (3mo std %)",
        f"{vol_value:.1f}%",
        delta=None,
    )
    st.caption(status_badge(breach))

with col2:
    churn_value = latest["churn_rate"] if not pd.isna(latest["churn_rate"]) else 0
    breach = churn_value > churn_threshold
    st.metric(
        "Churn Rate",
        f"{churn_value:.1f}%",
        delta=f"{risk_delta(churn_value, prev['churn_rate']):.1f} pp" if risk_delta(churn_value, prev['churn_rate']) is not None else None,
        delta_color="inverse",
    )
    st.caption(status_badge(breach))

with col3:
    overdue_value = latest["overdue_pct"] if not pd.isna(latest["overdue_pct"]) else 0
    breach = overdue_value > overdue_threshold
    st.metric(
        "Overdue Receivables",
        f"{overdue_value:.1f}%",
        delta=f"{risk_delta(overdue_value, prev['overdue_pct']):.1f} pp" if risk_delta(overdue_value, prev['overdue_pct']) is not None else None,
        delta_color="inverse",
    )
    st.caption(status_badge(breach))

with col4:
    margin_chg = latest["margin_change"] if not pd.isna(latest["margin_change"]) else 0
    breach = margin_chg < -margin_decline_threshold
    st.metric(
        "Profit Margin",
        f"{latest['profit_margin']:.1f}%",
        delta=f"{margin_chg:.1f} pp",
    )
    st.caption(status_badge(breach))

with col5:
    incidents = int(latest["compliance_incidents"])
    breach = incidents > 0
    st.metric(
        "Compliance Incidents",
        f"{incidents}",
        delta=f"{incidents - int(prev['compliance_incidents'])}" if len(monthly) > 1 else None,
        delta_color="inverse",
    )
    st.caption(status_badge(breach))

st.divider()

# ---------------------------------------------------------------
# Monthly trend charts
# ---------------------------------------------------------------
st.subheader("📈 Monthly Trends")

tab1, tab2, tab3, tab4 = st.tabs(
    ["Revenue Volatility", "Churn Rate", "Receivables Risk", "Profit Margin Stability"]
)

with tab1:
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=monthly["date"], y=monthly["revenue"], name="Revenue", yaxis="y1"))
    fig.add_trace(
        go.Scatter(
            x=monthly["date"], y=monthly["revenue_volatility"], name="Volatility (3mo std %)",
            yaxis="y2", line=dict(dash="dot", color="red")
        )
    )
    fig.add_hline(y=revenue_vol_threshold, line_dash="dash", line_color="orange",
                  annotation_text="Volatility threshold", yref="y2")
    fig.update_layout(
        yaxis=dict(title="Revenue ($)"),
        yaxis2=dict(title="Volatility (%)", overlaying="y", side="right"),
        legend=dict(orientation="h"),
        height=450,
    )
    st.plotly_chart(fig, use_container_width=True)
    st.caption(
        "Revenue volatility is the rolling 3-month standard deviation of month-over-month "
        "revenue % change. Spikes indicate unstable, harder-to-forecast revenue."
    )

with tab2:
    fig = px.line(monthly, x="date", y="churn_rate", markers=True, title="Customer Churn Rate (%)")
    fig.add_hline(y=churn_threshold, line_dash="dash", line_color="red", annotation_text="Alert threshold")
    fig.update_layout(height=450, yaxis_title="Churn Rate (%)")
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=monthly["date"], y=monthly["receivables_total"], name="Total Receivables"))
    fig.add_trace(go.Bar(x=monthly["date"], y=monthly["overdue_receivables"], name="Overdue Receivables"))
    fig.update_layout(barmode="overlay", height=450, yaxis_title="$")
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.line(monthly, x="date", y="overdue_pct", markers=True, title="Overdue Receivables (%)")
    fig2.add_hline(y=overdue_threshold, line_dash="dash", line_color="red", annotation_text="Alert threshold")
    fig2.update_layout(height=350, yaxis_title="Overdue (%)")
    st.plotly_chart(fig2, use_container_width=True)

with tab4:
    fig = px.line(monthly, x="date", y="profit_margin", markers=True, title="Profit Margin (%) Over Time")
    fig.update_layout(height=450, yaxis_title="Margin (%)")
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(monthly, x="date", y="margin_change", title="Month-over-Month Margin Change (pp)")
    fig2.add_hline(y=-margin_decline_threshold, line_dash="dash", line_color="red",
                   annotation_text="Decline alert")
    fig2.update_layout(height=350, yaxis_title="Change (pp)")
    st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ---------------------------------------------------------------
# Breakdown by region / segment
# ---------------------------------------------------------------
st.subheader("🔍 Risk Breakdown by Region & Segment")

colA, colB = st.columns(2)

with colA:
    region_risk = (
        fdf.groupby("region")
        .agg(
            revenue=("revenue", "sum"),
            churned_customers=("churned_customers", "sum"),
            customers_start=("customers_start", "sum"),
            overdue_receivables=("overdue_receivables", "sum"),
            receivables_total=("receivables_total", "sum"),
        )
        .reset_index()
    )
    region_risk["churn_rate"] = (region_risk["churned_customers"] / region_risk["customers_start"]) * 100
    fig = px.bar(region_risk, x="region", y="churn_rate", color="region", title="Churn Rate by Region (%)")
    fig.update_layout(height=400, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

with colB:
    segment_risk = (
        fdf.groupby("segment")
        .agg(
            overdue_receivables=("overdue_receivables", "sum"),
            receivables_total=("receivables_total", "sum"),
        )
        .reset_index()
    )
    segment_risk["overdue_pct"] = (segment_risk["overdue_receivables"] / segment_risk["receivables_total"]) * 100
    fig = px.bar(segment_risk, x="segment", y="overdue_pct", color="segment", title="Overdue Receivables by Segment (%)")
    fig.update_layout(height=400, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------------------------------------------------------------
# Compliance incidents
# ---------------------------------------------------------------
st.subheader("🚨 Compliance Incidents Over Time")
fig = px.bar(monthly, x="date", y="compliance_incidents", title="Monthly Compliance Incidents")
fig.update_layout(height=350, yaxis_title="Incidents")
st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------
# Raw data
# ---------------------------------------------------------------
with st.expander("View filtered raw data"):
    st.dataframe(fdf, use_container_width=True)

st.caption(
    "KRIs shown are illustrative and computed from synthetic data generated by generate_data.py. "
    "Adjust thresholds in the sidebar to reflect your organization's actual risk appetite."
)
