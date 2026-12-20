from __future__ import annotations

import streamlit as st

from src.ui.referencia_clases import render_bloque_especies_y_clases
from src.ui.tema import render_info_card

PERFIL = {
    "nombre": "Efraín Zenón Salinas Sánchez",
    "programa": "Doctorado en Informática Aplicada",
    "institucion": "Universidad Mayor de San Andrés (UMSA)",
    "modulo": "Módulo VII: Bioinformática",
    "ubicacion": "La Paz, Bolivia",
}


def render_home(auditoria: dict) -> None:
    col_hero, col_perfil = st.columns([1.65, 1], gap="large")
    estado = "APROBADO INTEGRAL" if auditoria.get("aprobado_integral") else "EN REVISIÓN DOCENTE"
    with col_hero:
        st.markdown(
            f'<div class="hero-box"><div class="hero-chip">{PERFIL["modulo"]} · {estado}</div>'
            "<h1>Pipeline Auditable de Clasificación y QC para Secuencias FASTA</h1>"
            "<p>Arquitectura MLOps local con integridad SHA-256, representación híbrida "
            "(composición biológica + SVD de 4-mers), monitoreo de domain shift y triaje HITL.</p></div>",
            unsafe_allow_html=True,
        )
    with col_perfil:
        st.markdown(
            f'<div class="card"><div class="card-kicker">Doctorante:</div>'
            f'<div class="card-title">{PERFIL["nombre"]}</div>'
            f'<p class="card-copy"><strong>{PERFIL["programa"]}</strong><br/>'
            f'{PERFIL["institucion"]}<br/>{PERFIL["ubicacion"]}</p>'
            f'<div style="margin-top:0.75rem;">'
            f'<span class="pill-ok">Fase A: {auditoria.get("fase_a", "—")}</span>'
            f'<span class="pill-ok">Fase B: {auditoria.get("fase_b", "—")}</span>'
            f'<span class="pill-ok">Fase C: {auditoria.get("fase_c", "—")}</span></div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Contexto, Problema y Propuesta")
    c1, c2, c3 = st.columns(3, gap="medium")
    with c1:
        render_info_card(
            "Contexto",
            "Auditoría Genómica Local",
            "Reproducibilidad y control de calidad previo a la inferencia sin exponer datos.",
        )
    with c2:
        render_info_card(
            "Problema",
            "Fragilidad y Domain Shift",
            "Riesgos de serialización, duplicados o pérdida de confianza en otras especies.",
        )
    with c3:
        render_info_card(
            "Propuesta",
            "Modelo Híbrido + HITL",
            "HistGradientBoosting sobre rasgos + SVD de 4-mers, comparado con baseline y cola experta.",
        )

    st.markdown("### Qué Verás en Cada Menú")
    st.markdown(
        '<div class="grid-menu">'
        '<div class="card"><div class="card-kicker">Fase A · Datos</div>'
        '<div class="card-title">Integridad y Listado</div>'
        '<p class="card-copy">Hashes SHA-256, política N y tabla paginada por especie (Human, Chimpanzee, Dog).</p></div>'
        '<div class="card"><div class="card-kicker">Fase B · Modelo</div>'
        '<div class="card-title">Métricas y Matriz</div>'
        '<p class="card-copy">Particiones train/test, algoritmo, comparativa, matriz de confusión y especies.</p></div>'
        '<div class="card"><div class="card-kicker">Fase C · FASTA & HITL</div>'
        '<div class="card-title">Clasificación en Línea</div>'
        '<p class="card-copy">Evaluación de 1 o varias secuencias FASTA y guardado de decisiones.</p></div>'
        "</div>",
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown("### Especies en `data/raw/` y Clases Codificadas (Referencia)")
    st.caption(
        "human.txt (base), chimpanzee.txt y dog.txt (pruebas de domain shift). "
        "Las etiquetas 0–6 son referencia del dataset y no constituyen diagnóstico clínico."
    )
    cols = st.columns(3, gap="medium")
    cols[0].metric("Base principal", "human.txt", "Entrenamiento / QC")
    cols[1].metric("Shift cercano", "chimpanzee.txt", "~0.8806 conf. (n=500)")
    cols[2].metric("Shift lejano", "dog.txt", "~0.7302 conf. (n=500)")

    render_bloque_especies_y_clases(
        "Ver tabla de especies (humanos, chimpancés, perros) y glosario de clases 0–6"
    )