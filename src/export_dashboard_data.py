import json
import os
import pandas as pd

PROC_DIR = os.path.join("data", "processed")


def main():
    deliv = pd.read_pickle(os.path.join(PROC_DIR, "delivered_ue.pkl"))

    cube = deliv.groupby(["week_num", "city", "hour_band", "experiment_group"], as_index=False).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        refund_gmv=("refund_gmv", "sum"),
        discount=("discount", "sum"),
        delivery_fee=("delivery_fee", "sum"),
        net_rev=("net_rev_gross", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        pkg_cost=("packaging_cost", "sum"),
        store_cost=("night_store_cost_alloc", "sum"),
        cm_gross=("cm_gross", "sum"),
        cm_ref22=("cm_ref22", "sum"),
        on_time_cnt=("on_time", "sum"),
        refund_cnt=("is_refunded", "sum"),
    )

    rep_slice = deliv.groupby(["city", "hour_band", "experiment_group", "customer_id"]).size().reset_index(name="n")
    rep = rep_slice.groupby(["city", "hour_band", "experiment_group"], as_index=False).agg(
        buyers=("customer_id", "nunique"),
        repeat_buyers=("n", lambda s: int((s >= 2).sum())),
    )

    night = deliv[deliv["is_night"]]
    stores = night.groupby(["store_id", "city", "experiment_group"], as_index=False).agg(
        orders=("order_id", "count"),
        gmv=("gmv", "sum"),
        cm_gross=("cm_gross", "sum"),
        on_time_cnt=("on_time", "sum"),
    )

    payload = {
        "cube": cube.round(2).to_dict(orient="records"),
        "rep": rep.to_dict(orient="records"),
        "stores": stores.round(2).to_dict(orient="records"),
        "meta": {
            "n_treat_users": 21098,
            "n_ctrl_users": 20902,
            "weekly_forecast": [
                {"week": "W9", "actual": 3946, "linear": None, "flat": None},
                {"week": "W10", "actual": 3766, "linear": None, "flat": None},
                {"week": "W11", "actual": 3791, "linear": None, "flat": None},
                {"week": "W12", "actual": 3560, "linear": None, "flat": None},
                {"week": "W13", "actual": 3538, "linear": None, "flat": None},
                {"week": "W14", "actual": 3637, "linear": None, "flat": None},
                {"week": "W15", "actual": 3567, "linear": None, "flat": None},
                {"week": "W16", "actual": 3538, "linear": None, "flat": None},
                {"week": "W17", "actual": None, "linear": 3436, "flat": 3570},
                {"week": "W18", "actual": None, "linear": 3384, "flat": 3570},
                {"week": "W19", "actual": None, "linear": 3332, "flat": 3570},
                {"week": "W20", "actual": None, "linear": 3281, "flat": 3570},
            ],
        },
    }

    out_path = os.path.join(PROC_DIR, "dashboard_data.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    print(f"Saved {out_path} ({os.path.getsize(out_path)/1024:.1f} KB)")


if __name__ == "__main__":
    main()
