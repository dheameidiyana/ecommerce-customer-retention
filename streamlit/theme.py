from __future__ import annotations

import html
from contextlib import contextmanager

import streamlit as st

# ---------------------------------------------------------------------------
# Forest Workspace — Palette V1
# ---------------------------------------------------------------------------
FOREST = "#24402F"
DEEP = "#1B3025"
LIME = "#C9EA8D"
CREAM = "#E9E6DC"
PANEL = "#F7F5EE"
INK = "#111A15"
MUTED = "#6F7A71"
LINE = "#DCD7CA"
LINE_STRONG = "#C9C3B4"
WHITE = "#FFFFFF"
SOFT = "#F1EDE3"
LIME_SOFT = "#E4EFD2"

SUCCESS = "#3C7A54"
WARNING = "#D9772F"
DANGER = "#B42318"
INFO = "#4E6B57"
SUCCESS_TINT = "#E7F6DF"
WARNING_TINT = "#F8EDDA"
DANGER_TINT = "#F7E3E1"

CHART1 = "#6F9A4E"
CHART2 = "#2F5D45"
CHART3 = "#7A9A5A"
CHART_GRID = "#E6E2D8"
SERIES = [CHART1, CHART2, CHART3, WARNING, DANGER, INFO, SUCCESS]

# Forest Workspace semantic aliases (match design palette naming).
PANEL_SOFT = PANEL          # #F7F5EE kartu
CANVAS = "#F0ECE0"          # latar konten beige agar kartu putih menonjol
POTENTIAL = CHART3          # #7A9A5A segmen Potential
SLATEBLUE = INFO            # #4E6B57 info
EMBER = WARNING             # #D9772F berisiko
OK = SUCCESS                # #3C7A54 aktif/sukses
DISPLAY_FONT = "'Fraunces', Georgia, 'Times New Roman', serif"
BODY_FONT = "'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"

# Backward-compatible aliases.
NAVY = FOREST
ROYAL = CHART1
ORANGE = WARNING
GOLD = LIME

SEGMENT_TONE = {
    "Champions": "success",
    "Loyal Customers": "success",
    "Potential Loyalist": "lime",
    "New Customers": "info",
    "Need Attention": "warning",
    "At Risk": "warning",
    "Hibernating": "gray",
    "Lost": "danger",
}

SEGMENT_COLOR = {
    "Champions": SUCCESS,
    "Loyal Customers": CHART2,
    "Potential Loyalist": CHART3,
    "New Customers": INFO,
    "Need Attention": WARNING,
    "At Risk": WARNING,
    "Hibernating": MUTED,
    "Lost": DANGER,
}

ICONS = {
    "wallet": '<rect x="3" y="6" width="18" height="14" rx="2"/><path d="M3 10h18"/><path d="M16 15h2"/>',
    "cart": '<circle cx="9" cy="20" r="1"/><circle cx="18" cy="20" r="1"/><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.6L21 8H6"/>',
    "users": '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    "receipt": '<path d="M6 2h12v20l-3-2-3 2-3-2-3 2V2z"/><path d="M9 7h6"/><path d="M9 11h6"/>',
    "repeat": '<path d="M17 1l4 4-4 4"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><path d="M7 23l-4-4 4-4"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/>',
    "star": '<polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>',
    "alert": '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "trending": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
    "chart": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
    "target": '<circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/>',
    "map": '<path d="M21 10c0 7-9 13-9 13S3 17 3 10a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "arrow": '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/>',
    "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z"/>',
}


