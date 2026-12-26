"""E-commerce sales and customer analytics (simulated data)."""

import sqlite3
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 20)

DB_FILE = "sales.db"
SEED = 42


def generate_data(n_customers=1000, n_orders=6000, seed=SEED):
    # all data here is simulated
    rng = np.random.default_rng(seed)

    customers = pd.DataFrame({
        "customer_id": np.arange(1, n_customers + 1),
        "region": rng.choice(["North", "South", "East", "West"], n_customers,
                             p=[0.28, 0.30, 0.17, 0.25]),
        "age_group": rng.choice(["18-24", "25-34", "35-44", "45+"], n_customers,
                                p=[0.25, 0.40, 0.22, 0.13]),
    })

    price_range = {
        "Electronics": (3000, 40000),
        "Fashion": (500, 4000),
        "Home & Kitchen": (400, 6000),
        "Beauty": (200, 2500),
        "Books": (150, 800),
    }
    rows = []
    pid = 1
    for cat, (lo, hi) in price_range.items():
        for i in range(1, 9):
            rows.append((pid, f"{cat} Product {i}", cat, int(rng.integers(lo, hi))))
            pid += 1
    products = pd.DataFrame(rows, columns=["product_id", "product_name",
                                           "category", "price"])

    # skewed activity so a few customers order far more than the rest
    activity = rng.gamma(shape=0.6, scale=1.0, size=n_customers)
    cust_ids = rng.choice(customers["customer_id"], n_orders,
                          p=activity / activity.sum())

    cat_weight = products["category"].map({"Electronics": 0.15, "Fashion": 0.30,
                                           "Home & Kitchen": 0.22, "Beauty": 0.20,
                                           "Books": 0.13})
    prod_ids = rng.choice(products["product_id"], n_orders,
                          p=(cat_weight / cat_weight.sum()).to_numpy())

    days = pd.date_range("2025-01-01", "2025-12-31", freq="D")
    month_w = np.array([1.0, 0.9, 0.95, 0.95, 1.0, 0.9, 0.9, 1.05, 1.1, 1.6, 1.9, 1.6])
    day_w = month_w[days.month - 1] * np.where(days.dayofweek >= 5, 1.15, 1.0)
    order_dates = rng.choice(days, n_orders, p=day_w / day_w.sum())

    discount = rng.choice([0, 5, 10, 15, 20], n_orders, p=[0.40, 0.15, 0.20, 0.15, 0.10])
    quantity = 1 + rng.poisson(0.25 + 0.03 * discount)

    orders = pd.DataFrame({
        "order_id": np.arange(1, n_orders + 1),
        "customer_id": cust_ids,
        "product_id": prod_ids,
        "order_date": pd.to_datetime(order_dates).strftime("%Y-%m-%d"),
        "quantity": quantity,
        "discount_pct": discount,
    })
    orders = orders.merge(products[["product_id", "price"]], on="product_id")
    orders["order_value"] = (orders["price"] * orders["quantity"]
                             * (1 - orders["discount_pct"] / 100)).round(2)
    orders = (orders.drop(columns="price")
                    .sort_values("order_id").reset_index(drop=True))

    return customers, products, orders


def load_to_sql(customers, products, orders):
    conn = sqlite3.connect(DB_FILE)
    customers.to_sql("customers", conn, if_exists="replace", index=False)
    products.to_sql("products", conn, if_exists="replace", index=False)
    orders.to_sql("orders", conn, if_exists="replace", index=False)
    return conn


QUERIES = {
    "Q1. Headline KPIs": """
        SELECT COUNT(*)                        AS orders,
               COUNT(DISTINCT customer_id)     AS customers,
               ROUND(SUM(order_value))         AS revenue_inr,
               ROUND(AVG(order_value))         AS avg_order_value
        FROM orders;
    """,

    "Q2. Monthly revenue and month-over-month growth": """
        WITH monthly AS (
            SELECT strftime('%Y-%m', order_date) AS month,
                   SUM(order_value)              AS revenue
            FROM orders
            GROUP BY month
        )
        SELECT month,
               ROUND(revenue) AS revenue,
               ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
                     / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct
        FROM monthly
        ORDER BY month;
    """,

    "Q3. Category performance": """
        SELECT p.category,
               COUNT(*)                         AS orders,
               ROUND(SUM(o.order_value))        AS revenue,
               ROUND(100.0 * SUM(o.order_value)
                     / (SELECT SUM(order_value) FROM orders), 1) AS revenue_share_pct,
               ROUND(AVG(o.discount_pct), 1)    AS avg_discount_pct
        FROM orders o
        JOIN products p ON o.product_id = p.product_id
        GROUP BY p.category
        ORDER BY revenue DESC;
    """,

    "Q4. Top 2 products in each category": """
        WITH ranked AS (
            SELECT p.category, p.product_name,
                   SUM(o.order_value) AS revenue,
                   RANK() OVER (PARTITION BY p.category
                                ORDER BY SUM(o.order_value) DESC) AS rnk
            FROM orders o
            JOIN products p ON o.product_id = p.product_id
            GROUP BY p.category, p.product_name
        )
        SELECT category, product_name, ROUND(revenue) AS revenue, rnk
        FROM ranked
        WHERE rnk <= 2
        ORDER BY category, rnk;
    """,

    "Q5. Regional performance": """
        SELECT c.region,
               COUNT(DISTINCT o.customer_id)   AS customers,
               COUNT(*)                        AS orders,
               ROUND(SUM(o.order_value))       AS revenue,
               ROUND(SUM(o.order_value) / COUNT(DISTINCT o.customer_id)) AS revenue_per_customer
        FROM orders o
        JOIN customers c ON o.customer_id = c.customer_id
        GROUP BY c.region
        ORDER BY revenue DESC;
    """,

    "Q6. Impact of discounts": """
        SELECT discount_pct,
               COUNT(*)                     AS orders,
               ROUND(AVG(quantity), 2)      AS avg_quantity,
               ROUND(AVG(order_value))      AS avg_order_value
        FROM orders
        GROUP BY discount_pct
        ORDER BY discount_pct;
    """,

    "Q7. One-time vs repeat customers": """
        WITH per_customer AS (
            SELECT customer_id, COUNT(*) AS n_orders, SUM(order_value) AS spend
            FROM orders
            GROUP BY customer_id
        )
        SELECT CASE WHEN n_orders = 1 THEN '1 order (one-time)'
                    WHEN n_orders <= 3 THEN '2-3 orders'
                    ELSE '4+ orders (loyal)' END AS customer_type,
               COUNT(*)                                     AS customers,
               ROUND(100.0 * SUM(spend) / (SELECT SUM(order_value) FROM orders), 1) AS revenue_share_pct
        FROM per_customer
        GROUP BY customer_type
        ORDER BY customers DESC;
    """,
}


