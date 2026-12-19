from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

ALFABETO_ESTRICTO: set[str] = set("ACGT")
ALFABETO_CON_N: set[str] = set("ACGTN")


@dataclass
class RegistroContrato:
    registro_id: str
    estado: str  # APROBADO_CONTRATO | AISLADO_LIMITE | RECHAZADO
    motivo: str
    longitud: int
    conteo_n: int
    sha256_secuencia: str


def sha256_archivo(ruta: Path) -> str:
    h = hashlib.sha256()
    with ruta.open("rb") as f:
        for bloque in iter(lambda: f.read(65536), b""):
            h.update(bloque)
    return h.hexdigest()


def sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def verificar_manifiesto(ruta_entrada: Path, manifiesto_path: Path | None) -> tuple[bool, str]:
    if manifiesto_path is None:
        return True, "sin_manifiesto"
    if not manifiesto_path.exists():
        return False, f"manifiesto_no_encontrado:{manifiesto_path}"

    hash_actual = sha256_archivo(ruta_entrada)
    nombre_objetivo = ruta_entrada.name

    try:
        if manifiesto_path.suffix.lower() == ".json":
            data = json.loads(manifiesto_path.read_text(encoding="utf-8"))
            archivos = data.get("archivos", data) if isinstance(data, dict) else {}
            esperado = archivos.get(nombre_objetivo) or archivos.get(str(ruta_entrada))
            if not esperado:
                return False, f"archivo_ausente_en_manifiesto:{nombre_objetivo}"
            if str(esperado).lower() != hash_actual.lower():
                return False, f"mismatch_sha256:{nombre_objetivo}"
            return True, "sha256_ok"
    except Exception as exc:
        return False, f"manifiesto_invalido:{exc}"

    for linea in manifiesto_path.read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        partes = linea.split()
        if len(partes) >= 2:
            hash_esp, nombre = partes[0], partes[-1]
            if Path(nombre).name == nombre_objetivo:
                if hash_esp.lower() != hash_actual.lower():
                    return False, f"mismatch_sha256:{nombre_objetivo}"
                return True, "sha256_ok"

    return False, f"archivo_ausente_en_manifiesto:{nombre_objetivo}"


def iterar_fasta(ruta: Path) -> Iterable[tuple[str, str]]:
    cabecera: str | None = None
    chunks: list[str] = []
    tiene_cabecera = False

    with ruta.open("r", encoding="utf-8", errors="strict") as f:
        for num_linea, raw in enumerate(f, start=1):
            linea = raw.strip()
            if not linea:
                continue
            if linea.startswith(">"):
                if cabecera is not None:
                    yield cabecera, "".join(chunks)
                cabecera = linea[1:].strip() or f"sin_id_linea_{num_linea}"
                chunks = []
                tiene_cabecera = True
            else:
                if not tiene_cabecera:
                    raise ValueError(f"FASTA sin cabecera '>' antes de la linea {num_linea}")
                chunks.append(linea)

    if cabecera is not None:
        yield cabecera, "".join(chunks)
    elif not tiene_cabecera:
        raise ValueError("FASTA sin registros ni cabecera valida")


def iterar_kaggle(ruta: Path) -> Iterable[tuple[str, str]]:
    with ruta.open("r", encoding="utf-8", newline="", errors="strict") as f:
        lector = csv.DictReader(f)
        if not lector.fieldnames or "sequence" not in lector.fieldnames:
            raise ValueError("Formato kaggle requiere columna 'sequence'")
        for idx, fila in enumerate(lector, start=1):
            seq = (fila.get("sequence") or "").strip()
            clase = (fila.get("class") or "").strip()
            reg_id = f"fila_{idx}" if not clase else f"fila_{idx}_clase_{clase}"
            yield reg_id, seq