def svg_icon(name: str, size: int = 18) -> str:
    path = ICONS.get(name, ICONS["chart"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round">{path}</svg>'
    )


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------
def money(value: float, compact: bool = True) -> str:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "-"
    if value != value:
        return "-"
    if compact:
        absolute = abs(value)
        if absolute >= 1_000_000:
            return f"${value / 1_000_000:,.2f}M"
        if absolute >= 1_000:
            return f"${value / 1_000:,.1f}K"
    return f"${value:,.0f}"


def number(value: float) -> str:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "-"
    if value != value:
        return "-"
    return f"{value:,.0f}"


def pct(value: float, digits: int = 1) -> str:
    try:
        value = float(value)
    except (TypeError, ValueError):
        return "-"
    if value != value:
        return "-"
    return f"{value * 100:,.{digits}f}%"


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------
ROOT = f"""
:root {{
  --forest: {FOREST};
  --deep: {DEEP};
  --lime: {LIME};
  --cream: {CREAM};
  --panel: {PANEL};
  --ink: {INK};
  --muted: {MUTED};
  --line: {LINE};
  --line-strong: {LINE_STRONG};
  --white: {WHITE};
  --soft: {SOFT};
  --lime-soft: {LIME_SOFT};
  --success: {SUCCESS};
  --warning: {WARNING};
  --danger: {DANGER};
  --info: {INFO};
  --success-tint: {SUCCESS_TINT};
  --warning-tint: {WARNING_TINT};
  --danger-tint: {DANGER_TINT};
  --panel-soft: {PANEL_SOFT};
  --canvas: {CANVAS};
  --font-display: {DISPLAY_FONT};
  --font-body: {BODY_FONT};
}}
"""

FONT_IMPORT = (
    "@import url('https://fonts.googleapis.com/css2?"
    "family=Fraunces:opsz,wght@9..144,400;9..144,500;9..144,600;9..144,700;9..144,800"
    "&family=Manrope:wght@400;500;600;700;800"
    "&family=Sora:wght@500;600;700;800&display=swap');"
)

STATIC_CSS = """
html, body, .stApp, [class*="css"] {
  font-family: 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  color: var(--ink);
}
h1, h2, h3, h4, .display { font-family: 'Sora', 'Manrope', sans-serif; }

#MainMenu, header[data-testid="stHeader"], footer,
[data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stDeployButton,
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarResizeHandle"] {
  display: none !important;
}

[data-testid="stAppViewContainer"], .stApp {
  background: var(--canvas);
}
[data-testid="stMain"] {
  background: var(--canvas) !important;
  width: 100%;
  max-width: none;
  height: 100% !important;
  margin: 0 !important;
  overflow-y: auto !important;
}
[data-testid="stMainBlockContainer"], .block-container {
  max-width: 1400px;
  width: 100%;
  min-height: 0;
  height: auto !important;
  margin: 0 auto;
  padding: 1.2rem 1.8rem 2.6rem;
  background: transparent !important;
  border-radius: 0;
  box-shadow: none;
}
[data-testid="stVerticalBlock"] { gap: 0.6rem; }
[data-testid="stHorizontalBlock"] { gap: 0.7rem; }

/* ------------------------------- Top nav ----------------------------- */
.brand-mark { display: flex; align-items: center; gap: 9px; }
.brand-dot {
  width: 11px;
  height: 11px;
  border-radius: 50%;
  background: var(--lime);
  box-shadow: 0 0 0 4px var(--lime-soft);
  flex: 0 0 11px;
}
.brand-word {
  font-family: 'Sora', sans-serif;
  color: var(--forest);
  font-size: 18px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.nav-meta { display: flex; justify-content: flex-end; }
.nav-date {
  background: var(--white);
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 10px;
  font-weight: 700;
  padding: 5px 11px;
  border-radius: 999px;
  white-space: nowrap;
}
.nav-divider { height: 1px; background: var(--line); margin: 6px 0 2px; }

/* ------------------------------- Pills ------------------------------- */
.st-key-nav [data-testid="stButtonGroup"] > div[role="radiogroup"],
.st-key-segment_filter [data-testid="stButtonGroup"] > div[role="radiogroup"] {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  width: auto;
  padding: 2px 0;
}
button[data-variant="pills"] {
  border: 1px solid var(--line) !important;
  background: transparent !important;
  color: var(--muted) !important;
  border-radius: 999px !important;
  padding: 5px 12px !important;
  min-height: 0 !important;
  box-shadow: none !important;
  font-family: 'Manrope', sans-serif !important;
  font-size: 11px !important;
  font-weight: 700 !important;
  line-height: 1.2 !important;
  flex: 0 0 auto;
}
button[data-variant="pills"] p {
  color: inherit !important;
  font-family: inherit !important;
  font-size: inherit !important;
  font-weight: inherit !important;
  line-height: inherit !important;
  margin: 0 !important;
}
button[data-variant="pills"]:hover {
  border-color: var(--lime) !important;
  color: var(--forest) !important;
}
button[data-variant="pills"][aria-checked="true"],
button[data-variant="pills"][data-selected="true"] {
  background: var(--forest) !important;
  border-color: var(--forest) !important;
  color: var(--lime) !important;
}

/* ------------------------------ Popover ------------------------------ */
div[data-testid="stPopover"] button {
  border: 1px solid var(--line) !important;
  background: var(--white) !important;
  color: var(--forest) !important;
  border-radius: 999px !important;
  padding: 5px 12px !important;
  min-height: 0 !important;
  font-family: 'Manrope', sans-serif !important;
  font-size: 11px !important;
  font-weight: 700 !important;
  box-shadow: none !important;
}
div[data-testid="stPopover"] button:hover { border-color: var(--lime) !important; }

/* ----------------------------- Page header --------------------------- */
.page-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  padding: 4px 2px 2px;
  flex-wrap: wrap;
}
.page-head-left { min-width: 0; }
.page-eyebrow {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--success);
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.page-eyebrow::before {
  content: "";
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--lime);
  display: inline-block;
}
h1.page-title {
  font-family: 'Sora', sans-serif;
  color: var(--forest) !important;
  font-size: clamp(30px, 3.4vw, 46px) !important;
  font-weight: 800;
  letter-spacing: -0.035em;
  line-height: 1.02;
  margin: 6px 0 0;
}
h1.page-title::after {
  content: "";
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--lime);
  margin-left: 10px;
  vertical-align: 0.18em;
}
.page-sub { color: var(--muted); font-size: 12.5px; margin: 6px 0 0; max-width: 680px; }

/* ------------------------------ KPI strip ---------------------------- */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  margin: 8px 0 16px;
}
.ks-item { padding: 14px 18px 15px; border-left: 1px solid var(--line); }
.ks-item:first-child { border-left: none; padding-left: 2px; }
.ks-label {
  color: var(--muted);
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.ks-value {
  font-family: 'Sora', sans-serif;
  color: var(--forest);
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
  margin-top: 3px;
}
.ks-note { color: var(--muted); font-size: 10.5px; margin-top: 3px; }
.ks-item.warning .ks-value { color: var(--warning); }
.ks-item.danger .ks-value { color: var(--danger); }
.ks-item.success .ks-value { color: var(--success); }

/* ---------------------------- Section head --------------------------- */
.section-head { margin: 18px 0 10px; }
.section-head h2 {
  font-family: 'Sora', sans-serif;
  font-size: 18px;
  font-weight: 700;
  color: var(--forest);
  margin: 0;
  letter-spacing: -0.01em;
}
.section-head p { color: var(--muted); font-size: 11px; margin: 2px 0 0; }

/* ------------------------------ Cards -------------------------------- */
.card-marker { display: none; }
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .card-marker) {
  background: var(--white) !important;
  border: 1px solid var(--line) !important;
  border-radius: 18px !important;
  padding: 14px 16px 12px !important;
  gap: 0.55rem !important;
  position: relative;
  box-shadow: 0 1px 2px rgba(17, 26, 21, 0.03);
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .dark-marker) {
  background: linear-gradient(140deg, var(--forest) 0%, var(--deep) 100%) !important;
  border: 1px solid rgba(201, 234, 141, 0.20) !important;
  border-radius: 22px !important;
  padding: 18px 20px 16px !important;
  gap: 0.5rem !important;
  box-shadow: 0 18px 40px rgba(27, 48, 37, 0.30);
}

.dark-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.dark-eyebrow {
  color: var(--lime);
  font-family: 'Sora', sans-serif;
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.16em;
  text-transform: uppercase;
}
.dark-sub { color: #C9D8C4; font-size: 10.5px; margin-top: 3px; }
.dark-chip {
  background: rgba(255, 255, 255, 0.10);
  border: 1px solid rgba(255, 255, 255, 0.14);
  color: #E8F0DC;
  font-size: 9.5px;
  font-weight: 700;
  padding: 3px 9px;
  border-radius: 999px;
  white-space: nowrap;
}
.dark-value {
  font-family: 'Sora', sans-serif;
  color: #FFFFFF;
  font-size: 28px;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
  margin-top: 2px;
}
.dark-value span {
  color: #C9D8C4;
  font-family: 'Manrope', sans-serif;
  font-size: 10.5px;
  font-weight: 500;
  margin-left: 8px;
}
/* ----------------------------- Risk card ----------------------------- */
.risk-card {
  background: var(--white);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 14px 16px;
  box-shadow: 0 1px 2px rgba(17, 26, 21, 0.03);
}
.risk-head { display: flex; align-items: center; gap: 8px; }
.risk-icon {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: var(--warning-tint);
  color: var(--warning);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 26px;
}
.risk-label {
  color: var(--muted);
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.risk-value {
  font-family: 'Sora', sans-serif;
  color: var(--forest);
  font-size: 28px;
  font-weight: 800;
  margin-top: 6px;
  line-height: 1;
}
.risk-meta { display: flex; align-items: center; gap: 8px; margin-top: 6px; flex-wrap: wrap; }
.risk-badge {
  background: var(--warning-tint);
  color: #92400E;
  font-size: 10px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 999px;
}
.risk-note { color: var(--muted); font-size: 10px; }
/* ----------------------------- Lime card ----------------------------- */
.lime-card {
  background: linear-gradient(140deg, var(--lime) 0%, #B8E07A 100%);
  border: 1px solid rgba(36, 72, 47, 0.14);
  border-radius: 18px;
  padding: 14px 16px;
  color: var(--forest);
  margin-top: 14px;
  box-shadow: 0 10px 24px rgba(201, 234, 141, 0.20);
}
.lime-head { display: flex; align-items: center; gap: 8px; }
.lime-icon {
  width: 26px;
  height: 26px;
  border-radius: 8px;
  background: rgba(36, 72, 47, 0.12);
  color: var(--forest);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 26px;
}
.lime-label {
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.lime-value { font-family: 'Sora', sans-serif; font-size: 28px; font-weight: 800; margin-top: 6px; line-height: 1; }
.lime-note { font-size: 10.5px; line-height: 1.4; margin-top: 5px; color: #24482F; }

/* ------------------------------- Table ------------------------------- */
.table-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 8px; }
.table-head h3 { font-family: 'Sora', sans-serif; font-size: 14px; font-weight: 700; color: var(--ink); margin: 0; }
.table-head p { font-size: 11px; color: var(--muted); margin: 2px 0 0; }
.table-wrap { overflow: auto; border: 1px solid var(--line); border-radius: 12px; background: var(--white); }
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .card-marker) .table-wrap {
  border: none;
  border-radius: 0;
  background: transparent;
}
table.data-table { width: 100%; border-collapse: collapse; font-size: 12px; min-width: 640px; }
table.data-table thead th {
  position: sticky;
  top: 0;
  background: var(--panel);
  color: var(--muted);
  font-size: 9.5px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  text-align: left;
  padding: 8px 10px;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
  z-index: 1;
}
table.data-table tbody td {
  padding: 8px 10px;
  border-bottom: 1px solid #F1F0E8;
  color: var(--ink);
  vertical-align: middle;
  white-space: nowrap;
}
table.data-table tbody tr:hover { background: var(--panel); }
table.data-table tbody tr:last-child td { border-bottom: none; }
.cell-strong { font-weight: 700; color: var(--forest); }
.cell-muted { color: var(--muted); }
.cell-wrap { white-space: normal; min-width: 220px; display: inline-block; }

.chip {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  white-space: nowrap;
}
.chip-success { background: var(--success-tint); color: var(--forest); }
.chip-lime { background: var(--lime-soft); color: var(--forest); }
.chip-info { background: #E4EFD2; color: var(--info); }
.chip-warning { background: var(--warning-tint); color: #92400E; }
.chip-danger { background: var(--danger-tint); color: var(--danger); }
.chip-gray { background: var(--soft); color: var(--muted); }

/* ---------------------------- Chart heads ---------------------------- */
.chart-head { margin-bottom: 8px; }
.chart-head h3 { font-family: 'Sora', sans-serif; font-size: 13.5px; font-weight: 700; color: var(--ink); margin: 0; }
.chart-head p { font-size: 10.5px; color: var(--muted); margin: 4px 0 0; }
.js-plotly-plot { border-radius: 10px; }

/* ----------------------------- Widgets ------------------------------- */
label[data-testid="stWidgetLabel"] p {
  font-size: 10.5px;
  font-weight: 700;
  color: var(--muted);
  letter-spacing: 0.02em;
}
div[data-baseweb="select"] > div {
  border-radius: 10px;
  border-color: var(--line);
  background: var(--white);
}
div[data-baseweb="select"] > div:hover { border-color: var(--lime); }
div[data-baseweb="input"] { border-radius: 10px; border-color: var(--line); }
[data-testid="stDateInput"] input { border-radius: 10px; font-size: 12.5px; }
.stMultiSelect [data-baseweb="tag"] {
  background: var(--lime-soft) !important;
  color: var(--forest) !important;
  border-radius: 6px !important;
}
[data-testid="stDataFrame"] {
  border: 1px solid var(--line);
  border-radius: 12px;
  overflow: hidden;
  background: var(--white) !important;
}

/* ------------------------------- Note -------------------------------- */
.note {
  background: rgba(255, 255, 255, 0.55);
  border: 1px dashed var(--line-strong);
  border-radius: 12px;
  color: var(--muted);
  font-size: 10.5px;
  padding: 10px 14px;
  margin-top: 10px;
  line-height: 1.45;
}

h1, h2, h3, h4 { color: var(--forest); }

/* ---------------------------- Scrollbar ----------------------------- */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-thumb { background: var(--line-strong); border-radius: 999px; }
::-webkit-scrollbar-track { background: var(--panel); }

/* ---------------------------- Responsive ---------------------------- */
@media (max-width: 900px) {
  [data-testid="stMain"] {
    width: 100%;
    max-width: none;
    height: 100% !important;
    margin: 0 !important;
    border-radius: 0;
  }
  [data-testid="stMainBlockContainer"], .block-container {
    margin: 0;
    min-height: 0;
    height: auto !important;
    border-radius: 0;
    padding: 1rem 1rem 2rem;
  }
  .page-head { align-items: flex-start; }
  .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .ks-item { border-left: none; border-top: 1px solid var(--line); padding-left: 2px; }
  .ks-item:nth-child(-n+2) { border-top: none; }
  .ks-item:nth-child(even) { padding-left: 14px; border-left: 1px solid var(--line); }
  .dark-value { font-size: 23px; }
  .page-title { font-size: 30px !important; }
  .nav-meta { justify-content: flex-start; }
}

/* =================================================================== */
/* Forest Workspace v2 — STAYDESK-style layout                          */
/* =================================================================== */

/* Display font (serif) — brand + page title only */
.brand-word, h1.page-title {
  font-family: var(--font-display) !important;
  font-weight: 600 !important;
  letter-spacing: -0.01em !important;
}
.ks-value, .dark-value, .risk-value, .lime-value, .ring-value, .kpi-value {
  font-family: var(--font-body) !important;
  font-variant-numeric: tabular-nums;
}

/* ---------------------------- Sidebar rail --------------------------- */
[data-testid="stSidebar"] {
  background: radial-gradient(120% 70% at 18% 0%, rgba(201, 234, 141, 0.08), transparent 45%), var(--forest) !important;
  border-right: 1px solid rgba(201, 234, 141, 0.14);
  width: 252px !important;
  min-width: 252px !important;
  max-width: 252px !important;
  transform: none !important;
  margin-left: 0 !important;
  visibility: visible !important;
  position: relative !important;
}
[data-testid="stSidebar"] [data-testid="stSidebarHeader"] { display: none !important; }
[data-testid="stSidebar"] > div { background: transparent !important; }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"],
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
  padding: 0 0.6rem 0.6rem !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] label { color: #D5E1CE; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: 0.3rem; }

.side-brand {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 20px 8px 10px;
}
.side-brand .side-brand-mark {
  width: 38px;
  height: 38px;
  border-radius: 12px;
  background: var(--lime);
  color: var(--forest);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 38px;
}
.side-brand-text { display: flex; flex-direction: column; line-height: 1.1; }
.side-brand-text b {
  font-family: var(--font-display);
  color: #FFFFFF;
  font-size: 20px;
  font-weight: 600;
  letter-spacing: -0.01em;
}
.side-brand-text small {
  color: rgba(213, 225, 206, 0.72);
  font-size: 9px;
  font-weight: 700;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  white-space: nowrap;
  margin-top: 3px;
}
.side-context {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 10px 4px 4px;
  padding: 9px 11px;
  border-radius: 11px;
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(201, 234, 141, 0.16);
  color: #E8F0DC;
  font-size: 11px;
  font-weight: 600;
}
.side-context .dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: var(--lime); flex: 0 0 7px;
}
.side-group {
  color: rgba(213, 225, 206, 0.55);
  font-size: 8px;
  font-weight: 800;
  letter-spacing: 0.07em;
  text-transform: uppercase;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  line-height: 1.45;
  margin: 18px 11px 0;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-group) {
  height: 30px !important;
  min-height: 30px !important;
}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.side-group) + [data-testid="stElementContainer"] {
  margin-top: 9px !important;
}
.side-sep { height: 1px; background: rgba(255, 255, 255, 0.08); margin: 10px 6px 4px; }

[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"],
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
  width: 100%;
  background: transparent !important;
  border: 1px solid transparent !important;
  border-radius: 11px !important;
  color: #CBD9C5 !important;
  justify-content: flex-start !important;
  padding: 8px 11px !important;
  min-height: 38px !important;
  gap: 10px !important;
  box-shadow: none !important;
  margin: 1px 0 !important;
  transition: background 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] > div,
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] > div {
  justify-content: flex-start !important;
  width: 100% !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] > div > span,
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] > div > span {
  justify-content: flex-start !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] p {
  font-family: var(--font-body);
  font-size: 13px !important;
  font-weight: 600 !important;
  color: #CBD9C5 !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover {
  background: rgba(201, 234, 141, 0.10) !important;
  color: #FFFFFF !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover p { color: #FFFFFF !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] {
  background: var(--lime) !important;
  border-color: var(--lime) !important;
  color: var(--forest) !important;
  box-shadow: 0 6px 16px rgba(201, 234, 141, 0.18);
}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] p {
  color: var(--forest) !important;
  font-weight: 800 !important;
  font-size: 13px !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] svg,
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] svg {
  width: 17px !important; height: 17px !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] svg { color: var(--forest) !important; }
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"] [data-testid="stIconMaterial"] {
  color: #CBD9C5 !important;
  font-size: 18px !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-secondary"]:hover [data-testid="stIconMaterial"] {
  color: #FFFFFF !important;
}
[data-testid="stSidebar"] [data-testid="stBaseButton-primary"] [data-testid="stIconMaterial"] {
  color: var(--forest) !important;
  font-size: 18px !important;
}
.side-brand .side-brand-mark svg { color: var(--forest) !important; }

.side-foot {
  margin: 14px 4px 2px;
  padding: 11px 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(201, 234, 141, 0.12);
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
  display: flex;
  align-items: center;
  gap: 9px;
}
.side-foot .sf-avatar {
  width: 30px; height: 30px; border-radius: 50%;
  background: var(--lime); color: var(--forest);
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 800; flex: 0 0 30px;
}
.side-foot .sf-text { display: flex; flex-direction: column; line-height: 1.2; }
.side-foot .sf-text b { color: #FFFFFF; font-size: 11px; }
.side-foot .sf-text small { color: rgba(213, 225, 206, 0.7); font-size: 9.5px; }
.side-foot .sf-online {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: rgba(213, 225, 206, 0.75);
  font-size: 9px;
  font-weight: 700;
}
.side-foot .sf-online i {
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--lime);
  box-shadow: 0 0 0 3px rgba(201, 234, 141, 0.15);
}

.side-info {
  margin: 0 4px 8px;
  padding: 6px 12px;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(201, 234, 141, 0.12);
  display: flex; flex-direction: column;
}
.si-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 7px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
}
.si-row:first-child { border-top: none; }
.side-info .si-label { color: rgba(213, 225, 206, 0.6); font-size: 10px; font-weight: 600; }
.side-info .si-val { color: #E8F0DC; font-size: 10.5px; font-weight: 700; }

/* ------------------------------ App bar ------------------------------ */
.app-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 10px 2px 14px;
  border-bottom: 1px solid var(--line);
  margin-bottom: 4px;
  flex-wrap: wrap;
}
.app-bar-left { display: flex; align-items: center; gap: 12px; }
.app-brand-mark {
  width: 34px; height: 34px; border-radius: 10px;
  background: var(--forest); color: var(--lime);
  display: flex; align-items: center; justify-content: center;
  flex: 0 0 34px;
}
.app-context { display: flex; flex-direction: column; line-height: 1.15; }
.app-context b { color: var(--ink); font-size: 13px; font-weight: 800; }
.app-context small { color: var(--muted); font-size: 10px; font-weight: 600; }
.app-bar-right { display: flex; align-items: center; gap: 10px; }
.app-avatar {
  width: 36px; height: 36px; border-radius: 50%;
  background: var(--forest); color: var(--lime);
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 800;
}

/* ----------------------------- Page head ----------------------------- */
.page-head { padding: 14px 2px 2px; }
.page-title {
  color: var(--forest) !important;
  font-size: clamp(28px, 3vw, 38px) !important;
  line-height: 1.05 !important;
  margin: 4px 0 0 !important;
}
.page-head-right { display: flex; align-items: center; gap: 10px; }
.topbar-chip {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  background: var(--white);
  border: 1px solid var(--line);
  color: var(--muted);
  font-size: 10.5px;
  font-weight: 700;
  padding: 7px 13px;
  border-radius: 999px;
}
.topbar-chip .dot { width: 7px; height: 7px; border-radius: 50%; background: var(--success); }

/* ---------------------------- KPI cards ------------------------------ */
.kpi-cards {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin: 18px 0 18px;
}
.kpi-card {
  background: var(--white);
  border: 1px solid var(--line);
  border-radius: 14px;
  padding: 16px 18px 15px;
  box-shadow: 0 1px 2px rgba(17, 26, 21, 0.04);
}
.kpi-top { display: flex; align-items: center; gap: 8px; }
.kpi-icon {
  width: 18px; height: 18px;
  color: var(--forest);
  opacity: 0.85;
  display: flex; align-items: center; justify-content: center;
  flex: 0 0 18px;
}
.kpi-icon svg { width: 17px; height: 17px; }
.kpi-card.warning .kpi-icon { color: var(--warning); }
.kpi-card.danger .kpi-icon { color: var(--danger); }
.kpi-card.success .kpi-icon { color: var(--success); }
.kpi-label {
  color: var(--muted);
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
.kpi-value {
  color: var(--ink);
  font-size: 25px;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.1;
  margin-top: 10px;
}
.kpi-foot { display: flex; align-items: center; gap: 8px; margin-top: 6px; flex-wrap: wrap; }
.kpi-note { color: var(--muted); font-size: 10.5px; }
.kpi-delta { font-size: 10.5px; font-weight: 800; }
.kpi-delta.up { color: var(--success); }
.kpi-delta.down { color: var(--danger); }

/* -------------------------- Card refinement -------------------------- */
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .card-marker) {
  border-radius: 16px !important;
  box-shadow: 0 1px 3px rgba(17, 26, 21, 0.05) !important;
}

/* --------------------------- Toolbar filters ------------------------- */
.toolbar-label {
  color: var(--muted);
  font-size: 9.5px;
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin: 0 0 7px 2px;
}
[data-testid="stDateInput"] > div,
div[data-baseweb="select"] > div {
  background: var(--white) !important;
  border-radius: 11px !important;
  border-color: var(--line) !important;
  min-height: 38px;
}

/* --------------------------- Avatar cells ---------------------------- */
.cell-user { display: flex; align-items: center; gap: 9px; }
.cell-avatar {
  width: 28px; height: 28px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 10px; font-weight: 800; color: #FFFFFF; flex: 0 0 28px;
}
.cell-user-text { display: flex; flex-direction: column; line-height: 1.2; }
.cell-user-text b { color: var(--ink); font-size: 11.5px; font-weight: 700; }
.cell-user-text small { color: var(--muted); font-size: 9.5px; }

/* ---------------------------- Donut card ----------------------------- */
.donut-grid { display: flex; align-items: center; gap: 6px; }
.donut-legend {
  display: flex; flex-direction: column; gap: 11px;
  justify-content: center; padding: 4px 2px; flex: 1;
}
.donut-row { display: flex; align-items: center; gap: 9px; font-size: 12px; }
.donut-dot { width: 10px; height: 10px; border-radius: 3px; flex: 0 0 10px; }
.donut-row .dl-label { color: var(--ink); font-weight: 600; flex: 1; }
.donut-row .dl-value {
  color: var(--muted); font-size: 11px; font-weight: 700;
  font-variant-numeric: tabular-nums;
}

/* ---------------------------- Table polish --------------------------- */
table.data-table { font-size: 12px; }
table.data-table tbody tr { transition: background 0.12s ease; }
table.data-table tbody td { padding: 9px 12px; }
.chip { padding: 3px 10px; }

/* --------------------------- Pagination ------------------------------ */
[class*="st-key-pgbar_"] {
  border-top: 1px solid var(--line);
  margin-top: 16px;
  padding-top: 14px;
}
[class*="st-key-pgbar_"] [data-testid="stHorizontalBlock"] {
  gap: 0.35rem;
  align-items: center;
  justify-content: flex-end;
}
.pg-info {
  height: 30px; line-height: 30px;
  color: var(--muted); font-size: 11px; font-weight: 600;
  white-space: nowrap;
}
.pg-info b { color: var(--ink); font-weight: 800; }
[class*="st-key-pgbar_"] [data-testid="stElementContainer"],
[class*="st-key-pgbar_"] [data-testid="stMarkdown"],
[class*="st-key-pgbar_"] [data-testid="stMarkdownContainer"] {
  height: 30px !important;
  min-height: 30px !important;
}
.pg-sep {
  display: inline-block; width: 1px; height: 30px;
  border-left: 1px solid var(--line); margin: 0 2px;
}
.pg-gap {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 16px; height: 30px;
  color: var(--muted); font-size: 14px; font-weight: 700;
}
[class*="st-key-pgbar_"] [class*="_prev"] button p,
[class*="st-key-pgbar_"] [class*="_next"] button p {
  font-size: 16px !important;
}
[class*="st-key-pg_"] button[data-testid^="stBaseButton"] {
  min-height: 30px !important;
  height: 30px !important;
  min-width: 30px !important;
  padding: 0 9px !important;
  margin: 0 !important;
  border-radius: 8px !important;
}
[class*="st-key-pg_"] button[data-testid^="stBaseButton"] p {
  font-size: 13px !important;
  font-weight: 700 !important;
  line-height: 1 !important;
}
[class*="st-key-pg_"] [data-testid="stBaseButton-secondary"] {
  border: 1px solid var(--line) !important;
  background: var(--white) !important;
}
[class*="st-key-pg_"] [data-testid="stBaseButton-secondary"] p { color: var(--ink) !important; }
[class*="st-key-pg_"] [data-testid="stBaseButton-primary"] {
  background: var(--forest) !important;
  border: 1px solid var(--forest) !important;
}
[class*="st-key-pg_"] [data-testid="stBaseButton-primary"] p { color: var(--lime) !important; }
[class*="st-key-pg_"] button:disabled { opacity: 0.65; }

/* --------------------------- Inline control -------------------------- */
.inline-control-title {
  color: var(--forest);
  font-family: var(--font-body);
  font-size: 13.5px;
  font-weight: 800;
}
div[class*="st-key-trend_gran"] [data-testid="stButtonGroup"] > div[role="radiogroup"] {
  justify-content: flex-end;
  gap: 4px;
  background: var(--white);
  border: 1px solid var(--line);
  border-radius: 999px;
  padding: 3px;
}
div[class*="st-key-trend_gran"] button[data-variant="pills"] {
  border: none !important;
  border-radius: 999px !important;
  padding: 4px 12px !important;
}
div[class*="st-key-trend_gran"] button[data-variant="pills"][aria-checked="true"],
div[class*="st-key-trend_gran"] button[data-variant="pills"][data-selected="true"] {
  background: var(--forest) !important;
  color: var(--lime) !important;
}
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .card-marker) .st-key-trend_gran {
  position: absolute !important;
  top: 12px !important;
  right: 14px !important;
  width: auto !important;
  max-width: max-content !important;
  z-index: 8;
}

/* --------------------------- Filter toolbar -------------------------- */
.toolbar-marker { display: none; }
div[data-testid="stVerticalBlock"]:has(> div[data-testid="stElementContainer"] .toolbar-marker) {
  background: var(--white) !important;
  border: 1px solid var(--line) !important;
  border-radius: 18px !important;
  padding: 16px 18px !important;
  gap: 0.7rem !important;
  box-shadow: 0 1px 3px rgba(17, 26, 21, 0.04);
}

/* ------------------------ Model conclusion --------------------------- */
[class*="st-key-model_conclusion"] .risk-card,
[class*="st-key-model_conclusion"] .lime-card {
  margin-top: 0;
  min-height: 152px;
}
[class*="st-key-model_conclusion"] [data-testid="stHorizontalBlock"] {
  align-items: stretch;
  gap: 1rem;
}
"""

CSS = "<style>" + FONT_IMPORT + ROOT + STATIC_CSS + "</style>"


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Layout components
# ---------------------------------------------------------------------------
def app_bar(workspace: str = "Retail Retention", workspace_note: str = "Workspace") -> None:
    """Global utility bar: workspace selector and avatar."""
    st.markdown(
        f"""
        <div class="app-bar">
          <div class="app-bar-left">
            <span class="app-brand-mark">{svg_icon("spark", 18)}</span>
            <span class="app-context"><b>{html.escape(workspace)}</b>
              <small>{html.escape(workspace_note)}</small></span>
          </div>
          <div class="app-bar-right">
            <span class="app-avatar">BI</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_nav(
    groups: list[tuple[str, list[dict]]],
    current: str,
    brand: str = "Ecometrics",
    context: str = "Semester 5 · BI 2026",
    order_count: int | None = None,
) -> str:
    """Render the left navigation rail and return the selected page value."""
    selected = current
    order_text = number(order_count) if order_count is not None else "6.068"
    with st.sidebar:
        st.markdown(
            f'<div class="side-brand"><span class="side-brand-mark">{svg_icon("spark", 18)}</span>'
            f'<span class="side-brand-text"><b>{html.escape(brand)}</b>'
            f"<small>Customer Retention</small></span></div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<div class="side-context"><span class="dot"></span>{html.escape(context)}</div>',
            unsafe_allow_html=True,
        )
        for group_label, items in groups:
            if group_label:
                st.markdown(
                    f'<div class="side-group">{html.escape(group_label)}</div>',
                    unsafe_allow_html=True,
                )
            for item in items:
                active = item["value"] == current
                if st.button(
                    item["label"],
                    key=f"nav__{item['value']}",
                    icon=f":material/{item['icon']}:",
                    type="primary" if active else "secondary",
                    use_container_width=True,
                ):
                    selected = item["value"]
        st.markdown(
            '<div class="side-sep"></div>'
            '<div class="side-group">Info</div>'
            '<div class="side-info">'
            '<div class="si-row"><span class="si-label">Sumber</span>'
            '<span class="si-val">Simulasi CSV</span></div>'
            '<div class="si-row"><span class="si-label">Order valid</span>'
            f'<span class="si-val">{order_text}</span></div>'
            "</div>"
            f'<div class="side-foot"><span class="sf-avatar">BI</span>'
            f'<span class="sf-text"><b>Business Intelligence</b>'
            f"<small>Proyek 2 · 2026</small></span>"
            f'<span class="sf-online"><i></i>Online</span></div>',
            unsafe_allow_html=True,
        )
    return selected


def topbar(
    title: str,
    subtitle: str,
    eyebrow: str = "PROJECT 2 · BI 2026",
) -> None:
    st.markdown(
        f"""
        <div class="page-head">
          <div class="page-head-left">
            <div class="page-eyebrow">{html.escape(eyebrow)}</div>
            <h1 class="page-title">{html.escape(title)}</h1>
            <p class="page-sub">{html.escape(subtitle)}</p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def kpi_cards(items: list[dict]) -> None:
    cards = ""
    for item in items:
        tone = str(item.get("tone", "default"))
        tone_class = f" {tone}" if tone in {"warning", "danger", "success"} else ""
        icon = svg_icon(str(item.get("icon", "chart")), 17)
        delta = item.get("delta")
        delta_tone = str(item.get("delta_tone", "up"))
        delta_html = (
            f'<span class="kpi-delta {html.escape(delta_tone)}">{html.escape(str(delta))}</span>'
            if delta
            else ""
        )
        cards += (
            f'<div class="kpi-card{tone_class}">'
            f'<div class="kpi-top"><span class="kpi-icon">{icon}</span>'
            f'<span class="kpi-label">{html.escape(str(item.get("label", "")))}</span></div>'
            f'<div class="kpi-value">{html.escape(str(item.get("value", "-")))}</div>'
            f'<div class="kpi-foot">{delta_html}'
            f'<span class="kpi-note">{html.escape(str(item.get("note", "")))}</span></div>'
            f"</div>"
        )
    st.markdown(f'<div class="kpi-cards">{cards}</div>', unsafe_allow_html=True)


def avatar_cell(name: str, sub: str = "") -> str:
    raw = str(name)
    parts = [p for p in raw.replace("_", " ").replace("-", " ").split() if p]
    initials = "".join(p[0] for p in parts[:2]).upper() or raw[:2].upper()
    palette = [CHART1, CHART2, CHART3, INFO]
    color = palette[sum(ord(ch) for ch in raw) % len(palette)]
    sub_html = f"<small>{html.escape(str(sub))}</small>" if sub else ""
    return (
        f'<div class="cell-user">'
        f'<span class="cell-avatar" style="background:{color}">{html.escape(initials)}</span>'
        f'<span class="cell-user-text"><b>{html.escape(raw)}</b>{sub_html}</span></div>'
    )


def page_header(
    title: str,
    subtitle: str,
    eyebrow: str = "PROJECT 2 · BI 2026",
) -> None:
    topbar(title=title, subtitle=subtitle, eyebrow=eyebrow)


def kpi_strip(items: list[dict]) -> None:
    cells = ""
    for item in items:
        tone = str(item.get("tone", "default"))
        tone_class = f" {tone}" if tone in {"warning", "danger", "success"} else ""
        cells += (
            f'<div class="ks-item{tone_class}">'
            f'<div class="ks-label">{html.escape(str(item.get("label", "")))}</div>'
            f'<div class="ks-value">{html.escape(str(item.get("value", "-")))}</div>'
            f'<div class="ks-note">{html.escape(str(item.get("note", "")))}</div>'
            f"</div>"
        )
    st.markdown(f'<div class="kpi-strip">{cells}</div>', unsafe_allow_html=True)


def section_header(title: str, subtitle: str | None = None) -> None:
    sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
    st.markdown(
        f'<div class="section-head"><h2>{html.escape(title)}</h2>{sub}</div>',
        unsafe_allow_html=True,
    )


section = section_header


@contextmanager
def panel(title: str, subtitle: str = "", control=None):
    with st.container():
        sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
        st.markdown(
            f'<div class="chart-head"><span class="card-marker"></span>'
            f"<h3>{html.escape(title)}</h3>{sub}</div>",
            unsafe_allow_html=True,
        )
        if control is not None:
            control()
        yield


def chart_card(
    title: str,
    subtitle: str,
    fig,
    height: int = 300,
    key: str | None = None,
    legend: bool = False,
    control=None,
) -> None:
    fig = chart_theme(fig, height=height, legend=legend)
    with panel(title, subtitle, control=control):
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
            key=key,
        )


def donut_card(
    title: str,
    subtitle: str,
    labels: list[str],
    values: list[float],
    colors: list[str],
    center_value: str = "",
    center_label: str = "",
    key: str | None = None,
    height: int = 260,
    value_fmt=None,
) -> None:
    import plotly.graph_objects as go

    total = float(sum(values)) or 1.0
    value_fmt = value_fmt or (lambda v: f"{v:,.0f}")
    fig = go.Figure(
        go.Pie(
            labels=list(labels),
            values=list(values),
            hole=0.72,
            sort=False,
            direction="clockwise",
            marker=dict(colors=list(colors), line=dict(color="#FFFFFF", width=2)),
            textinfo="none",
            hoverinfo="label+percent",
        )
    )
    center = (
        f"<b>{html.escape(str(center_value))}</b>"
        f"<br><span style='font-size:10px;color:{MUTED}'>{html.escape(str(center_label))}</span>"
        if center_value
        else ""
    )
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=0, b=0),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        annotations=[
            dict(
                text=center,
                showarrow=False,
                font=dict(size=21, color=FOREST, family="Manrope"),
            )
        ],
    )
    rows = ""
    for label, value, color in zip(labels, values, colors):
        share = (float(value) / total) * 100 if total else 0.0
        rows += (
            f'<div class="donut-row"><span class="donut-dot" style="background:{color}"></span>'
            f'<span class="dl-label">{html.escape(str(label))}</span>'
            f'<span class="dl-value">{value_fmt(float(value))} · {share:.0f}%</span></div>'
        )
    with panel(title, subtitle):
        left, right = st.columns([1, 1.05], vertical_alignment="center")
        with left:
            st.plotly_chart(
                fig,
                width="stretch",
                config={"displayModeBar": False, "responsive": True},
                key=key,
            )
        with right:
            st.markdown(f'<div class="donut-legend">{rows}</div>', unsafe_allow_html=True)


