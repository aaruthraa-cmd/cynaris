"""
excel_report.py
───────────────
Generates the professional management-ready Excel workbook.

Sheets:
  1. Executive Summary
  2. Restaurant Performance Scorecard
  3. Top 10 Restaurants
  4. Bottom 10 Restaurants
  5. Weekly KPI Trends
  6. Data Quality Report
  7. Methodology

Formatting:
  - Conditional formatting (green/yellow/red bands on scores)
  - Data bars on order volume
  - Frozen header rows
  - Auto-fitted column widths
  - Filters on scorecard sheet
  - Professional header style
"""

import os
from datetime import datetime
import pandas as pd
import numpy as np
import openpyxl
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.formatting.rule import (
    ColorScaleRule, DataBarRule, CellIsRule, FormulaRule
)
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, Reference
import yaml
import warnings
warnings.filterwarnings("ignore")

from src.logger import get_logger
logger = get_logger(__name__)


# ── Style constants ───────────────────────────────────────────────────────────

HEADER_FILL   = PatternFill("solid", fgColor="1A3A4A")
HEADER_FONT   = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
SUBHEAD_FILL  = PatternFill("solid", fgColor="2E6DA4")
SUBHEAD_FONT  = Font(name="Calibri", bold=True, color="FFFFFF", size=10)
TITLE_FONT    = Font(name="Calibri", bold=True, size=14, color="1A3A4A")
LABEL_FONT    = Font(name="Calibri", bold=True, size=10)
BODY_FONT     = Font(name="Calibri", size=10)
ALT_FILL      = PatternFill("solid", fgColor="F2F7FB")
GREEN_FILL    = PatternFill("solid", fgColor="C6EFCE")
YELLOW_FILL   = PatternFill("solid", fgColor="FFEB9C")
RED_FILL      = PatternFill("solid", fgColor="FFC7CE")
GREEN_FONT    = Font(color="276221", bold=True)
YELLOW_FONT   = Font(color="9C5700", bold=True)
RED_FONT      = Font(color="9C0006", bold=True)
CENTER        = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT          = Alignment(horizontal="left",   vertical="center", wrap_text=True)
RIGHT         = Alignment(horizontal="right",  vertical="center")

THIN = Side(style="thin", color="D0D0D0")
MED  = Side(style="medium", color="AAAAAA")

def thin_border():
    return Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

def header_border():
    return Border(left=MED, right=MED, top=MED, bottom=MED)


def _load_config() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "settings.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


def _load_weights() -> dict:
    path = os.path.join(
        os.path.dirname(__file__), "..", "config", "kpi_weights.yaml"
    )
    with open(path) as f:
        return yaml.safe_load(f)


def _resolve(rel: str) -> str:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, rel)


def _auto_width(ws, min_w=10, max_w=45):
    """Auto-fit column widths based on content."""
    for col in ws.columns:
        max_len = 0
        for cell in col:
            try:
                val = str(cell.value) if cell.value is not None else ""
                max_len = max(max_len, len(val))
            except Exception:
                pass
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = min(max(max_len + 2, min_w), max_w)


def _write_title_row(ws, row: int, title: str, ncols: int) -> None:
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=ncols)
    cell = ws.cell(row=row, column=1, value=title)
    cell.font = TITLE_FONT
    cell.alignment = CENTER
    cell.fill = PatternFill("solid", fgColor="EAF2FB")
    ws.row_dimensions[row].height = 28