def run_sql(conn):
    results = {}
    for title, query in QUERIES.items():
        df = pd.read_sql_query(query, conn)
        results[title] = df
        print(f"\n--- {title} ---")
        print(df.to_string(index=False))
    return results


def rfm_analysis(orders):
    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    snapshot = orders["order_date"].max() + pd.Timedelta(days=1)

    rfm = orders.groupby("customer_id").agg(
        recency=("order_date", lambda d: (snapshot - d.max()).days),
        frequency=("order_id", "count"),
        monetary=("order_value", "sum"),
    )

    # score 1 (worst) to 5 (best); rank first so ties don't break qcut
    rfm["R"] = pd.qcut(rfm["recency"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)

    conditions = [
        (rfm["R"] >= 4) & (rfm["F"] >= 4),
        (rfm["R"] >= 3) & (rfm["F"] >= 3),
        (rfm["R"] <= 2) & (rfm["F"] >= 3),
        (rfm["R"] <= 2),
    ]
    labels = ["Champions", "Loyal", "At Risk", "Lost / Inactive"]
    rfm["segment"] = np.select(conditions, labels, default="Potential")

    summary = (rfm.groupby("segment")
                  .agg(customers=("monetary", "size"),
                       avg_recency_days=("recency", "mean"),
                       avg_orders=("frequency", "mean"),
                       total_revenue=("monetary", "sum"))
                  .round(1))
    summary["revenue_share_pct"] = (100 * summary["total_revenue"]
                                    / summary["total_revenue"].sum()).round(1)
    summary = summary.sort_values("total_revenue", ascending=False)

    print("\nRFM customer segments")
    print(summary.to_string())
    return rfm, summary


def extra_insights(orders, rfm):
    orders = orders.copy()
    orders["order_date"] = pd.to_datetime(orders["order_date"])
    total = orders["order_value"].sum()

    spend = np.sort(rfm["monetary"].to_numpy())[::-1]
    top20 = spend[: int(len(spend) * 0.2)].sum() / spend.sum() * 100
    q4 = orders.loc[orders["order_date"].dt.month >= 10, "order_value"].sum() / total * 100

    disc = orders.assign(discounted=orders["discount_pct"] > 0).groupby("discounted").agg(
        orders=("order_id", "count"), avg_qty=("quantity", "mean"),
        avg_order_value=("order_value", "mean")).round(2)

    print("\nKey insights")
    print(f"Top 20% of customers generate {top20:.1f}% of revenue")
    print(f"Oct-Dec contributes {q4:.1f}% of annual revenue")
    print(disc.to_string())


def make_charts(results, rfm_summary):
    monthly = results["Q2. Monthly revenue and month-over-month growth"]
    cat = results["Q3. Category performance"]

    fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))

    ax[0].plot(monthly["month"], monthly["revenue"] / 1e5, marker="o")
    ax[0].set_title("Monthly revenue (INR lakh)")
    ax[0].tick_params(axis="x", rotation=60)
    ax[0].grid(alpha=0.3)

    ax[1].barh(cat["category"], cat["revenue"] / 1e5, color="#2b6cb0")
    ax[1].invert_yaxis()
    ax[1].set_title("Revenue by category (INR lakh)")

    ax[2].bar(rfm_summary.index, rfm_summary["customers"], color="#2f855a")
    ax[2].set_title("Customers per RFM segment")
    ax[2].tick_params(axis="x", rotation=20)

    plt.tight_layout()
    plt.savefig("dashboard.png", dpi=150)
    print("\nSaved dashboard.png")


if __name__ == "__main__":
    customers, products, orders = generate_data()
    orders.to_csv("orders.csv", index=False)

    conn = load_to_sql(customers, products, orders)
    results = run_sql(conn)
    conn.close()

    rfm, rfm_summary = rfm_analysis(orders)
    rfm.to_csv("rfm_segments.csv")
    extra_insights(orders, rfm)
    make_charts(results, rfm_summary)
