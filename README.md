# Auditoría y Triaje Multiclase de Secuencias FASTA/ADN (Sesión 11)

Pipeline reproducible en Python (CLI + cliente web en Streamlit) para validar, clasificar en familias génicas y auditar secuencias de ADN del dataset público `nageshsingh/dna-sequence-dataset`, con control de integridad `SHA-256`, deduplicación anti-fuga, cuantificación de incertidumbre y deriva a revisión humana (HITL).

> **Aviso de alcance:** este prototipo es de carácter académico/operativo de control de calidad. No emite diagnósticos clínicos ni sustituye alineamiento o curación biológica confirmatoria.

## Arquitectura del proyecto

El sistema sigue un diseño modular en **tres capas auditables** (Fases A, B y C), orientado a trazabilidad criptográfica, cuantificación de incertidumbre y supervisión humana (HITL), sin emitir diagnósticos clínicos.

| Capa / Fase | Módulos principales | Responsabilidad técnica | Entradas / Salidas clave |
| :--- | :--- | :--- | :--- |
| **Fase A · Ingesta y contrato** | `manifiesto.py`, `contrato_fase_a.py` | Calcula hashes `SHA-256` y aplica validación *fail-fast* (archivos vacíos, cabeceras, alfabeto y longitud mínima). | **In:** `data/raw/*`, `*.fa` · **Out:** `manifiesto_sha256.*` |
| **Fase B · Preparación y modelado** | `entrenar_fasta.py` | Deduplica por hash para evitar fuga, compara *baseline* vs. *k-mers* + clasificador, calcula matriz de confusión y audita *domain shift* entre especies. | **In:** registros validados · **Out:** `modelo_fasta.joblib`, `metricas.json` |
| **Fase C · Operación y auditoría** | `cli_fasta.py`, `app_fasta.py` | Expone inferencia por consola y web (Streamlit) con probabilidades, `confianza_top1`, `margen_top1_top2`, semáforo `APROBADO_QC` / `REQUIERE_REVISIÓN` y bitácora HITL. | **In:** secuencia/lote · **Out:** `revision_humana.csv` |

### Flujo de datos y dependencias

```mermaid
flowchart LR
    subgraph A[Fase A · Contrato]
        RAW[data/raw / FASTA] --> MAN[manifiesto.py]
        RAW --> CON[contrato_fase_a.py]
    end

    subgraph B[Fase B · ML y Auditoría]
        CON --> TRN[entrenar_fasta.py]
        TRN --> ART[metricas.json / modelo]
    end

    subgraph C[Fase C · Entrega]
        ART --> CLI[cli_fasta.py]
        ART --> WEB[app_fasta.py]
        CLI --> LOG[revision_humana.csv]
        WEB --> LOG
    end
```

### Estructura de carpetas

```text
Sesion11_Salinas_Sanchez_Efrain/
├── README.md
├── ficha_proyecto.md
├── requirements.txt
├── .gitignore
├── run.py
├── docs/
│   └── diccionario_datos.md
├── datos_sinteticos/
│   └── manifiesto_sha256.txt
├── src/
│   ├── manifiesto.py
│   ├── contrato_fase_a.py
│   ├── entrenar_fasta.py
│   ├── cli_fasta.py
│   └── app_fasta.py
├── tests/
│   ├── test_contrato.py
│   └── pruebas_manual.csv
├── resultados/
│   ├── manifiesto_sha256.json
│   ├── metricas.json
│   └── revision_humana.csv
├── registro_correcciones.csv
└── revision_par.md
```

---

## Ejecución

### Evaluación rápida para el docente (sin descargas externas)

Diseñada para validar el entregable en menos de 2 minutos usando únicamente las muestras incluidas en el ZIP y generando evidencia verificable:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py --modo docente
```

- **Salida esperada:** `resultados/evaluacion_docente.log`, `resultados/auditoria_docente.json` y estado de `pytest`.
- **Nota:** los archivos pesados de Kaggle (`data/raw/*.txt`, `archive.zip`) no se incluyen en el ZIP final; si se desea entrenar el pipeline completo, colócalos en `data/raw/` y usa la sección siguiente.

### Ejecución completa y por fases (revisión por pares / CLI / Web)

| Modalidad | Comando | Propósito |
| :--- | :--- | :--- |
| **Flujo único** | `python run.py --fase all` | Ejecuta el pipeline end-to-end (recomendado para pares). |
| **Manifiesto SHA-256** | `python src/manifiesto.py --input-dir data/raw` | Registra integridad de archivos de entrada. |
| **Contrato Fase A** | `python src/contrato_fase_a.py --input data/raw/human.txt --formato kaggle` | Valida formato, alfabeto y longitudes (*fail-fast*). |
| **Entrenamiento** | `python src/entrenar_fasta.py --input data/raw/human.txt --out resultados/` | Deduplica, entrena *baseline* vs. *k-mers* y guarda métricas. |
| **Inferencia CLI** | `python src/cli_fasta.py --fasta datos_sinteticos/muestra_valida.fasta --modelo resultados/modelo_fasta.joblib` | Evalúa un FASTA por consola con estado QC/HITL. |
| **Cliente Web** | `streamlit run src/app_fasta.py` | Interfaz interactiva de inferencia, probabilidades y bitácora. |
| **Pruebas automáticas** | `pytest -q` | Verifica casos válidos, inválidos y límites. |