def _write_header_row(ws, row: int, headers: list[str]) -> None:
    for col_i, header in enumerate(headers, 1):
        cell = ws.cell(row=row, column=col_i, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = CENTER
        cell.border = header_border()
    ws.row_dimensions[row].height = 22


def _write_df_to_sheet(ws, df: pd.DataFrame, start_row: int, alternate: bool = True) -> int:
    """Write a DataFrame to a sheet starting at start_row. Returns next free row."""
    for r_idx, row_vals in enumerate(df.itertuples(index=False), start_row):
        for c_idx, val in enumerate(row_vals, 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            # Convert numpy types to Python native
            if isinstance(val, (np.integer,)):
                val = int(val)
            elif isinstance(val, (np.floating,)):
                val = float(val) if not np.isnan(val) else None
            cell.value = val
            cell.font = BODY_FONT
            cell.alignment = RIGHT if isinstance(val, (int, float)) else LEFT
            cell.border = thin_border()
            if alternate and (r_idx - start_row) % 2 == 1:
                cell.fill = ALT_FILL
    return start_row + len(df)


# ── Sheet builders ────────────────────────────────────────────────────────────

def _sheet_executive_summary(wb, ranked_df, weekly_df, anomalies, validation_report, config):
    ws = wb.create_sheet("Executive Summary")
    ws.sheet_view.showGridLines = False

    # Title block
    _write_title_row(ws, 1, "🍽  RESTAURANT PERFORMANCE ANALYTICS — EXECUTIVE SUMMARY", 6)
    ws.cell(row=2, column=1, value=f"Generated: {datetime.now().strftime('%d %B %Y, %H:%M')}")
    ws.cell(row=2, column=1).font = Font(name="Calibri", italic=True, size=9, color="888888")

    # Key metrics block
    headers = ["Metric", "Value"]
    _write_header_row(ws, 4, headers + [""] * 4)

    total = len(ranked_df)
    excellent = (ranked_df["performance_band"] == "Excellent").sum()
    good = (ranked_df["performance_band"] == "Good").sum()
    poor = (ranked_df["performance_band"] == "Needs Improvement").sum()

    metrics = [
        ("Total Restaurants Ranked",          f"{total}"),
        ("Excellent Performers (≥75 score)",  f"{excellent}  ({excellent/total*100:.0f}%)"),
        ("Good Performers (50–74 score)",      f"{good}  ({good/total*100:.0f}%)"),
        ("Needs Improvement (<50 score)",      f"{poor}  ({poor/total*100:.0f}%)"),
        ("Highest Score",                      f"{ranked_df['overall_score'].max():.1f}"),
        ("Lowest Score",                       f"{ranked_df['overall_score'].min():.1f}"),
        ("Fleet Avg Rating",                   f"{ranked_df['avg_rating'].mean():.2f} / 5.00"),
        ("Fleet Avg Refund Rate",              f"{ranked_df['refund_rate'].mean():.1f}%"),
        ("Fleet Avg Delivery Time",            f"{ranked_df['delivery_time_avg'].mean():.0f} min"),
        ("Analysis Period",                    "Jan – Mar 2024 (13 weeks)"),
        ("Anomalies Detected",                 str(len(anomalies))),
        ("Data Quality Status",                "✅ Passed" if validation_report.get("overall_passed") else "⚠️ Issues Found"),
    ]

    for r, (k, v) in enumerate(metrics, 5):
        ws.cell(row=r, column=1, value=k).font = LABEL_FONT
        ws.cell(row=r, column=2, value=v).font = BODY_FONT
        ws.cell(row=r, column=1).border = thin_border()
        ws.cell(row=r, column=2).border = thin_border()
        if r % 2 == 0:
            ws.cell(row=r, column=1).fill = ALT_FILL
            ws.cell(row=r, column=2).fill = ALT_FILL

    # Top 3 anomalies
    anomaly_start = 5 + len(metrics) + 2
    ws.cell(row=anomaly_start, column=1, value="Key Anomalies Detected").font = Font(bold=True, size=12, color="1A3A4A")

    for i, finding in enumerate(anomalies[:3], anomaly_start + 1):
        sev_map = {"high": "🔴", "medium": "🟡", "low": "🟢"}
        icon = sev_map.get(finding.get("severity", "low"), "⚪")
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=6)
        cell = ws.cell(row=i, column=1,
                       value=f"{icon} [{finding['severity'].upper()}] {finding['type'].replace('_', ' ').title()} — {finding['restaurant_id']}: {finding['description'][:200]}")
        cell.font = Font(name="Calibri", size=9)
        cell.alignment = LEFT
        ws.row_dimensions[i].height = 30

    _auto_width(ws)
    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 36
    ws.freeze_panes = "A3"


def _sheet_scorecard(wb, ranked_df, config, weights):
    ws = wb.create_sheet("Scorecard")
    ws.sheet_view.showGridLines = False

    name_col = "restaurant_name" if "restaurant_name" in ranked_df.columns else "restaurant_id"

    display_cols = [
        "rank", name_col, "city", "cuisine_type",
        "order_volume", "avg_rating",
        "refund_rate", "delivery_time_avg", "delivery_time_std",
        "overall_score", "performance_band",
    ]
    display_cols = [c for c in display_cols if c in ranked_df.columns]

    headers = {
        "rank": "Rank",
        name_col: "Restaurant",
        "city": "City",
        "cuisine_type": "Cuisine",
        "order_volume": "Orders",
        "avg_rating": "Avg Rating",
        "refund_rate": "Refund %",
        "delivery_time_avg": "Avg Delivery (min)",
        "delivery_time_std": "Delivery Std Dev",
        "overall_score": "Overall Score",
        "performance_band": "Band",
    }

    _write_title_row(ws, 1, "Restaurant Performance Scorecard — Full Rankings", len(display_cols))
    _write_header_row(ws, 2, [headers.get(c, c) for c in display_cols])

    df_display = ranked_df[display_cols].copy()
    _write_df_to_sheet(ws, df_display, start_row=3)

    # Conditional formatting on overall_score column
    score_col_idx = display_cols.index("overall_score") + 1
    score_col_letter = get_column_letter(score_col_idx)
    band_col_idx = display_cols.index("performance_band") + 1 if "performance_band" in display_cols else None
    n_rows = len(df_display)
    score_range = f"{score_col_letter}3:{score_col_letter}{n_rows + 2}"

    ws.conditional_formatting.add(
        score_range,
        CellIsRule(operator="greaterThanOrEqual", formula=["75"], fill=GREEN_FILL, font=GREEN_FONT)
    )
    ws.conditional_formatting.add(
        score_range,
        CellIsRule(operator="between", formula=["50", "74.99"], fill=YELLOW_FILL, font=YELLOW_FONT)
    )
    ws.conditional_formatting.add(
        score_range,
        CellIsRule(operator="lessThan", formula=["50"], fill=RED_FILL, font=RED_FONT)
    )

    # Data bar on order volume
    if "order_volume" in display_cols:
        vol_col_idx = display_cols.index("order_volume") + 1
        vol_col_letter = get_column_letter(vol_col_idx)
        ws.conditional_formatting.add(
            f"{vol_col_letter}3:{vol_col_letter}{n_rows + 2}",
            DataBarRule(start_type="min", start_value=0, end_type="max", end_value=None,
                        color="638EC6")
        )

    # Colour scale on avg_rating
    if "avg_rating" in display_cols:
        rat_col = get_column_letter(display_cols.index("avg_rating") + 1)
        ws.conditional_formatting.add(
            f"{rat_col}3:{rat_col}{n_rows + 2}",
            ColorScaleRule(start_type="min", start_color="FFC7CE",
                           mid_type="percentile", mid_value=50, mid_color="FFEB9C",
                           end_type="max", end_color="C6EFCE")
        )

    # Freeze header rows and add filter
    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:{get_column_letter(len(display_cols))}2"
    _auto_width(ws)


def _sheet_top_bottom(wb, top_df, bottom_df):
    for label, df in [("Top 10", top_df), ("Bottom 10", bottom_df)]:
        ws = wb.create_sheet(label)
        ws.sheet_view.showGridLines = False

        name_col = "restaurant_name" if "restaurant_name" in df.columns else "restaurant_id"
        display_cols = [
            "rank", name_col, "order_volume", "avg_rating",
            "refund_rate", "delivery_time_avg", "delivery_time_std",
            "overall_score", "performance_band",
        ]
        display_cols = [c for c in display_cols if c in df.columns]

        is_top = label == "Top 10"
        title = "🏆 Top 10 Performing Restaurants" if is_top else "⚠️  Bottom 10 Performing Restaurants"
        fill_color = "C6EFCE" if is_top else "FFC7CE"

        _write_title_row(ws, 1, title, len(display_cols))
        _write_header_row(ws, 2, display_cols)
        _write_df_to_sheet(ws, df[display_cols], start_row=3)

        # Highlight all rows
        for row in ws.iter_rows(min_row=3, max_row=2 + len(df)):
            for cell in row:
                cell.fill = PatternFill("solid", fgColor=fill_color)

        ws.freeze_panes = "A3"
        _auto_width(ws)


def _sheet_weekly_trends(wb, weekly_df):
    ws = wb.create_sheet("Weekly KPI Trends")
    ws.sheet_view.showGridLines = False

    fleet = (
        weekly_df.groupby("week_label")
        .apply(lambda g: pd.Series({
            "total_orders": g["total_orders"].sum(),
            "avg_rating": g["avg_rating"].mean(),
            "refund_rate": (g["refunded_orders"].sum() / g["total_orders"].sum() * 100),
            "avg_delivery_time": g["delivery_time_avg"].mean(),
        }))
        .reset_index()
        .sort_values("week_label")
        .round(2)
    )

    _write_title_row(ws, 1, "Weekly KPI Trends — Fleet Aggregated", len(fleet.columns))
    _write_header_row(ws, 2, ["Week", "Total Orders", "Avg Rating", "Refund Rate %", "Avg Delivery (min)"])
    _write_df_to_sheet(ws, fleet, start_row=3)

    ws.freeze_panes = "A3"
    ws.auto_filter.ref = f"A2:E{len(fleet) + 2}"
    _auto_width(ws)


def _sheet_data_quality(wb, validation_report):
    ws = wb.create_sheet("Data Quality Report")
    ws.sheet_view.showGridLines = False

    _write_title_row(ws, 1, "Data Quality Validation Report", 4)

    row = 3
    for dataset_name, rep in [
        ("Sales Transactions", validation_report.get("transactions", {})),
        ("Product Catalogue", validation_report.get("products", {})),
        ("Customer Profiles", validation_report.get("customers", {})),
    ]:
        ws.cell(row=row, column=1, value=dataset_name).font = Font(bold=True, size=11, color="1A3A4A")
        row += 1
        ws.cell(row=row, column=1, value="Total Rows").font = LABEL_FONT
        ws.cell(row=row, column=2, value=rep.get("total_rows", "N/A"))
        row += 1
        ws.cell(row=row, column=1, value="Status").font = LABEL_FONT
        status_cell = ws.cell(row=row, column=2)
        if rep.get("passed"):
            status_cell.value = "✅ Passed"
            status_cell.fill = GREEN_FILL
        else:
            status_cell.value = "⚠️ Issues Found"
            status_cell.fill = YELLOW_FILL
        row += 1

        issues = rep.get("issues", [])
        if issues:
            for issue in issues:
                ws.cell(row=row, column=2, value=f"• {issue}").font = Font(color="9C0006", size=9)
                row += 1
        else:
            ws.cell(row=row, column=2, value="No issues found.").font = Font(color="276221", size=9)
            row += 1
        row += 1

    _auto_width(ws)


def _sheet_methodology(wb, weights):
    ws = wb.create_sheet("Methodology")
    ws.sheet_view.showGridLines = False

    _write_title_row(ws, 1, "KPI Methodology & Scoring Framework", 4)

    kpi_data = [
        ("KPI", "Formula", "Direction", "Weight"),
        ("Order Volume",           "COUNT(DISTINCT valid order_id) per restaurant", "Higher = Better", f"{weights['kpi_weights']['order_volume']['weight']}"),
        ("Average Rating",         "MEAN(customer_rating) for Delivered orders only", "Higher = Better", f"{weights['kpi_weights']['avg_rating']['weight']}"),
        ("Refund Rate",            "Refunded orders / Valid orders × 100", "Lower = Better", f"{weights['kpi_weights']['refund_rate']['weight']}"),
        ("Avg Delivery Time",      "MEAN(delivery_time_minutes) for Delivered orders", "Lower = Better", f"{weights['kpi_weights']['delivery_time_avg']['weight']}"),
        ("Delivery Std Deviation", "STD(delivery_time_minutes) — consistency metric", "Lower = Better", f"{weights['kpi_weights']['delivery_time_std']['weight']}"),
    ]

    for r, row_vals in enumerate(kpi_data, 3):
        for c, val in enumerate(row_vals, 1):
            cell = ws.cell(row=r, column=c, value=val)
            if r == 3:
                cell.font = HEADER_FONT
                cell.fill = HEADER_FILL
                cell.alignment = CENTER
            else:
                cell.font = BODY_FONT
                cell.alignment = LEFT
            cell.border = thin_border()

    notes = [
        "",
        "Normalisation: Min-Max scaling applied to each KPI independently before weighting.",
        "Scoring: overall_score = Σ (weight_i / Σweights) × normalised_score_i × 100",
        "Score Bands: Excellent ≥ 75  |  Good 50–74  |  Needs Improvement < 50",
        "Eligibility: Restaurants with fewer than 10 valid orders excluded from rankings.",
        "Valid orders: Delivered + Refunded + Partially Refunded (Cancelled orders excluded).",
        "Ratings: Only from Delivered orders (Cancelled/Refunded carry no meaningful rating).",
        "To change weights: edit config/kpi_weights.yaml and re-run python main.py",
    ]
    for i, note in enumerate(notes, len(kpi_data) + 4):
        cell = ws.cell(row=i, column=1, value=note)
        cell.font = Font(name="Calibri", size=9, italic=True, color="555555")
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=4)

    _auto_width(ws)


