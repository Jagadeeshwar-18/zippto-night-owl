import json
import os
import numpy as np
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")


def hour_band(h: int) -> str:
    if 0 <= h < 4:
        return "00-04 Night"
    if 4 <= h < 6:
        return "04-06 Early"
    if 6 <= h < 12:
        return "06-12 Morning"
    if 12 <= h < 18:
        return "12-18 Afternoon"
    if 18 <= h < 22:
        return "18-22 Evening"
    return "22-00 Late"


def main():
    orders = pd.read_pickle(os.path.join(PROC_DIR, "orders_clean.pkl"))
    stores = pd.read_csv(os.path.join(RAW_DIR, "stores.csv"))
    cost_rider = pd.read_csv(os.path.join(RAW_DIR, "cost_rider_by_hour.csv"))
    exp = pd.read_csv(os.path.join(RAW_DIR, "experiment_assignment.csv"))
    with open(os.path.join(RAW_DIR, "cost_sheet.json")) as f:
        cs = json.load(f)

    gm_rate = cs["gross_margin_on_goods"]
    pkg_cost = cs["packaging_cost_per_order"]
    night_store_cost = cs["night_store_cost_per_store_per_night_inr"]

    df = orders.copy()
    df["date_ist"] = df["created_at_ist"].dt.date
    df["hour_ist"] = df["created_at_ist"].dt.hour
    start_date = pd.Timestamp("2026-08-03")
    df["week_num"] = ((df["created_at_ist"].dt.normalize() - start_date).dt.days // 7) + 1
    df["is_post_launch"] = df["created_at_ist"] >= pd.Timestamp("2026-09-28 00:00:00")
    df["is_night"] = df["hour_ist"].isin([0, 1, 2, 3])
    df["hour_band"] = df["hour_ist"].apply(hour_band)
    df["on_time"] = np.where(
        df["status"] == "DELIVERED",
        (df["delivered_minutes"] <= df["promised_minutes"]).astype(float),
        np.nan,
    )

    df = df.merge(stores[["store_id", "night_enabled"]], on="store_id", how="left")
    df = df.merge(cost_rider, left_on="hour_ist", right_on="hour", how="left")
    df = df.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

    deliv = df[df["status"] == "DELIVERED"].copy()
    deliv["net_rev_gross"] = gm_rate * (deliv["gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    deliv["net_rev_ref22"] = gm_rate * (deliv["gmv"] - deliv["refund_gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    deliv["packaging_cost"] = pkg_cost

    # Allocate Rs 2,300/store-night across delivered night orders on that store-night
    night_mask = deliv["is_night"] & deliv["night_enabled"]
    sn_counts = deliv[night_mask].groupby(["store_id", "date_ist"]).size().rename("sn_orders")
    deliv = deliv.merge(sn_counts, on=["store_id", "date_ist"], how="left")
    deliv["night_store_cost_alloc"] = np.where(night_mask, night_store_cost / deliv["sn_orders"], 0.0)

    deliv["cm1"] = deliv["net_rev_gross"] - deliv["rider_cost_per_order"] - pkg_cost
    deliv["cm_gross"] = deliv["cm1"] - deliv["night_store_cost_alloc"]
    deliv["cm_ref22"] = deliv["net_rev_ref22"] - deliv["rider_cost_per_order"] - pkg_cost - deliv["night_store_cost_alloc"]

    print("=== UNIT ECONOMICS BY HOUR BAND (ALL 16 WEEKS) ===")
    hb = deliv.groupby("hour_band").agg(
        orders=("order_id", "count"),
        aov=("gmv", "mean"),
        net_rev=("net_rev_gross", "mean"),
        rider=("rider_cost_per_order", "mean"),
        store_alloc=("night_store_cost_alloc", "mean"),
        cm1=("cm1", "mean"),
        cm_gross=("cm_gross", "mean"),
        cm_ref22=("cm_ref22", "mean"),
        on_time_pct=("on_time", lambda s: s.mean() * 100),
    )
    print(hb.round(2).to_string())

    print("\n=== NIGHT ORDERS (00-04 IST) BY CITY & BREAK-EVEN ===")
    night_d = deliv[deliv["is_night"]]
    city_n = night_d.groupby("city").agg(
        orders=("order_id", "count"),
        orders_per_sn=("order_id", lambda s: len(s) / (4 * 56)),
        cm1=("cm1", "mean"),
        cm_gross=("cm_gross", "mean"),
        total_cm=("cm_gross", "sum"),
    )
    city_n["breakeven_per_sn"] = night_store_cost / city_n["cm1"]
    print(city_n.round(2).to_string())

    print("\n=== NIGHT BY CITY x EXPERIMENT GROUP ===")
    ce = night_d.groupby(["city", "experiment_group"]).agg(
        orders=("order_id", "count"),
        avg_fee=("delivery_fee", "mean"),
        cm_gross=("cm_gross", "mean"),
        total_cm=("cm_gross", "sum"),
    )
    print(ce.round(2).to_string())

    df.to_pickle(os.path.join(PROC_DIR, "orders_enriched.pkl"))
    deliv.to_pickle(os.path.join(PROC_DIR, "delivered_ue.pkl"))
    print(f"\nSaved -> {PROC_DIR}\\delivered_ue.pkl")


if __name__ == "__main__":
    main()
