"""
visualization.py
────────────────
Generates and saves all 10 required charts plus supplementary visuals.

All charts are saved to the visualizations/ subdirectories defined in
config/settings.yaml. Every function returns the figure path.

Charts produced:
  1. Order volume distribution (histogram)
  2. Restaurant rating distribution
  3. Refund rate distribution
  4. Delivery time distribution
  5. Weekly order volume trend (line, all restaurants aggregated)
  6. Weekly rating trend (line)
  7. Refund rate trend (line)
  8. Top 10 restaurant comparison (horizontal bar)
  9. Bottom 10 restaurant comparison (horizontal bar)
  10. KPI correlation heatmap
"""

import os
import warnings
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")          # Non-interactive backend — safe for scripts
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import seaborn as sns
import yaml
from src.logger import get_logger

logger = get_logger(__name__)
warnings.filterwarnings("ignore", category=FutureWarning)


# ── Config helpers ────────────────────────────────────────────────────────────

def _load_config() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


def _resolve(rel: str) -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, rel)


def _setup_style(config: dict) -> None:
    style = config["visualization"].get("style", "seaborn-v0_8-whitegrid")
    try:
        plt.style.use(style)
    except OSError:
        plt.style.use("ggplot")
    sns.set_palette(config["visualization"].get("color_palette", "husl"))


def _save(fig: plt.Figure, path: str, config: dict) -> str:
    dpi = config["visualization"].get("figure_dpi", 150)
    fig.tight_layout()
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"  Saved: {path}")
    return path


def _fig(config: dict) -> tuple[plt.Figure, plt.Axes]:
    w = config["visualization"].get("figure_width", 12)
    h = config["visualization"].get("figure_height", 7)
    return plt.subplots(figsize=(w, h))


# ── 1. Order Volume Distribution ─────────────────────────────────────────────

