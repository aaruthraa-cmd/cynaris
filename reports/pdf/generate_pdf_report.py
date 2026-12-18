"""
generate_pdf_report.py
──────────────────────
Generates the PDF management summary report using only the standard
library + matplotlib (no LaTeX, no WeasyPrint dependency).

Run:  python reports/pdf/generate_pdf_report.py
Output: reports/pdf/restaurant_performance_summary.pdf
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np
import pandas as pd
from datetime import datetime

from src.data_loader import load_all, build_restaurant_master
from src.data_cleaning import run_cleaning_pipeline
from src.feature_engineering import build_restaurant_summary, build_restaurant_weekly_agg
from src.kpi_calculator import calculate_kpi_scores, calculate_rating_trend
from src.restaurant_ranking import rank_restaurants, get_top_n, get_bottom_n
from src.anomaly_detection import run_anomaly_detection

# ── Colour palette ─────────────────────────────────────────────────────────
C_DARK   = '#1A3A4A'
C_BLUE   = '#2E6DA4'
C_GREEN  = '#27AE60'
C_YELLOW = '#F39C12'
C_RED    = '#E74C3C'
C_LIGHT  = '#EAF2FB'
C_WHITE  = '#FFFFFF'

OUT_PATH = os.path.join(os.path.dirname(__file__), 'restaurant_performance_summary.pdf')


def _header(fig, title: str, subtitle: str = '') -> None:
    fig.patch.set_facecolor(C_WHITE)
    fig.text(0.5, 0.97, title, ha='center', va='top',
             fontsize=18, fontweight='bold', color=C_DARK)
    if subtitle:
        fig.text(0.5, 0.93, subtitle, ha='center', va='top',
                 fontsize=11, color='#555555')


def _footer(fig) -> None:
    fig.text(0.5, 0.01,
             f'Zomato Restaurant Analytics System  •  Generated {datetime.now().strftime("%d %b %Y")}  •  Cynaris Solutions Internship',
             ha='center', va='bottom', fontsize=7, color='#999999')


def page_title(pdf):
    fig = plt.figure(figsize=(11, 8.5))
    fig.patch.set_facecolor(C_DARK)

    fig.text(0.5, 0.65, '🍽  RESTAURANT PERFORMANCE', ha='center',
             fontsize=28, fontweight='bold', color=C_WHITE)
    fig.text(0.5, 0.56, 'ANALYTICS SYSTEM', ha='center',
             fontsize=28, fontweight='bold', color=C_WHITE)
    fig.text(0.5, 0.46, 'Management Summary Report', ha='center',
             fontsize=16, color='#AAAAAA')
    fig.text(0.5, 0.38, 'Analysis Period: January – March 2024  •  13 Weeks  •  50 Restaurants',
             ha='center', fontsize=12, color='#BBBBBB')
    fig.text(0.5, 0.30, f'Generated: {datetime.now().strftime("%d %B %Y")}',
             ha='center', fontsize=11, color='#888888')
    fig.text(0.5, 0.18, 'Cynaris Solutions  •  Data Analyst Internship Project',
             ha='center', fontsize=10, color='#666666')

    # Decorative rule
    ax = fig.add_axes([0.2, 0.52, 0.6, 0.004])
    ax.set_facecolor('#007F86')
    ax.axis('off')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_executive_summary(pdf, ranked_df, anomalies):
    fig = plt.figure(figsize=(11, 8.5))
    _header(fig, 'Executive Summary', 'Key metrics at a glance — Jan–Mar 2024')
    _footer(fig)

    # Metric cards (2 rows × 4 cols)
    total = len(ranked_df)
    excellent = (ranked_df['performance_band'] == 'Excellent').sum()
    good      = (ranked_df['performance_band'] == 'Good').sum()
    poor      = (ranked_df['performance_band'] == 'Needs Improvement').sum()

    cards = [
        ('Total Restaurants',   str(total),                       C_BLUE),
        ('Excellent (≥75)',     f'{excellent}  ({excellent/total*100:.0f}%)',  C_GREEN),
        ('Good (50–74)',        f'{good}  ({good/total*100:.0f}%)',            C_YELLOW),
        ('Needs Improvement',  f'{poor}  ({poor/total*100:.0f}%)',             C_RED),
        ('Highest Score',      f'{ranked_df["overall_score"].max():.1f}',      C_GREEN),
        ('Lowest Score',       f'{ranked_df["overall_score"].min():.1f}',      C_RED),
        ('Fleet Avg Rating',   f'{ranked_df["avg_rating"].mean():.2f} / 5.00', C_BLUE),
        ('Anomalies Detected', str(len(anomalies)),                             C_YELLOW),
    ]

    for i, (label, value, color) in enumerate(cards):
        row, col = divmod(i, 4)
        x = 0.05 + col * 0.235
        y = 0.72 - row * 0.22
        ax = fig.add_axes([x, y, 0.21, 0.17])
        ax.set_facecolor(color)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        ax.text(0.5, 0.65, value, ha='center', va='center',
                fontsize=18, fontweight='bold', color=C_WHITE)
        ax.text(0.5, 0.20, label, ha='center', va='center',
                fontsize=9, color=C_WHITE, alpha=0.9)

    # Fleet KPI bar
    kpi_labels = ['Avg Rating\n(÷5×100)', 'Refund Rate\n(%)', 'Avg Delivery\n(min÷90×100)']
    kpi_values = [
        ranked_df['avg_rating'].mean() / 5 * 100,
        ranked_df['refund_rate'].mean(),
        ranked_df['delivery_time_avg'].mean() / 90 * 100,
    ]
    kpi_colors = [C_GREEN, C_RED, C_YELLOW]

    ax2 = fig.add_axes([0.07, 0.10, 0.86, 0.22])
    bars = ax2.bar(kpi_labels, kpi_values, color=kpi_colors, edgecolor='white', width=0.5)
    for bar, val in zip(bars, kpi_values):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                 f'{val:.1f}', ha='center', fontsize=11, fontweight='bold', color=C_DARK)
    ax2.set_ylim(0, 100)
    ax2.set_title('Fleet KPI Indicators (normalised to 0–100 scale)',
                  fontsize=10, color=C_DARK, pad=6)
    ax2.spines[['top','right']].set_visible(False)
    ax2.set_facecolor(C_LIGHT)

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_top_bottom(pdf, top_df, bottom_df):
    name_col = 'restaurant_name' if 'restaurant_name' in top_df.columns else 'restaurant_id'

    fig, axes = plt.subplots(1, 2, figsize=(11, 8.5))
    _header(fig, 'Top 10 vs Bottom 10 Restaurants', 'Ranked by Overall Performance Score (0–100)')
    _footer(fig)
    fig.patch.set_facecolor(C_WHITE)

    # Top 10
    top_s = top_df.sort_values('overall_score')
    bars = axes[0].barh(top_s[name_col], top_s['overall_score'],
                        color=C_GREEN, edgecolor='white', alpha=0.88)
    for bar, val in zip(bars, top_s['overall_score']):
        axes[0].text(bar.get_width() + 0.4, bar.get_y() + bar.get_height()/2,
                     f'{val:.1f}', va='center', fontsize=8.5, fontweight='bold')
    axes[0].set_xlim(0, 100)
    axes[0].set_title('🏆  Top 10', fontsize=13, fontweight='bold', color=C_GREEN, pad=8)
    axes[0].set_xlabel('Overall Score')
    axes[0].spines[['top','right']].set_visible(False)
    axes[0].set_facecolor(C_LIGHT)

    # Bottom 10
    bot_s = bottom_df.sort_values('overall_score', ascending=False)
    bars2 = axes[1].barh(bot_s[name_col], bot_s['overall_score'],
                         color=C_RED, edgecolor='white', alpha=0.88)
    for bar, val in zip(bars2, bot_s['overall_score']):
        axes[1].text(bar.get_width() + 0.4, bar.get_y() + bar.get_height()/2,
                     f'{val:.1f}', va='center', fontsize=8.5, fontweight='bold')
    axes[1].set_xlim(0, 100)
    axes[1].set_title('⚠️   Bottom 10', fontsize=13, fontweight='bold', color=C_RED, pad=8)
    axes[1].set_xlabel('Overall Score')
    axes[1].spines[['top','right']].set_visible(False)
    axes[1].set_facecolor(C_LIGHT)

    plt.subplots_adjust(top=0.88, bottom=0.07, wspace=0.35)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_kpi_distributions(pdf, restaurant_summary):
    fig, axes = plt.subplots(2, 2, figsize=(11, 8.5))
    _header(fig, 'KPI Distributions', 'All 50 restaurants — full analysis period')
    _footer(fig)
    fig.patch.set_facecolor(C_WHITE)

    kpis = [
        ('order_volume',      'Order Volume',          'steelblue',  'Orders'),
        ('avg_rating',        'Average Rating',        C_GREEN,      'Rating (1–5)'),
        ('refund_rate',       'Refund Rate',           C_RED,        '% Refunded'),
        ('delivery_time_avg', 'Avg Delivery Time',     C_YELLOW,     'Minutes'),
    ]

    for ax, (col, title, color, xlabel) in zip(axes.flat, kpis):
        vals = restaurant_summary[col].dropna()
        ax.hist(vals, bins=14, color=color, edgecolor='white', alpha=0.85)
        ax.axvline(vals.mean(), color=C_DARK, linestyle='--', linewidth=1.8,
                   label=f'Mean: {vals.mean():.1f}')
        ax.set_title(title, fontsize=11, fontweight='bold', color=C_DARK)
        ax.set_xlabel(xlabel, fontsize=9)
        ax.set_ylabel('Restaurants', fontsize=9)
        ax.legend(fontsize=8)
        ax.spines[['top','right']].set_visible(False)
        ax.set_facecolor(C_LIGHT)

    plt.subplots_adjust(top=0.88, hspace=0.40, wspace=0.32)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_weekly_trends(pdf, weekly_df):
    fleet = (
        weekly_df.groupby('week_label')
        .apply(lambda g: pd.Series({
            'total_orders': g['total_orders'].sum(),
            'avg_rating':   g['avg_rating'].mean(),
            'refund_rate':  g['refunded_orders'].sum() / g['total_orders'].sum() * 100,
        }))
        .reset_index()
        .sort_values('week_label')
    )

    fig, axes = plt.subplots(3, 1, figsize=(11, 8.5))
    _header(fig, 'Weekly KPI Trends', 'Fleet aggregated — 13-week view')
    _footer(fig)
    fig.patch.set_facecolor(C_WHITE)

    configs = [
        ('total_orders', 'Weekly Order Volume',  C_BLUE,   'Orders'),
        ('avg_rating',   'Weekly Avg Rating',    C_GREEN,  'Rating'),
        ('refund_rate',  'Weekly Refund Rate',   C_RED,    '% Refunded'),
    ]
    for ax, (col, title, color, ylabel) in zip(axes, configs):
        ax.plot(fleet['week_label'], fleet[col], marker='o', color=color,
                linewidth=2, markersize=6, markerfacecolor='white', markeredgewidth=2)
        ax.fill_between(range(len(fleet)), fleet[col].values,
                        alpha=0.10, color=color)
        ax.set_xticks(range(len(fleet)))
        ax.set_xticklabels(fleet['week_label'], rotation=45, ha='right', fontsize=7)
        ax.set_title(title, fontsize=10, fontweight='bold', color=C_DARK)
        ax.set_ylabel(ylabel, fontsize=8)
        ax.spines[['top','right']].set_visible(False)
        ax.set_facecolor(C_LIGHT)

    plt.subplots_adjust(top=0.88, hspace=0.65, bottom=0.08)
    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_anomalies(pdf, anomalies):
    fig = plt.figure(figsize=(11, 8.5))
    _header(fig, 'Anomaly Detection Report', 'Evidence-based findings from statistical analysis')
    _footer(fig)
    fig.patch.set_facecolor(C_WHITE)

    sev_color = {'high': C_RED, 'medium': C_YELLOW, 'low': C_GREEN}
    top3 = anomalies[:3]

    for i, finding in enumerate(top3):
        y_top = 0.82 - i * 0.26
        color = sev_color.get(finding['severity'], C_BLUE)

        # Coloured severity bar
        ax_bar = fig.add_axes([0.05, y_top - 0.01, 0.007, 0.19])
        ax_bar.set_facecolor(color)
        ax_bar.axis('off')

        # Content
        sev_label = finding['severity'].upper()
        type_label = finding['type'].replace('_', ' ').title()
        fig.text(0.07, y_top + 0.14,
                 f'Finding #{i+1}  [{sev_label}]  —  {type_label}',
                 fontsize=11, fontweight='bold', color=color)
        fig.text(0.07, y_top + 0.09,
                 f'Restaurant: {finding["restaurant_id"]}',
                 fontsize=9, color=C_DARK)

        desc = finding['description']
        # Wrap at ~110 chars
        words = desc.split()
        lines, line = [], []
        for w in words:
            if sum(len(x)+1 for x in line) + len(w) > 110:
                lines.append(' '.join(line))
                line = [w]
            else:
                line.append(w)
        if line:
            lines.append(' '.join(line))

        for j, ln in enumerate(lines[:3]):
            fig.text(0.07, y_top + 0.05 - j*0.038,
                     ln, fontsize=8.5, color='#333333')

        # Light divider
        ax_div = fig.add_axes([0.05, y_top - 0.025, 0.90, 0.001])
        ax_div.set_facecolor('#DDDDDD')
        ax_div.axis('off')

    if len(anomalies) > 3:
        fig.text(0.5, 0.06,
                 f'+ {len(anomalies)-3} additional findings in data/processed/anomaly_report.csv',
                 ha='center', fontsize=9, color='#777777', style='italic')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def page_methodology(pdf):
    fig = plt.figure(figsize=(11, 8.5))
    _header(fig, 'Methodology & Scoring Framework', '')
    _footer(fig)
    fig.patch.set_facecolor(C_WHITE)

    rows = [
        ('KPI', 'Formula', 'Direction', 'Weight'),
        ('Order Volume',           'COUNT(DISTINCT valid order_id)',              '↑ Higher = Better', '25%'),
        ('Average Rating',         'AVG(customer_rating)  Delivered only',       '↑ Higher = Better', '30%'),
        ('Refund Rate',            'Refunded orders / Valid orders × 100',        '↓ Lower = Better',  '20%'),
        ('Avg Delivery Time',      'AVG(delivery_time_minutes)  Delivered only', '↓ Lower = Better',  '15%'),
        ('Delivery Std Deviation', 'STD(delivery_time_minutes)  consistency',    '↓ Lower = Better',  '10%'),
    ]

    col_x  = [0.05, 0.28, 0.65, 0.84]
    row_y0 = 0.78
    row_h  = 0.09

    for r_i, row in enumerate(rows):
        y = row_y0 - r_i * row_h
        bg = C_DARK if r_i == 0 else (C_LIGHT if r_i % 2 == 0 else C_WHITE)
        fc = C_WHITE if r_i == 0 else C_DARK
        rect = mpatches.FancyBboxPatch((0.04, y - 0.012), 0.92, row_h - 0.005,
                                        boxstyle='round,pad=0.005',
                                        facecolor=bg, edgecolor='none',
                                        transform=fig.transFigure, figure=fig)
        fig.add_artist(rect)
        for x, cell in zip(col_x, row):
            fig.text(x, y + 0.028, cell, fontsize=9,
                     fontweight='bold' if r_i == 0 else 'normal',
                     color=fc, va='center')

    notes = [
        'Normalisation: Min-Max scaling  →  each KPI mapped to [0, 1] independently.',
        'Score formula: overall_score = Σ (weight_i / Σweights) × normalised_score_i  × 100',
        'Bands:  Excellent ≥ 75   |   Good 50–74   |   Needs Improvement < 50',
        'Eligibility: restaurants with fewer than 10 valid orders excluded from rankings.',
        'To change weights: edit  config/kpi_weights.yaml  →  re-run  python main.py',
    ]
    for i, note in enumerate(notes):
        fig.text(0.05, 0.19 - i * 0.038, f'• {note}', fontsize=8.5, color='#444444')

    pdf.savefig(fig, bbox_inches='tight')
    plt.close(fig)


def build_pdf():
    print('Loading data...', flush=True)
    transactions_raw, products_raw, customers_raw = load_all()
    transactions, products, customers = run_cleaning_pipeline(
        transactions_raw, products_raw, customers_raw
    )
    restaurant_master = build_restaurant_master(transactions, products)
    restaurant_summary = build_restaurant_summary(transactions)
    weekly_df = build_restaurant_weekly_agg(transactions)
    weekly_df = calculate_rating_trend(weekly_df)
    scored_df = calculate_kpi_scores(restaurant_summary)
    ranked_df = rank_restaurants(scored_df, restaurant_master)
    top_df    = get_top_n(ranked_df)
    bottom_df = get_bottom_n(ranked_df)
    anomalies = run_anomaly_detection(transactions, restaurant_summary, weekly_df)

    print(f'Building PDF → {OUT_PATH}', flush=True)
    with PdfPages(OUT_PATH) as pdf:
        page_title(pdf)
        page_executive_summary(pdf, ranked_df, anomalies)
        page_top_bottom(pdf, top_df, bottom_df)
        page_kpi_distributions(pdf, restaurant_summary)
        page_weekly_trends(pdf, weekly_df)
        page_anomalies(pdf, anomalies)
        page_methodology(pdf)

        d = pdf.infodict()
        d['Title']   = 'Restaurant Performance Analytics — Management Summary'
        d['Author']  = 'Cynaris Solutions Data Analyst Internship'
        d['Subject'] = 'KPI Scorecard Jan–Mar 2024'
        d['CreationDate'] = datetime.now()

    size_kb = os.path.getsize(OUT_PATH) // 1024
    print(f'✅  PDF saved: {OUT_PATH}  ({size_kb} KB, 7 pages)')


if __name__ == '__main__':
    build_pdf()
