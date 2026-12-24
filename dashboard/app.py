import json
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl Dashboard", page_icon="🌙", layout="wide")

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "dashboard_data.json"


@st.cache_data
def load_data():
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
    return (
        pd.DataFrame(raw["cube"]),
        pd.DataFrame(raw["rep"]),
        pd.DataFrame(raw["stores"]),
        raw["meta"],
    )


def answer_question(q: str) -> str:
    s = q.lower()
    if any(k in s for k in ["profit", "money", "margin", "lose", "burn"]):
        return (
            "Night Owl (00–04 IST) loses **₹6.32 lakh overall** (**−₹21.52/order** gross CM; "
            "**−₹24.36/order** if refund-adjusted). Variable CM1 before the ₹2,300/store-night cost is "
            "**+₹48.71/order**. In the **Control group (₹25 fee)**, **Bengaluru (+₹10.58/order)** and "
            "**Mumbai (+₹4.31/order)** are already profitable."
        )
    if any(k in s for k in ["city", "worst", "hyderabad", "gurugram", "bengaluru", "mumbai"]):
        return (
            "**Hyderabad (−₹52.14/order, −₹2.64L)** is the most negative city, closely followed by "
            "**Gurugram (−₹50.65/order, −₹2.65L)** — together they drive **84% of total losses** at "
            "22.6 and 23.4 orders/store-night (half the ~47–48 break-even). "
            "Bengaluru (−₹1.77 overall; +₹10.58 control) and Mumbai (−₹9.41 overall; +₹4.31 control) are near break-even."
        )
    if any(k in s for k in ["experiment", "free", "a/b", "novelty", "lift"]):
        return (
            "SRM passed (`21,098` vs `20,902`, `p = 0.339`). Free delivery lifted night orders/user by "
            "**+14.85%** (`0.7467` vs `0.6501`, `p = 1.66e-10`) via frequency, not conversion (`+0.35 pp`, `p = 0.377`) "
            "or AOV (`+₹0.99`, `p = 0.707`). Weekly lift decayed from **+36.6% (W9) to 0.0% (W16)** while "
            "cutting CM by **−₹24.60/order**."
        )
    if any(k in s for k in ["halo", "day", "habit"]):
        return (
            "No causal daytime halo. Experimental non-night orders/user were flat (`+0.95%`, `p = 0.275`), "
            "and night-buyer DiD was **−0.053 day orders/user** (`p = 0.089`, not significant)."
        )
    if any(k in s for k in ["clean", "data", "utc", "dup", "refund", "test"]):
        return (
            "From **340,249 raw rows** → **325,642 base orders** (**316,981 delivered**): "
            "`102,224` UTC rows converted to IST, `102,359` non-canonical city rows normalized, "
            "`3,702` duplicate `order_id`s removed (`1,133` exact raw + `2,569` cross-system), "
            "`900` QA test orders dropped, and `10,005` refund rows collapsed."
        )
    if any(k in s for k in ["forecast", "predict", "next"]):
        return (
            "4-week night demand forecast (W17–W20): Linear trend (`−51.6 orders/wk`, `R² = 0.705`, `p = 0.009`) "
            "projects **3,436 → 3,281** weekly orders. Flat last-4-week mean is **3,570/wk** (`3,478–3,662`)."
        )
    return "Try asking about: **profitability, worst city, A/B experiment, novelty decay, daytime halo, data cleaning, or 4-week forecast**."


cube, rep, stores, meta = load_data()

st.title("🌙 Zippto Night Owl — Executive Analytics Dashboard")
st.caption("16 Weeks (Aug 3 – Nov 22, 2026) · 316,981 Cleaned Delivered Orders · Night Launch Sep 28 (W9–W16, 00:00–04:00 IST)")

# Sidebar Filters (M5)
with st.sidebar:
    st.header("Filters")
    cities = ["All 4 Cities"] + sorted(cube["city"].unique().tolist())
    sel_city = st.selectbox("City", cities)

    hour_bands = ["All Hour Bands"] + ["00-04 Night", "06-12 Morning", "12-18 Afternoon", "18-22 Evening", "22-00 Late"]
    sel_hb = st.selectbox("Hour Band (IST)", hour_bands, index=1)

    week_opts = ["All Weeks (W1–W16)", "Since Launch (W9–W16)", "Pre-Launch (W1–W8)"] + [f"W{w}" for w in range(1, 17)]
    sel_week = st.selectbox("Week Window", week_opts, index=1)

    exp_opts = ["Both Groups", "control", "free_delivery"]
    sel_exp = st.selectbox("Experiment Group", exp_opts)

    margin_basis = st.radio("Margin Basis", ["Gross CM (cost sheet)", "Refund-Adj CM (22% of refund)"])
    use_ref = "Refund-Adj" in margin_basis

