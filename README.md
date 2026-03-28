# QuickBooks Invoice Dashboard

A Streamlit dashboard that connects to QuickBooks Online via OAuth 2.0 and displays real-time invoice insights including paid, pending, and overdue statuses.

## Features

- OAuth 2.0 authentication with QuickBooks Sandbox
- Real-time invoice fetching via QuickBooks API
- Automatic token refresh on expiry
- Paid / Pending / Overdue status detection
- 4 metric cards — total invoices, total amount, paid, outstanding
- Pie chart — invoice status breakdown
- Bar chart — top 5 customers by invoice value
- Color-coded filterable invoice table
- One-click reconnect if token expires

## Tech Stack

- Python 3.11
- Streamlit
- Plotly
- Pandas
- QuickBooks Online API (Sandbox)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/salman-221b/QuickBooks-demo.git
cd QuickBooks-demo
```

### 2. Create and activate conda environment

```bash
conda env create -f environment.yml
conda activate qb-dashboard
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

```env
CLIENT_ID=your_intuit_client_id
CLIENT_SECRET=your_intuit_client_secret
REDIRECT_URI=https://developer.intuit.com/v2/OAuth2Playground/RedirectUrl
REALM_ID=your_sandbox_company_realm_id
ACCESS_TOKEN=
REFRESH_TOKEN=
```

> You can find your Client ID, Client Secret, and Realm ID on the [Intuit Developer Portal](https://developer.intuit.com) under your app's **Keys & OAuth** section (use Development keys).

### 4. Run the dashboard

```bash
streamlit run dashboard.py
```

## First-Time Authentication

On first run, the dashboard will show a **Connect to QuickBooks** screen:

1. Click the **Connect to QuickBooks** button — it opens the Intuit authorization page
2. Log in with your Intuit developer account and authorize the app
3. You will be redirected to the Intuit OAuth Playground — copy the `code` value from the URL
4. Paste the code into the dashboard and click **Submit**
5. Tokens are saved automatically and the dashboard loads

On all future runs, the dashboard loads directly with no re-authentication needed.

## Project Structure

```
quickbooks-dashboard/
├── dashboard.py          # Main Streamlit app with embedded OAuth flow
├── fetch_invoices.py     # QuickBooks API integration and data processing
├── environment.yml       # Conda environment file
├── .env.example          # Environment variable template
├── .gitignore            # Excludes .env and cache files
└── README.md
```

## Notes

- This app uses the **QuickBooks Sandbox** environment — no real financial data is used
- Access tokens expire after 1 hour — the app refreshes them automatically
- Never commit your `.env` file — it is excluded via `.gitignore`