def dark_feature_card(
    title: str,
    subtitle: str,
    fig,
    value: str | None = None,
    value_note: str | None = None,
    pill: str | None = None,
    height: int = 300,
    key: str | None = None,
) -> None:
    fig = dark_chart_theme(fig, height=height)
    pill_html = f'<span class="dark-chip">{html.escape(pill)}</span>' if pill else ""
    value_html = ""
    if value is not None:
        note = f"<span>{html.escape(value_note)}</span>" if value_note else ""
        value_html = f'<div class="dark-value">{html.escape(str(value))}{note}</div>'
    with st.container():
        st.markdown(
            f'<div class="dark-head"><span class="dark-marker"></span>'
            f"<div><div class=\"dark-eyebrow\">{html.escape(title)}</div>"
            f'<div class="dark-sub">{html.escape(subtitle)}</div></div>{pill_html}</div>',
            unsafe_allow_html=True,
        )
        if value_html:
            st.markdown(value_html, unsafe_allow_html=True)
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
            key=key,
        )


def risk_card(
    label: str,
    value: str,
    badge: str,
    note: str,
    icon: str = "alert",
) -> None:
    st.markdown(
        f"""
        <div class="risk-card">
          <div class="risk-head"><span class="risk-icon">{svg_icon(icon, 15)}</span>
            <span class="risk-label">{html.escape(label)}</span></div>
          <div class="risk-value">{html.escape(str(value))}</div>
          <div class="risk-meta"><span class="risk-badge">{html.escape(badge)}</span>
            <span class="risk-note">{html.escape(note)}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def lime_card(
    label: str,
    value: str,
    note: str,
    icon: str = "spark",
) -> None:
    st.markdown(
        f"""
        <div class="lime-card">
          <div class="lime-head"><span class="lime-icon">{svg_icon(icon, 15)}</span>
            <span class="lime-label">{html.escape(label)}</span></div>
          <div class="lime-value">{html.escape(str(value))}</div>
          <div class="lime-note">{html.escape(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def table_panel(
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[str]],
    max_height: int | None = None,
    min_width: int | None = None,
    key: str | None = None,
    page_size: int = 8,
) -> None:
    with st.container():
        st.markdown(
            f'<div class="table-head"><span class="card-marker"></span>'
            f"<div><h3>{html.escape(title)}</h3><p>{html.escape(subtitle)}</p></div>"
            "</div>",
            unsafe_allow_html=True,
        )
        render_table(
            headers,
            rows,
            max_height=max_height,
            min_width=min_width,
            page_key=key,
            page_size=page_size,
        )


def note(text: str) -> None:
    st.markdown(f'<div class="note">{html.escape(text)}</div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Table helpers
# ---------------------------------------------------------------------------
def chip(text: str, tone: str = "success") -> str:
    return f'<span class="chip chip-{html.escape(tone)}">{html.escape(str(text))}</span>'


def segment_chip(segment: str) -> str:
    return chip(segment, SEGMENT_TONE.get(str(segment), "gray"))


def strong(text) -> str:
    return f'<span class="cell-strong">{html.escape(str(text))}</span>'


def muted(text) -> str:
    return f'<span class="cell-muted">{html.escape(str(text))}</span>'


def _page_items(page: int, pages: int, window: int = 1):
    if pages <= 7:
        return list(range(pages))
    items: list = [0]
    low = max(1, page - window)
    high = min(pages - 2, page + window)
    if low > 1:
        items.append("…")
    items.extend(range(low, high + 1))
    if high < pages - 2:
        items.append("…")
    items.append(pages - 1)
    return items


def pagination_controls(
    state_key: str,
    page: int,
    pages: int,
    start: int,
    end: int,
    total: int,
) -> None:
    with st.container(key=f"pgbar_{state_key}"):
        with st.container(
            horizontal=True,
            horizontal_alignment="right",
            vertical_alignment="center",
            gap="small",
        ):
            st.markdown(
                f'<div class="pg-info">Menampilkan <b>{start + 1}–{end}</b> '
                f'dari <b>{number(total)}</b></div>',
                unsafe_allow_html=True,
            )
            st.markdown('<span class="pg-sep"></span>', unsafe_allow_html=True)
            if st.button(
                "‹",
                key=f"{state_key}_prev",
                disabled=page <= 0,
                width="content",
            ):
                st.session_state[state_key] = page - 1
                st.rerun()
            for item in _page_items(page, pages):
                if isinstance(item, int):
                    if st.button(
                        str(item + 1),
                        key=f"{state_key}_n{item}",
                        type="primary" if item == page else "secondary",
                        width="content",
                    ):
                        st.session_state[state_key] = item
                        st.rerun()
                else:
                    st.markdown('<span class="pg-gap">…</span>', unsafe_allow_html=True)
            if st.button(
                "›",
                key=f"{state_key}_next",
                disabled=page >= pages - 1,
                width="content",
            ):
                st.session_state[state_key] = page + 1
                st.rerun()


def render_table(
    headers: list[str],
    rows: list[list[str]],
    max_height: int | None = None,
    min_width: int | None = None,
    page_key: str | None = None,
    page_size: int = 8,
) -> None:
    total = len(rows)
    pages = 1
    page = 0
    start = 0
    end = total
    visible = rows
    state_key = f"pg_{page_key}" if page_key else None
    if state_key and page_size and total > page_size:
        pages = (total + page_size - 1) // page_size
        page = max(0, min(int(st.session_state.get(state_key, 0)), pages - 1))
        st.session_state[state_key] = page
        start = page * page_size
        end = min(start + page_size, total)
        visible = rows[start:end]
        max_height = None
    style = f' style="max-height:{max_height}px"' if max_height else ""
    table_style = f' style="min-width:{min_width}px"' if min_width else ""
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in visible
    )
    st.markdown(
        f'<div class="table-wrap"{style}><table class="data-table"{table_style}>'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    if state_key and pages > 1:
        pagination_controls(state_key, page, pages, start, end, total)


# ---------------------------------------------------------------------------
# Plotly themes
# ---------------------------------------------------------------------------
def chart_theme(fig, height: int = 300, legend: bool = False):
    fig.update_layout(
        height=height,
        font=dict(family="Manrope, sans-serif", size=12, color=INK),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        margin=dict(l=6, r=16, t=8, b=10),
        colorway=SERIES,
        hoverlabel=dict(
            bgcolor=WHITE,
            bordercolor=LINE,
            font=dict(color=INK, family="Manrope", size=12),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            x=0,
            font=dict(size=10),
            bgcolor="rgba(0,0,0,0)",
        ),
        showlegend=legend,
        separators=".,",
    )
    fig.update_xaxes(
        gridcolor=CHART_GRID,
        linecolor=LINE,
        zeroline=False,
        tickfont=dict(size=10, color=MUTED),
        title_font=dict(size=10, color=MUTED),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor=CHART_GRID,
        linecolor=LINE,
        zeroline=False,
        tickfont=dict(size=10, color=MUTED),
        title_font=dict(size=10, color=MUTED),
        automargin=True,
    )
    return fig


def dark_chart_theme(fig, height: int = 300):
    fig.update_layout(
        height=height,
        font=dict(family="Manrope, sans-serif", size=11, color="#E8F0DC"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=4, r=18, t=6, b=4),
        colorway=[LIME, "#A7C77E", CHART1, WARNING],
        hoverlabel=dict(
            bgcolor=DEEP,
            bordercolor=LIME,
            font=dict(color=WHITE, family="Manrope", size=11),
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.0,
            x=0,
            font=dict(size=10, color="#E8F0DC"),
            bgcolor="rgba(0,0,0,0)",
        ),
        showlegend=False,
        separators=".,",
    )
    fig.update_xaxes(
        gridcolor="rgba(255,255,255,0.08)",
        linecolor="rgba(255,255,255,0.15)",
        zeroline=False,
        tickfont=dict(size=9.5, color="#C9D8C4"),
        title_font=dict(size=9.5, color="#C9D8C4"),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="rgba(255,255,255,0.08)",
        linecolor="rgba(255,255,255,0.15)",
        zeroline=False,
        tickfont=dict(size=9.5, color="#C9D8C4"),
        title_font=dict(size=9.5, color="#C9D8C4"),
        automargin=True,
    )
    return fig


style_fig = chart_theme
