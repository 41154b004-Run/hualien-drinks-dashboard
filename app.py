import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="花蓮手搖飲口碑與輿情分析儀表板",
    page_icon="🥤",
    layout="wide",
)

st.title("🥤 花蓮手搖飲口碑與輿情分析儀表板")
st.markdown(
    "整合花蓮地區飲料店 Google Maps 顧客評論進行互動式分析 — "
    "可依地區、品牌類型與店家即時篩選，探索情緒分數、營運面向評價與原始評論內容。"
)

SENTIMENT_LABELS = {
    "positive": "正面",
    "neutral": "中立",
    "negative": "負面",
}

ASPECT_LABELS = {
    "drink flavor/sweetness and ice content": "飲品口味／甜度冰塊",
    "price/value for money": "價格／CP值",
    "staff service attitude": "店員服務態度",
    "queue/food service speed": "排隊／出餐速度",
    "environmental hygiene/parking": "環境衛生／停車",
    "other": "其他",
}

CUSTOMER_LABELS = {
    "tourist": "觀光客",
    "local/student": "在地人／學生",
    "cannot be determined": "無法判斷",
}


@st.cache_data(ttl=60)
def load_data(path: str = "hualien_analyzed.csv", mtime: float = 0.0) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    df["score"] = pd.to_numeric(df["score"], errors="coerce")
    df["sentiment"] = df["sentiment"].astype(str).str.strip().str.lower()
    df["comment"] = df["comment"].fillna("").astype(str)
    df["sentiment_zh"] = df["sentiment"].map(SENTIMENT_LABELS).fillna(df["sentiment"])
    df["aspect_zh"] = df["aspect"].map(ASPECT_LABELS).fillna(df["aspect"])
    if "customer_type" in df.columns:
        df["customer_type_zh"] = df["customer_type"].map(CUSTOMER_LABELS).fillna(df["customer_type"])
    return df


try:
    data_path = "hualien_analyzed.csv"
    df = load_data(data_path, os.path.getmtime(data_path))
except FileNotFoundError:
    st.error("找不到 `hualien_analyzed.csv`，請確認資料檔案已上傳至儲存庫根目錄。")
    st.stop()

# --- 側邊欄篩選器 ---
st.sidebar.header("🔍 資料篩選條件")
st.sidebar.caption("未選取任何標籤時，預設顯示全部資料。")

areas = sorted(df["area"].dropna().unique().tolist())
selected_areas = st.sidebar.multiselect(
    "地區",
    options=areas,
    default=[],
    placeholder="選擇地區（留空＝全部）",
)

categories = sorted(df["category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect(
    "品牌類型",
    options=categories,
    default=[],
    placeholder="選擇品牌類型（留空＝全部）",
)

store_keyword = st.sidebar.text_input(
    "店家關鍵字搜尋",
    placeholder="輸入店名關鍵字（例如：茶、青山、麻古）...",
)

base_df = df.copy()
if selected_areas:
    base_df = base_df[base_df["area"].isin(selected_areas)]
if selected_categories:
    base_df = base_df[base_df["category"].isin(selected_categories)]
if store_keyword.strip():
    base_df = base_df[base_df["store_name"].str.contains(store_keyword.strip(), case=False, na=False)]

available_stores = sorted(base_df["store_name"].dropna().unique().tolist())
selected_stores = st.sidebar.multiselect(
    "店家名稱",
    options=available_stores,
    default=[],
    placeholder="選擇店家（留空＝全部）",
)

filtered_df = base_df[base_df["store_name"].isin(selected_stores)] if selected_stores else base_df

if filtered_df.empty:
    st.warning("目前篩選條件下沒有符合的評論資料，請調整左側篩選條件。")
    st.stop()

# --- 頂部 KPI 數據卡片 ---
total_comments = len(filtered_df)
avg_score = filtered_df["score"].mean()
positive_pct = (filtered_df["sentiment"] == "positive").mean() * 100

kpi1, kpi2, kpi3 = st.columns(3)
kpi1.metric("總評論數", f"{total_comments:,} 則")
kpi2.metric("平均情緒分數", f"{avg_score:.2f} / 5.00")
kpi3.metric("正面評論佔比", f"{positive_pct:.1f}%")

st.divider()

# --- 互動式圖表區（雙欄排版） ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("各店家於不同討論面向之平均分數")
    aspect_df = (
        filtered_df.groupby(["store_name", "aspect_zh"], as_index=False)["score"]
        .mean()
        .round(2)
    )
    fig_aspect = px.bar(
        aspect_df,
        x="store_name",
        y="score",
        color="aspect_zh",
        barmode="group",
        text="score",
        labels={
            "store_name": "店家名稱",
            "score": "平均分數 (1-5)",
            "aspect_zh": "討論面向",
        },
    )
    fig_aspect.update_layout(yaxis_range=[0, 5.5], legend_title_text="討論面向")
    st.plotly_chart(fig_aspect, use_container_width=True)

with col_right:
    st.subheader("在地品牌 vs. 全國連鎖正負評比較")
    pos_neg_df = filtered_df[filtered_df["sentiment"].isin(["positive", "negative"])]
    if pos_neg_df.empty:
        st.info("目前篩選範圍內沒有正面或負面評論。")
    else:
        cat_sent_df = (
            pos_neg_df.groupby(["category", "sentiment_zh"], as_index=False)
            .size()
            .rename(columns={"size": "count"})
        )
        fig_cat = px.bar(
            cat_sent_df,
            x="category",
            y="count",
            color="sentiment_zh",
            barmode="group",
            text="count",
            color_discrete_map={"正面": "#2ca02c", "負面": "#d62728"},
            labels={
                "category": "品牌類型",
                "count": "評論則數",
                "sentiment_zh": "情緒傾向",
            },
        )
        st.plotly_chart(fig_cat, use_container_width=True)

st.divider()

# --- 真實評論查詢工具 ---
st.subheader("💬 真實評論查詢工具")

q_col1, q_col2 = st.columns([1, 2])
with q_col1:
    sentiment_filter = st.selectbox(
        "情緒篩選",
        options=["全部", "正面", "負面"],
        index=0,
    )
with q_col2:
    keyword = st.text_input("關鍵字搜尋", placeholder="輸入關鍵字（例如：珍珠、排隊、服務）...")

query_df = filtered_df.copy()
if sentiment_filter != "全部":
    query_df = query_df[query_df["sentiment_zh"] == sentiment_filter]
if keyword.strip():
    query_df = query_df[query_df["comment"].str.contains(keyword.strip(), case=False, na=False)]

st.caption(f"共找到 {len(query_df):,} 則符合條件的評論")

rename_cols = {
    "store_name": "店家名稱",
    "category": "品牌類型",
    "area": "地區",
    "sentiment_zh": "情緒傾向",
    "score": "分數",
    "aspect_zh": "討論面向",
    "customer_type_zh": "客群類型",
    "comment": "評論內容",
}
display_cols = [c for c in rename_cols if c in query_df.columns]
st.dataframe(
    query_df[display_cols].rename(columns=rename_cols),
    use_container_width=True,
    hide_index=True,
)
