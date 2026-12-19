from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import streamlit as st

from src.features_adn import ComposicionADNTransformer, SelectorColumnaSecuencia

ESPECIES_RAW: dict[str, str] = {
    "Human": "human.txt",
    "Chimpanzee": "chimpanzee.txt",
    "Dog": "dog.txt",
}


def _registrar_compat_pickle_legacy() -> None:
    main_mod = sys.modules.get("__main__")
    if main_mod is None:
        return
    if not hasattr(main_mod, "SelectorColumnaSecuencia"):
        setattr(main_mod, "SelectorColumnaSecuencia", SelectorColumnaSecuencia)
    if not hasattr(main_mod, "ComposicionADNTransformer"):
        setattr(main_mod, "ComposicionADNTransformer", ComposicionADNTransformer)


@st.cache_resource
def cargar_modelo_cached(ruta_str: str, _mtime: float) -> tuple[Any, list[str] | None, str]:
    ruta = Path(ruta_str)
    try:
        artefacto = joblib.load(ruta)
    except AttributeError:
        _registrar_compat_pickle_legacy()
        artefacto = joblib.load(ruta)

    if isinstance(artefacto, dict):
        estimador = (
            artefacto.get("pipeline")
            or artefacto.get("modelo")
            or artefacto.get("estimator")
        )
        if estimador is None:
            raise ValueError("El artefacto no contiene 'pipeline' ni 'modelo'.")
        clases = artefacto.get("clases")
        algoritmo = str(artefacto.get("algoritmo", "modelo_joblib"))
        return estimador, list(clases) if clases is not None else None, algoritmo

    clases = getattr(artefacto, "classes_", None)
    return artefacto, list(clases) if clases is not None else None, type(artefacto).__name__


def cargar_json_seguro(ruta: Path) -> dict[str, Any]:
    if not ruta.exists():
        return {}
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _leer_archivo_especie(ruta: Path, especie: str, limite: int | None = None) -> pd.DataFrame:
    if not ruta.exists():
        return pd.DataFrame()

    filas: list[dict[str, Any]] = []
    with ruta.open("r", encoding="utf-8", errors="replace") as fh:
        for i, linea in enumerate(fh):
            texto = linea.strip()
            if not texto:
                continue
            if i == 0 and "sequence" in texto.lower():
                continue
            partes = texto.split("\t")
            if len(partes) >= 2:
                seq = partes[0].strip().upper()
                clase = partes[1].strip()
            else:
                seq = texto.upper()
                clase = "—"
            filas.append(
                {
                    "especie": especie,
                    "id": f"{especie[:3].lower()}_{i}",
                    "clase": clase,
                    "longitud": len(seq),
                    "vista_previa": seq[:70] + ("..." if len(seq) > 70 else ""),
                }
            )
            if limite is not None and len(filas) >= limite:
                break
    return pd.DataFrame(filas)


@st.cache_data(show_spinner=False)
def cargar_datasets_originales(base_dir_str: str, limite_por_especie: int = 5000) -> dict[str, pd.DataFrame]:
    raw_dir = Path(base_dir_str) / "data" / "raw"
    salida: dict[str, pd.DataFrame] = {}
    for especie, nombre_archivo in ESPECIES_RAW.items():
        df_sp = _leer_archivo_especie(raw_dir / nombre_archivo, especie, limite=limite_por_especie)
        if not df_sp.empty:
            salida[especie] = df_sp
    return salida


def parsear_fasta_texto(texto: str) -> list[dict[str, str]]:
    registros: list[dict[str, str]] = []
    header, partes = "", []
    for linea in texto.splitlines():
        limpia = linea.strip()
        if not limpia:
            continue
        if limpia.startswith(">"):
            if header:
                registros.append({"id": header, "sequence": "".join(partes).upper()})
            header = limpia[1:].strip() or f"seq_{len(registros) + 1}"
            partes = []
        else:
            partes.append(limpia)
    if header:
        registros.append({"id": header, "sequence": "".join(partes).upper()})
    if not registros and texto.strip():
        seq_unica = "".join(ch for ch in texto.upper() if ch.isalpha())
        if seq_unica:
            registros.append({"id": "secuencia_1", "sequence": seq_unica})
    return registros


def _espera_dataframe(estimador: Any) -> bool:
    if hasattr(estimador, "named_steps"):
        primero = next(iter(estimador.named_steps.values()), None)
        if primero is not None and primero.__class__.__name__ == "ColumnTransformer":
            return True
    feats = getattr(estimador, "feature_names_in_", None)
    return feats is not None and "sequence" in set(feats)


def predecir_lote(estimador: Any, secuencias: list[str]) -> tuple[list[str], np.ndarray, np.ndarray]:
    entrada: Any = (
        pd.DataFrame({"sequence": secuencias}) if _espera_dataframe(estimador) else secuencias
    )
    preds = [str(v) for v in estimador.predict(entrada)]
    if hasattr(estimador, "predict_proba"):
        probs = np.asarray(estimador.predict_proba(entrada), dtype=np.float64)
        if probs.ndim == 1:
            probs = np.column_stack([1.0 - probs, probs])
        orden = np.sort(probs, axis=1)
        conf = orden[:, -1]
        margen = orden[:, -1] - orden[:, -2] if probs.shape[1] >= 2 else orden[:, -1]
        return preds, conf, margen
    n = len(secuencias)
    return preds, np.ones(n), np.zeros(n)