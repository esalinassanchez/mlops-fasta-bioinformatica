from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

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