# ── Master builder ────────────────────────────────────────────────────────────

def generate_excel_report(
    ranked_df: pd.DataFrame,
    top_df: pd.DataFrame,
    bottom_df: pd.DataFrame,
    weekly_df: pd.DataFrame,
    anomalies: list[dict],
    validation_report: dict,
    config: dict | None = None,
) -> str:
    """
    Build and save the complete Excel workbook.

    Returns the saved file path.
    """
    if config is None:
        config = _load_config()
    weights = _load_weights()

    logger.info("=" * 60)
    logger.info("Generating Excel report")
    logger.info("=" * 60)

    wb = openpyxl.Workbook()
    # Remove default sheet
    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    logger.info("  Building: Executive Summary")
    _sheet_executive_summary(wb, ranked_df, weekly_df, anomalies, validation_report, config)

    logger.info("  Building: Scorecard")
    _sheet_scorecard(wb, ranked_df, config, weights)

    logger.info("  Building: Top 10 / Bottom 10")
    _sheet_top_bottom(wb, top_df, bottom_df)

    logger.info("  Building: Weekly KPI Trends")
    _sheet_weekly_trends(wb, weekly_df)

    logger.info("  Building: Data Quality Report")
    _sheet_data_quality(wb, validation_report)

    logger.info("  Building: Methodology")
    _sheet_methodology(wb, weights)

    # Save
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"restaurant_performance_{timestamp}.xlsx"
    out_dir = _resolve(config["output"]["excel_dir"])
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, filename)
    wb.save(path)
    logger.info(f"Excel report saved: {path}")
    return path
