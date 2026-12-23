import os
import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")


def main():
    customers = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    deliv = pd.read_pickle(os.path.join(PROC_DIR, "delivered_ue.pkl"))

    post_n = deliv[deliv["is_post_launch"] & deliv["is_night"]]

    # BONUS 1: Do night users order more during the day too? (Pre/Post DiD)
    print("=== BONUS 1: DAYTIME HALO CHECK (DiD) ===")
    night_users = set(post_n["customer_id"].unique())
    pre_day = deliv[(~deliv["is_post_launch"]) & (~deliv["is_night"])].groupby("customer_id").size().rename("pre_day")
    post_day = deliv[deliv["is_post_launch"] & (~deliv["is_night"])].groupby("customer_id").size().rename("post_day")

    cohort = customers[["customer_id"]].copy()
    cohort["is_night_user"] = cohort["customer_id"].isin(night_users)
    cohort = cohort.merge(pre_day, on="customer_id", how="left").merge(post_day, on="customer_id", how="left").fillna(0.0)
    cohort["diff"] = cohort["post_day"] - cohort["pre_day"]

    nu = cohort[cohort["is_night_user"]]
    du = cohort[~cohort["is_night_user"]]
    _, p_did = stats.ttest_ind(nu["diff"], du["diff"], equal_var=False)
    print(f"Night users     (n={len(nu):,}): Pre={nu['pre_day'].mean():.3f} | Post={nu['post_day'].mean():.3f} | Diff={nu['diff'].mean():+.3f}")
    print(f"Non-night users (n={len(du):,}): Pre={du['pre_day'].mean():.3f} | Post={du['post_day'].mean():.3f} | Diff={du['diff'].mean():+.3f}")
    print(f"DiD estimate: {nu['diff'].mean() - du['diff'].mean():+.3f} day orders/user (p={p_did:.3e})")

    # BONUS 2: 4-week night demand forecast (Weeks 17-20)
    print("\n=== BONUS 2: 4-WEEK NIGHT DEMAND FORECAST (W17-W20) ===")
    wk_tot = post_n.groupby("week_num")["order_id"].count()
    x = wk_tot.index.values.astype(float)
    y = wk_tot.values.astype(float)
    slope, intercept, r_val, p_val, _ = stats.linregress(x, y)
    print(f"Weekly Night Orders (W9-W16): {list(zip(x.astype(int), y.astype(int)))}")
    print(f"Linear trend: slope={slope:+.1f} orders/wk | R2={r_val**2:.3f} | p={p_val:.4f}")

    mean_l4, std_l4 = y[-4:].mean(), y[-4:].std(ddof=1)
    for w in [17, 18, 19, 20]:
        lin = intercept + slope * w
        print(f"W{w}: Linear={lin:,.0f} | Flat Last-4wk Mean={mean_l4:,.0f} (95% band: {mean_l4 - 1.96*std_l4:,.0f} to {mean_l4 + 1.96*std_l4:,.0f})")


if __name__ == "__main__":
    main()