def evaluar_secuencia(
    reg_id: str,
    secuencia_raw: str,
    min_len: int,
    politica_n: str,
) -> RegistroContrato:
    seq = secuencia_raw.strip().upper()
    conteo_n = seq.count("N")
    digest = sha256_texto(seq)

    if not seq:
        return RegistroContrato(reg_id, "RECHAZADO", "secuencia_vacia", 0, 0, digest)

    chars = set(seq)
    fuera_de_n = chars - ALFABETO_CON_N
    if fuera_de_n:
        ordenados = "".join(sorted(fuera_de_n))
        return RegistroContrato(
            reg_id,
            "RECHAZADO",
            f"caracteres_fuera_alfabeto:{ordenados}",
            len(seq),
            conteo_n,
            digest,
        )

    if conteo_n > 0:
        if politica_n == "rechazar":
            return RegistroContrato(
                reg_id,
                "RECHAZADO",
                f"base_n_no_permitida:count={conteo_n}",
                len(seq),
                conteo_n,
                digest,
            )
        if len(seq) < min_len:
            return RegistroContrato(
                reg_id,
                "RECHAZADO",
                f"longitud_insuficiente_y_n:len={len(seq)}<min={min_len}",
                len(seq),
                conteo_n,
                digest,
            )
        return RegistroContrato(
            reg_id,
            "AISLADO_LIMITE",
            f"base_n_aislada:count={conteo_n}",
            len(seq),
            conteo_n,
            digest,
        )

    if not chars.issubset(ALFABETO_ESTRICTO):
        return RegistroContrato(reg_id, "RECHAZADO", "alfabeto_invalido", len(seq), conteo_n, digest)

    if len(seq) < min_len:
        return RegistroContrato(
            reg_id,
            "RECHAZADO",
            f"longitud_insuficiente:len={len(seq)}<min={min_len}",
            len(seq),
            conteo_n,
            digest,
        )

    return RegistroContrato(reg_id, "APROBADO_CONTRATO", "ok", len(seq), conteo_n, digest)


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Comprobacion fail-fast de contrato Fase A")
    parser.add_argument("--input", required=True, type=Path, help="Ruta a archivo FASTA o Kaggle CSV/TXT")
    parser.add_argument("--formato", choices=["fasta", "kaggle"], required=True)
    parser.add_argument("--min-len", type=int, default=20, help="Longitud minima aceptada en pb")
    parser.add_argument(
        "--politica-n",
        choices=["rechazar", "aislar"],
        default="aislar",
        help="Regla para bases N: rechazar (estricto ACGT) o aislar (caso limite/auditoria)",
    )
    parser.add_argument("--manifiesto", type=Path, default=None, help="Manifiesto SHA-256 (.txt o .json)")
    parser.add_argument("--reporte", type=Path, default=None, help="Salida JSON de auditoria")
    parser.add_argument("--cuarentena", type=Path, default=None, help="CSV con registros rechazados/aislados")
    parser.add_argument(
        "--permitir-rechazos",
        action="store_true",
        help="No abortar con exit code 1 si hay registros rechazados (util para auditar lotes mixtos)",
    )
    return parser


def main() -> None:
    args = construir_parser().parse_args()
    ruta = args.input

    if args.min_len < 1:
        print("[FAIL-FAST] --min-len debe ser mayor o igual a 1", file=sys.stderr)
        raise SystemExit(2)

    if not ruta.exists():
        print(f"[FAIL-FAST] Archivo inexistente: {ruta}", file=sys.stderr)
        raise SystemExit(2)
    if ruta.stat().st_size == 0:
        print(f"[FAIL-FAST] Archivo vacio (0 bytes): {ruta}", file=sys.stderr)
        raise SystemExit(2)

    ok_hash, motivo_hash = verificar_manifiesto(ruta, args.manifiesto)
    if not ok_hash:
        print(f"[FAIL-FAST] Integridad SHA-256 fallida ({motivo_hash}): {ruta}", file=sys.stderr)
        raise SystemExit(2)

    try:
        registros_iter = iterar_fasta(ruta) if args.formato == "fasta" else iterar_kaggle(ruta)
        resultados = [
            evaluar_secuencia(reg_id, seq, min_len=args.min_len, politica_n=args.politica_n)
            for reg_id, seq in registros_iter
        ]
    except Exception as exc:
        print(f"[FAIL-FAST] Error de estructura/codificacion: {exc}", file=sys.stderr)
        raise SystemExit(2)

    total = len(resultados)
    aprobados = sum(1 for r in resultados if r.estado == "APROBADO_CONTRATO")
    aislados = sum(1 for r in resultados if r.estado == "AISLADO_LIMITE")
    rechazados = sum(1 for r in resultados if r.estado == "RECHAZADO")

    resumen = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "archivo": str(ruta),
        "sha256_archivo": sha256_archivo(ruta),
        "integridad_manifiesto": motivo_hash,
        "formato": args.formato,
        "min_len": args.min_len,
        "politica_n": args.politica_n,
        "total_registros": total,
        "aprobados_contrato": aprobados,
        "aislados_limite": aislados,
        "rechazados": rechazados,
        "contrato_aprobado": total > 0 and rechazados == 0,
    }

    if args.reporte:
        args.reporte.parent.mkdir(parents=True, exist_ok=True)
        args.reporte.write_text(json.dumps(resumen, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.cuarentena:
        args.cuarentena.parent.mkdir(parents=True, exist_ok=True)
        with args.cuarentena.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["registro_id", "estado", "motivo", "longitud", "conteo_n", "sha256_secuencia"])
            for r in resultados:
                if r.estado != "APROBADO_CONTRATO":
                    writer.writerow([r.registro_id, r.estado, r.motivo, r.longitud, r.conteo_n, r.sha256_secuencia])

    print(json.dumps(resumen, indent=2, ensure_ascii=False))

    if total == 0:
        raise SystemExit(2)
    if rechazados > 0 and not args.permitir_rechazos:
        raise SystemExit(1)


if __name__ == "__main__":
    main()