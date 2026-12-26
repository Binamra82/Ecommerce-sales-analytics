# E-Commerce Sales & Customer Analytics

An end-to-end analytics project using **Python, NumPy, pandas and SQL (SQLite)**.
It answers business questions about revenue, products, discounts and customers.

> **Data note:** the dataset is **simulated** with NumPy (1,000 customers, 40 products,
> 6,000 orders across 2025, prices in INR). It is not real company data, so the findings
> below show the *method*, and they reflect patterns built into the simulation.

![Dashboard](dashboard.png)

## Business questions
1. How is revenue trending month by month?
2. Which categories, products and regions drive revenue?
3. Do discounts increase order size?
4. Who are the best customers, and who is about to churn?
5. How dependent is revenue on a small group of customers?

## Tools and techniques
| Tool | Used for |
|---|---|
| NumPy | Simulating data, sorting spend, quintile-based conditions (`np.select`) |
| pandas | Cleaning, `groupby`, `merge`, RFM scoring (`qcut`), insights |
| SQL | `JOIN`, `GROUP BY`, CTEs, window functions (`LAG`, `RANK`), `CASE WHEN`, subqueries |
| matplotlib | Dashboard charts |

## Files
- `main.py` – the full project (data generation, SQL queries, RFM, charts)
- `requirements.txt` – Python libraries needed
- `dashboard.png` – 3-panel summary chart
- `orders.csv`, `rfm_segments.csv` – output data
- `sales.db` – SQLite database created when you run the script

## How to run
```
pip install -r requirements.txt
python main.py
```

## Key findings (from the simulated data)
- **KPIs:** 6,000 orders, 776 active customers, revenue about INR 3.65 crore, average order value about INR 6,084.
- **Seasonality:** Oct-Dec (festive season) brings about 40% of annual revenue; October grows about 87% over September.
- **Category concentration:** Electronics earns about 71% of revenue from only about 14% of orders.
- **Discounts:** discounted orders have a higher average quantity (1.59 vs 1.26) and order value (INR 6,254 vs 5,831). Profit margin is not in the data, so this does not prove discounts are profitable.
- **Customer concentration:** the top 20% of customers generate about 65% of revenue.
- **RFM segmentation:** 211 Champions bring about 62% of revenue. 93 "At Risk" customers (previously frequent, now inactive) hold about 8% of revenue.

## Recommendations
1. **Plan inventory and marketing for Oct-Dec**, since it carries about 40% of the year's revenue.
2. **Protect Champions** with loyalty rewards or early access, as they drive most revenue.
3. **Run a win-back campaign for the At Risk segment** (93 customers, average 78 days inactive).
4. **Diversify beyond Electronics** to reduce dependence on one category.
5. **Test discounts carefully:** targeted 10-15% offers raise order size, but check margins before scaling.

## Limitations and next steps
- Simulated data; replace with a real dataset (for example a Kaggle e-commerce dataset) for real insights.
- No cost or margin data, so profitability can't be assessed.
- Next steps: cohort retention analysis, A/B test analysis of discounts, a Power BI or Tableau dashboard.
