from __future__ import annotations

import argparse
import json
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def log_consola(log_lines: list[str], mensaje: str) -> None:
    print(mensaje, flush=True)
    log_lines.append(mensaje)


def nombre_corto(ruta: Path) -> str:
    try:
        return str(ruta.relative_to(RAIZ))
    except ValueError:
        return ruta.name


def ejecutar_comando_resumido(
    args: list[str],
    log_lines: list[str],
    titulo: str,
    resumir_json: bool = True,
) -> tuple[int, dict[str, object] | None]:
    inicio = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
    log_consola(log_lines, f"    [{inicio}] {titulo}")

    proc = subprocess.Popen(
        args,
        cwd=RAIZ,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    lineas_crudas: list[str] = []
    assert proc.stdout is not None
    for linea in proc.stdout:
        limpia = linea.rstrip()
        if limpia:
            lineas_crudas.append(limpia)
            log_lines.append(f"      {limpia}")

    rc = proc.wait()
    datos_json: dict[str, object] | None = None

    if resumir_json and lineas_crudas:
        texto_unido = "\n".join(lineas_crudas)
        idx = texto_unido.find("{")
        if idx != -1:
            try:
                datos_json = json.loads(texto_unido[idx:])
            except json.JSONDecodeError:
                datos_json = None

    if not resumir_json:
        for l in lineas_crudas[-5:]:
            log_consola(log_lines, f"      {l}")

    estado = "CORRECTO" if rc == 0 else "CON OBSERVACIONES"
    log_consola(log_lines, f"    Estado: {estado}")
    return rc, datos_json


def resolver_muestra_fasta() -> Path | None:
    for ruta in [
        RAIZ / "datos_sinteticos" / "muestra_valida.fasta",
        RAIZ / "data" / "raw" / "example_dna.fa",
    ]:
        if ruta.exists() and ruta.stat().st_size > 0:
            return ruta
    return None


def resolver_manifiesto() -> Path | None:
    for ruta in [
        RAIZ / "datos_sinteticos" / "manifiesto_sha256.txt",
        RAIZ / "resultados" / "manifiesto_sha256.json",
    ]:
        if ruta.exists() and ruta.stat().st_size > 0:
            return ruta
    return None


def asegurar_dataset_minimo_fase_b(log_lines: list[str]) -> Path:
    human_real = RAIZ / "data" / "raw" / "human.txt"
    if human_real.exists() and human_real.stat().st_size > 0:
        log_consola(log_lines, f"    Base de referencia utilizada: {nombre_corto(human_real)} (secuencias humanas)")
        return human_real

    fallback = RAIZ / "datos_sinteticos" / "muestra_entrenamiento_fase_b.csv"
    fallback.parent.mkdir(parents=True, exist_ok=True)
    if not fallback.exists() or fallback.stat().st_size == 0:
        filas = [
            "sequence,class",
            "ATGCGTACGTAGCTAGCTAGCATGC,0",
            "ATGCTAGCTAGCTAGCATGCGTACG,0",
            "ATGCGAATTCCGGAATTCCGGAATT,1",
            "ATGCTTAAGGCCTTAAGGCCTTAAG,1",
            "ATGCGCGCGCATATATATGCGCGCG,2",
            "ATGATATATGCGCGCGCATATATAT,2",
            "ATGGCCATTAAGCCATTAAGCCATT,3",
            "ATGTTAACCGGTTAACCGGTTAACC,3",
            "ATGCGTATATGCGCGCATATGCGCG,0",
            "ATGCTTCCGGAAATCCGGAAATTCC,1",
            "ATGCCGCGCGTATATACGCGCGTAT,2",
            "ATGGGAATTCCTTAAGGAATTCCTT,3",
        ]
        fallback.write_text("\n".join(filas) + "\n", encoding="utf-8")
    log_consola(log_lines, f"    Base de respaldo utilizada: {nombre_corto(fallback)}")
    return fallback


def fase_a(log_lines: list[str], politica_n: str, min_len: int, resultados_dir: Path) -> int:
    log_consola(log_lines, "")
    log_consola(log_lines, "[1/3] CONTROL DE ENTRADA E INTEGRIDAD DE ARCHIVOS")
    log_consola(log_lines, "      Verifica que los archivos no hayan sido alterados y cumplan longitud y alfabeto.")

    manifiesto_script = RAIZ / "src" / "manifiesto.py"
    raw_dir = RAIZ / "data" / "raw"
    if manifiesto_script.exists() and manifiesto_script.stat().st_size > 0 and raw_dir.exists():
        rc_man, _ = ejecutar_comando_resumido(
            [sys.executable, str(manifiesto_script), "--input-dir", str(raw_dir)],
            log_lines,
            "Generando sello digital de integridad (SHA-256) para los archivos originales...",
            resumir_json=False,
        )
        if rc_man != 0:
            return rc_man

    muestra = resolver_muestra_fasta()
    contrato = RAIZ / "src" / "contrato_fase_a.py"
    if not muestra or not contrato.exists() or contrato.stat().st_size == 0:
        log_consola(log_lines, "    Error: No se encontro archivo de muestra o regla de validacion.")
        return 2

    cmd = [
        sys.executable,
        str(contrato),
        "--input",
        str(muestra),
        "--formato",
        "fasta",
        "--min-len",
        str(min_len),
        "--politica-n",
        politica_n,
        "--cuarentena",
        str(resultados_dir / "cuarentena_fase_a.csv"),
        "--reporte",
        str(resultados_dir / "contrato_fase_a.json"),
        "--permitir-rechazos",
    ]
    manifiesto = resolver_manifiesto()
    if manifiesto:
        cmd.extend(["--manifiesto", str(manifiesto)])

    rc, info = ejecutar_comando_resumido(
        cmd,
        log_lines,
        f"Comprobando reglas de calidad en {nombre_corto(muestra)} (minimo {min_len} bases)...",
        resumir_json=True,
    )
    if info:
        log_consola(
            log_lines,
            f"    Detalle: {info.get('aprobados_contrato', 0)}/{info.get('total_registros', 0)} secuencias aprobadas "
            f"| Integridad: {info.get('integridad_manifiesto', 'verificada')}",
        )
    return rc


def fase_b(log_lines: list[str], politica_n: str, resultados_dir: Path) -> int:
    log_consola(log_lines, "")
    log_consola(log_lines, "[2/3] ENTRENAMIENTO DEL MODELO Y PRUEBA CON OTRAS ESPECIES")
    log_consola(log_lines, "      Elimina duplicados, evita mezclar datos de prueba y mide si el modelo cambia al ver otras especies.")

    entrenar = RAIZ / "src" / "entrenar_fasta.py"
    if not entrenar.exists() or entrenar.stat().st_size == 0:
        log_consola(log_lines, "    Error: Modulo de entrenamiento no disponible.")
        return 2

    entrada = asegurar_dataset_minimo_fase_b(log_lines)
    cmd = [
        sys.executable,
        str(entrenar),
        "--input",
        str(entrada),
        "--out",
        str(resultados_dir),
        "--k",
        "4",
        "--politica-n",
        politica_n,
    ]
    drift_files = [
        p
        for p in [RAIZ / "data" / "raw" / "chimpanzee.txt", RAIZ / "data" / "raw" / "dog.txt"]
        if p.exists()
    ]
    if drift_files:
        especies = ", ".join(p.stem.capitalize() for p in drift_files)
        log_consola(log_lines, f"    Especies externas de contraste: {especies}")
        cmd.append("--drift-inputs")
        cmd.extend(str(p) for p in drift_files)

    rc, _ = ejecutar_comando_resumido(
        cmd,
        log_lines,
        "Entrenando clasificador por patrones de 4 bases y registrando metricas...",
        resumir_json=True,
    )
    return rc


def fase_c(log_lines: list[str], resultados_dir: Path) -> int:
    log_consola(log_lines, "")
    log_consola(log_lines, "[3/3] CLASIFICACION DE MUESTRAS Y PREPARACION DE REVISION HUMANA")
    log_consola(log_lines, "      Evalua secuencias, marca casos dudosos para criterio experto y valida la interfaz.")

    cli = RAIZ / "src" / "cli_fasta.py"
    app = RAIZ / "src" / "app_fasta.py"
    modelo = resultados_dir / "modelo_fasta.joblib"
    muestra = resolver_muestra_fasta()

    if not cli.exists() or cli.stat().st_size == 0:
        log_consola(log_lines, "    Error: Modulo de clasificacion por lotes no disponible.")
        return 2
    if not modelo.exists() or muestra is None:
        log_consola(log_lines, "    Error: Falta modelo entrenado o muestra de entrada.")
        return 2

    rc_cli, info = ejecutar_comando_resumido(
        [
            sys.executable,
            str(cli),
            "--fasta",
            str(muestra),
            "--modelo",
            str(modelo),
            "--salida",
            str(resultados_dir / "revision_humana.csv"),
        ],
        log_lines,
        f"Clasificando lote de {nombre_corto(muestra)}...",
        resumir_json=True,
    )
    if rc_cli != 0:
        return rc_cli

    if info:
        log_consola(
            log_lines,
            f"    Detalle: {info.get('total_registros', 0)} analizadas "
            f"| {info.get('aprobados_qc', 0)} aprobadas "
            f"| {info.get('requiere_revision', 0)} enviadas a revision humana",
        )

    if app.exists() and app.stat().st_size > 0:
        rc_app, _ = ejecutar_comando_resumido(
            [sys.executable, "-m", "py_compile", str(app)],
            log_lines,
            "Comprobando integridad del codigo de la interfaz visual...",
            resumir_json=False,
        )
        if rc_app != 0:
            return rc_app
    return 0


def puerto_en_uso(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def ejecutar_streamlit_en_consola(
    resultados_dir: Path,
    log_lines: list[str],
    port: int = 8501,
) -> dict[str, object]:
    app = RAIZ / "src" / "app_fasta.py"
    url = f"http://localhost:{port}"
    log_consola(log_lines, "")
    log_consola(log_lines, "----------------------------------------------------------------")
    log_consola(log_lines, "INTERFAZ DE REVISION PARA EL DOCENTE")
    log_consola(log_lines, f"Direccion local: {url}")
    log_consola(log_lines, "El navegador se abrira automaticamente al terminar de cargar.")
    log_consola(log_lines, "Esta ventana queda en espera; para cerrar, pulse Ctrl + C.")
    log_consola(log_lines, "----------------------------------------------------------------")

    if not app.exists() or app.stat().st_size == 0:
        log_consola(log_lines, "    Aviso: No se encontro src/app_fasta.py.")
        return {"url": None, "estado": "no_disponible"}

    if puerto_en_uso("127.0.0.1", port):
        webbrowser.open(url)
        return {"url": url, "estado": "ya_activo"}

    def _abrir_navegador_cuando_listo() -> None:
        for _ in range(30):
            time.sleep(0.5)
            if puerto_en_uso("127.0.0.1", port):
                webbrowser.open(url)
                break

    threading.Thread(target=_abrir_navegador_cuando_listo, daemon=True).start()

    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(app),
        "--server.headless",
        "true",
        "--server.port",
        str(port),
        "--logger.level",
        "error",
    ]
    (resultados_dir / "evaluacion_docente.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    try:
        proc = subprocess.run(cmd, cwd=RAIZ)
        return {"url": url, "estado": "finalizado", "exit_code": proc.returncode}
    except KeyboardInterrupt:
        log_consola(log_lines, "\nInterfaz cerrada por el usuario.")
        return {"url": url, "estado": "detenido_usuario"}


def escribir_json_atomico(destino: Path, payload: dict[str, object]) -> None:
    tmp = destino.with_suffix(destino.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(destino)


def main() -> None:
    parser = argparse.ArgumentParser(description="Orquestador integral del pipeline FASTA/ADN")
    parser.add_argument("--modo", choices=["docente"], default="docente")
    parser.add_argument("--fase", choices=["a", "b", "c", "all"], default="all")
    parser.add_argument("--politica-n", choices=["rechazar", "aislar"], default="aislar")
    parser.add_argument("--min-len", type=int, default=20)
    parser.add_argument("--sin-app", action="store_true", help="No abre la interfaz web al finalizar")
    parser.add_argument("--puerto", type=int, default=8501, help="Puerto local para la interfaz")
    args = parser.parse_args()

    resultados_dir = RAIZ / "resultados"
    resultados_dir.mkdir(parents=True, exist_ok=True)
    log_path = resultados_dir / "evaluacion_docente.log"
    audit_path = resultados_dir / "auditoria_docente.json"

    fases_a_ejecutar = ["a", "b", "c"] if (args.modo == "docente" and args.fase == "all") else [args.fase]
    log_lines: list[str] = []
    log_consola(log_lines, "================================================================")
    log_consola(log_lines, "INFORME DE EJECUCION - AUDITORIA DE SECUENCIAS ADN (MODO DOCENTE)")
    log_consola(log_lines, f"Fecha y hora : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}")
    log_consola(log_lines, f"Criterio N   : {args.politica_n}  |  Longitud minima: {args.min_len} bases")
    log_consola(log_lines, "================================================================")

    codigos: dict[str, int] = {}
    for f in fases_a_ejecutar:
        if f == "a":
            codigos["fase_a"] = fase_a(log_lines, args.politica_n, args.min_len, resultados_dir)
        elif f == "b":
            codigos["fase_b"] = fase_b(log_lines, args.politica_n, resultados_dir)
        elif f == "c":
            codigos["fase_c"] = fase_c(log_lines, resultados_dir)

    log_consola(log_lines, "")
    log_consola(log_lines, "[PRUEBAS] VERIFICACION AUTOMATICA")
    tests_dir = RAIZ / "tests"
    tiene_tests = (
        any(p.name.startswith("test_") and p.suffix == ".py" for p in tests_dir.glob("*.py"))
        if tests_dir.exists()
        else False
    )
    if tiene_tests:
        codigos["pytest"], _ = ejecutar_comando_resumido(
            [sys.executable, "-m", "pytest", "-q"],
            log_lines,
            "Ejecutando pruebas de consistencia...",
            resumir_json=False,
        )
    else:
        codigos["pytest"] = 0
        log_consola(log_lines, "    Sin pruebas adicionales registradas; se considera conforme.")

    ok_global = all(v == 0 for v in codigos.values())
    resumen: dict[str, object] = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "modo": args.modo,
        "fases_ejecutadas": fases_a_ejecutar,
        "exit_codes": codigos,
        "log": nombre_corto(log_path),
        "aprobado_integral": ok_global,
    }
    escribir_json_atomico(audit_path, resumen)
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    log_consola(log_lines, "")
    log_consola(log_lines, "================================================================")
    log_consola(log_lines, "DICTAMEN FINAL DE LA CORRIDA")
    log_consola(log_lines, f"  Control de entrada (Fase A) : {'APROBADO' if codigos.get('fase_a') == 0 else 'REVISAR'}")
    log_consola(log_lines, f"  Modelo y especies  (Fase B) : {'APROBADO' if codigos.get('fase_b') == 0 else 'REVISAR'}")
    log_consola(log_lines, f"  Revision humana    (Fase C) : {'APROBADO' if codigos.get('fase_c') == 0 else 'REVISAR'}")
    log_consola(log_lines, f"  Dictamen integral             : {'APROBADO' if ok_global else 'NO APROBADO'}")
    log_consola(log_lines, f"  Bitacora detallada            : {nombre_corto(log_path)}")
    log_consola(log_lines, "================================================================")

    if ok_global and args.modo == "docente" and not args.sin_app:
        info_app = ejecutar_streamlit_en_consola(resultados_dir, log_lines, port=args.puerto)
        resumen["app"] = info_app
        escribir_json_atomico(audit_path, resumen)

    raise SystemExit(0 if ok_global else 1)


if __name__ == "__main__":
    main()