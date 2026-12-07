import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Hualien Hand-Shaken Drinks Dashboard",
    page_icon="🥤",
    layout="wide",
)

st.title("🥤 Hualien Hand-Shaken Drinks Reputation and Public Opinion Analysis Dashboard")
st.markdown(
    "Interactive analysis of Google Maps customer reviews across Hualien beverage shops — "
    "filter by region, brand type, and store to explore sentiment scores, operational aspects, and raw reviews."
)


@st.cache_data
def load_data(path: str = "hualien_analyzed.csv") -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    # Normalize column names so both TitleCase and lowercase CSV headers work seamlessly
    df.columns = [c.strip().lower() for c in df.columns]
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["sentiment"] = df["sentiment"].astype(str).str.strip().str.lower()
    df["comment"] = df["comment"].fillna("").astype(str)
    return df


try:
    df = load_data()
except FileNotFoundError:
    st.error("`hualien_analyzed.csv` was not found in the repository root. Please upload it alongside `app.py`.")
    st.stop()

# --- Sidebar Filters ---
st.sidebar.header("🔍 Filters")

areas = sorted(df["area"].dropna().unique().tolist())
selected_areas = st.sidebar.multiselect("Region (area)", options=areas, default=areas)

categories = sorted(df["category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect("Brand Type (category)", options=categories, default=categories)

available_stores = sorted(
    df[df["area"].isin(selected_areas) & df["category"].isin(selected_categories)]["store_name"]
    .dropna()
    .unique()
    .tolist()
)
selected_stores = st.sidebar.multiselect("Store Name (store_name)", options=available_stores, default=available_stores)

filtered_df = df[
    df["area"].isin(selected_areas)
    & df["category"].isin(selected_categories)
    & df["store_name"].isin(selected_stores)
]

if filtered_df.empty:
    st.warning("No reviews match the current filter selection. Please adjust the sidebar filters.")
    st.stop()

# --- Top KPI Data Cards ---
total_comments = len(filtered_df)
avg_score = filtered_df["score"].mean()
positive_pct = (filtered_df["sentiment"] == "positive").mean() * 100

kpi1, kpi2, kpi3 = st.columns(3)
kpi1.metric("Total Number of Comments", f"{total_comments:,}")
kpi2.metric("Average Sentiment Score", f"{avg_score:.2f} / 5.00")
kpi3.metric("Percentage of Positive Comments", f"{positive_pct:.1f}%")

st.divider()

# --- Interactive Chart Area (Two-Column Layout) ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Average Store Score by Discussion Aspect")
    aspect_df = (
        filtered_df.groupby(["store_name", "aspect"], as_index=False)["score"]
        .mean()
        .round(2)
    )
    fig_aspect = px.bar(
        aspect_df,
        x="store_name",
        y="score",
        color="aspect",
        barmode="group",
        text="score",
        labels={
            "store_name": "Store Name",
            "score": "Average Score (1-5)",
            "aspect": "Discussion Aspect",
        },
    )
    fig_aspect.update_layout(yaxis_range=[0, 5.5], legend_title_text="Aspect")
    st.plotly_chart(fig_aspect, use_container_width=True)

with col_right:
    st.subheader("Local Brands vs. National Chains Sentiment")
    pos_neg_df = filtered_df[filtered_df["sentiment"].isin(["positive", "negative"])]
    if pos_neg_df.empty:
        st.info("No positive or negative reviews in the current selection.")
    else:
        cat_sent_df = (
            pos_neg_df.groupby(["category", "sentiment"], as_index=False)
            .size()
            .rename(columns={"size": "count"})
        )
        fig_cat = px.bar(
            cat_sent_df,
            x="category",
            y="count",
            color="sentiment",
            barmode="group",
            text="count",
            color_discrete_map={"positive": "#2ca02c", "negative": "#d62728"},
            labels={
                "category": "Brand Type",
                "count": "Number of Reviews",
                "sentiment": "Sentiment",
            },
        )
        st.plotly_chart(fig_cat, use_container_width=True)

st.divider()

# --- Real Comments Query Tool ---
st.subheader("💬 Real Comments Query Tool")

q_col1, q_col2 = st.columns([1, 2])
with q_col1:
    sentiment_filter = st.selectbox(
        "Sentiment Filter",
        options=["all", "positive", "negative"],
        index=0,
    )
with q_col2:
    keyword = st.text_input("Keyword Search", placeholder="Enter a keyword (e.g., 珍珠, 排隊, 服務)...")

query_df = filtered_df.copy()
if sentiment_filter != "all":
    query_df = query_df[query_df["sentiment"] == sentiment_filter]
if keyword.strip():
    query_df = query_df[query_df["comment"].str.contains(keyword.strip(), case=False, na=False)]

st.caption(f"Showing {len(query_df):,} matching review(s)")
display_cols = [
    c for c in ["store_name", "category", "area", "sentiment", "score", "aspect", "customer_type", "comment"]
    if c in query_df.columns
]
st.dataframe(query_df[display_cols], use_container_width=True, hide_index=True)
