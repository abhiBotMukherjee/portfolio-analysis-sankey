import os
import pandas as pd
import requests
from sec_api import QueryApi, FormNportApi
import plotly.graph_objects as go

# ============================================================
# CONFIG
# ============================================================
SEC_API_KEY = os.getenv("SEC_API_KEY")
PORTFOLIO_CSV = "test_portfolio.csv"

queryApi = QueryApi(api_key=SEC_API_KEY)
nportApi = FormNportApi(api_key=SEC_API_KEY)


# ============================================================
# SEC NPORT filing lookup
# ============================================================
def get_latest_nport_accession(ticker: str) -> str:
    """
    Retrieve accession number for the most recent NPORT-P filing for given ETF ticker.
    """
    query = {
        "query": f'formType:"NPORT-P" AND seriesAndClassesContractsInformation.classesContracts.ticker:"{ticker}"',
        "from": "0",
        "size": "1",
        "sort": [{"filedAt": {"order": "desc"}}]
    }

    response = queryApi.get_filings(query)
    filings = response.get("filings", [])

    if len(filings) == 0:
        print(f"No NPORT-P filings found for: {ticker}")
        return None

    return filings[0]["accessionNo"]


def get_etf_holdings_from_nport(accession_no: str) -> pd.DataFrame:
    """
    Download the NPORT filing JSON and parse holdings into a clean dataframe.
    """
    search_query = {
        "query": f'accessionNo:"{accession_no}"',
        "from": "0",
        "size": "1",
        "sort": [{"filedAt": {"order": "desc"}}],
    }

    response = nportApi.get_data(search_query)
    filing = pd.json_normalize(response["filings"][0])

    # holdings are in invstOrSecs list
    holdings_raw = pd.json_normalize(filing["invstOrSecs"].iloc[0])

    df = pd.DataFrame({
        "name": holdings_raw.get("name"),
        "ticker": holdings_raw.get("title"),     # SEC does not provide tickers reliably; uses 'title'
        "cusip": holdings_raw.get("cusip"),
        "value_usd": holdings_raw.get("valUSD"),
        "pct_weight": holdings_raw.get("pctVal"),
        "units": holdings_raw.get("units")
    })
    df = df[df["name"].str.contains("FUTURE|SWAP|EMINI|CALL|PUT", case=False) == False]

    df = df.dropna(subset=["pct_weight"])
    df["pct_weight"] = df["pct_weight"].astype(float)

    # Normalize weights from percentage to decimal
    df["weight"] = df["pct_weight"] / 100.0

    return df


def get_etf_holdings(ticker: str) -> pd.DataFrame:
    """
    Master ETF holdings fetch using real NPORT-P filings.
    """
    print(f"\nFetching latest NPORT filing for {ticker}…")
    accession_no = get_latest_nport_accession(ticker)

    if accession_no is None:
        print(f" → No filings found. Treating {ticker} as non-ETF.")
        return pd.DataFrame()

    print(f"Latest accession: {accession_no}")
    print("Downloading holdings…")

    df = get_etf_holdings_from_nport(accession_no)
    print(f"Retrieved {len(df)} holdings for {ticker}.")

    return df


# ============================================================
# Portfolio processing
# ============================================================
def expand_portfolio(portfolio_df):
    rows = []

    for _, row in portfolio_df.iterrows():
        etf = row["ticker"]
        amount = row["amount"]

        print(f"\nProcessing {etf}…")
        holdings_df = get_etf_holdings(etf)

        if len(holdings_df) == 0:
            # It's a stock, not an ETF
            rows.append({
                "etf": etf,
                "stock": etf,
                "exposure": amount
            })
            continue

        # ETF case
        for _, h in holdings_df.iterrows():
            stock = h["ticker"] if pd.notna(h["ticker"]) else h["name"]
            weight = h["weight"]   # already in decimal form (0.05 = 5%)

            rows.append({
                "etf": etf,
                "stock": stock,
                "exposure": amount * weight
            })

    return pd.DataFrame(rows)



# ============================================================
# Sankey Diagram Generator
# ============================================================
def build_sankey(exposure_df):
    # Unique ETFs and stocks
    etfs = exposure_df["etf"].unique().tolist()
    stocks = exposure_df["stock"].unique().tolist()

    # All nodes = ETFs first, then stocks
    nodes = etfs + stocks
    node_index = {name: i for i, name in enumerate(nodes)}

    # Map source/target
    sources = exposure_df["etf"].map(node_index)
    targets = exposure_df["stock"].map(node_index)
    values  = exposure_df["exposure"]

    # Build Sankey
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15,
            thickness=15,
            label=nodes
        ),
        link=dict(
            source=sources,
            target=targets,
            value=values
        )
    )])

    fig.update_layout(
        title_text="ETF → Stock Exposure Sankey",
        font_size=12
    )
    fig.show()



# ============================================================
# MAIN
# ============================================================
if __name__ == "__main__":

    portfolio = pd.read_csv(PORTFOLIO_CSV)
    portfolio["ticker"] = portfolio["ticker"].str.upper()

    print("\nLoaded portfolio:")
    print(portfolio)

    exposure_df = expand_portfolio(portfolio)

    print("\nExpanded hierarchy:")
    print(exposure_df)

    # Aggregate final exposure
    final = (
    exposure_df.groupby("stock")["exposure"]
    .sum()
    .reset_index()
    .sort_values(by="exposure", ascending=False)
)

    print("\nFinal Stock-Level Exposure:")
    print(final)


    # Sankey
    build_sankey(exposure_df)
