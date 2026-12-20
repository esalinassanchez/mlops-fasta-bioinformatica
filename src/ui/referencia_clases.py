from __future__ import annotations

import streamlit as st

REFERENCIA_CLASES_DNA: dict[int, tuple[str, str]] = {
    0: ("GPCR", "Receptores de membrana que captan señales externas"),
    1: ("Tyrosine kinase", "Enzimas que activan cascadas de señalización"),
    2: ("Tyrosine phosphatase", "Enzimas que apagan o regulan señales"),
    3: ("Synthetase", "Enzimas que unen moléculas (suele asociarse a ATP)"),
    4: ("Synthase", "Enzimas que ensamblan moléculas (referencia dataset)"),
    5: ("Ion channel", "Canales que regulan el paso de iones"),
    6: ("Transcription factor", "Proteínas que regulan la expresión génica"),
}

ESPECIES_REFERENCIA: list[dict[str, str]] = [
    {
        "Archivo": "human.txt",
        "Especie": "Humano (Homo sapiens)",
        "Rol en el pipeline": "Base principal de entrenamiento / validación interna",
        "Nota de domain shift": "Referencia de distribución original",
    },
    {
        "Archivo": "chimpanzee.txt",
        "Especie": "Chimpancé (Pan troglodytes)",
        "Rol en el pipeline": "Evaluación externa / prueba de domain shift",
        "Nota de domain shift": "Mayor cercanía evolutiva; confianza media reportada ~0.8806 (n=500)",
    },
    {
        "Archivo": "dog.txt",
        "Especie": "Perro (Canis lupus familiaris)",
        "Rol en el pipeline": "Evaluación externa / prueba de domain shift",
        "Nota de domain shift": "Mayor distancia; caída esperada de confianza ~0.7302 (n=500)",
    },
]


def _normalizar_clase_id(clase_id: object) -> int | None:
    if clase_id is None:
        return None
    try:
        if isinstance(clase_id, bool):
            return None
        if isinstance(clase_id, (int, float)):
            return int(clase_id)
        texto = str(clase_id).strip()
        return int(float(texto))
    except (ValueError, TypeError):
        return None


def formatear_clase(clase_id: object, classes_modelo: object = None) -> str:
    idx = _normalizar_clase_id(clase_id)
    if idx is None:
        return f"{clase_id} (sin mapa)"

    nombre, _ = REFERENCIA_CLASES_DNA.get(idx, ("Clase no mapeada", ""))
    if classes_modelo is not None:
        try:
            clases_normalizadas = [
                _normalizar_clase_id(c) for c in list(classes_modelo)
            ]
            if idx not in clases_normalizadas:
                return f"Clase {idx} · {nombre} (revisar encoder)"
        except TypeError:
            pass

    return f"Clase {idx} · {nombre}"


def render_bloque_especies_y_clases(
    titulo_expander: str = "Contexto de especies y glosario de clases (no diagnóstico)",
    expanded: bool = False,
) -> None:
    with st.expander(titulo_expander, expanded=expanded):
        st.caption(
            "Referencia orientativa basada en nageshsingh/dna-sequence-dataset. "
            "No constituye diagnóstico clínico ni validación biológica confirmatoria; "
            "ante duda o baja confianza, derivar a revisión humana (HITL)."
        )
        st.markdown("**Especies y fuentes en `data/raw/`**")
        st.table(ESPECIES_REFERENCIA)

        st.markdown("**Glosario de clases codificadas (0–6)**")
        st.table(
            [
                {"Código": k, "Familia": v[0], "Resumen": v[1]}
                for k, v in REFERENCIA_CLASES_DNA.items()
            ]
        )