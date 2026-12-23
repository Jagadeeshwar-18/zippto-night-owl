import os
import numpy as np
import pandas as pd
from scipy import stats

RAW_DIR = os.path.join("data", "raw")
PROC_DIR = os.path.join("data", "processed")


def ab_test(t, c, label: str):
    t = np.asarray(t, dtype=float)
    c = np.asarray(c, dtype=float)
    mt, mc = t.mean(), c.mean()
    diff = mt - mc
    rel = (diff / mc * 100) if mc != 0 else np.nan
    se = np.sqrt(t.var(ddof=1) / len(t) + c.var(ddof=1) / len(c))
    ci_lo, ci_hi = diff - 1.96 * se, diff + 1.96 * se
    _, p_val = stats.ttest_ind(t, c, equal_var=False)
    print(
        f"{label:28s} | T={mt:8.4f} | C={mc:8.4f} | "
        f"Diff={diff:+8.4f} ({rel:+6.2f}%) | 95%CI=[{ci_lo:+.4f}, {ci_hi:+.4f}] | p={p_val:.3e}"
    )


def main():
    exp = pd.read_csv(os.path.join(RAW_DIR, "experiment_assignment.csv"))
    customers = pd.read_csv(os.path.join(RAW_DIR, "customers.csv"))
    deliv = pd.read_pickle(os.path.join(PROC_DIR, "delivered_ue.pkl"))

    # 1. Sample Ratio Mismatch (SRM) check
    counts = exp["experiment_group"].value_counts()
    n_t = int(counts.get("free_delivery", 0))
    n_c = int(counts.get("control", 0))
    chi2_srm, p_srm = stats.chisquare([n_t, n_c], [len(exp) / 2, len(exp) / 2])
    print("=== 1. RANDOMIZATION & SRM CHECK ===")
    print(f"free_delivery={n_t:,} ({n_t/len(exp)*100:.2f}%) | control={n_c:,} ({n_c/len(exp)*100:.2f}%) | chi2={chi2_srm:.3f}, p={p_srm:.4f}")

    ec = exp.merge(customers[["customer_id", "city"]], on="customer_id")
    chi2_city, p_city, _, _ = stats.chi2_contingency(pd.crosstab(ec["city"], ec["experiment_group"]))
    print(f"City balance: chi2={chi2_city:.3f}, p={p_city:.4f}")

    # 2. Pre-period balance (Weeks 1-8)
    pre_d = deliv[~deliv["is_post_launch"]]
    pre_u = exp[["customer_id", "experiment_group"]].merge(
        pre_d.groupby("customer_id").agg(pre_orders=("order_id", "count"), pre_gmv=("gmv", "sum")).reset_index(),
        on="customer_id",
        how="left",
    ).fillna(0.0)
    pre_u["pre_active"] = (pre_u["pre_orders"] > 0).astype(int)
    print("\n=== 2. PRE-PERIOD BALANCE (WEEKS 1-8) ===")
    for col in ["pre_active", "pre_orders", "pre_gmv"]:
        ab_test(
            pre_u.loc[pre_u["experiment_group"] == "free_delivery", col],
            pre_u.loc[pre_u["experiment_group"] == "control", col],
            col,
        )

    # 3. Post-launch night ITT readout (all 42,000 assigned users)
    post_d = deliv[deliv["is_post_launch"]].copy()
    post_n = post_d[post_d["is_night"]].copy()

    u_n = exp[["customer_id", "experiment_group"]].merge(
        post_n.groupby("customer_id").agg(
            night_orders=("order_id", "count"),
            night_gmv=("gmv", "sum"),
            night_cm=("cm_gross", "sum"),
        ).reset_index(),
        on="customer_id",
        how="left",
    ).fillna(0.0)
    u_n["night_converted"] = (u_n["night_orders"] > 0).astype(int)
    tm = u_n["experiment_group"] == "free_delivery"
    cm = u_n["experiment_group"] == "control"

    print("\n=== 3. POST-LAUNCH NIGHT EXPERIMENT (ITT, N=42,000) ===")
    ab_test(u_n.loc[tm, "night_converted"], u_n.loc[cm, "night_converted"], "Night Conversion (ITT)")
    ab_test(u_n.loc[tm, "night_orders"], u_n.loc[cm, "night_orders"], "Night Orders/User (ITT)")
    ab_test(u_n.loc[tm, "night_gmv"], u_n.loc[cm, "night_gmv"], "Night GMV/User (ITT)")
    ab_test(u_n.loc[tm, "night_cm"], u_n.loc[cm, "night_cm"], "Night CM/User (ITT)")

    print("\n=== 4. BUYER-LEVEL & ORDER-LEVEL METRICS ===")
    ab_test(u_n.loc[tm & (u_n["night_orders"] > 0), "night_orders"], u_n.loc[cm & (u_n["night_orders"] > 0), "night_orders"], "Night Freq/Buyer")
    no_t = post_n[post_n["experiment_group"] == "free_delivery"]
    no_c = post_n[post_n["experiment_group"] == "control"]
    ab_test(no_t["gmv"], no_c["gmv"], "Night AOV/Order")
    ab_test(no_t["cm_gross"], no_c["cm_gross"], "Night CM/Order")

    # Day + Total halo check
    u_all = exp[["customer_id", "experiment_group"]].merge(
        post_d.groupby("customer_id").agg(
            day_orders=("is_night", lambda s: (~s).sum()),
            total_cm=("cm_gross", "sum"),
        ).reset_index(),
        on="customer_id",
        how="left",
    ).fillna(0.0)
    print("\n=== 5. DAYTIME & TOTAL CM IMPACT (ITT) ===")
    ab_test(u_all.loc[u_all["experiment_group"] == "free_delivery", "day_orders"], u_all.loc[u_all["experiment_group"] == "control", "day_orders"], "Day Orders/User (ITT)")
    ab_test(u_all.loc[u_all["experiment_group"] == "free_delivery", "total_cm"], u_all.loc[u_all["experiment_group"] == "control", "total_cm"], "Total CM/User (ITT)")

    # 4. Novelty decay across Weeks 9-16
    print("\n=== 6. WEEKLY NOVELTY EFFECT DECAY (W9-W16) ===")
    wk = post_n.groupby(["week_num", "experiment_group"]).agg(
        orders=("order_id", "count"),
        users=("customer_id", "nunique"),
        cm=("cm_gross", "mean"),
    ).unstack("experiment_group")
    for w in sorted(post_n["week_num"].unique()):
        ot = int(wk.loc[w, ("orders", "free_delivery")])
        oc = int(wk.loc[w, ("orders", "control")])
        lift = ((ot / n_t) / (oc / n_c) - 1) * 100
        cmt = float(wk.loc[w, ("cm", "free_delivery")])
        cmc = float(wk.loc[w, ("cm", "control")])
        print(f"W{w:2d} | Orders T={ot:4d} C={oc:4d} | Lift={lift:+6.1f}% | CM/ord T=Rs {cmt:+.2f} C=Rs {cmc:+.2f}")


if __name__ == "__main__":
    main()
