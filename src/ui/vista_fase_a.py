from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import streamlit as st

from src.ui.datos_io import cargar_datasets_originales
from src.ui.tema import render_metric_card

URL_KAGGLE_DNA = "https://www.kaggle.com/datasets/nageshsingh/dna-sequence-dataset"


def render_fase_a(base_dir: Path, metricas: dict) -> None:
    st.markdown("### Fase A · Datasets Originales, Integridad y Control de Entrada")

    manifiesto = base_dir / "datos_sinteticos" / "manifiesto_sha256.txt"
    datasets = cargar_datasets_originales(str(base_dir))

    st.markdown(
        f"""
        <div class="card" style="margin-bottom:1rem;">
            <div class="card-kicker">Fuente externa · Kaggle</div>
            <div class="card-title">DNA Sequence Dataset (Human, Chimpanzee y Dog)</div>
            <p class="card-copy">
                Descarga o consulta el corpus original en
                <a href="{URL_KAGGLE_DNA}" target="_blank" rel="noopener noreferrer"
                   style="color:#5B2C83;font-weight:700;text-decoration:underline;">
                    Kaggle — nageshsingh/dna-sequence-dataset
                </a>
                y colócalo en <code>data/raw/</code> (<code>human.txt</code>, <code>chimpanzee.txt</code>, <code>dog.txt</code>).
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    total_filas = sum(len(df) for df in datasets.values())
    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        render_metric_card("Human", f"{len(datasets.get('Human', pd.DataFrame())):,}", "data/raw/human.txt")
    with c2:
        render_metric_card("Chimpanzee", f"{len(datasets.get('Chimpanzee', pd.DataFrame())):,}", "data/raw/chimpanzee.txt")
    with c3:
        render_metric_card("Dog", f"{len(datasets.get('Dog', pd.DataFrame())):,}", "data/raw/dog.txt")
    with c4:
        render_metric_card(
            "Únicos SHA-256",
            str(metricas.get("registros_unicos_sha256", total_filas)),
            f"Política N: {metricas.get('politica_n', 'aislar')}",
        )

    st.markdown("#### Explorador paginado por especie")
    if not datasets:
        st.warning("No se encontraron `human.txt`, `chimpanzee.txt` ni `dog.txt` en `data/raw/`.")
        return

    opciones = ["Todas"] + list(datasets.keys())
    col_f1, col_f2, col_f3, col_f4 = st.columns([1.2, 1, 1, 2])
    especie_sel = col_f1.selectbox("Especie", opciones, index=0)
    tam = col_f2.selectbox("Filas por página", [10, 25, 50, 100], index=1)

    df_vista = (
        pd.concat(list(datasets.values()), ignore_index=True)
        if especie_sel == "Todas"
        else datasets[especie_sel]
    )

    total_pag = max(1, math.ceil(len(df_vista) / tam))
    pag = col_f3.number_input(
        "Página",
        min_value=1,
        max_value=total_pag,
        value=1,
        step=1,
        key=f"pag_{especie_sel}",
    )
    ini, fin = (pag - 1) * tam, pag * tam
    col_f4.caption(f"Mostrando {ini + 1}–{min(fin, len(df_vista))} de {len(df_vista)} registros (pág. {pag}/{total_pag})")

    st.dataframe(df_vista.iloc[ini:fin], use_container_width=True)

    if manifiesto.exists():
        with st.expander("Ver manifiesto SHA-256"):
            st.code(manifiesto.read_text(encoding="utf-8", errors="replace"), language="text")