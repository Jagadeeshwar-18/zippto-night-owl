import json
import os
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")


def main():
    raw = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"), low_memory=False)
    stores = pd.read_csv(os.path.join(RAW_DIR, "stores.csv"))
    exp = pd.read_csv(os.path.join(RAW_DIR, "experiment_assignment.csv"))
    with open(os.path.join(RAW_DIR, "cost_sheet.json")) as f:
        cs = json.load(f)

    deliv = pd.read_pickle(os.path.join(PROC_DIR, "delivered_ue.pkl"))
    sl = deliv[deliv["is_post_launch"]].copy()
    sl_n = sl[sl["is_night"]]
    sl_d = sl[~sl["is_night"]]

    # Store-nights since launch (including zero-order store-nights)
    n_night_stores = int(stores["night_enabled"].sum())
    n_nights = (sl_n["date_ist"].max() - pd.Timestamp("2026-09-28").date()).days + 1
    total_sn_cost = n_night_stores * n_nights * cs["night_store_cost_per_store_per_night_inr"]

    print(f"Q1  Delivered orders (all 16 weeks): {len(deliv):,}")

    q2 = sl.groupby("city").apply(lambda g: (g["gmv"] - g["refund_gmv"]).sum()).sort_values(ascending=False)
    print("\nQ2  Net GMV by city since launch (ranked):")
    for i, (city, val) in enumerate(q2.items(), 1):
        print(f"    {i}. {city}: Rs {val:,.2f}")

    print(f"\nQ3  Night share since launch: {len(sl_n)/len(sl)*100:.2f}% ({len(sl_n):,}/{len(sl):,})")
    print(f"Q4  AOV since launch -> Night: Rs {sl_n['gmv'].mean():.2f} | Day: Rs {sl_d['gmv'].mean():.2f}")
    print(f"Q5  On-time % since launch -> Night: {sl_n['on_time'].mean()*100:.2f}% | Day: {sl_d['on_time'].mean()*100:.2f}%")

    cm_n = (sl_n["net_rev_gross"].sum() - sl_n["rider_cost_per_order"].sum() - len(sl_n)*cs["packaging_cost_per_order"] - total_sn_cost) / len(sl_n)
    cm_d = (sl_d["net_rev_gross"].sum() - sl_d["rider_cost_per_order"].sum() - len(sl_d)*cs["packaging_cost_per_order"]) / len(sl_d)
    print(f"Q6  CM/order since launch -> Night: Rs {cm_n:.2f} | Day: Rs {cm_d:.2f}")

    city_sn = stores[stores["night_enabled"]].groupby("city").size() * n_nights
    city_cm = {}
    for city in sorted(sl_n["city"].unique()):
        g = sl_n[sl_n["city"] == city]
        sc = city_sn[city] * cs["night_store_cost_per_store_per_night_inr"]
        city_cm[city] = (g["net_rev_gross"].sum() - g["rider_cost_per_order"].sum() - len(g)*cs["packaging_cost_per_order"] - sc) / len(g)
    worst_city = min(city_cm, key=city_cm.get)
    print(f"Q7  Most negative CM/night order: {worst_city} (Rs {city_cm[worst_city]:.2f}) | All: { {k: round(v, 2) for k, v in city_cm.items()} }")

    nb = sl_n.groupby("customer_id").size()
    print(f"Q8  Night repeat rate: {(nb >= 2).mean()*100:.2f}% ({(nb >= 2).sum():,}/{len(nb):,})")
    print(f"Q9  Refund rate (refunded GMV / GMV) -> Night: {sl_n['refund_gmv'].sum()/sl_n['gmv'].sum()*100:.2f}% | Day: {sl_d['refund_gmv'].sum()/sl_d['gmv'].sum()*100:.2f}%")

    q10 = int(raw.duplicated(subset=["order_id"]).sum())
    q11 = int(raw["created_at"].astype(str).str.endswith("Z").sum())
    print(f"Q10 Duplicate order rows removed: {q10:,}")
    print(f"Q11 Raw rows stamped in UTC: {q11:,}")

    n_t = (exp["experiment_group"] == "free_delivery").sum()
    n_c = (exp["experiment_group"] == "control").sum()
    o_t = (sl_n["experiment_group"] == "free_delivery").sum()
    o_c = (sl_n["experiment_group"] == "control").sum()
    r_t, r_c = o_t / n_t, o_c / n_c
    print(f"Q12 Experiment -> Free: {r_t:.4f} ({o_t:,}/{n_t:,}) | Control: {r_c:.4f} ({o_c:,}/{n_c:,}) | Lift: {(r_t/r_c - 1)*100:+.2f}%")


if __name__ == "__main__":
    main()

