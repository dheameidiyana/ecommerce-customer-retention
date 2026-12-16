from __future__ import annotations

import html
from contextlib import contextmanager

import streamlit as st

# ---------------------------------------------------------------------------
# Forest Workspace — Palette V1
# ---------------------------------------------------------------------------
FOREST = "#24482F"
DEEP = "#1B3025"
LIME = "#C9EA8D"
CREAM = "#E9E6DC"
PANEL = "#F7F5EE"
INK = "#111A15"
MUTED = "#6F7A71"
LINE = "#D0D7CA"
LINE_STRONG = "#C9C9BA"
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
}}
"""

FONT_IMPORT = "@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=Sora:wght@500;600;700;800&display=swap');"

STATIC_CSS = """
html, body, .stApp, [class*="css"] {
  font-family: 'Manrope', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  color: var(--ink);
}
h1, h2, h3, h4, .display { font-family: 'Sora', 'Manrope', sans-serif; }

#MainMenu, header[data-testid="stHeader"], footer,
[data-testid="stToolbar"], [data-testid="stDecoration"],
[data-testid="stStatusWidget"], .stDeployButton,
[data-testid="stSidebar"], [data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"] {
  display: none !important;
}

[data-testid="stAppViewContainer"], .stApp {
  background:
    radial-gradient(circle at 12% 0%, rgba(201, 234, 141, 0.14) 0%, rgba(27, 48, 37, 0) 34%),
    radial-gradient(circle at 90% 8%, rgba(201, 234, 141, 0.10) 0%, rgba(27, 48, 37, 0) 28%),
    var(--deep);
}
[data-testid="stMain"] {
  background: var(--panel) !important;
  border-radius: 26px;
  width: calc(100% - 36px);
  max-width: 1500px;
  height: calc(100% - 36px) !important;
  margin: 18px auto !important;
  overflow: auto;
}
[data-testid="stMainBlockContainer"], .block-container {
  max-width: none;
  width: 100%;
  min-height: 0;
  height: auto !important;
  margin: 0;
  padding: 1.2rem 2rem 2.4rem;
  background: transparent !important;
  border-radius: 0;
  box-shadow: none;
}
[data-testid="stVerticalBlock"] { gap: 0.7rem; }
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

.ring-wrap { display: flex; align-items: center; gap: 14px; justify-content: flex-end; }
.ring-note {
  max-width: 160px;
  color: var(--muted);
  font-size: 10.5px;
  line-height: 1.35;
  text-align: right;
}
.ring {
  --pct: 50;
  --ring-color: var(--forest);
  width: 112px;
  height: 112px;
  border-radius: 50%;
  background: conic-gradient(var(--ring-color) calc(var(--pct) * 1%), var(--line) 0);
  display: grid;
  place-items: center;
  position: relative;
  flex: 0 0 112px;
}
.ring::before {
  content: "";
  position: absolute;
  inset: 9px;
  border-radius: 50%;
  background: var(--panel);
}
.ring.success { --ring-color: var(--success); }
.ring.warning { --ring-color: var(--warning); }
.ring.danger { --ring-color: var(--danger); }
.ring-center { position: relative; z-index: 1; text-align: center; }
.ring-value {
  font-family: 'Sora', sans-serif;
  font-weight: 800;
  font-size: 20px;
  color: var(--forest);
  line-height: 1;
}
.ring-label {
  font-size: 8.5px;
  font-weight: 800;
  letter-spacing: 0.14em;
  color: var(--muted);
  margin-top: 3px;
}

