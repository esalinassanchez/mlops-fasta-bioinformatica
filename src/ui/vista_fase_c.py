from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from src.features_adn import VALID_BASES, calcular_rasgos_composicionales, limpiar_secuencia
from src.ui.datos_io import cargar_modelo_cached, parsear_fasta_texto, predecir_lote
from src.ui.referencia_clases import formatear_clase, render_bloque_especies_y_clases
from src.ui.tema import render_metric_card


def render_fase_c(
    ruta_modelo: Path,
    ruta_cola: Path,
    umbral_conf: float,
    umbral_margen: float,
    min_len: int,
) -> None:
    st.markdown("### Fase C · Clasificación FASTA en Línea y Cola HITL")
    if not ruta_modelo.exists():
        st.error(f"No se encontró el modelo en `{ruta_modelo}`.")
        return

    estimador, clases, alg = cargar_modelo_cached(str(ruta_modelo), ruta_modelo.stat().st_mtime)
    st.caption(
        f"Modelo activo: **{alg}** · Clases: `{clases}` · "
        "Etiquetas de referencia del dataset (no diagnóstico clínico)."
    )

    col_in, col_out = st.columns([1.05, 1.15], gap="large")
    with col_in:
        subido = st.file_uploader("Subir archivo FASTA", type=["fa", "fasta", "txt"])
        texto = st.text_area("Secuencia (1 o varias FASTA)", value=">seq_1\nATGCGTACGTAGCTAGCTAGCTAGCT", height=160)
        if subido is not None:
            texto = subido.getvalue().decode("utf-8", errors="replace")
        ir = st.button("Clasificar secuencia(s)", type="primary", use_container_width=True)

    with col_out:
        if ir:
            regs = parsear_fasta_texto(texto)
            if not regs:
                st.error("Sin secuencias válidas.")
            else:
                seqs = [r["sequence"] for r in regs]
                preds, confs, margenes = predecir_lote(estimador, seqs)
                filas = []
                for r, p, c, m in zip(regs, preds, confs, margenes):
                    seq = r["sequence"]
                    rasgos = calcular_rasgos_composicionales(limpiar_secuencia(seq, "aislar"))
                    fuera = [ch for ch in seq if ch not in VALID_BASES and ch != "N"]
                    motivos = []
                    if len(seq) < min_len:
                        motivos.append("longitud_insuficiente")
                    if fuera:
                        motivos.append("caracteres_fuera_acgt")
                    if "N" in seq:
                        motivos.append("contiene_n")
                    if float(c) < umbral_conf:
                        motivos.append("baja_confianza")
                    if float(m) < umbral_margen:
                        motivos.append("margen_estrecho")
                    filas.append(
                        {
                            "id": r["id"],
                            "prediccion": p,
                            "clase_referencia": formatear_clase(p, clases),
                            "confianza": round(float(c), 4),
                            "margen": round(float(m), 4),
                            "gc_pct": round(rasgos[1] * 100, 2),
                            "estado_qc": "revision_humana" if motivos else "aprobado",
                            "motivos": ";".join(motivos) if motivos else "ninguno",
                        }
                    )
                if len(filas) == 1:
                    r0 = filas[0]
                    render_metric_card(
                        f"Categoría · {r0['id']}",
                        r0["clase_referencia"],
                        f"Confianza {r0['confianza']} · {r0['estado_qc']}",
                    )
                st.dataframe(pd.DataFrame(filas), use_container_width=True)

    st.markdown("#### Cola de Revisión Humana (HITL)")
    if not ruta_cola.exists():
        st.info(f"Aún no existe `{ruta_cola}`.")
        return

    df_cola = pd.read_csv(ruta_cola)
    if "decision_experto" not in df_cola.columns:
        df_cola["decision_experto"] = ""

    col_clase = next(
        (c for c in ("prediccion", "clase_predicha", "clase") if c in df_cola.columns),
        None,
    )
    df_vista = df_cola.copy()
    if col_clase is not None and "clase_referencia" not in df_vista.columns:
        df_vista.insert(
            df_vista.columns.get_loc(col_clase) + 1,
            "clase_referencia",
            df_vista[col_clase].apply(lambda x: formatear_clase(x, clases) if pd.notna(x) else ""),
        )

    editado = st.data_editor(df_vista, use_container_width=True, num_rows="dynamic")
    if st.button("Guardar decisiones HITL"):
        ruta_cola.parent.mkdir(parents=True, exist_ok=True)
        a_guardar = editado.drop(columns=["clase_referencia"], errors="ignore")
        a_guardar.to_csv(ruta_cola, index=False, encoding="utf-8")
        st.success(f"Guardado en `{ruta_cola}`.")

    st.divider()
    render_bloque_especies_y_clases("Glosario de clases (0–6) y contexto de especies para HITL")