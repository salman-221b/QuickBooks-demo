import requests
import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv, set_key
from base64 import b64encode

load_dotenv()

ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
REFRESH_TOKEN = os.getenv("REFRESH_TOKEN")
REALM_ID = os.getenv("REALM_ID")
CLIENT_ID = os.getenv("CLIENT_ID")
CLIENT_SECRET = os.getenv("CLIENT_SECRET")

BASE_URL = f"https://sandbox-quickbooks.api.intuit.com/v3/company/{REALM_ID}"


def refresh_access_token():
    credentials = b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()
    headers = {
        "Authorization": f"Basic {credentials}",
        "Content-Type": "application/x-www-form-urlencoded"
    }
    data = {
        "grant_type": "refresh_token",
        "refresh_token": REFRESH_TOKEN
    }
    response = requests.post(
        "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer",
        headers=headers,
        data=data
    )
    if response.status_code == 200:
        tokens = response.json()
        new_access = tokens.get("access_token")
        new_refresh = tokens.get("refresh_token")
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        set_key(env_path, "ACCESS_TOKEN", new_access)
        set_key(env_path, "REFRESH_TOKEN", new_refresh)
        return new_access
    else:
        print("Failed to refresh token:", response.text)
        return None


def get_status(balance, due_date_str):
    if balance == 0:
        return "Paid"
    if due_date_str and due_date_str != "N/A":
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d")
        if due_date < datetime.today():
            return "Overdue"
    return "Pending"


def fetch_invoices(token=None):
    if not token:
        token = ACCESS_TOKEN

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json"
    }

    query = "SELECT * FROM Invoice MAXRESULTS 100"
    response = requests.get(
        f"{BASE_URL}/query",
        headers=headers,
        params={"query": query, "minorversion": "65"}
    )

    if response.status_code == 401:
        print("Token expired, refreshing...")
        new_token = refresh_access_token()
        if new_token:
            return fetch_invoices(token=new_token)
        else:
            return pd.DataFrame()

    if response.status_code != 200:
        print("Error fetching invoices:", response.text)
        return pd.DataFrame()

    data = response.json()
    raw_invoices = data.get("QueryResponse", {}).get("Invoice", [])

    if not raw_invoices:
        print("No invoices found.")
        return pd.DataFrame()

    invoices = []
    for inv in raw_invoices:
        balance = float(inv.get("Balance", 0))
        total = float(inv.get("TotalAmt", 0))
        due_date = inv.get("DueDate", "N/A")
        txn_date = inv.get("TxnDate", "N/A")
        customer = inv.get("CustomerRef", {}).get("name", "Unknown")
        status = get_status(balance, due_date)

        invoices.append({
            "Invoice #": inv.get("DocNumber", inv.get("Id")),
            "Customer": customer,
            "Date": txn_date,
            "Due Date": due_date,
            "Total Amount ($)": total,
            "Balance Due ($)": balance,
            "Amount Paid ($)": round(total - balance, 2),
            "Status": status
        })

    df = pd.DataFrame(invoices)
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    df["Due Date"] = pd.to_datetime(df["Due Date"], errors="coerce")
    df = df.sort_values("Date", ascending=False).reset_index(drop=True)
    return df


if __name__ == "__main__":
    df = fetch_invoices()
    if not df.empty:
        print(df.to_string())
        print(f"\nTotal invoices: {len(df)}")
