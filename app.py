import streamlit as st
import pandas as pd
import numpy as np
from huggingface_hub import hf_hub_download

st.set_page_config(page_title="Food Delivery Profit Analysis")
st.title("Food Delivery Profit Analysis")
st.write("Analyze food delivery profitability and simulate commission/discount strategies.")

REPO = "selimyildirim18/Food_Delivery"

@st.cache_resource
def load_data():
    try:
        path = hf_hub_download(
            repo_id=REPO,
            filename="food_orders_new_delhi.csv",
            repo_type="dataset"
        )
        df = pd.read_csv(path)
        df["Order Date and Time"] = pd.to_datetime(df["Order Date and Time"])
        df["Delivery Date and Time"] = pd.to_datetime(df["Delivery Date and Time"])

        df["Delivery Minutes"] = (
            (df["Delivery Date and Time"] - df["Order Date and Time"])
            .dt.total_seconds() / 60
        )

        def get_disc(disc_s, order_value):
            if pd.isna(disc_s):
                return 0.0
            s = str(disc_s).lower()
            if "off" in s:
                val = float("".join([c for c in s.split()[0] if c.isdigit()]))
                return val
            if "%" in s:
                pct = float("".join([c for c in s.split("%")[0] if c.isdigit()]))
                return order_value * pct / 100
            return 0.0

        df["Discount Amount"] = df.apply(
            lambda x: get_disc(x["Discounts and Offers"], x["Order Value"]), axis=1
        )
        df["Total Costs"] = df["Delivery Fee"] + df["Payment Processing Fee"] + df["Discount Amount"]
        df["Revenue"] = df["Commission Fee"]
        df["Profit"] = df["Revenue"] - df["Total Costs"]

        return df
    except Exception as e:
        st.error(f"Veri yuklenemedi: {e}")
        return None

with st.spinner("Loading data..."):
    df = load_data()

if df is not None:
    tab1, tab2 = st.tabs(["Dashboard", "Profit Simulator"])

    with tab1:

        st.subheader("Key Metrics")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Orders", f"{len(df):,}")
        col2.metric("Avg Profit/Order", f"₹{df['Profit'].mean():.2f}")
        col3.metric("Profitable Orders", f"{(df['Profit'] > 0).mean()*100:.1f}%")
        col4.metric("Loss Orders", f"{(df['Profit'] < 0).mean()*100:.1f}%")

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Revenue", f"₹{df['Revenue'].sum():,.0f}")
        col2.metric("Total Costs", f"₹{df['Total Costs'].sum():,.0f}")
        col3.metric("Total Profit", f"₹{df['Profit'].sum():,.0f}")

        st.divider()

        st.subheader("Profit Distribution")
        p_bins = pd.cut(df["Profit"], bins=20)
        p_hist = p_bins.value_counts().sort_index().reset_index()
        p_hist.columns = ["Profit Range", "Count"]
        p_hist["Profit Range"] = p_hist["Profit Range"].astype(str)
        st.bar_chart(p_hist.set_index("Profit Range"))

        st.divider()

        st.subheader("Cost Breakdown")
        costs = {
            "Delivery Fee": df["Delivery Fee"].sum(),
            "Payment Processing Fee": df["Payment Processing Fee"].sum(),
            "Discount Amount": df["Discount Amount"].sum()
        }
        costs_df = pd.DataFrame(costs.items(), columns=["Cost Type", "Total (₹)"])
        costs_df["Total (₹)"] = costs_df["Total (₹)"].round(2)
        st.dataframe(costs_df, use_container_width=True)

        st.divider()

        st.subheader("Delivery Time Analysis")
        col1, col2 = st.columns(2)
        col1.metric("Avg Delivery Time", f"{df['Delivery Minutes'].mean():.1f} min")
        col2.metric("Median Delivery Time", f"{df['Delivery Minutes'].median():.1f} min")

        st.divider()

        if "Payment Method" in df.columns:
            st.subheader("Profit by Payment Method")
            pay_p = df.groupby("Payment Method")["Profit"].mean().reset_index()
            pay_p.columns = ["Payment Method", "Avg Profit (₹)"]
            st.bar_chart(pay_p.set_index("Payment Method"))

        if "Restaurant ID" in df.columns:
            st.subheader("Top Restaurants by Profit")
            rest_p = df.groupby("Restaurant ID")["Profit"].sum().sort_values(ascending=False).head(10).reset_index()
            rest_p.columns = ["Restaurant ID", "Total Profit (₹)"]
            st.dataframe(rest_p, use_container_width=True)

    with tab2:
        st.subheader("Commission & Discount Simulator")
        st.write("Adjust commission and discount rates to see the simulated profit impact.")

        col1, col2 = st.columns(2)
        with col1:
            sim_comm = st.slider("Commission %", 0.0, 50.0, 27.7, 0.1)
        with col2:
            sim_disc = st.slider("Discount %", 0.0, 30.0, 5.62, 0.1)

        df["Sim Commission Fee"] = df["Order Value"] * (sim_comm / 100)
        df["Sim Discount Amount"] = df["Order Value"] * (sim_disc / 100)
        df["Sim Total Costs"] = df["Delivery Fee"] + df["Payment Processing Fee"] + df["Sim Discount Amount"]
        df["Sim Profit"] = df["Sim Commission Fee"] - df["Sim Total Costs"]

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Actual")
            st.metric("Total Profit", f"₹{df['Profit'].sum():,.0f}")
            st.metric("Avg Profit/Order", f"₹{df['Profit'].mean():.2f}")
            st.metric("Profitable Orders", f"{(df['Profit'] > 0).mean()*100:.1f}%")

        with col2:
            st.subheader("Simulated")
            st.metric("Total Profit", f"₹{df['Sim Profit'].sum():,.0f}",
                      delta=f"₹{df['Sim Profit'].sum() - df['Profit'].sum():,.0f}")
            st.metric("Avg Profit/Order", f"₹{df['Sim Profit'].mean():.2f}",
                      delta=f"₹{df['Sim Profit'].mean() - df['Profit'].mean():.2f}")
            st.metric("Profitable Orders", f"{(df['Sim Profit'] > 0).mean()*100:.1f}%",
                      delta=f"{(df['Sim Profit'] > 0).mean()*100 - (df['Profit'] > 0).mean()*100:.1f}%")

        st.divider()

        st.subheader("Actual vs Simulated Profit Distribution")
        cmp_df = pd.DataFrame({
            "Actual Profit": df["Profit"].values,
            "Simulated Profit": df["Sim Profit"].values
        })
        st.line_chart(cmp_df)
