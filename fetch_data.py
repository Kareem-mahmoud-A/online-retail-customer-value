"""
fetch_data.py - download the UCI Online Retail dataset and turn it into one row per customer.

Where the data comes from
-------------------------
UCI Machine Learning Repository, "Online Retail" (dataset 352):
https://archive.ics.uci.edu/dataset/352/online+retail
A UK-based online retailer's invoice lines from 1 December 2010 to 9 December 2011.
Licensed CC BY 4.0, so it can be redistributed with attribution.

What this script does
---------------------
1. Downloads the zip and reads the spreadsheet inside it.
2. Keeps only real sales: a known customer, positive quantity, positive price.
3. Rolls the invoice lines up to one row per customer, with revenue, number of
   invoices and the dates of the first and last purchase.

Run:  python fetch_data.py
Out:  data/customers_2011.csv
"""
import io
import os
import urllib.request
import zipfile

import pandas as pd

SOURCE_URL = "https://archive.ics.uci.edu/static/public/352/online+retail.zip"
OUT = os.path.join("data", "customers_2011.csv")


def download_raw():
    """Download the zip and return the spreadsheet inside it as a DataFrame."""
    request = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": "online-retail-project/1.0"}
    )
    with urllib.request.urlopen(request, timeout=180) as response:
        payload = response.read()

    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        name = [n for n in archive.namelist() if n.lower().endswith(".xlsx")][0]
        with archive.open(name) as handle:
            return pd.read_excel(handle)


def clean(raw):
    """Keep real sales only, and add a revenue column."""
    sales = raw.copy()
    sales["InvoiceNo"] = sales["InvoiceNo"].astype(str)

    # A row is a real sale when we know the customer, the quantity is positive
    # (negative rows are returns and cancellations) and the price is positive.
    sales = sales[
        sales["CustomerID"].notna()
        & (sales["Quantity"] > 0)
        & (sales["UnitPrice"] > 0)
    ].copy()

    sales["CustomerID"] = sales["CustomerID"].astype(int)
    sales["revenue"] = sales["Quantity"] * sales["UnitPrice"]
    return sales


def per_customer(sales):
    """Roll invoice lines up to one row per customer."""
    customers = (
        sales.groupby("CustomerID")
        .agg(
            revenue=("revenue", "sum"),
            invoices=("InvoiceNo", "nunique"),
            first_purchase=("InvoiceDate", "min"),
            last_purchase=("InvoiceDate", "max"),
            country=("Country", "first"),
        )
        .reset_index()
    )
    customers = customers.sort_values("revenue", ascending=False).reset_index(drop=True)
    return customers


def main():
    raw = download_raw()
    sales = clean(raw)
    customers = per_customer(sales)

    os.makedirs("data", exist_ok=True)
    customers.to_csv(OUT, index=False)

    print(f"{len(raw)} raw rows -> {len(sales)} sales rows -> {len(customers)} customers")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
