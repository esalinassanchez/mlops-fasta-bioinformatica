# Ficha del Proyecto — Auditoría y Triaje Multiclase de Secuencias FASTA/ADN

- **Programa:** Doctorado en Informática Aplicada — Módulo VII: Bioinformática
- **Instancia:** Sesión 11 · Laboratorio de Proyecto Integrador
- **Autor:** Efraín Salinas Sánchez
- **Itinerario principal:** Ruta B — IA y estadística (con controles de integridad, incertidumbre y supervisión humana inspirados en el Tema 9)
- **Estado de fase:** Fase A (Delimitación, contrato y supuestos comprobables)

---

## 1. Contexto y pertinencia bioinformática
En flujos bioinformáticos contemporáneos, el volumen de secuencias crece más rápido que la capacidad de inspección manual o de cómputo. Antes de ejecutar comparaciones pesadas (como alineamientos exhaustivos o búsquedas de homología) o entregar reportes a etapas posteriores, los equipos necesitan verificar la integridad de los archivos, detectar cambios de dominio (por ejemplo, desplazamientos entre especies o lotes) y sostener trazabilidad criptográfica.

La clasificación multiclase de familias génicas acoplada a control de calidad no busca reemplazar la curación biológica ni el análisis funcional profundo; su valor operativo está en actuar como **pre-filtro de triaje y gobernanza**:
- **Priorización de cómputo:** aislar o marcar secuencias atípicas antes de etapas costosas.
- **Detección de *drift*:** observar si al cambiar de dominio (p. ej., entrenar en `human.txt` y auditar `chimpanzee.txt` o `dog.txt`) caen la confianza o el margen `top1 - top2` y sube la derivación a revisión humana.
- **Auditabilidad:** dejar constancia verificable de qué entró, qué se rechazó por contrato, qué modelo respondió y qué correcciones se aplicaron.

## 2. Problema y objetivo
- **Problema:** Un clasificador de secuencias sin contrato *fail-fast*, sin deduplicación previa al particionamiento y sin cuantificación explícita de incertidumbre puede devolver etiquetas sobre entradas vacías, corruptas, ambiguas o fuera de dominio, ocultando fuga de información o errores operativos.
- **Objetivo general:** Construir y auditar un pipeline reproducible (CLI + cliente web) para validar, clasificar en 7 familias génicas y someter a control de calidad con derivación HITL (Human in the loop) secuencias del dataset público `nageshsingh/dna-sequence-dataset`, documentando supuestos, pruebas, límites y correcciones entre pares.
- **Requisitos funcionales verificables (RF):**
  - **RF-01 (Contrato Fase A):** Rechazar o aislar con error explícito archivos vacíos, cabeceras inválidas o caracteres fuera del alfabeto configurado (`ACGT` en modo estricto; `N` solo bajo regla explícita, pendiente de fijar en el primer corte de `contrato_fase_a.py`).
  - **RF-02 (Anti-fuga y evaluación):** Deduplicar por hash SHA-256 antes de separar conjuntos, reportar matriz de confusión y comparar el clasificador por *k-mers* contra un *baseline* simple.
  - **RF-03 (Triage QC/HITL y trazabilidad):** Emitir probabilidades por clase, `confianza_top1`, `margen_top1_top2`, estado (`APROBADO_QC` / `REQUIERE_REVISIÓN`) y registro auditable en CLI y web.

## 3. Usuarios, procedencia y diccionario de datos
- **Usuarios previstos:** Analista bioinformático, ingeniero de datos/MLOps y revisor par académico (sin rol clínico ni facultad diagnóstica).
- **Origen y licencia:** Dataset público de Kaggle `nageshsingh/dna-sequence-dataset` (`human.txt`, `chimpanzee.txt`, `dog.txt`) y muestra estructural `example_dna.fa`. El archivo comprimido original (`archive.zip`) se retira de `data/raw/` para evitar duplicidad y fugas en el ZIP final; la integridad de los archivos activos queda respaldada por `datos_sinteticos/manifiesto_sha256.txt` y `resultados/manifiesto_sha256.json` regenerados tras la limpieza.
- **Condición ética:** Exclusivamente datos públicos de muestra; cero datos genómicos identificables de pacientes, credenciales ni rutas privadas en el paquete de entrega.
- **Esquema y unidades:**
  - Archivos tabulares (`*.txt`): `sequence` (cadena de nucleótidos; unidad: pares de bases / pb), `class` (entero de familia génica `0`–`6`).
  - FASTA (`*.fa`): cabecera `>` seguida de líneas de secuencia.
  - Métricas de decisión: probabilidades en `[0, 1]`, `confianza_top1 = max(P)`, `margen_top1_top2 = P_1 - P_2`.