def plot_order_volume_distribution(
    restaurant_summary: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fig, ax = _fig(config)
    vals = restaurant_summary["order_volume"].dropna()
    ax.hist(vals, bins=20, color=config["visualization"]["neutral_color"], edgecolor="white", alpha=0.85)
    ax.axvline(vals.mean(), color="#e74c3c", linestyle="--", linewidth=2, label=f"Mean: {vals.mean():.0f}")
    ax.axvline(vals.median(), color="#f39c12", linestyle=":", linewidth=2, label=f"Median: {vals.median():.0f}")
    ax.set_title("Order Volume Distribution Across Restaurants", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Total Orders per Restaurant", fontsize=12)
    ax.set_ylabel("Number of Restaurants", fontsize=12)
    ax.legend(fontsize=11)
    ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{int(x):,}"))
    path = _resolve(f"{config['output']['visualizations_dir']}/distributions/order_volume_distribution.png")
    return _save(fig, path, config)


# ── 2. Rating Distribution ────────────────────────────────────────────────────

def plot_rating_distribution(
    restaurant_summary: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fig, ax = _fig(config)
    vals = restaurant_summary["avg_rating"].dropna()
    ax.hist(vals, bins=15, color=config["visualization"]["top_color"], edgecolor="white", alpha=0.85)
    ax.axvline(vals.mean(), color="#e74c3c", linestyle="--", linewidth=2, label=f"Mean: {vals.mean():.2f}")
    ax.set_title("Average Rating Distribution Across Restaurants", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Average Customer Rating (1–5)", fontsize=12)
    ax.set_ylabel("Number of Restaurants", fontsize=12)
    ax.set_xlim(1, 5)
    ax.legend(fontsize=11)
    path = _resolve(f"{config['output']['visualizations_dir']}/distributions/rating_distribution.png")
    return _save(fig, path, config)


# ── 3. Refund Rate Distribution ───────────────────────────────────────────────

def plot_refund_rate_distribution(
    restaurant_summary: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fig, ax = _fig(config)
    vals = restaurant_summary["refund_rate"].dropna()
    ax.hist(vals, bins=15, color=config["visualization"]["bottom_color"], edgecolor="white", alpha=0.85)
    ax.axvline(vals.mean(), color="#2c3e50", linestyle="--", linewidth=2, label=f"Mean: {vals.mean():.1f}%")
    ax.set_title("Refund Rate Distribution Across Restaurants", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Refund Rate (%)", fontsize=12)
    ax.set_ylabel("Number of Restaurants", fontsize=12)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter())
    ax.legend(fontsize=11)
    path = _resolve(f"{config['output']['visualizations_dir']}/distributions/refund_rate_distribution.png")
    return _save(fig, path, config)


# ── 4. Delivery Time Distribution ─────────────────────────────────────────────

def plot_delivery_time_distribution(
    transactions: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    delivered = transactions[transactions["order_status"] == "Delivered"]
    vals = delivered["delivery_time_minutes"].dropna()

    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    axes[0].hist(vals, bins=30, color=config["visualization"]["neutral_color"], edgecolor="white", alpha=0.85)
    axes[0].axvline(vals.mean(), color="#e74c3c", linestyle="--", linewidth=2, label=f"Mean: {vals.mean():.0f} min")
    axes[0].set_title("Delivery Time Distribution", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Delivery Time (minutes)")
    axes[0].set_ylabel("Number of Orders")
    axes[0].legend()

    axes[1].boxplot(vals, vert=True, patch_artist=True,
                    boxprops=dict(facecolor=config["visualization"]["neutral_color"], alpha=0.7))
    axes[1].set_title("Delivery Time Box Plot", fontsize=13, fontweight="bold")
    axes[1].set_ylabel("Delivery Time (minutes)")
    axes[1].set_xticks([])

    fig.suptitle("Delivery Time Analysis", fontsize=15, fontweight="bold", y=1.02)
    path = _resolve(f"{config['output']['visualizations_dir']}/distributions/delivery_time_distribution.png")
    return _save(fig, path, config)


# ── 5. Weekly Order Volume Trend ──────────────────────────────────────────────

def plot_weekly_order_volume(
    weekly_df: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fleet_weekly = (
        weekly_df.groupby("week_label")
        .agg(total_orders=("total_orders", "sum"))
        .reset_index()
        .sort_values("week_label")
    )

    fig, ax = _fig(config)
    ax.plot(fleet_weekly["week_label"], fleet_weekly["total_orders"],
            marker="o", color=config["visualization"]["neutral_color"],
            linewidth=2.5, markersize=8, markerfacecolor="white", markeredgewidth=2)
    ax.fill_between(fleet_weekly["week_label"], fleet_weekly["total_orders"],
                    alpha=0.15, color=config["visualization"]["neutral_color"])
    ax.set_title("Weekly Order Volume — All Restaurants (Fleet)", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Week", fontsize=12)
    ax.set_ylabel("Total Orders", fontsize=12)
    ax.set_xticklabels(fleet_weekly["week_label"], rotation=45, ha="right")
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax.grid(axis="y", alpha=0.4)
    path = _resolve(f"{config['output']['visualizations_dir']}/trends/weekly_order_volume.png")
    return _save(fig, path, config)


# ── 6. Weekly Rating Trend ────────────────────────────────────────────────────

def plot_weekly_rating_trend(
    weekly_df: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fleet_weekly = (
        weekly_df.dropna(subset=["avg_rating"])
        .groupby("week_label")
        .agg(fleet_avg_rating=("avg_rating", "mean"))
        .reset_index()
        .sort_values("week_label")
    )

    fig, ax = _fig(config)
    ax.plot(fleet_weekly["week_label"], fleet_weekly["fleet_avg_rating"],
            marker="s", color=config["visualization"]["top_color"],
            linewidth=2.5, markersize=8, markerfacecolor="white", markeredgewidth=2)
    ax.axhline(fleet_weekly["fleet_avg_rating"].mean(), color="#95a5a6",
               linestyle="--", linewidth=1.5, label="Overall mean")
    ax.set_ylim(3.0, 5.0)
    ax.set_title("Weekly Average Rating Trend — Fleet", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Week", fontsize=12)
    ax.set_ylabel("Average Rating", fontsize=12)
    ax.set_xticklabels(fleet_weekly["week_label"], rotation=45, ha="right")
    ax.legend(fontsize=11)
    path = _resolve(f"{config['output']['visualizations_dir']}/trends/weekly_rating_trend.png")
    return _save(fig, path, config)


# ── 7. Refund Rate Trend ──────────────────────────────────────────────────────

def plot_refund_rate_trend(
    weekly_df: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    fleet_weekly = (
        weekly_df.groupby("week_label")
        .apply(lambda g: pd.Series({
            "refund_rate": g["refunded_orders"].sum() / g["total_orders"].sum() * 100
        }))
        .reset_index()
        .sort_values("week_label")
    )

    fig, ax = _fig(config)
    ax.plot(fleet_weekly["week_label"], fleet_weekly["refund_rate"],
            marker="^", color=config["visualization"]["bottom_color"],
            linewidth=2.5, markersize=8, markerfacecolor="white", markeredgewidth=2)
    ax.fill_between(fleet_weekly["week_label"], fleet_weekly["refund_rate"],
                    alpha=0.1, color=config["visualization"]["bottom_color"])
    ax.set_title("Weekly Refund Rate Trend — Fleet", fontsize=15, fontweight="bold", pad=15)
    ax.set_xlabel("Week", fontsize=12)
    ax.set_ylabel("Refund Rate (%)", fontsize=12)
    ax.set_xticklabels(fleet_weekly["week_label"], rotation=45, ha="right")
    ax.yaxis.set_major_formatter(mtick.PercentFormatter())
    path = _resolve(f"{config['output']['visualizations_dir']}/trends/refund_rate_trend.png")
    return _save(fig, path, config)


# ── 8. Top 10 Comparison ──────────────────────────────────────────────────────

def plot_top_bottom_comparison(
    top_df: pd.DataFrame, bottom_df: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    name_col = "restaurant_name" if "restaurant_name" in top_df.columns else "restaurant_id"

    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    # Top 10
    top_sorted = top_df.sort_values("overall_score")
    bars = axes[0].barh(top_sorted[name_col], top_sorted["overall_score"],
                        color=config["visualization"]["top_color"], alpha=0.85, edgecolor="white")
    axes[0].set_title("Top 10 Restaurants — Performance Score", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Overall Score (0–100)")
    axes[0].set_xlim(0, 100)
    for bar, val in zip(bars, top_sorted["overall_score"]):
        axes[0].text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                     f"{val:.1f}", va="center", fontsize=9)

    # Bottom 10
    bottom_sorted = bottom_df.sort_values("overall_score", ascending=False)
    bars2 = axes[1].barh(bottom_sorted[name_col], bottom_sorted["overall_score"],
                         color=config["visualization"]["bottom_color"], alpha=0.85, edgecolor="white")
    axes[1].set_title("Bottom 10 Restaurants — Performance Score", fontsize=13, fontweight="bold")
    axes[1].set_xlabel("Overall Score (0–100)")
    axes[1].set_xlim(0, 100)
    for bar, val in zip(bars2, bottom_sorted["overall_score"]):
        axes[1].text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                     f"{val:.1f}", va="center", fontsize=9)

    fig.suptitle("Top 10 vs Bottom 10 Restaurants", fontsize=15, fontweight="bold", y=1.01)
    path = _resolve(f"{config['output']['visualizations_dir']}/comparisons/top_bottom_comparison.png")
    return _save(fig, path, config)


# ── 10. KPI Correlation Heatmap ───────────────────────────────────────────────

def plot_kpi_heatmap(
    restaurant_summary: pd.DataFrame, config: dict | None = None
) -> str:
    if config is None:
        config = _load_config()
    _setup_style(config)

    kpi_cols = [
        c for c in [
            "order_volume", "avg_rating", "refund_rate",
            "delivery_time_avg", "delivery_time_std", "total_revenue", "avg_order_value"
        ] if c in restaurant_summary.columns
    ]

    corr = restaurant_summary[kpi_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr, mask=mask, annot=True, fmt=".2f", cmap="RdYlGn",
        center=0, linewidths=0.5, ax=ax,
        annot_kws={"size": 11},
        cbar_kws={"shrink": 0.8},
    )
    ax.set_title("KPI Correlation Heatmap", fontsize=15, fontweight="bold", pad=15)
    ax.set_xticklabels(ax.get_xticklabels(), rotation=30, ha="right", fontsize=10)
    ax.set_yticklabels(ax.get_yticklabels(), rotation=0, fontsize=10)
    path = _resolve(f"{config['output']['visualizations_dir']}/comparisons/kpi_correlation_heatmap.png")
    return _save(fig, path, config)


# ── Master runner ─────────────────────────────────────────────────────────────

def generate_all_visualizations(
    transactions: pd.DataFrame,
    restaurant_summary: pd.DataFrame,
    weekly_df: pd.DataFrame,
    top_df: pd.DataFrame,
    bottom_df: pd.DataFrame,
    config: dict | None = None,
) -> list[str]:
    """
    Generate and save all visualisations. Returns list of saved file paths.
    """
    if config is None:
        config = _load_config()

    logger.info("=" * 60)
    logger.info("Generating visualizations")
    logger.info("=" * 60)

    paths = []
    funcs = [
        ("Order volume distribution",   lambda: plot_order_volume_distribution(restaurant_summary, config)),
        ("Rating distribution",         lambda: plot_rating_distribution(restaurant_summary, config)),
        ("Refund rate distribution",    lambda: plot_refund_rate_distribution(restaurant_summary, config)),
        ("Delivery time distribution",  lambda: plot_delivery_time_distribution(transactions, config)),
        ("Weekly order volume trend",   lambda: plot_weekly_order_volume(weekly_df, config)),
        ("Weekly rating trend",         lambda: plot_weekly_rating_trend(weekly_df, config)),
        ("Refund rate trend",           lambda: plot_refund_rate_trend(weekly_df, config)),
        ("Top/Bottom comparison",       lambda: plot_top_bottom_comparison(top_df, bottom_df, config)),
        ("KPI correlation heatmap",     lambda: plot_kpi_heatmap(restaurant_summary, config)),
    ]

    for label, func in funcs:
        logger.info(f"  Generating: {label}")
        try:
            path = func()
            paths.append(path)
        except Exception as e:
            logger.error(f"  Failed to generate '{label}': {e}")

    logger.info(f"Visualizations complete: {len(paths)}/{len(funcs)} charts saved")
    return paths