/* ------------------------------ KPI strip ---------------------------- */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  margin: 8px 0 4px;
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
.section-head { margin: 20px 0 4px; }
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
.dark-foot {
  display: flex;
  align-items: center;
  gap: 10px;
  border-top: 1px solid rgba(255, 255, 255, 0.12);
  padding-top: 10px;
  margin-top: 2px;
}
.mini-avatars { display: flex; align-items: center; }
.mini-avatar {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 2px solid var(--forest);
  margin-left: -6px;
  font-size: 8px;
  font-weight: 800;
  color: #FFFFFF;
  display: flex;
  align-items: center;
  justify-content: center;
}
.mini-avatar:first-child { margin-left: 0; }
.dark-foot-text { display: flex; flex-direction: column; line-height: 1.2; }
.dark-foot-text b { color: #FFFFFF; font-size: 10.5px; }
.dark-foot-text small { color: #C9D8C4; font-size: 9.5px; }
.dark-pill {
  margin-left: auto;
  background: var(--lime);
  color: var(--forest);
  font-size: 10px;
  font-weight: 800;
  padding: 4px 12px;
  border-radius: 999px;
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
.risk-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  color: var(--muted);
  font-size: 10.5px;
}
.circle-dark {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: var(--forest);
  color: var(--lime);
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 0 0 28px;
}

/* ----------------------------- Lime card ----------------------------- */
.lime-card {
  background: linear-gradient(140deg, var(--lime) 0%, #B8E07A 100%);
  border: 1px solid rgba(36, 72, 47, 0.14);
  border-radius: 18px;
  padding: 14px 16px;
  color: var(--forest);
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
.lime-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 10px;
  font-size: 10.5px;
  font-weight: 700;
}

/* ------------------------------- Table ------------------------------- */
.table-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; margin-bottom: 8px; }
.table-head h3 { font-family: 'Sora', sans-serif; font-size: 14px; font-weight: 700; color: var(--ink); margin: 0; }
.table-head p { font-size: 11px; color: var(--muted); margin: 2px 0 0; }
.table-action {
  background: var(--lime-soft);
  color: var(--forest);
  font-size: 10px;
  font-weight: 800;
  padding: 4px 11px;
  border-radius: 999px;
  white-space: nowrap;
}
.table-wrap { overflow: auto; border: 1px solid var(--line); border-radius: 12px; background: var(--white); }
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
.chart-head { margin-bottom: 2px; }
.chart-head h3 { font-family: 'Sora', sans-serif; font-size: 13.5px; font-weight: 700; color: var(--ink); margin: 0; }
.chart-head p { font-size: 10.5px; color: var(--muted); margin: 2px 0 0; }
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

/* --------------------------- Insight Box ----------------------------- */
.insight-box {
  background: var(--white);
  border: 1px solid var(--line);
  border-left: 4px solid var(--forest);
  border-radius: 14px;
  padding: 14px 16px;
  margin-top: 14px;
}
.insight-title {
  font-family: 'Sora', sans-serif;
  font-size: 13px;
  font-weight: 700;
  color: var(--forest);
  margin: 0 0 10px;
  letter-spacing: -0.01em;
}
.insight-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}
.insight-col h4 {
  font-size: 10px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  color: var(--muted);
  margin: 0 0 6px;
}
.insight-col ul {
  margin: 0;
  padding-left: 16px;
  font-size: 12px;
  color: var(--ink);
  line-height: 1.5;
}
.insight-col li { margin-bottom: 4px; }
@media (max-width: 900px) {
  .insight-grid { grid-template-columns: 1fr; gap: 10px; }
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
  .ring-wrap { justify-content: flex-start; }
  .ring { width: 92px; height: 92px; flex-basis: 92px; }
  .ring-value { font-size: 17px; }
  .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .ks-item { border-left: none; border-top: 1px solid var(--line); padding-left: 2px; }
  .ks-item:nth-child(-n+2) { border-top: none; }
  .ks-item:nth-child(even) { padding-left: 14px; border-left: 1px solid var(--line); }
  .dark-value { font-size: 23px; }
  .dark-foot { flex-wrap: wrap; }
  .dark-pill { margin-left: 0; }
  .page-title { font-size: 30px !important; }
  .nav-meta { justify-content: flex-start; }
}
"""

CSS = "<style>" + FONT_IMPORT + ROOT + STATIC_CSS + "</style>"


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Layout components
# ---------------------------------------------------------------------------
def brand_mark(brand: str = "Ecometrics") -> None:
    st.markdown(
        f'<div class="brand-mark"><span class="brand-dot"></span>'
        f'<span class="brand-word">{html.escape(brand)}</span></div>',
        unsafe_allow_html=True,
    )


def nav_meta(text: str = "Snapshot 24 Agu 2025") -> None:
    st.markdown(
        f'<div class="nav-meta"><span class="nav-date">{html.escape(text)}</span></div>',
        unsafe_allow_html=True,
    )


def ring_gauge_html(
    value_pct: float,
    label: str,
    note: str = "",
    tone: str = "success",
) -> str:
    try:
        pct_value = max(0.0, min(100.0, float(value_pct)))
    except (TypeError, ValueError):
        pct_value = 0.0
    tone_class = f" {tone}" if tone in {"success", "warning", "danger"} else ""
    note_html = f'<div class="ring-note">{html.escape(note)}</div>' if note else ""
    return (
        f'<div class="ring-wrap">{note_html}'
        f'<div class="ring{tone_class}" style="--pct:{pct_value:.1f};">'
        f'<div class="ring-center"><div class="ring-value">{pct_value:.1f}%</div>'
        f'<div class="ring-label">{html.escape(label)}</div></div></div></div>'
    )


def page_header(
    title: str,
    subtitle: str,
    eyebrow: str = "PROJECT 2 · BI 2026",
    gauge_value: float = 0.0,
    gauge_label: str = "",
    gauge_note: str = "",
    gauge_tone: str = "success",
) -> None:
    ring = ring_gauge_html(gauge_value, gauge_label, gauge_note, gauge_tone)
    st.markdown(
        f"""
        <div class="page-head">
          <div class="page-head-left">
            <div class="page-eyebrow">{html.escape(eyebrow)}</div>
            <h1 class="page-title">{html.escape(title)}</h1>
            <p class="page-sub">{html.escape(subtitle)}</p>
          </div>
          <div class="page-head-right">{ring}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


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
def panel(title: str, subtitle: str = ""):
    with st.container():
        sub = f"<p>{html.escape(subtitle)}</p>" if subtitle else ""
        st.markdown(
            f'<div class="chart-head"><span class="card-marker"></span>'
            f"<h3>{html.escape(title)}</h3>{sub}</div>",
            unsafe_allow_html=True,
        )
        yield


def chart_card(
    title: str,
    subtitle: str,
    fig,
    height: int = 300,
    key: str | None = None,
    legend: bool = False,
) -> None:
    fig = chart_theme(fig, height=height, legend=legend)
    with panel(title, subtitle):
        st.plotly_chart(
            fig,
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
            key=key,
        )


def dark_footer(title: str, note: str, avatars: list[dict], action: str | None = None) -> str:
    circles = ""
    for avatar in avatars:
        color = html.escape(str(avatar.get("color", CHART1)))
        label = html.escape(str(avatar.get("label", "")))
        circles += f'<span class="mini-avatar" style="background:{color};">{label}</span>'
    pill_html = f'<span class="dark-pill">{html.escape(action)}</span>' if action else ""
    return (
        f'<div class="dark-foot"><div class="mini-avatars">{circles}</div>'
        f'<div class="dark-foot-text"><b>{html.escape(title)}</b><small>{html.escape(note)}</small></div>'
        f"{pill_html}</div>"
    )


def dark_feature_card(
    title: str,
    subtitle: str,
    fig,
    value: str | None = None,
    value_note: str | None = None,
    pill: str | None = None,
    footer: str | None = None,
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
        if footer:
            st.markdown(footer, unsafe_allow_html=True)


def risk_card(
    label: str,
    value: str,
    badge: str,
    note: str,
    action: str | None = None,
    icon: str = "alert",
) -> None:
    foot_html = (
        f'<div class="risk-foot"><span>{html.escape(action)}</span></div>'
        if action
        else ""
    )
    st.markdown(
        f"""
        <div class="risk-card">
          <div class="risk-head"><span class="risk-icon">{svg_icon(icon, 15)}</span>
            <span class="risk-label">{html.escape(label)}</span></div>
          <div class="risk-value">{html.escape(str(value))}</div>
          <div class="risk-meta"><span class="risk-badge">{html.escape(badge)}</span>
            <span class="risk-note">{html.escape(note)}</span></div>
          {foot_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def lime_card(
    label: str,
    value: str,
    note: str,
    action: str | None = None,
    icon: str = "spark",
) -> None:
    foot_html = (
        f'<div class="lime-foot"><span>{html.escape(action)}</span></div>'
        if action
        else ""
    )
    st.markdown(
        f"""
        <div class="lime-card">
          <div class="lime-head"><span class="lime-icon">{svg_icon(icon, 15)}</span>
            <span class="lime-label">{html.escape(label)}</span></div>
          <div class="lime-value">{html.escape(str(value))}</div>
          <div class="lime-note">{html.escape(note)}</div>
          {foot_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def table_panel(
    title: str,
    subtitle: str,
    headers: list[str],
    rows: list[list[str]],
    action: str | None = None,
    max_height: int | None = None,
    min_width: int | None = None,
) -> None:
    action_html = f'<span class="table-action">{html.escape(action)}</span>' if action else ""
    with st.container():
        st.markdown(
            f'<div class="table-head"><span class="card-marker"></span>'
            f"<div><h3>{html.escape(title)}</h3><p>{html.escape(subtitle)}</p></div>"
            f"{action_html}</div>",
            unsafe_allow_html=True,
        )
        render_table(headers, rows, max_height=max_height, min_width=min_width)


def note(text: str) -> None:
    st.markdown(f'<div class="note">{html.escape(text)}</div>', unsafe_allow_html=True)


def insight_box(
    findings: list[str],
    recommendations: list[str],
    title: str = "Temuan Utama & Rekomendasi Tindakan",
) -> None:
    f_items = "".join(f"<li>{html.escape(item)}</li>" for item in findings)
    r_items = "".join(f"<li>{html.escape(item)}</li>" for item in recommendations)
    st.markdown(
        f"""
        <div class="insight-box">
          <div class="insight-title">{html.escape(title)}</div>
          <div class="insight-grid">
            <div class="insight-col">
              <h4>Temuan Utama (Insight)</h4>
              <ul>{f_items}</ul>
            </div>
            <div class="insight-col">
              <h4>Rekomendasi Keputusan</h4>
              <ul>{r_items}</ul>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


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


def render_table(
    headers: list[str],
    rows: list[list[str]],
    max_height: int | None = None,
    min_width: int | None = None,
) -> None:
    style = f' style="max-height:{max_height}px"' if max_height else ""
    table_style = f' style="min-width:{min_width}px"' if min_width else ""
    head = "".join(f"<th>{html.escape(str(h))}</th>" for h in headers)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows
    )
    st.markdown(
        f'<div class="table-wrap"{style}><table class="data-table"{table_style}>'
        f"<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>",
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Plotly themes
# ---------------------------------------------------------------------------
def chart_theme(fig, height: int = 300, legend: bool = False):
    fig.update_layout(
        height=height,
        font=dict(family="Manrope, sans-serif", size=12, color=INK),
        paper_bgcolor=WHITE,
        plot_bgcolor=WHITE,
        margin=dict(l=4, r=20, t=8, b=4),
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
