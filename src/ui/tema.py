from __future__ import annotations

import streamlit as st

SECCIONES = [
    "Home",
    "Fase A · Datos",
    "Fase B · Modelo",
    "Fase C · FASTA & HITL",
]


def inyectar_tema() -> None:
    st.markdown(
        """
        <style>
        :root {
            --p-primary: #5B2C83;
            --p-dark: #3E1A5E;
            --p-accent: #A77BCA;
            --bg-canvas: #F8F6FB;
            --bg-surface: #FFFFFF;
            --text-main: #221430;
            --text-muted: #5F526E;
            --border-soft: #E5DCF0;
        }
        .stApp {
            background: var(--bg-canvas);
            color: var(--text-main);
        }
        .block-container {
            max-width: 1160px !important;
            padding-top: 1.5rem !important;
            padding-bottom: 3rem !important;
            margin: 0 auto !important;
        }
        .top-nav {
            display: flex;
            flex-wrap: wrap;
            align-items: center;
            justify-content: space-between;
            gap: 0.75rem 1.25rem;
            background: var(--bg-surface);
            border: 1px solid var(--border-soft);
            border-radius: 16px;
            padding: 0.85rem 1.25rem;
            margin-bottom: 1.15rem;
            box-shadow: 0 6px 20px rgba(62, 26, 94, 0.06);
        }
        .brand-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: var(--p-dark);
        }
        .brand-sub {
            font-size: 0.82rem;
            color: var(--text-muted);
        }
        .hero-box {
            background: linear-gradient(135deg, var(--p-dark) 0%, var(--p-primary) 65%, #73429C 100%);
            color: #FFFFFF;
            border-radius: 18px;
            padding: 1.75rem 1.85rem;
            box-shadow: 0 12px 28px rgba(62, 26, 94, 0.18);
        }
        .hero-chip {
            display: inline-block;
            background: rgba(167, 123, 202, 0.25);
            border: 1px solid rgba(255, 255, 255, 0.28);
            color: #F4ECFC;
            padding: 0.22rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 600;
            margin-bottom: 0.75rem;
        }
        .hero-box h1 {
            color: #FFFFFF !important;
            font-size: 1.65rem !important;
            line-height: 1.2 !important;
            margin: 0 0 0.5rem 0 !important;
        }
        .hero-box p {
            color: #EFE6F8;
            font-size: 0.96rem;
            margin: 0;
            line-height: 1.55;
        }
        .card {
            background: var(--bg-surface);
            border: 1px solid var(--border-soft);
            border-radius: 16px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 4px 14px rgba(62, 26, 94, 0.05);
            height: 100%;
        }
        .card-kicker {
            font-size: 0.74rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.07em;
            color: var(--p-primary);
            margin-bottom: 0.35rem;
        }
        .card-title {
            font-size: 1.08rem;
            font-weight: 700;
            color: var(--p-dark);
            margin-bottom: 0.35rem;
        }
        .card-metric {
            font-size: 1.55rem;
            font-weight: 800;
            color: var(--p-dark);
            margin: 0.1rem 0 0.25rem 0;
        }
        .card-copy {
            font-size: 0.9rem;
            color: var(--text-muted);
            line-height: 1.5;
            margin: 0;
        }
        .pill-ok {
            display: inline-block;
            background: #F1E8FA;
            color: var(--p-dark);
            border: 1px solid var(--p-accent);
            padding: 0.22rem 0.7rem;
            border-radius: 999px;
            font-size: 0.78rem;
            font-weight: 700;
            margin-right: 0.3rem;
            margin-top: 0.25rem;
        }
        .grid-menu {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
            gap: 0.9rem;
            margin-top: 0.5rem;
        }
        div[data-testid="stSegmentedControl"] button[aria-pressed="true"] {
            background-color: #5B2C83 !important;
            color: #FFFFFF !important;
            border-color: #3E1A5E !important;
        }
        .stButton > button[kind="primary"] {
            background-color: #5B2C83;
            border-color: #3E1A5E;
        }
        .stButton > button[kind="primary"]:hover {
            background-color: #3E1A5E;
        }
        @media (max-width: 768px) {
            .block-container { padding-top: 1rem !important; }
            .hero-box { padding: 1.25rem !important; }
            .hero-box h1 { font-size: 1.35rem !important; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_metric_card(kicker: str, value: str, copy: str) -> None:
    st.markdown(
        f'<div class="card"><div class="card-kicker">{kicker}</div>'
        f'<div class="card-metric">{value}</div><p class="card-copy">{copy}</p></div>',
        unsafe_allow_html=True,
    )


def render_info_card(kicker: str, title: str, copy: str) -> None:
    st.markdown(
        f'<div class="card"><div class="card-kicker">{kicker}</div>'
        f'<div class="card-title">{title}</div><p class="card-copy">{copy}</p></div>',
        unsafe_allow_html=True,
    )


def render_menu_superior(seccion_actual: str) -> str:
    st.markdown(
        '<div class="top-nav"><div><div class="brand-title">FASTA QC · Gobernanza Bioinformática</div>'
        '<div class="brand-sub">Auditoría reproducible · Domain Shift · Human-in-the-Loop</div></div></div>',
        unsafe_allow_html=True,
    )
    if hasattr(st, "segmented_control"):
        elegida = st.segmented_control(
            "Menú",
            options=SECCIONES,
            default=seccion_actual,
            label_visibility="collapsed",
        )
        return elegida or seccion_actual

    cols = st.columns(len(SECCIONES))
    elegida = seccion_actual
    for col, nombre in zip(cols, SECCIONES):
        if col.button(
            nombre,
            type="primary" if nombre == seccion_actual else "secondary",
            use_container_width=True,
            key=f"nav_{nombre}",
        ):
            elegida = nombre
    return elegida