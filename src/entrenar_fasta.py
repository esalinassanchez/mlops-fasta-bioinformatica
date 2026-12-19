from __future__ import annotations

import argparse
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import TruncatedSVD
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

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

VALID_BASES = set("ACGT")


def limpiar_secuencia(seq: str, politica_n: str = "aislar") -> str:
    limpia = "".join(ch for ch in str(seq).upper() if ch.isalpha())
    if politica_n == "rechazar":
        return "".join(ch if ch in VALID_BASES else "" for ch in limpia)
    return "".join(ch if ch in VALID_BASES else "N" for ch in limpia)


def calcular_rasgos_composicionales(seq: str) -> list[float]:
    s = str(seq).upper()
    longitud = max(len(s), 1)
    counts = Counter(s)
    a = counts.get("A", 0) / longitud
    c = counts.get("C", 0) / longitud
    g = counts.get("G", 0) / longitud
    t = counts.get("T", 0) / longitud
    n = counts.get("N", 0) / longitud
    gc = (counts.get("G", 0) + counts.get("C", 0)) / longitud

    entropia = 0.0
    for base in ("A", "C", "G", "T", "N"):
        p = counts.get(base, 0) / longitud
        if p > 0:
            entropia -= p * math.log2(p)

    # Proporciones de dinucleótidos clave (CpG y TpA)
    cpg = s.count("CG") / max(longitud - 1, 1)
    tpa = s.count("TA") / max(longitud - 1, 1)

    return [float(len(s)), gc, entropia, a, c, g, t, n, cpg, tpa]


class ComposicionADNTransformer(BaseEstimator, TransformerMixin):
    """Extrae descriptores biológicos/composicionales de cada secuencia."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        filas = [calcular_rasgos_composicionales(seq) for seq in X]
        return np.asarray(filas, dtype=np.float64)


class SelectorColumnaSecuencia(BaseEstimator, TransformerMixin):
    """Selecciona la columna 'sequence' de un DataFrame o arreglo 1D."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        if isinstance(X, pd.DataFrame):
            return X["sequence"].astype(str).tolist()
        arr = np.asarray(X).ravel()
        return [str(v) for v in arr]


def cargar_dataset(ruta: Path, politica_n: str) -> pd.DataFrame:
    if ruta.suffix.lower() == ".csv":
        df = pd.read_csv(ruta)
        if not {"sequence", "class"}.issubset(df.columns):
            raise ValueError("El CSV de entrenamiento debe contener columnas 'sequence' y 'class'.")
        df = df[["sequence", "class"]].dropna().copy()
        df["sequence"] = df["sequence"].map(lambda s: limpiar_secuencia(s, politica_n))
        df = df[df["sequence"].str.len() > 0].copy()
        df["sha256_seq"] = df["sequence"].map(lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest())
        df = df.drop_duplicates(subset=["sha256_seq"]).reset_index(drop=True)
        return df

    # Fallback para archivos tipo human.txt (tabulados: clase, secuencia)
    registros = []
    with ruta.open("r", encoding="utf-8", errors="replace") as fh:
        for i, linea in enumerate(fh):
            if i == 0 and "sequence" in linea.lower():
                continue
            partes = linea.strip().split("\t")
            if len(partes) < 2:
                continue
            seq = limpiar_secuencia(partes[0], politica_n)
            clase = partes[1].strip()
            if seq:
                registros.append({"sequence": seq, "class": clase})
    df = pd.DataFrame(registros)
    df["sha256_seq"] = df["sequence"].map(lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest())
    df = df.drop_duplicates(subset=["sha256_seq"]).reset_index(drop=True)
    return df


def cargar_secuencias_drift(ruta: Path, politica_n: str, limite: int = 500) -> list[str]:
    seqs: list[str] = []
    with ruta.open("r", encoding="utf-8", errors="replace") as fh:
        for i, linea in enumerate(fh):
            if i == 0 and "sequence" in linea.lower():
                continue
            seq = linea.strip().split("\t")[0]
            limpia = limpiar_secuencia(seq, politica_n)
            if len(limpia) >= 20:
                seqs.append(limpia)
            if len(seqs) >= limite:
                break
    return seqs