## 4. Arquitectura, entradas y salidas
- **Entradas:** Lote tabular (`sequence`, `class`) o FASTA (`>cabecera` + secuencia), con verificación de integridad vía SHA-256.
- **Flujo por fases:**
  1. **Fase A (`contrato_fase_a.py` + manifiestos):** Validación *fail-fast*, conteo de rechazos y hashes.
  2. **Fase B (`entrenar_fasta.py`):** Deduplicación, *baseline* vs. *k-mers*, matriz de confusión y auditoría de *drift* entre especies.
  3. **Fase C (CLI + Streamlit):** Inferencia individual/por lote, semáforo QC/HITL y bitácora de revisión humana.
- **Salidas:** `resultados/metricas.json`, `resultados/revision_humana.csv`, `resultados/evaluacion_docente.log`, `resultados/auditoria_docente.json`, `tests/pruebas_manual.csv`, `registro_correcciones.csv` y `revision_par.md`.

## 5. Supuestos comprobables y evidencia
1. **S-01 (Integridad alfabética):** Las secuencias admitidas en entrenamiento cumplen `ACGT` (normalizando a mayúsculas) y longitud mínima; cualquier carácter fuera de contrato se rechaza o aísla sin silenciamiento (el tratamiento de `N` queda sujeto a la regla fijada en `contrato_fase_a.py`).
2. **S-02 (No fuga por duplicados exactos):** Deduplicando por SHA-256, la intersección de secuencias exactas entre particiones de entrenamiento y prueba es nula.
3. **S-03 (Sensibilidad a *domain shift*):** Evaluar un modelo entrenado en `human.txt` sobre `chimpanzee.txt` o `dog.txt` evidencia cambio de dominio (reflejado en métricas y/o mayor tasa de `REQUIERE_REVISIÓN`).

## 6. Pruebas de aceptación (válida, inválida y límite)
- **Válida:** Registro `ACGT` de longitud suficiente -> aprueba Fase A, entrega probabilidades y estado QC.
- **Inválida:** Archivo vacío, sin cabecera `>` o con caracteres inválidos (p. ej. `X` o dígitos) -> corte *fail-fast* con mensaje explícito y registro en evidencia.
- **Límite:** Secuencia corta, presencia de `N` o margen `top1 - top2` bajo -> rechazo documentado o etiquetado `REQUIERE_REVISIÓN`.

## 7. Limitaciones, qué NO puede concluirse y exclusiones
- **No concluyente:** No emite diagnósticos clínicos, no sustituye alineamiento confirmatorio (p. ej., BLAST) ni equivale a validación multi-paciente, ya que el dataset bruto no contiene identificadores de individuo independientes.
- **Riesgos de uso inapropiado:** Automatizar decisiones médicas o descartar secuencias raras/biológicamente válidas por umbrales mal calibrados.
- **Fuera de alcance:** Entrenamiento de modelos fundacionales/GPU, bases con PHI, control de accesos/roles multiusuario de producción y despliegue clínico.

## 8. Reproducibilidad, correcciones y revisión entre pares
- **Reproducibilidad:** Entradas oficiales documentadas en `README.md` (`python run.py --modo docente` para evaluación sin descargas externas y `python run.py --fase all` para flujo completo), con semillas fijas, `requirements.txt`, `.gitignore` (excluyendo `archive.zip`, `.venv/` y volcados pesados del ZIP final) y verificación de hashes.
- **Ciclo de auditoría:** Todo hallazgo de autoprueba o revisión par (Crítico/Alto/Medio/Bajo) se conserva en `registro_correcciones.csv` con evidencia antes/después y re-prueba, sin borrar fallos del informe.