from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

import sys
from pathlib import Path

_RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
if str(_RAIZ_PROYECTO) not in sys.path:
    sys.path.insert(0, str(_RAIZ_PROYECTO))

from src.features_adn import (  # noqa: E402
    VALID_BASES,
    ComposicionADNTransformer,
    SelectorColumnaSecuencia,
    calcular_rasgos_composicionales,
    limpiar_secuencia,
)

def leer_fasta(ruta: Path) -> list[dict[str, str]]:
    registros: list[dict[str, str]] = []
    header = ""
    seq_partes: list[str] = []

    with ruta.open("r", encoding="utf-8", errors="replace") as fh:
        for linea in fh:
            texto = linea.strip()
            if not texto:
                continue
            if texto.startswith(">"):
                if header:
                    registros.append({"id": header, "sequence": "".join(seq_partes).upper()})
                header = texto[1:].strip() or f"seq_{len(registros) + 1}"
                seq_partes = []
            else:
                seq_partes.append(texto)

    if header:
        registros.append({"id": header, "sequence": "".join(seq_partes).upper()})
    return registros


def desempaquetar_modelo(artefacto: Any) -> tuple[Any, list[str] | None, str]:
    if isinstance(artefacto, dict):
        estimador = (
            artefacto.get("pipeline")
            or artefacto.get("modelo")
            or artefacto.get("estimator")
        )
        if estimador is None:
            raise ValueError("El archivo de modelo no contiene 'pipeline' ni 'modelo'.")
        clases = artefacto.get("clases")
        algoritmo = str(artefacto.get("algoritmo", "modelo_joblib"))
        return estimador, list(clases) if clases is not None else None, algoritmo

    clases = getattr(artefacto, "classes_", None)
    return artefacto, list(clases) if clases is not None else None, type(artefacto).__name__


def espera_dataframe_secuencia(estimador: Any) -> bool:
    if hasattr(estimador, "named_steps"):
        primer_paso = next(iter(estimador.named_steps.values()), None)
        if primer_paso is not None and primer_paso.__class__.__name__ == "ColumnTransformer":
            return True
    feature_names = getattr(estimador, "feature_names_in_", None)
    if feature_names is not None and "sequence" in set(feature_names):
        return True
    return False


def predecir_con_confianza(
    estimador: Any,
    secuencias: list[str],
    clases_meta: list[str] | None,
) -> tuple[list[str], np.ndarray, np.ndarray]:
    entrada: Any = (
        pd.DataFrame({"sequence": secuencias}) if espera_dataframe_secuencia(estimador) else secuencias
    )

    pred_raw = estimador.predict(entrada)
    predicciones = [str(v) for v in pred_raw]

    if hasattr(estimador, "predict_proba"):
        probs = np.asarray(estimador.predict_proba(entrada), dtype=np.float64)
        if probs.ndim == 1:
            probs = np.column_stack([1.0 - probs, probs])
        ordenado = np.sort(probs, axis=1)
        confianza = ordenado[:, -1]
        margen = ordenado[:, -1] - ordenado[:, -2] if probs.shape[1] >= 2 else ordenado[:, -1]
        return predicciones, confianza, margen

    if hasattr(estimador, "decision_function"):
        scores = np.asarray(estimador.decision_function(entrada), dtype=np.float64)
        if scores.ndim == 1:
            confianza = 1.0 / (1.0 + np.exp(-np.clip(scores, -20.0, 20.0)))
            margen = np.abs(scores)
            return predicciones, confianza, margen
        ordenado = np.sort(scores, axis=1)
        margen = ordenado[:, -1] - ordenado[:, -2] if scores.shape[1] >= 2 else ordenado[:, -1]
        confianza = 1.0 / (1.0 + np.exp(-np.clip(margen, -20.0, 20.0)))
        return predicciones, confianza, margen

    n = len(secuencias)
    _ = clases_meta
    return predicciones, np.ones(n, dtype=np.float64), np.zeros(n, dtype=np.float64)


def main() -> None:
    parser = argparse.ArgumentParser(description="Predicción por lotes FASTA y cola HITL")
    parser.add_argument("--fasta", required=True, type=Path)
    parser.add_argument("--modelo", required=True, type=Path)
    parser.add_argument("--salida", required=True, type=Path)
    parser.add_argument("--umbral-confianza", type=float, default=0.70)
    parser.add_argument("--umbral-margen", type=float, default=0.15)
    parser.add_argument("--min-len", type=int, default=20)
    args = parser.parse_args()

    registros = leer_fasta(args.fasta)
    if not registros:
        raise ValueError(f"No se encontraron secuencias FASTA en {args.fasta}")

    artefacto = joblib.load(args.modelo)
    estimador, clases_meta, algoritmo = desempaquetar_modelo(artefacto)
    secuencias = [r["sequence"] for r in registros]
    predicciones, confianza, margen = predecir_con_confianza(estimador, secuencias, clases_meta)

    filas: list[dict[str, Any]] = []
    aprobados_qc = 0
    requiere_revision = 0

    for reg, pred, conf, marg in zip(registros, predicciones, confianza, margen):
        seq = reg["sequence"]
        bases_invalidas = sorted({ch for ch in seq if ch not in set("ACGT")})
        tiene_n = "N" in seq
        longitud_ok = len(seq) >= args.min_len

        motivos: list[str] = []
        if not longitud_ok:
            motivos.append("longitud_insuficiente")
        if bases_invalidas:
            motivos.append("caracteres_fuera_acgt")
        if tiene_n:
            motivos.append("contiene_n")
        if float(conf) < args.umbral_confianza:
            motivos.append("baja_confianza")
        if float(marg) < args.umbral_margen:
            motivos.append("margen_estrecho")

        derivado = len(motivos) > 0
        if derivado:
            requiere_revision += 1
        else:
            aprobados_qc += 1

        filas.append(
            {
                "id_secuencia": reg["id"],
                "longitud": len(seq),
                "algoritmo": algoritmo,
                "prediccion": pred,
                "confianza": round(float(conf), 4),
                "margen": round(float(marg), 4),
                "estado_qc": "revision_humana" if derivado else "aprobado",
                "motivos_revision": ";".join(motivos) if motivos else "ninguno",
            }
        )

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas).to_csv(args.salida, index=False, encoding="utf-8")

    print(
        json.dumps(
            {
                "salida": str(args.salida),
                "algoritmo": algoritmo,
                "total_registros": len(filas),
                "aprobados_qc": aprobados_qc,
                "requiere_revision": requiere_revision,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()