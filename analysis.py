"""
analysis.py - which customers carry this retailer's revenue?

The question
------------
A wholesale gift retailer sells to a few thousand accounts. Before spending money
on marketing or account management, the useful question is: how concentrated is the
revenue, and which accounts are worth protecting?

Input:  data/customers_2011.csv   (one row per customer)
Output: outputs/segments.csv      (customers and revenue per RFM segment)
        outputs/pareto.csv        (revenue share by customer decile)
        outputs/summary.md        (the numbers quoted in the README)
        outputs/*.png             (three charts)

Run:  python analysis.py
"""
import os

import matplotlib

matplotlib.use("Agg")  # we only save PNG files, so no screen is needed
import matplotlib.pyplot as plt
import pandas as pd

DATA = os.path.join("data", "customers_2011.csv")
OUT = "outputs"

# The dataset ends on 9 December 2011; recency is measured from a day after that.
SNAPSHOT = pd.Timestamp("2011-12-10")


def load_customers():
    customers = pd.read_csv(DATA, parse_dates=["first_purchase", "last_purchase"])
    customers["recency_days"] = (SNAPSHOT - customers["last_purchase"]).dt.days
    return customers


def pareto(customers):
    """Revenue share held by the top 1%, 5%, 10%, 20% of customers, by decile."""
    ordered = customers.sort_values("revenue", ascending=False).reset_index(drop=True)
    ordered["rank"] = ordered.index + 1
    ordered["cumulative_share"] = ordered["revenue"].cumsum() / ordered["revenue"].sum()

    rows = []
    for decile in range(1, 11):
        cutoff = int(len(ordered) * decile / 10)
        rows.append(
            {
                "top_percent": decile * 10,
                "customers": cutoff,
                "revenue_share": ordered.loc[cutoff - 1, "cumulative_share"],
            }
        )
    return pd.DataFrame(rows), ordered


def segment(customers):
    """Split customers into four groups using recency, frequency and value."""
    frame = customers.copy()

    # Score each dimension in quarters: 4 is the best quarter.
    frame["r_score"] = pd.qcut(frame["recency_days"], 4, labels=[4, 3, 2, 1]).astype(int)
    frame["f_score"] = pd.qcut(frame["invoices"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
    frame["m_score"] = pd.qcut(frame["revenue"], 4, labels=[1, 2, 3, 4]).astype(int)

    def name(row):
        if row["f_score"] >= 3 and row["r_score"] >= 3:
            return "Loyal, buying recently"
        if row["m_score"] == 4 and row["r_score"] <= 2:
            return "Big but gone quiet"
        if row["f_score"] == 1:
            return "One-off buyer"
        return "Occasional"

    frame["segment"] = frame.apply(name, axis=1)
    return frame


def main():
    os.makedirs(OUT, exist_ok=True)
    customers = load_customers()
    deciles, ordered = pareto(customers)
    customers = segment(customers)

    deciles.to_csv(os.path.join(OUT, "pareto.csv"), index=False)

    segments = (
        customers.groupby("segment")
        .agg(
            customers=("CustomerID", "count"),
            revenue=("revenue", "sum"),
            median_revenue=("revenue", "median"),
            median_recency_days=("recency_days", "median"),
        )
        .reset_index()
    )
    segments["revenue_share"] = segments["revenue"] / segments["revenue"].sum()
    segments = segments.sort_values("revenue", ascending=False)
    segments.to_csv(os.path.join(OUT, "segments.csv"), index=False)

    total_revenue = customers["revenue"].sum()
    top_1 = deciles.loc[deciles["top_percent"] == 10, "revenue_share"].iloc[0]
    top_20 = deciles.loc[deciles["top_percent"] == 20, "revenue_share"].iloc[0]
    one_off = customers[customers["invoices"] == 1]
    big_quiet = segments[segments["segment"] == "Big but gone quiet"].iloc[0]

    summary = f"""# Online retail: who carries the revenue?

Customers with at least one real sale: {len(customers):,}
Revenue in the period: {total_revenue:,.0f}

## Concentration

- The top 10% of customers hold {top_1:.1%} of revenue
- The top 20% of customers hold {top_20:.1%} of revenue
- Customers with a single invoice: {len(one_off):,} ({len(one_off) / len(customers):.1%} of the base),
  {one_off['revenue'].sum() / total_revenue:.1%} of revenue

## Segments

{segments[['segment', 'customers', 'revenue', 'revenue_share', 'median_recency_days']].to_string(index=False)}

The "big but gone quiet" group is {int(big_quiet['customers'])} customers holding
{big_quiet['revenue_share']:.1%} of revenue, with a median of {big_quiet['median_recency_days']:.0f} days
since their last order.
"""
    with open(os.path.join(OUT, "summary.md"), "w", encoding="utf-8") as handle:
        handle.write(summary)
    print(summary)

    # Chart 1: the Pareto curve.
    fig, ax = plt.subplots(figsize=(7, 4.5))
    share_of_customers = ordered["rank"] / len(ordered)
    ax.plot(share_of_customers, ordered["cumulative_share"], color="#0f766e", linewidth=2)
    ax.plot([0, 1], [0, 1], linestyle="--", color="#9ca3af", linewidth=1, label="If revenue were spread evenly")
    ax.axvline(0.2, color="#b91c1c", linestyle=":", linewidth=1)
    ax.set_title("Revenue concentration across customers")
    ax.set_xlabel("Share of customers, largest first")
    ax.set_ylabel("Share of revenue")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "pareto.png"), dpi=150)
    plt.close(fig)

    # Chart 2: revenue by segment.
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.barh(segments["segment"], segments["revenue_share"] * 100, color="#0f766e")
    ax.set_title("Share of revenue by customer segment")
    ax.set_xlabel("% of revenue")
    ax.invert_yaxis()
    for index, value in enumerate(segments["revenue_share"] * 100):
        ax.text(value + 0.5, index, f"{value:.0f}%", va="center")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "segment_revenue.png"), dpi=150)
    plt.close(fig)

    # Chart 3: how many customers in each segment, for contrast.
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.barh(segments["segment"], segments["customers"], color="#1f77b4")
    ax.set_title("Number of customers by segment")
    ax.set_xlabel("Customers")
    ax.invert_yaxis()
    for index, value in enumerate(segments["customers"]):
        ax.text(value + 5, index, str(int(value)), va="center")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "segment_customers.png"), dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
