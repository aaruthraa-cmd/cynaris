"""
Zomato Restaurant Analytics — Streamlit Dashboard
Run: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
from pathlib import Path

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Zomato Restaurant Analytics",
    page_icon="🍽️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Paths ──────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
RANKINGS   = ROOT / "data/processed/restaurant_rankings.csv"
ANOMALIES  = ROOT / "data/processed/anomaly_report.csv"
WEEKLY     = ROOT / "data/processed/weekly_kpi_trends.csv"

# ─── Load data ───────────────────────────────────────────────────────────────
@st.cache_data
def load_data():
    rankings  = pd.read_csv(RANKINGS)
    anomalies = pd.read_csv(ANOMALIES)
    weekly    = pd.read_csv(WEEKLY)
    return rankings, anomalies, weekly

rankings, anomalies, weekly = load_data()

# ─── Colour helpers ──────────────────────────────────────────────────────────
BAND_COLOUR = {
    "Excellent":         "#22c55e",
    "Good":              "#f59e0b",
    "Needs Improvement": "#ef4444",
}
SEV_COLOUR = {
    "high":   "#ef4444",
    "medium": "#f59e0b",
    "low":    "#22c55e",
}
SEV_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🟢"}

# ─── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main { background-color: #0f172a; }
    .block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

    .metric-card {
        background: linear-gradient(135deg, #1e293b, #0f172a);
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.2rem 1.5rem;
        text-align: center;
    }
    .metric-label {
        color: #94a3b8;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        margin-bottom: 0.4rem;
    }
    .metric-value {
        color: #f1f5f9;
        font-size: 2rem;
        font-weight: 700;
        line-height: 1;
    }
    .metric-sub {
        color: #64748b;
        font-size: 0.75rem;
        margin-top: 0.3rem;
    }

    .section-header {
        color: #f1f5f9;
        font-size: 1.1rem;
        font-weight: 700;
        border-left: 4px solid #f97316;
        padding-left: 0.75rem;
        margin-bottom: 1rem;
        margin-top: 0.5rem;
    }

    .band-excellent { color: #22c55e; font-weight: 700; }
    .band-good      { color: #f59e0b; font-weight: 700; }
    .band-needs     { color: #ef4444; font-weight: 700; }

    .anomaly-high   { border-left: 4px solid #ef4444; background: #1e1215; padding: 0.8rem 1rem; border-radius: 0 8px 8px 0; margin-bottom: 0.5rem; }
    .anomaly-medium { border-left: 4px solid #f59e0b; background: #1c1810; padding: 0.8rem 1rem; border-radius: 0 8px 8px 0; margin-bottom: 0.5rem; }
    .anomaly-low    { border-left: 4px solid #22c55e; background: #101c12; padding: 0.8rem 1rem; border-radius: 0 8px 8px 0; margin-bottom: 0.5rem; }

    div[data-testid="stSidebar"] { background: #0f172a; border-right: 1px solid #1e293b; }
    div[data-testid="stSidebar"] * { color: #cbd5e1 !important; }

    .stDataFrame { border-radius: 10px; }
    footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ─── Sidebar navigation ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🍽️ Restaurant Analytics")
    st.markdown("**Cynaris Solutions · DA Internship**")
    st.markdown("---")

    page = st.radio(
        "Navigate",
        ["📊 Executive Summary", "🏆 Rankings", "📈 KPI Trends", "🚨 Anomalies", "🔍 Restaurant Detail"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    st.markdown("**Dataset**")
    st.markdown(f"🗂 50 restaurants")
    st.markdown(f"📋 5,000 transactions")
    st.markdown(f"📅 Jan–Mar 2024")

    st.markdown("---")
    if st.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()

# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 1 — EXECUTIVE SUMMARY
# ═══════════════════════════════════════════════════════════════════════════════
if page == "📊 Executive Summary":
    st.markdown("# 📊 Executive Summary")
    st.markdown("**Zomato Restaurant Performance Analytics · Q1 2024**")
    st.markdown("---")

    # ── KPI metric cards ────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns(5)

    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Restaurants</div>
            <div class="metric-value">50</div>
            <div class="metric-sub">Analysed</div>
        </div>""", unsafe_allow_html=True)

    with c2:
        avg_score = rankings["overall_score"].mean()
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Avg Score</div>
            <div class="metric-value">{avg_score:.1f}</div>
            <div class="metric-sub">out of 100</div>
        </div>""", unsafe_allow_html=True)

    with c3:
        avg_rating = rankings["avg_rating"].mean()
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Fleet Rating</div>
            <div class="metric-value">{avg_rating:.2f}</div>
            <div class="metric-sub">out of 5.0</div>
        </div>""", unsafe_allow_html=True)

    with c4:
        avg_refund = rankings["refund_rate"].mean() * 100
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Refund Rate</div>
            <div class="metric-value">{avg_refund:.1f}%</div>
            <div class="metric-sub">fleet average</div>
        </div>""", unsafe_allow_html=True)

    with c5:
        high_count = len(anomalies[anomalies["severity"] == "high"])
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">High Alerts</div>
            <div class="metric-value" style="color:#ef4444">{high_count}</div>
            <div class="metric-sub">need attention</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Band breakdown + score distribution ─────────────────────────────────
    col_left, col_right = st.columns([1, 2])

    with col_left:
        st.markdown('<div class="section-header">Performance Bands</div>', unsafe_allow_html=True)
        band_counts = rankings["performance_band"].value_counts().reset_index()
        band_counts.columns = ["Band", "Count"]
        band_order = ["Excellent", "Good", "Needs Improvement"]
        band_counts["Band"] = pd.Categorical(band_counts["Band"], categories=band_order, ordered=True)
        band_counts = band_counts.sort_values("Band")
        colours = [BAND_COLOUR.get(b, "#64748b") for b in band_counts["Band"]]

        fig_band = go.Figure(go.Bar(
            x=band_counts["Band"],
            y=band_counts["Count"],
            marker_color=colours,
            text=band_counts["Count"],
            textposition="outside",
            textfont=dict(color="#f1f5f9", size=14),
        ))
        fig_band.update_layout(
            plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
            font_color="#94a3b8", height=280,
            margin=dict(t=10, b=10, l=10, r=10),
            xaxis=dict(showgrid=False, tickfont=dict(color="#94a3b8")),
            yaxis=dict(showgrid=False, visible=False),
            showlegend=False,
        )
        st.plotly_chart(fig_band, use_container_width=True)

    with col_right:
        st.markdown('<div class="section-header">Overall Score Distribution</div>', unsafe_allow_html=True)
        fig_hist = px.histogram(
            rankings, x="overall_score", nbins=20,
            color_discrete_sequence=["#f97316"],
        )
        fig_hist.update_traces(marker_line_color="#0f172a", marker_line_width=1)
        fig_hist.add_vline(x=rankings["overall_score"].mean(), line_dash="dash",
                           line_color="#94a3b8", annotation_text=f"Mean {avg_score:.1f}",
                           annotation_font_color="#94a3b8")
        fig_hist.update_layout(
            plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
            font_color="#94a3b8", height=280,
            margin=dict(t=10, b=10, l=10, r=10),
            xaxis_title="Overall Score", yaxis_title="Count",
            xaxis=dict(gridcolor="#334155"), yaxis=dict(gridcolor="#334155"),
            showlegend=False,
        )
        st.plotly_chart(fig_hist, use_container_width=True)

    # ── Top 5 and Bottom 5 ───────────────────────────────────────────────────
    col_top, col_bot = st.columns(2)

    with col_top:
        st.markdown('<div class="section-header">🥇 Top 5 Restaurants</div>', unsafe_allow_html=True)
        top5 = rankings.nsmallest(5, "rank")[["rank", "restaurant_name", "overall_score", "avg_rating", "refund_rate", "performance_band"]].copy()
        top5["refund_rate"] = (top5["refund_rate"] * 100).round(1).astype(str) + "%"
        top5["overall_score"] = top5["overall_score"].round(1)
        top5["avg_rating"] = top5["avg_rating"].round(2)
        top5.columns = ["Rank", "Restaurant", "Score", "Rating", "Refund %", "Band"]
        st.dataframe(top5, hide_index=True, use_container_width=True)

    with col_bot:
        st.markdown('<div class="section-header">⚠️ Bottom 5 Restaurants</div>', unsafe_allow_html=True)
        bot5 = rankings.nlargest(5, "rank")[["rank", "restaurant_name", "overall_score", "avg_rating", "refund_rate", "performance_band"]].copy()
        bot5 = bot5.sort_values("rank")
        bot5["refund_rate"] = (bot5["refund_rate"] * 100).round(1).astype(str) + "%"
        bot5["overall_score"] = bot5["overall_score"].round(1)
        bot5["avg_rating"] = bot5["avg_rating"].round(2)
        bot5.columns = ["Rank", "Restaurant", "Score", "Rating", "Refund %", "Band"]
        st.dataframe(bot5, hide_index=True, use_container_width=True)

    # ── KPI scatter ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">Rating vs Refund Rate (bubble = order volume)</div>', unsafe_allow_html=True)
    fig_scatter = px.scatter(
        rankings,
        x="avg_rating", y="refund_rate",
        size="order_volume", color="performance_band",
        hover_name="restaurant_name",
        hover_data={"overall_score": ":.1f", "order_volume": True},
        color_discrete_map=BAND_COLOUR,
        size_max=30,
    )
    fig_scatter.update_layout(
        plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
        font_color="#94a3b8", height=380,
        margin=dict(t=10, b=10, l=10, r=10),
        xaxis=dict(title="Average Rating", gridcolor="#334155"),
        yaxis=dict(title="Refund Rate", gridcolor="#334155", tickformat=".0%"),
        legend=dict(bgcolor="#1e293b", bordercolor="#334155"),
    )
    st.plotly_chart(fig_scatter, use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 2 — RANKINGS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🏆 Rankings":
    st.markdown("# 🏆 Restaurant Rankings")
    st.markdown("---")

    # ── Filters ─────────────────────────────────────────────────────────────
    fc1, fc2, fc3 = st.columns(3)
    with fc1:
        band_filter = st.multiselect(
            "Performance Band",
            options=["Excellent", "Good", "Needs Improvement"],
            default=["Excellent", "Good", "Needs Improvement"],
        )
    with fc2:
        city_filter = st.multiselect(
            "City",
            options=sorted(rankings["city"].unique()),
            default=sorted(rankings["city"].unique()),
        )
    with fc3:
        search = st.text_input("Search restaurant", placeholder="e.g. Restaurant 0049")

    filtered = rankings[
        rankings["performance_band"].isin(band_filter) &
        rankings["city"].isin(city_filter)
    ]
    if search:
        filtered = filtered[filtered["restaurant_name"].str.contains(search, case=False)]

    st.markdown(f"**{len(filtered)} restaurants** shown")

    # ── Horizontal bar chart ─────────────────────────────────────────────────
    st.markdown('<div class="section-header">Overall Performance Scores</div>', unsafe_allow_html=True)
    chart_df = filtered.sort_values("rank")
    colours = [BAND_COLOUR.get(b, "#64748b") for b in chart_df["performance_band"]]

    fig_bar = go.Figure(go.Bar(
        y=chart_df["restaurant_name"],
        x=chart_df["overall_score"],
        orientation="h",
        marker_color=colours,
        text=chart_df["overall_score"].round(1),
        textposition="outside",
        textfont=dict(color="#f1f5f9", size=10),
        hovertemplate="<b>%{y}</b><br>Score: %{x:.1f}<extra></extra>",
    ))
    fig_bar.update_layout(
        plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
        font_color="#94a3b8",
        height=max(400, len(chart_df) * 22),
        margin=dict(t=10, b=10, l=160, r=60),
        xaxis=dict(title="Overall Score", gridcolor="#334155", range=[0, 100]),
        yaxis=dict(autorange="reversed", tickfont=dict(size=10)),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    # ── Full table ───────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">Full Scorecard</div>', unsafe_allow_html=True)
    table = filtered[[
        "rank", "restaurant_name", "city", "cuisine_type",
        "order_volume", "avg_rating", "refund_rate",
        "delivery_time_avg", "overall_score", "performance_band"
    ]].copy()
    table["refund_rate"]       = (table["refund_rate"] * 100).round(1)
    table["delivery_time_avg"] = table["delivery_time_avg"].round(1)
    table["avg_rating"]        = table["avg_rating"].round(2)
    table["overall_score"]     = table["overall_score"].round(1)
    table = table.sort_values("rank")
    table.columns = ["Rank", "Restaurant", "City", "Cuisine", "Orders",
                     "Rating", "Refund %", "Delivery (min)", "Score", "Band"]
    st.dataframe(table, hide_index=True, use_container_width=True, height=500)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 3 — KPI TRENDS
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "📈 KPI Trends":
    st.markdown("# 📈 KPI Trends")
    st.markdown("---")

    # aggregate weekly fleet averages
    fleet_weekly = (
        weekly.groupby("week_label")
        .agg(
            total_orders=("total_orders", "sum"),
            avg_rating=("avg_rating", "mean"),
            refund_rate=("refund_rate", "mean"),
            delivery_time_avg=("delivery_time_avg", "mean"),
        )
        .reset_index()
        .sort_values("week_label")
    )

    # ── 4 KPI line charts ────────────────────────────────────────────────────
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=["Weekly Order Volume", "Average Rating", "Refund Rate %", "Avg Delivery Time (min)"],
        vertical_spacing=0.14,
        horizontal_spacing=0.1,
    )

    kpi_configs = [
        ("total_orders",    "#f97316", 1, 1, None),
        ("avg_rating",      "#22c55e", 1, 2, None),
        ("refund_rate",     "#ef4444", 2, 1, None),
        ("delivery_time_avg", "#3b82f6", 2, 2, None),
    ]

    for col, color, row, col_num, _ in kpi_configs:
        fig.add_trace(
            go.Scatter(
                x=fleet_weekly["week_label"],
                y=fleet_weekly[col],
                mode="lines+markers",
                line=dict(color=color, width=2.5),
                marker=dict(size=5),
                name=col,
                hovertemplate="%{x}<br>%{y:.2f}<extra></extra>",
            ),
            row=row, col=col_num,
        )

    fig.update_layout(
        plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
        font_color="#94a3b8", height=520,
        margin=dict(t=40, b=20, l=20, r=20),
        showlegend=False,
    )
    for i in range(1, 5):
        fig.update_xaxes(gridcolor="#334155", tickangle=45, row=(i-1)//2+1, col=(i-1)%2+1)
        fig.update_yaxes(gridcolor="#334155", row=(i-1)//2+1, col=(i-1)%2+1)

    st.plotly_chart(fig, use_container_width=True)

    # ── Restaurant-level trend drill-down ────────────────────────────────────
    st.markdown('<div class="section-header">Drill Down — Restaurant Weekly Trend</div>', unsafe_allow_html=True)

    selected_rest = st.selectbox(
        "Select a restaurant",
        options=sorted(rankings["restaurant_name"].unique()),
    )

    rest_id = rankings.loc[rankings["restaurant_name"] == selected_rest, "restaurant_id"].values[0]
    rest_weekly = weekly[weekly["restaurant_id"] == rest_id].sort_values("week_label")

    if not rest_weekly.empty:
        fig2 = make_subplots(
            rows=1, cols=3,
            subplot_titles=["Orders per Week", "Weekly Rating", "Refund Rate %"],
            horizontal_spacing=0.1,
        )
        fig2.add_trace(go.Bar(x=rest_weekly["week_label"], y=rest_weekly["total_orders"],
                              marker_color="#f97316", name="Orders"), row=1, col=1)
        fig2.add_trace(go.Scatter(x=rest_weekly["week_label"], y=rest_weekly["avg_rating"],
                                  mode="lines+markers", line=dict(color="#22c55e", width=2),
                                  name="Rating"), row=1, col=2)
        fig2.add_trace(go.Scatter(x=rest_weekly["week_label"], y=rest_weekly["refund_rate"],
                                  mode="lines+markers", line=dict(color="#ef4444", width=2),
                                  name="Refund"), row=1, col=3)
        fig2.update_layout(
            plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
            font_color="#94a3b8", height=300,
            margin=dict(t=40, b=20, l=20, r=20),
            showlegend=False,
        )
        for c in range(1, 4):
            fig2.update_xaxes(gridcolor="#334155", tickangle=45, row=1, col=c)
            fig2.update_yaxes(gridcolor="#334155", row=1, col=c)
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.info("No weekly data for this restaurant.")


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 4 — ANOMALIES
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🚨 Anomalies":
    st.markdown("# 🚨 Anomaly Detection Report")
    st.markdown("---")

    # ── Summary cards ───────────────────────────────────────────────────────
    total  = len(anomalies)
    highs  = len(anomalies[anomalies["severity"] == "high"])
    meds   = len(anomalies[anomalies["severity"] == "medium"])
    lows   = len(anomalies[anomalies["severity"] == "low"])

    ac1, ac2, ac3, ac4 = st.columns(4)
    for col, label, val, colour in [
        (ac1, "Total Anomalies", total,  "#f1f5f9"),
        (ac2, "🔴 HIGH",         highs,  "#ef4444"),
        (ac3, "🟡 MEDIUM",       meds,   "#f59e0b"),
        (ac4, "🟢 LOW",          lows,   "#22c55e"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value" style="color:{colour}">{val}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Filters ─────────────────────────────────────────────────────────────
    af1, af2 = st.columns(2)
    with af1:
        sev_filter = st.multiselect(
            "Severity", options=["high", "medium", "low"],
            default=["high", "medium", "low"],
        )
    with af2:
        type_filter = st.multiselect(
            "Anomaly Type",
            options=sorted(anomalies["type"].unique()),
            default=sorted(anomalies["type"].unique()),
        )

    filtered_anom = anomalies[
        anomalies["severity"].isin(sev_filter) &
        anomalies["type"].isin(type_filter)
    ]

    # ── Anomaly type breakdown chart ────────────────────────────────────────
    type_counts = anomalies.groupby(["type", "severity"]).size().reset_index(name="count")
    fig_anom = px.bar(
        type_counts, x="type", y="count", color="severity",
        color_discrete_map=SEV_COLOUR,
        barmode="stack",
    )
    fig_anom.update_layout(
        plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
        font_color="#94a3b8", height=280,
        margin=dict(t=10, b=10, l=10, r=10),
        xaxis=dict(title="", gridcolor="#334155"),
        yaxis=dict(title="Count", gridcolor="#334155"),
        legend=dict(bgcolor="#1e293b", bordercolor="#334155"),
    )
    st.plotly_chart(fig_anom, use_container_width=True)

    # ── Anomaly cards ────────────────────────────────────────────────────────
    st.markdown(f'<div class="section-header">Anomaly Details ({len(filtered_anom)} findings)</div>', unsafe_allow_html=True)

    for _, row in filtered_anom.iterrows():
        sev   = row["severity"]
        emoji = SEV_EMOJI.get(sev, "⚪")
        css   = f"anomaly-{sev}"
        st.markdown(f"""
        <div class="{css}">
            <strong>{emoji} [{sev.upper()}] — {row['type'].replace('_', ' ').title()}</strong><br>
            <span style="color:#94a3b8">🏪 {row['restaurant_id']}</span><br>
            <span style="color:#cbd5e1; font-size:0.88rem">{row['description']}</span>
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════════
# PAGE 5 — RESTAURANT DETAIL
# ═══════════════════════════════════════════════════════════════════════════════
elif page == "🔍 Restaurant Detail":
    st.markdown("# 🔍 Restaurant Detail")
    st.markdown("---")

    selected = st.selectbox(
        "Select a restaurant",
        options=rankings.sort_values("rank")["restaurant_name"].tolist(),
    )

    r = rankings[rankings["restaurant_name"] == selected].iloc[0]
    rest_id = r["restaurant_id"]

    # ── Header info ─────────────────────────────────────────────────────────
    band_col = BAND_COLOUR.get(r["performance_band"], "#64748b")
    hc1, hc2, hc3 = st.columns([2, 1, 1])
    with hc1:
        st.markdown(f"### {r['restaurant_name']}")
        st.markdown(f"📍 {r['city']} &nbsp;·&nbsp; 🍴 {r['cuisine_type']}")
        st.markdown(f"**ID:** `{rest_id}`")
    with hc2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Overall Score</div>
            <div class="metric-value" style="color:{band_col}">{r['overall_score']:.1f}</div>
            <div class="metric-sub">Rank #{int(r['rank'])} of 50</div>
        </div>""", unsafe_allow_html=True)
    with hc3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Performance Band</div>
            <div class="metric-value" style="color:{band_col}; font-size:1.2rem">{r['performance_band']}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── KPI breakdown ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">KPI Breakdown</div>', unsafe_allow_html=True)

    kpi_scores = {
        "Order Volume":        r["score_order_volume"] * 100,
        "Avg Rating":          r["score_avg_rating"] * 100,
        "Refund Rate":         r["score_refund_rate"] * 100,
        "Delivery Time":       r["score_delivery_time_avg"] * 100,
        "Delivery Consistency":r["score_delivery_time_std"] * 100,
    }

    kpi_df = pd.DataFrame(list(kpi_scores.items()), columns=["KPI", "Score"])
    kpi_colours = ["#22c55e" if s >= 70 else "#f59e0b" if s >= 40 else "#ef4444" for s in kpi_df["Score"]]

    fig_kpi = go.Figure(go.Bar(
        x=kpi_df["Score"],
        y=kpi_df["KPI"],
        orientation="h",
        marker_color=kpi_colours,
        text=kpi_df["Score"].round(1),
        textposition="outside",
        textfont=dict(color="#f1f5f9"),
    ))
    fig_kpi.add_vline(x=50, line_dash="dash", line_color="#475569",
                      annotation_text="50", annotation_font_color="#475569")
    fig_kpi.update_layout(
        plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
        font_color="#94a3b8", height=280,
        margin=dict(t=10, b=10, l=10, r=60),
        xaxis=dict(range=[0, 115], gridcolor="#334155", title="Score (0–100)"),
        yaxis=dict(showgrid=False),
    )
    st.plotly_chart(fig_kpi, use_container_width=True)

    # ── Raw metrics ─────────────────────────────────────────────────────────
    mc1, mc2, mc3, mc4 = st.columns(4)
    for col, label, val, sub in [
        (mc1, "Orders",        int(r["order_volume"]),                  "total"),
        (mc2, "Avg Rating",    f"{r['avg_rating']:.2f}",                "out of 5"),
        (mc3, "Refund Rate",   f"{r['refund_rate']*100:.1f}%",          "of orders"),
        (mc4, "Delivery Time", f"{r['delivery_time_avg']:.1f} min",     "average"),
    ]:
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">{label}</div>
                <div class="metric-value" style="font-size:1.5rem">{val}</div>
                <div class="metric-sub">{sub}</div>
            </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Weekly trend for this restaurant ────────────────────────────────────
    rest_weekly = weekly[weekly["restaurant_id"] == rest_id].sort_values("week_label")

    if not rest_weekly.empty:
        st.markdown('<div class="section-header">Weekly Performance Trend</div>', unsafe_allow_html=True)
        fig_w = make_subplots(rows=1, cols=2,
                              subplot_titles=["Orders & Revenue", "Rating Trend"],
                              horizontal_spacing=0.1)
        fig_w.add_trace(go.Bar(x=rest_weekly["week_label"], y=rest_weekly["total_orders"],
                               marker_color="#f97316", name="Orders"), row=1, col=1)
        fig_w.add_trace(go.Scatter(x=rest_weekly["week_label"], y=rest_weekly["avg_rating"],
                                   mode="lines+markers", line=dict(color="#22c55e", width=2.5),
                                   name="Rating"), row=1, col=2)
        fig_w.update_layout(
            plot_bgcolor="#1e293b", paper_bgcolor="#1e293b",
            font_color="#94a3b8", height=280,
            margin=dict(t=40, b=20, l=20, r=20),
            showlegend=False,
        )
        for c in range(1, 3):
            fig_w.update_xaxes(gridcolor="#334155", tickangle=45, row=1, col=c)
            fig_w.update_yaxes(gridcolor="#334155", row=1, col=c)
        st.plotly_chart(fig_w, use_container_width=True)

    # ── Anomalies for this restaurant ────────────────────────────────────────
    rest_anom = anomalies[anomalies["restaurant_id"] == rest_id]
    if not rest_anom.empty:
        st.markdown(f'<div class="section-header">Anomalies ({len(rest_anom)} found)</div>', unsafe_allow_html=True)
        for _, row in rest_anom.iterrows():
            sev   = row["severity"]
            emoji = SEV_EMOJI.get(sev, "⚪")
            css   = f"anomaly-{sev}"
            st.markdown(f"""
            <div class="{css}">
                <strong>{emoji} [{sev.upper()}] {row['type'].replace('_', ' ').title()}</strong><br>
                <span style="color:#cbd5e1; font-size:0.88rem">{row['description']}</span>
            </div>""", unsafe_allow_html=True)
    else:
        st.success("✅ No anomalies detected for this restaurant.")

# ─── Footer ──────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="color:#475569; font-size:0.75rem; text-align:center;">'
    'Cynaris Solutions · Data Analyst Internship · Zomato Restaurant Analytics · Q1 2024'
    '</p>',
    unsafe_allow_html=True,
)
