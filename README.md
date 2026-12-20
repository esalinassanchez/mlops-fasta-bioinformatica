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

> **Recomendación de entorno:** Ejecuta todo desde **PowerShell** (evita diferencias de sintaxis al activar `.venv` y resolver rutas). Puedes descomprimir el `.zip` recibido o clonar el repositorio desde `https://github.com/esalinassanchez/mlops-fasta-bioinformatica` y entrar a su carpeta raíz.

### Evaluación recomendada (dashboard interactivo · PowerShell)

1. Preparar entorno e instalar dependencias:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r .\requirements.txt
```

2. Lanzar primero la ejecución interactiva (recomendada para revisar Fases A, B y C en pantalla):

```powershell
python .\run.py --modo docente
```

- **Alternativa sin interfaz (auditoría y entrenamiento en lote):** `python .\run.py --modo docente --sin-app`
- **Salida esperada:** `resultados/evaluacion_docente.log`, `resultados/auditoria_docente.json` y estado de `pytest`.
- **Reproducibilidad offline:** los archivos base en `data/raw/` (`human.txt`, `chimpanzee.txt`, `dog.txt`, `example_dna.fa`) están habilitados en `.gitignore` para correr sin descargas externas; los paquetes pesados temporales (`archive.zip`, `.venv`, cachés) permanecen excluidos.

### Ejecución completa y por fases (revisión por pares / CLI / Web)

| Modalidad | Comando | Propósito |
| :--- | :--- | :--- |
| **Dashboard docente** | `python .\run.py --modo docente` | **Recomendado:** abre el flujo interactivo completo. |
| **Lote sin UI** | `python .\run.py --modo docente --sin-app` | Ejecuta auditoría y entrenamiento sin abrir Streamlit. |
| **Flujo único** | `python .\run.py --fase all` | Ejecuta el pipeline end-to-end (recomendado para pares). |
| **Manifiesto SHA-256** | `python .\src\manifiesto.py --input-dir data/raw` | Registra integridad de archivos de entrada. |
| **Contrato Fase A** | `python .\src\contrato_fase_a.py --input data/raw/human.txt --formato kaggle` | Valida formato, alfabeto y longitudes (*fail-fast*). |
| **Entrenamiento** | `python .\src\entrenar_fasta.py --input data/raw/human.txt --out resultados/` | Deduplica, entrena *baseline* vs. *k-mers* y guarda métricas. |
| **Inferencia CLI** | `python .\src\cli_fasta.py --fasta datos_sinteticos/muestra_valida.fasta --modelo resultados/modelo_fasta.joblib` | Evalúa un FASTA por consola con estado QC/HITL. |
| **Cliente Web** | `streamlit run .\src\app_fasta.py` | Interfaz interactiva de inferencia, probabilidades y bitácora. |
| **Pruebas automáticas** | `pytest -q` | Verifica casos válidos, inválidos y límites. |