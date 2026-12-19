from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.ui.tema import render_metric_card

PALETA = ["#3E1A5E", "#5B2C83", "#A77BCA", "#8C58B8"]


def _es_proporcion(val: float) -> bool:
    return 0.0 <= val <= 1.0


def _normalizar_comparacion(comp: dict[str, Any]) -> pd.DataFrame:
    if not isinstance(comp, dict) or not comp:
        return pd.DataFrame()
    df = pd.DataFrame.from_dict(comp, orient="index")
    cols = [
        c
        for c in df.columns
        if any(k in c.lower() for k in ("acc", "f1", "precision", "recall"))
    ]
    if not cols:
        return pd.DataFrame()
    sub = df[cols].apply(pd.to_numeric, errors="coerce").dropna(how="all")
    if sub.empty:
        return pd.DataFrame()
    if sub.max().max() <= 1.0:
        sub = sub * 100.0
    sub = sub.reset_index().rename(columns={"index": "modelo"})
    return sub.melt(id_vars="modelo", var_name="metrica", value_name="valor").dropna()


def _normalizar_domain_shift(drift: dict[str, Any]) -> pd.DataFrame:
    if not isinstance(drift, dict) or not drift:
        return pd.DataFrame()

    df_raw = pd.DataFrame.from_dict(drift, orient="index")
    candidatas = [
        c
        for c in df_raw.columns
        if any(k in c.lower() for k in ("confianza_media", "confidence", "accuracy", "coincidencia", "f1"))
    ]
    if not candidatas:
        return pd.DataFrame()

    sub = df_raw[candidatas].apply(pd.to_numeric, errors="coerce").dropna(how="all")
    if sub.empty:
        return pd.DataFrame()

    for col in sub.columns:
        serie_no_nula = sub[col].dropna()
        if not serie_no_nula.empty and serie_no_nula.max() <= 1.0 and _es_proporcion(float(serie_no_nula.min())):
            sub[col] = sub[col] * 100.0

    sub = sub.reset_index().rename(columns={"index": "especie"})
    return sub.melt(id_vars="especie", var_name="indicador", value_name="valor").dropna()


def _grafico_barras_horizontales_comp(df_melt: pd.DataFrame) -> None:
    try:
        import altair as alt

        chart = (
            alt.Chart(df_melt)
            .mark_bar(cornerRadiusEnd=6, height=18)
            .encode(
                y=alt.Y(
                    "modelo:N",
                    sort="-x",
                    title=None,
                    axis=alt.Axis(labelColor="#221430", labelLimit=240),
                ),
                x=alt.X("valor:Q", title="Puntaje (%)", scale=alt.Scale(domain=[0, 100])),
                color=alt.Color(
                    "metrica:N",
                    title="Métrica",
                    scale=alt.Scale(range=PALETA),
                    legend=alt.Legend(orient="top"),
                ),
                yOffset="metrica:N",
                tooltip=[
                    alt.Tooltip("modelo:N", title="Modelo"),
                    alt.Tooltip("metrica:N", title="Métrica"),
                    alt.Tooltip("valor:Q", title="Valor (%)", format=".2f"),
                ],
            )
            .properties(height=270)
            .configure_view(strokeOpacity=0)
            .configure_axis(gridColor="#ECE4F5", domainColor="#D8C8EB")
        )
        st.altair_chart(chart, use_container_width=True)
    except Exception:
        piv = df_melt.pivot(index="modelo", columns="metrica", values="valor").fillna(0)
        st.bar_chart(piv, horizontal=True, height=270)


