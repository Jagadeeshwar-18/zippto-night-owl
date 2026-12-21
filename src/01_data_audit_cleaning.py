import os
import pandas as pd

RAW_DIR = os.path.join("data", "raw")
OUT_DIR = os.path.join("data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)

CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}


def parse_to_ist(df: pd.DataFrame) -> pd.Series:
    dt = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
    utc_mask = df["source_system"] == "legacy_pos"
    ist_mask = df["source_system"] == "app"
    dt.loc[utc_mask] = (
        pd.to_datetime(df.loc[utc_mask, "created_at"], utc=True)
        .dt.tz_convert("Asia/Kolkata")
        .dt.tz_localize(None)
    )
    dt.loc[ist_mask] = pd.to_datetime(df.loc[ist_mask, "created_at"])
    return dt


def main():
    orders = pd.read_csv(os.path.join(RAW_DIR, "orders.csv"), low_memory=False)
    stores = pd.read_csv(os.path.join(RAW_DIR, "stores.csv"))
    print(f"Raw rows: {len(orders):,} | Unique order_ids: {orders['order_id'].nunique():,}")

    # 1. Standardize timestamps (UTC -> IST for legacy_pos)
    orders["created_at_ist"] = parse_to_ist(orders)
    legacy_mask = orders["source_system"] == "legacy_pos"
    raw_legacy = pd.to_datetime(orders.loc[legacy_mask, "created_at"].str.replace("Z", "", regex=False))
    date_shifted = (raw_legacy.dt.date != orders.loc[legacy_mask, "created_at_ist"].dt.date).sum()
    print(f"legacy_pos (UTC) rows: {legacy_mask.sum():,} | Date shifted: {date_shifted:,}")

    # 2. Standardize city spellings
    canonical = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
    non_canon = (~orders["city"].isin(canonical)).sum()
    orders["city"] = orders["city"].str.strip().str.lower().map(CITY_MAP)
    assert orders["city"].isna().sum() == 0, "Unmapped city found!"
    print(f"Non-canonical city rows normalized: {non_canon:,}")

    # 3. Deduplicate on order_id AFTER standardization
    dup_rows = orders.duplicated(subset=["order_id"]).sum()
    exact_dups = orders.duplicated().sum()
    df = orders.sort_values(["order_id", "source_system"]).drop_duplicates(subset=["order_id"], keep="first").copy()
    print(f"Duplicates dropped: {dup_rows:,} (exact: {exact_dups:,}, cross-system: {dup_rows - exact_dups:,})")

    # 4. Drop QA test orders
    test_cnt = int(df["is_test"].sum())
    df = df[~df["is_test"]].copy()
    print(f"Test orders dropped: {test_cnt:,}")

    # 5. Collapse negative refund rows (-R) onto original delivered order
    refunds = df[df["status"] == "REFUNDED"].copy()
    refunds["orig_order_id"] = refunds["order_id"].str.replace(r"-R$", "", regex=True)
    refund_agg = refunds.groupby("orig_order_id", as_index=False).agg(
        refund_gmv=("gmv", lambda s: -s.sum()),
        refund_count=("order_id", "count"),
    )
    clean = df[df["status"] != "REFUNDED"].copy()
    clean = clean.merge(refund_agg, left_on="order_id", right_on="orig_order_id", how="left")
    clean["refund_gmv"] = clean["refund_gmv"].fillna(0.0)
    clean["is_refunded"] = clean["refund_count"].fillna(0) > 0
    clean.drop(columns=["orig_order_id", "refund_count"], inplace=True)

    # Verify against stores
    check = clean.merge(stores[["store_id", "city"]], on="store_id", suffixes=("", "_store"))
    assert (check["city"] != check["city_store"]).sum() == 0, "City mismatch vs stores!"

    print(
        f"Clean base orders: {len(clean):,} | "
        f"DELIVERED: {(clean['status'] == 'DELIVERED').sum():,} | "
        f"CANCELLED: {(clean['status'] == 'CANCELLED').sum():,}"
    )
    out_path = os.path.join(OUT_DIR, "orders_clean.pkl")
    clean.to_pickle(out_path)
    print(f"Saved -> {out_path}")


if __name__ == "__main__":
    main()