# Apply Filters
df = cube.copy()
r_df = rep.copy()
s_df = stores.copy()

if sel_city != "All 4 Cities":
    df = df[df["city"] == sel_city]
    r_df = r_df[r_df["city"] == sel_city]
    s_df = s_df[s_df["city"] == sel_city]
if sel_hb != "All Hour Bands":
    df = df[df["hour_band"] == sel_hb]
    r_df = r_df[r_df["hour_band"] == sel_hb]
if sel_week == "Since Launch (W9–W16)":
    df = df[df["week_num"] >= 9]
elif sel_week == "Pre-Launch (W1–W8)":
    df = df[df["week_num"] <= 8]
elif sel_week.startswith("W"):
    df = df[df["week_num"] == int(sel_week[1:])]
if sel_exp != "Both Groups":
    df = df[df["experiment_group"] == sel_exp]
    r_df = r_df[r_df["experiment_group"] == sel_exp]
    s_df = s_df[s_df["experiment_group"] == sel_exp]

# KPI Calculations
n_orders = int(df["orders"].sum())
if n_orders == 0:
    st.warning("No orders match the selected filters.")
    st.stop()

gmv = float(df["gmv"].sum())
ref_gmv = float(df["refund_gmv"].sum())
cm_tot = float(df["cm_ref22"].sum() if use_ref else df["cm_gross"].sum())
cm_ord = cm_tot / n_orders
aov = gmv / n_orders
ot_pct = float(df["on_time_cnt"].sum() / n_orders * 100)
buyers = int(r_df["buyers"].sum())
rep_pct = (float(r_df["repeat_buyers"].sum()) / buyers * 100) if buyers else 0.0

c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Orders", f"{n_orders:,}")
c2.metric("GMV", f"₹{gmv/1e7:.2f} Cr" if gmv >= 1e7 else f"₹{gmv:,.0f}")
c3.metric("AOV", f"₹{aov:,.2f}")
c4.metric("Margin / Order", f"₹{cm_ord:+,.2f}", delta=f"Total ₹{cm_tot:,.0f}")
c5.metric("Repeat Rate", f"{rep_pct:.1f}%")
c6.metric("On-Time %", f"{ot_pct:.1f}%")

st.divider()

# Row 1 Charts
col_l, col_r = st.columns(2)

with col_l:
    st.subheader("Contribution Margin Build-Up (₹ / Order)")
    nr = (df["net_rev"].sum() - (0.22 * ref_gmv if use_ref else 0.0)) / n_orders
    rc = -df["rider_cost"].sum() / n_orders
    pc = -df["pkg_cost"].sum() / n_orders
    sc = -df["store_cost"].sum() / n_orders
    fig_wf = go.Figure(
        go.Bar(
            x=["Net Revenue", "Rider Cost", "Packaging", "Night Store Cost", "CM / Order"],
            y=[nr, rc, pc, sc, cm_ord],
            marker_color=["#38bdf8", "#f59e0b", "#a78bfa", "#fb7185", "#10b981" if cm_ord >= 0 else "#f43f5e"],
            text=[f"₹{v:+.1f}" for v in [nr, rc, pc, sc, cm_ord]],
            textposition="outside",
        )
    )
    fig_wf.update_layout(height=340, margin=dict(t=20, b=20, l=20, r=20), yaxis_title="₹ per Order")
    st.plotly_chart(fig_wf, use_container_width=True)