def _grafico_domain_shift_horizontal(df_drift: pd.DataFrame) -> None:
    try:
        import altair as alt

        chart = (
            alt.Chart(df_drift)
            .mark_bar(cornerRadiusEnd=6, height=20)
            .encode(
                y=alt.Y(
                    "especie:N",
                    title=None,
                    axis=alt.Axis(labelColor="#221430", labelLimit=180),
                ),
                x=alt.X("valor:Q", title="Confianza / Nivel (%)", scale=alt.Scale(domain=[0, 100])),
                color=alt.Color(
                    "indicador:N",
                    title="Indicador",
                    scale=alt.Scale(range=["#5B2C83", "#A77BCA", "#3E1A5E"]),
                    legend=alt.Legend(orient="top"),
                ),
                yOffset="indicador:N",
                tooltip=[
                    alt.Tooltip("especie:N", title="Especie"),
                    alt.Tooltip("indicador:N", title="Indicador"),
                    alt.Tooltip("valor:Q", title="Valor (%)", format=".2f"),
                ],
            )
            .properties(height=230)
            .configure_view(strokeOpacity=0)
            .configure_axis(gridColor="#ECE4F5", domainColor="#D8C8EB")
        )
        st.altair_chart(chart, use_container_width=True)
    except Exception:
        piv = df_drift.pivot(index="especie", columns="indicador", values="valor").fillna(0)
        st.bar_chart(piv, horizontal=True, height=230)


def render_fase_b(metricas: dict) -> None:
    st.markdown("### Fase B · Entrenamiento, Estadísticas y Desempeño")
    if not metricas:
        st.warning("Aún no existe `metricas.json`. Ejecuta `python .\\run.py --modo docente --sin-app`.")
        return

    c1, c2, c3, c4 = st.columns(4, gap="medium")
    with c1:
        render_metric_card(
            "Algoritmo",
            str(metricas.get("modelo_principal", "HGB Híbrido")),
            f"k = {metricas.get('k_mers', 4)}",
        )
    with c2:
        render_metric_card("Train", str(metricas.get("train_size", "—")), "Entrenamiento")
    with c3:
        render_metric_card("Test", str(metricas.get("test_size", "—")), "Evaluación")
    with c4:
        render_metric_card(
            "Únicos SHA-256",
            str(metricas.get("registros_unicos_sha256", "—")),
            "Sin fuga",
        )

    comp = metricas.get("comparacion_modelos", {})
    df_melt = _normalizar_comparacion(comp)

    col_graf, col_tabla = st.columns([1.35, 1], gap="large")
    with col_graf:
        st.markdown(
            '<div class="card-kicker">Comparativa editorial</div>'
            '<div class="card-title">Desempeño por modelo (barras horizontales)</div>',
            unsafe_allow_html=True,
        )
        if not df_melt.empty:
            _grafico_barras_horizontales_comp(df_melt)
        else:
            st.info("Sin métricas numéricas en `comparacion_modelos`.")

    with col_tabla:
        st.markdown(
            '<div class="card-kicker">Detalle tabular</div>'
            '<div class="card-title">Resumen de modelos</div>',
            unsafe_allow_html=True,
        )
        if comp:
            st.dataframe(pd.DataFrame.from_dict(comp, orient="index"), use_container_width=True, height=270)
        else:
            st.info("Sin bloque `comparacion_modelos` en `metricas.json`.")

    drift = metricas.get("domain_shift", {})
    df_drift = _normalizar_domain_shift(drift)
    if drift:
        st.markdown("#### Contraste entre especies (Domain Shift)")
        d_izq, d_der = st.columns([1.25, 1], gap="large")
        with d_izq:
            st.markdown(
                '<div class="card-kicker">Especies externas</div>'
                '<div class="card-title">Confianza por especie (chimpanzee vs dog)</div>',
                unsafe_allow_html=True,
            )
            if not df_drift.empty:
                _grafico_domain_shift_horizontal(df_drift)
            else:
                st.info("Sin indicadores numéricos de *domain shift* para graficar.")
        with d_der:
            st.markdown(
                '<div class="card-kicker">Detalle tabular</div>'
                '<div class="card-title">Muestras y confianza por especie</div>',
                unsafe_allow_html=True,
            )
            st.dataframe(pd.DataFrame.from_dict(drift, orient="index"), use_container_width=True, height=230)