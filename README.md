# Online retail: which customers carry the revenue?

A UK online gift retailer's invoices for one year, used to answer a question every
account manager has to answer before spending money: **how concentrated is the
revenue, and which accounts are worth protecting?**

![Revenue concentration: the top 10% of customers hold 61% of it.](outputs/pareto.png)

*Where the revenue sits: the pareto curve from the analysis.*

## The short answer

The revenue is very concentrated, and a meaningful block of it has gone quiet.

- **4,338 customers** produced **8,911,408** of revenue between December 2010 and
  December 2011.
- The **top 10% of customers hold 61.3%** of revenue; the **top 20% hold 74.6%**.
  Losing a handful of accounts would hurt far more than losing a thousand small ones.
- **1,493 customers (34.4%) bought only once**, and together they are just 6.9% of
  revenue.
- Splitting the base by recency, frequency and value leaves a group of **235 customers
  who are big but have gone quiet**: 9.8% of revenue, median 81 days since their last
  order. That is the group worth a phone call before any acquisition campaign.

## The data

- **Source:** UCI Machine Learning Repository, [Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail)
  (dataset 352), licensed CC BY 4.0. Invoice lines from a UK online retailer,
  1 December 2010 to 9 December 2011.
- **What counts as a sale:** a known customer, a positive quantity and a positive price.
  That drops 541,909 raw rows to 397,884 sale lines, because 135,080 lines have no
  customer attached and 9,288 are cancellations.
- **Included in the repo:** `data/customers_2011.csv`, one row per customer with revenue,
  invoice count and first/last purchase dates, so the analysis runs without the 23 MB
  download.

## How to run it

```
pip install -r requirements.txt
python analysis.py
```

That prints the numbers and writes the charts and CSVs into `outputs/`.

To rebuild the customer file from the original source (optional, it takes a minute):

```
python fetch_data.py
```

## What each file does

| File | What it does |
|---|---|
| `fetch_data.py` | Downloads the UCI zip, keeps real sales, rolls them up to one row per customer, writes the CSV. |
| `data/customers_2011.csv` | The data the analysis uses: one row per customer. |
| `analysis.py` | Concentration curve, the four segments, the charts and the summary. |
| `outputs/pareto.csv` | Revenue share by customer decile. |
| `outputs/segments.csv` | Customers, revenue and revenue share per segment. |
| `outputs/*.png` | The Pareto curve, revenue by segment, customers by segment. |

## Method

1. Clean the invoice lines: keep rows with a customer id, a positive quantity and a
   positive price, and compute revenue as quantity times price.
2. Roll up to one row per customer: total revenue, number of distinct invoices, first and
   last purchase date.
3. Sort customers by revenue and compute the cumulative share, which gives the
   concentration curve and the top-10% / top-20% figures.
4. Score every customer in quarters on recency (days since last order, measured from
   10 December 2011), frequency (invoices) and monetary value (revenue), and name four
   groups from those scores.

## What I would do with this

- Protect the 235 quiet big accounts first: a personal call costs nothing next to
  acquiring a new customer of that size.
- Treat the one-invoice, low-value group as a separate funnel - they are a third of the
  customer list but a small slice of revenue, so they justify email, not account managers.

## Caveats

- One year of data from one retailer; the concentration is a fact about this business, not
  a law about retail.
- The dataset has no marketing spend, so this says where revenue sits, not what it cost
  to get.
- "Big but gone quiet" is defined by the scores in `analysis.py`, not by the retailer.

## Notes

- The code is plain: a handful of group-bys and one apply, with comments where the
  reasoning is not obvious.
- Charts are written to files rather than shown on screen, so the script runs on a machine
  with no display.
