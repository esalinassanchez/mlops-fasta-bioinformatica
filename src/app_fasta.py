from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

_RAIZ = Path(__file__).resolve().parent.parent
if str(_RAIZ) not in sys.path:
    sys.path.insert(0, str(_RAIZ))

from src.ui.datos_io import cargar_json_seguro  # noqa: E402
from src.ui.referencia_clases import render_bloque_especies_y_clases  # noqa: E402
from src.ui.tema import SECCIONES, inyectar_tema, render_menu_superior  # noqa: E402
from src.ui.vista_fase_a import render_fase_a  # noqa: E402
from src.ui.vista_fase_b import render_fase_b  # noqa: E402
from src.ui.vista_fase_c import render_fase_c  # noqa: E402
from src.ui.vista_home import render_home  # noqa: E402


def main() -> None:
    st.set_page_config(
        page_title="Auditoría FASTA QC · UMSA",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inyectar_tema()

    res = _RAIZ / "resultados"
    st.session_state.setdefault("seccion_activa", SECCIONES[0])

    with st.sidebar:
        st.markdown("### Parámetros y Rutas")
        ruta_modelo = Path(st.text_input("Modelo (.joblib)", str(res / "modelo_fasta.joblib")))
        ruta_metricas = Path(st.text_input("Métricas (.json)", str(res / "metricas.json")))
        ruta_auditoria = Path(st.text_input("Auditoría (.json)", str(res / "auditoria_docente.json")))
        ruta_cola = Path(st.text_input("Cola HITL (.csv)", str(res / "revision_humana.csv")))
        st.divider()
        umbral_conf = st.slider("Confianza mínima", 0.10, 0.99, 0.70, 0.01)
        umbral_margen = st.slider("Margen mínimo", 0.00, 0.90, 0.15, 0.01)
        min_len = st.number_input("Longitud mínima (pb)", min_value=1, max_value=5000, value=20)
        st.divider()
        render_bloque_especies_y_clases("Referencia especies y clases (0–6)")

    seccion = render_menu_superior(st.session_state["seccion_activa"])
    st.session_state["seccion_activa"] = seccion

    auditoria = cargar_json_seguro(ruta_auditoria)
    metricas = cargar_json_seguro(ruta_metricas)

    if seccion == SECCIONES[0]:
        render_home(auditoria)
    elif seccion == SECCIONES[1]:
        render_fase_a(_RAIZ, metricas)
    elif seccion == SECCIONES[2]:
        render_fase_b(metricas)
    else:
        render_fase_c(ruta_modelo, ruta_cola, umbral_conf, umbral_margen, int(min_len))


if __name__ == "__main__":
    main()