with col_r:
    st.subheader("Night CM / Order by City × Experiment Group")
    nd = cube[cube["hour_band"] == "00-04 Night"].copy()
    if sel_week == "Since Launch (W9–W16)":
        nd = nd[nd["week_num"] >= 9]
    elif sel_week.startswith("W"):
        nd = nd[nd["week_num"] == int(sel_week[1:])]
    cg = nd.groupby(["city", "experiment_group"], as_index=False).agg(
        orders=("orders", "sum"),
        cm=("cm_ref22" if use_ref else "cm_gross", "sum"),
    )
    cg["cm_per_order"] = cg["cm"] / cg["orders"]
    fig_ce = px.bar(
        cg,
        x="city",
        y="cm_per_order",
        color="experiment_group",
        barmode="group",
        color_discrete_map={"control": "#10b981", "free_delivery": "#f43f5e"},
        text_auto="+.1f",
    )
    fig_ce.update_layout(height=340, margin=dict(t=20, b=20, l=20, r=20), yaxis_title="₹ per Order", legend_title="Group")
    st.plotly_chart(fig_ce, use_container_width=True)

# Row 2 Charts
col_l2, col_r2 = st.columns(2)

with col_l2:
    st.subheader("Weekly Experiment Lift: Novelty Effect Decay (W9–W16)")
    nw = cube[(cube["hour_band"] == "00-04 Night") & (cube["week_num"] >= 9)]
    if sel_city != "All 4 Cities":
        nw = nw[nw["city"] == sel_city]
    wk_piv = nw.groupby(["week_num", "experiment_group"])["orders"].sum().unstack(fill_value=0)
    if "free_delivery" in wk_piv.columns and "control" in wk_piv.columns:
        wk_piv["lift_pct"] = ((wk_piv["free_delivery"] / meta["n_treat_users"]) / (wk_piv["control"] / meta["n_ctrl_users"]) - 1) * 100
        fig_nov = px.line(
            x=[f"W{w}" for w in wk_piv.index],
            y=wk_piv["lift_pct"],
            markers=True,
            labels={"x": "Week", "y": "Order Lift vs Control (%)"},
        )
        fig_nov.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_nov.update_layout(height=320, margin=dict(t=20, b=20, l=20, r=20))
        st.plotly_chart(fig_nov, use_container_width=True)

with col_r2:
    st.subheader("4-Week Night Demand Forecast (W17–W20)")
    fc = pd.DataFrame(meta["weekly_forecast"])
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=fc["week"], y=fc["actual"], mode="lines+markers", name="Actual", line=dict(color="#10b981")))
    fig_fc.add_trace(go.Scatter(x=fc["week"], y=fc["linear"], mode="lines+markers", name="Linear (−51.6/wk)", line=dict(color="#f59e0b", dash="dash")))
    fig_fc.add_trace(go.Scatter(x=fc["week"], y=fc["flat"], mode="lines+markers", name="Flat Last-4wk (3,570)", line=dict(color="#a78bfa", dash="dot")))
    fig_fc.update_layout(height=320, margin=dict(t=20, b=20, l=20, r=20), yaxis_title="Weekly Night Orders")
    st.plotly_chart(fig_fc, use_container_width=True)

# Drill-Down Table + Bonus Chat
st.divider()
col_tbl, col_chat = st.columns([1.35, 0.85])

with col_tbl:
    st.subheader("Night Store Drill-Down (00:00–04:00 IST)")
    st_agg = s_df.groupby(["store_id", "city"], as_index=False).agg(
        Orders=("orders", "sum"),
        Total_CM=("cm_gross", "sum"),
        On_Time_Cnt=("on_time_cnt", "sum"),
    )
    st_agg["Orders/Night"] = (st_agg["Orders"] / 56.0).round(1)
    st_agg["CM/Order (₹)"] = (st_agg["Total_CM"] / st_agg["Orders"]).round(2)
    st_agg["Total CM (₹)"] = st_agg["Total_CM"].round(0)
    st_agg["On-Time %"] = (st_agg["On_Time_Cnt"] / st_agg["Orders"] * 100).round(1)
    st.dataframe(
        st_agg[["store_id", "city", "Orders", "Orders/Night", "CM/Order (₹)", "Total CM (₹)", "On-Time %"]].sort_values("Total CM (₹)", ascending=False),
        use_container_width=True,
        hide_index=True,
    )

with col_chat:
    st.subheader("Ask the Data (Bonus)")
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Ask me about profitability, cities, A/B lift, novelty decay, daytime halo, cleaning, or the 4-week forecast."}
        ]
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    if prompt := st.chat_input("e.g. Which city loses the most?"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        reply = answer_question(prompt)
        st.session_state.messages.append({"role": "assistant", "content": reply})
        st.rerun()