def construir_pipeline_hibrido(
    n_muestras: int,
    k: int,
    n_svd: int,
    max_iter: int,
    seed: int = 42,
) -> Pipeline:
    # Ajusta n_svd de forma segura para datasets pequeños (como el fallback docente)
    max_componentes = max(1, min(n_svd, n_muestras - 1, 256))

    rama_composicion = Pipeline(
        steps=[
            ("selector", SelectorColumnaSecuencia()),
            ("composicion", ComposicionADNTransformer()),
            ("imputacion", SimpleImputer(strategy="median")),
            ("escalado", StandardScaler()),
        ]
    )

    rama_kmer_svd = Pipeline(
        steps=[
            ("selector", SelectorColumnaSecuencia()),
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(k, k),
                    min_df=1 if n_muestras < 50 else 2,
                    max_features=4096,
                ),
            ),
            ("svd", TruncatedSVD(n_components=max_componentes, random_state=seed)),
            ("escalado", StandardScaler()),
        ]
    )

    features = FeatureUnion(
        transformer_list=[
            ("composicion", rama_composicion),
            ("kmer_svd", rama_kmer_svd),
        ]
    )

    use_early_stopping = n_muestras >= 100
    clasificador = HistGradientBoostingClassifier(
        max_iter=max_iter,
        learning_rate=0.06,
        max_leaf_nodes=31,
        min_samples_leaf=max(2, min(20, n_muestras // 10)),
        early_stopping=use_early_stopping,
        random_state=seed,
    )

    return Pipeline(
        steps=[
            ("features", ColumnTransformer([("seq", features, ["sequence"])])),
            ("clf", clasificador),
        ]
    )


def construir_baseline_lineal(k: int, n_muestras: int) -> Pipeline:
    return Pipeline(
        steps=[
            ("selector", SelectorColumnaSecuencia()),
            (
                "tfidf",
                TfidfVectorizer(
                    analyzer="char",
                    ngram_range=(k, k),
                    min_df=1 if n_muestras < 50 else 2,
                    max_features=4096,
                ),
            ),
            ("clf", LogisticRegression(max_iter=500)),
        ]
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Entrenamiento híbrido FASTA/ADN con trazabilidad")
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--politica-n", choices=["rechazar", "aislar"], default="aislar")
    parser.add_argument("--svd-components", type=int, default=64)
    parser.add_argument("--max-iter", type=int, default=150)
    parser.add_argument("--drift-inputs", nargs="*", type=Path, default=[])
    args = parser.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    df = cargar_dataset(args.input, args.politica_n)
    if len(df) < 4:
        raise ValueError("Dataset insuficiente tras deduplicación SHA-256.")

    clases_unicas = df["class"].nunique()
    puede_estratificar = clases_unicas > 1 and (df["class"].value_counts().min() >= 2)
    X_train, X_test, y_train, y_test = train_test_split(
        df[["sequence"]],
        df["class"],
        test_size=0.2,
        random_state=42,
        stratify=df["class"] if puede_estratificar else None,
    )

    # Referencia mínima (mayoría)
    dummy = DummyClassifier(strategy="most_frequent")
    dummy.fit(X_train["sequence"].tolist(), y_train)
    pred_dummy = dummy.predict(X_test["sequence"].tolist())

    # Contraste lineal clásico (baseline interpretable)
    baseline_lr = construir_baseline_lineal(args.k, len(X_train))
    baseline_lr.fit(X_train["sequence"].tolist(), y_train)
    pred_lr = baseline_lr.predict(X_test["sequence"].tolist())

    # Modelo principal propuesto: HistGradientBoosting híbrido
    modelo_hgb = construir_pipeline_hibrido(
        n_muestras=len(X_train),
        k=args.k,
        n_svd=args.svd_components,
        max_iter=args.max_iter,
    )
    modelo_hgb.fit(X_train, y_train)
    pred_hgb = modelo_hgb.predict(X_test)

    # Evaluación de cambio de especie (domain shift)
    drift_reporte: dict[str, dict[str, object]] = {}
    for ruta_drift in args.drift_inputs:
        if not ruta_drift.exists():
            continue
        seqs_drift = cargar_secuencias_drift(ruta_drift, args.politica_n)
        if not seqs_drift:
            continue
        df_drift = pd.DataFrame({"sequence": seqs_drift})
        probs_hgb = modelo_hgb.predict_proba(df_drift)
        conf_media_hgb = float(np.max(probs_hgb, axis=1).mean())

        probs_lr = baseline_lr.predict_proba(seqs_drift)
        conf_media_lr = float(np.max(probs_lr, axis=1).mean())

        drift_reporte[ruta_drift.name] = {
            "muestras_evaluadas": len(seqs_drift),
            "confianza_media_hgb": round(conf_media_hgb, 4),
            "confianza_media_logreg": round(conf_media_lr, 4),
            "delta_confianza": round(conf_media_hgb - conf_media_lr, 4),
        }

    artifact_path = args.out / "modelo_fasta.joblib"
    joblib.dump(
        {
            "pipeline": modelo_hgb,
            "algoritmo": "HistGradientBoostingClassifier_hibrido",
            "k": args.k,
            "politica_n": args.politica_n,
            "clases": sorted(df["class"].unique().tolist()),
        },
        artifact_path,
    )

    metricas = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "modelo_principal": "HistGradientBoostingClassifier_hibrido",
        "k_mers": args.k,
        "registros_unicos_sha256": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "comparacion_modelos": {
            "dummy_most_frequent": {
                "accuracy": round(float(accuracy_score(y_test, pred_dummy)), 4),
                "f1_macro": round(float(f1_score(y_test, pred_dummy, average="macro", zero_division=0)), 4),
            },
            "logistic_regression_tfidf": {
                "accuracy": round(float(accuracy_score(y_test, pred_lr)), 4),
                "f1_macro": round(float(f1_score(y_test, pred_lr, average="macro", zero_division=0)), 4),
            },
            "hist_gradient_boosting_hibrido": {
                "accuracy": round(float(accuracy_score(y_test, pred_hgb)), 4),
                "f1_macro": round(float(f1_score(y_test, pred_hgb, average="macro", zero_division=0)), 4),
            },
        },
        "domain_shift": drift_reporte,
    }

    metricas_path = args.out / "metricas.json"
    metricas_path.write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        json.dumps(
            {
                "modelo": str(artifact_path),
                "metricas": str(metricas_path),
                "algoritmo": "HistGradientBoostingClassifier_hibrido",
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()