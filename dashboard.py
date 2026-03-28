import streamlit as st
import plotly.express as px
import pandas as pd
import requests
import os
from base64 import b64encode
from dotenv import load_dotenv, set_key
from fetch_invoices import fetch_invoices

load_dotenv()

CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")
REDIRECT_URI = os.getenv("REDIRECT_URI", "https://developer.intuit.com/v2/OAuth2Playground/RedirectUrl")
REALM_ID = os.getenv("REALM_ID")

SANDBOX_AUTH_URL = "https://appcenter.intuit.com/connect/oauth2"
SANDBOX_TOKEN_URL = "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer"
SCOPE = "com.intuit.quickbooks.accounting"

st.set_page_config(page_title="Invoice Dashboard", page_icon="📊", layout="wide")
st.title("📊 QuickBooks Invoice Dashboard")
st.caption("Live data from QuickBooks Sandbox")


def get_authorization_url():
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": SCOPE,
        "state": "qb-dashboard"
    }
    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{SANDBOX_AUTH_URL}?{query}"


def exchange_code_for_tokens(auth_code):
    credentials = b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json"
    }
    data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": REDIRECT_URI
    }
    response = requests.post(SANDBOX_TOKEN_URL, headers=headers, data=data)
    if response.status_code == 200:
        tokens = response.json()
        return tokens.get("access_token"), tokens.get("refresh_token")
    else:
        st.error(f"Token exchange failed: {response.text}")
        return None, None


def save_tokens(access_token, refresh_token):
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    set_key(env_path, "ACCESS_TOKEN", access_token)
    set_key(env_path, "REFRESH_TOKEN", refresh_token)


# ── Resolve token — session state takes priority over .env ────
if "access_token" not in st.session_state:
    st.session_state.access_token = os.getenv("ACCESS_TOKEN", "")

ACCESS_TOKEN = st.session_state.access_token


# ── Auth Gate ─────────────────────────────────────────────────
if not ACCESS_TOKEN:
    st.warning("You need to connect to QuickBooks first.")
    auth_url = get_authorization_url()

    st.markdown("**Step 1** — Click the button below to authorize with QuickBooks:")
    st.link_button("🔗 Connect to QuickBooks", auth_url)

    st.markdown("**Step 2** — After authorizing, copy the `code` value from the redirect URL and paste it below:")
    auth_code = st.text_input("Paste auth code here")

    if st.button("Submit") and auth_code:
        with st.spinner("Getting tokens..."):
            access_token, refresh_token = exchange_code_for_tokens(auth_code.strip())
        if access_token:
            save_tokens(access_token, refresh_token)
            # Store in session state immediately — no restart needed
            st.session_state.access_token = access_token
            st.success("Connected!")
            st.balloons()
            st.rerun()
        else:
            st.error("Failed to get tokens. Check your credentials in .env")
    st.stop()


# ── Fetch Data ────────────────────────────────────────────────
with st.spinner("Fetching invoices from QuickBooks..."):
    df = fetch_invoices(token=ACCESS_TOKEN)

if df.empty:
    st.error("No invoices found or token expired. Use the reconnect option below.")
    with st.expander("🔄 Reconnect to QuickBooks"):
        if st.button("Clear tokens and reconnect"):
            st.session_state.access_token = ""
            env_path = os.path.join(os.path.dirname(__file__), ".env")
            set_key(env_path, "ACCESS_TOKEN", "")
            set_key(env_path, "REFRESH_TOKEN", "")
            st.rerun()
    st.stop()

# ── Metric Cards ──────────────────────────────────────────────
total_invoices = len(df)
total_amount = df["Total Amount ($)"].sum()
total_paid = df["Amount Paid ($)"].sum()
total_outstanding = df["Balance Due ($)"].sum()

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Invoices", total_invoices)
col2.metric("Total Amount", f"${total_amount:,.2f}")
col3.metric("Amount Paid", f"${total_paid:,.2f}")
col4.metric("Outstanding", f"${total_outstanding:,.2f}")

st.divider()

# ── Charts ────────────────────────────────────────────────────
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Invoice Status Breakdown")
    status_counts = df["Status"].value_counts().reset_index()
    status_counts.columns = ["Status", "Count"]
    color_map = {"Paid": "#22c55e", "Pending": "#f59e0b", "Overdue": "#ef4444"}
    fig_pie = px.pie(
        status_counts, names="Status", values="Count",
        color="Status", color_discrete_map=color_map, hole=0.4
    )
    fig_pie.update_traces(textposition="inside", textinfo="percent+label")
    fig_pie.update_layout(showlegend=False, margin=dict(t=10, b=10))
    st.plotly_chart(fig_pie, use_container_width=True)

with col_right:
    st.subheader("Top 5 Customers by Invoice Value")
    top_customers = (
        df.groupby("Customer")["Total Amount ($)"]
        .sum().sort_values(ascending=False).head(5).reset_index()
    )
    fig_bar = px.bar(
        top_customers, x="Customer", y="Total Amount ($)",
        color="Total Amount ($)", color_continuous_scale="Blues", text_auto=".2s"
    )
    fig_bar.update_layout(
        coloraxis_showscale=False, margin=dict(t=10, b=10),
        xaxis_title="", yaxis_title="Total ($)"
    )
    st.plotly_chart(fig_bar, use_container_width=True)

st.divider()

# ── Invoice Table ─────────────────────────────────────────────
st.subheader("All Invoices")

status_filter = st.multiselect(
    "Filter by status",
    options=["Paid", "Pending", "Overdue"],
    default=["Paid", "Pending", "Overdue"]
)

filtered_df = df[df["Status"].isin(status_filter)].copy()
filtered_df["Date"] = filtered_df["Date"].dt.strftime("%Y-%m-%d")
filtered_df["Due Date"] = filtered_df["Due Date"].dt.strftime("%Y-%m-%d")


def color_status(val):
    colors = {
        "Paid": "background-color: #dcfce7; color: #166534",
        "Pending": "background-color: #fef9c3; color: #854d0e",
        "Overdue": "background-color: #fee2e2; color: #991b1b"
    }
    return colors.get(val, "")


styled = filtered_df.style.applymap(color_status, subset=["Status"])
st.dataframe(styled, use_container_width=True, hide_index=True)
st.caption(f"Showing {len(filtered_df)} of {total_invoices} invoices")

# ── Reconnect Option ──────────────────────────────────────────
with st.expander("🔄 Reconnect to QuickBooks"):
    st.write("Use this if your token has expired.")
    if st.button("Clear tokens and reconnect"):
        st.session_state.access_token = ""
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        set_key(env_path, "ACCESS_TOKEN", "")
        set_key(env_path, "REFRESH_TOKEN", "")
        st.rerun()
