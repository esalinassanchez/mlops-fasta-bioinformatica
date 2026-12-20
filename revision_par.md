# Revisión de Par — Pipeline Auditable de Clasificación y QC para Secuencias FASTA

- **Fecha:** 2026-12-19
- **Módulo:** Doctorado en Informática Aplicada (UMSA) — Módulo VII: Bioinformática
- **Autor:** Efraín Zenón Salinas Sánchez
- **Revisor par:** Katia Luz Mansilla Arce
- **Modalidad de cierre:** Consolidación asistida de observaciones técnicas por restricción de agenda del revisor; respaldado por la estructura de fases (0, A, B y C) y corrida reproducible local.

---

## 1. Preguntas guía del revisor (síntesis)

| Pregunta guía | Estado | Evidencia / Nota |
| :--- | :---: | :--- |
| ¿La entrada y la salida están definidas con unidades y fuentes? | Cumple | `data/raw/` (`human.txt`, `chimpanzee.txt`, `dog.txt`, `example_dna.fa`), mín. 20 pb, salidas en `resultados/` |
| ¿Los cálculos son verificables mediante un caso pequeño conocido? | Cumple | `example_dna.fa` y respaldo para hashes SHA-256 y reglas QC |
| ¿Se documentó el sistema de coordenadas, si aplica? | N/A (documentado) | Secuencias FASTA lineales sin referencia espacial/geográfica |
| ¿Hay datos faltantes, duplicados o valores imposibles sin manejar? | Cumple | Deduplicación SHA-256 + `src/contrato_fase_a.py` (`ACGT`, `aislar` N) |
| ¿Se distinguieron resultados descriptivos de conclusiones clínicas? | Cumple | Métricas y *domain shift* como soporte descriptivo/HITL |
| ¿Se mantiene la independencia del conjunto de prueba, cuando hay ML? | Cumple | Deduplicación previa al *split* estratificado + evaluación externa |
| ¿El proyecto se ejecuta con los pasos del README? | Cumple | `run.py --modo docente --sin-app` y `run.py --modo docente` |
| ¿Se comparte únicamente material permitido y se excluyen datos sensibles? | Cumple | Sin datos personales/clínicos; `.gitignore` filtra entornos y temporales |

---

## 2. Observaciones y respuestas (OBS-01 a OBS-05)

### OBS-01 · Reproducibilidad offline y archivos en `data/raw/`
- **Archivo / alcance:** `.gitignore`, `data/raw/`
- **Observación:** Confirmar que los insumos base (`human.txt`, `chimpanzee.txt`, `dog.txt` y `example_dna.fa`) queden habilitados para ejecución sin descargar de Kaggle, excluyendo entornos, cachés y artefactos regenerables.
- **Respuesta del autor:** Se ajustó `.gitignore` para versionar los archivos necesarios en `data/raw/` y mantener fuera `.venv`, cachés y salidas temporales.
- **Estado:** RESUELTO

### OBS-02 · Robustez del split estratificado y trazabilidad de duplicados
- **Archivo / alcance:** `src/entrenar_fasta.py`, `src/features_adn.py`
- **Observación:** Verificar que la deduplicación por hash SHA-256 y la partición estratificada no fallen ante muestras pequeñas ni filtren secuencias entre entrenamiento, prueba y evaluación de *domain shift*.
- **Respuesta del autor:** Se mantienen la deduplicación previa al *split*, los controles defensivos en `src/entrenar_fasta.py` y la separación con las muestras externas (`chimpanzee.txt` y `dog.txt`, n = 500 por especie).
- **Estado:** RESUELTO

### OBS-03 · Alcance descriptivo y derivación HITL en Fase C
- **Archivo / alcance:** `src/ui/vista_fase_c.py`, `resultados/revision_humana.csv`
- **Observación:** Asegurar que las métricas (`accuracy`, `F1-macro` y confianza por *domain shift*) no se presenten como diagnóstico clínico y que la cola HITL registre los casos derivados.
- **Respuesta del autor:** Las salidas se reportan como soporte descriptivo y control de calidad; las reglas QC (longitud `< 20 pb`, alfabeto fuera de `ACGT`, bases `N`, confianza `< 0.70` o margen `< 0.15`) derivan a `revision_humana` para guardar `decision_experto`.
- **Estado:** RESUELTO

### OBS-04 · Aplicabilidad de sistema de coordenadas en secuencias genómicas
- **Archivo / alcance:** `docs/diccionario_datos.md`
- **Observación:** Documentar si aplica sistema de coordenadas para el dominio de datos del proyecto.
- **Respuesta del autor:** No aplica sistema de coordenadas geográficas ni espaciales porque el pipeline procesa secuencias lineales FASTA/ADN; se deja asentada la no aplicabilidad en el cierre de revisión.
- **Estado:** RESUELTO (N/A)

### OBS-05 · Ejecución del proyecto según los pasos del `README.md`
- **Archivo / alcance:** `README.md`, `run.py`
- **Observación:** Confirmar que los comandos documentados coincidan con el `.gitignore` vigente y la corrida limpia sin descarga manual.
- **Respuesta del autor:** Se verificaron `python .\run.py --modo docente --sin-app` (generación y auditoría) y `python .\run.py --modo docente` (interfaz) sobre el clon limpio con `data/raw/`.
- **Estado:** RESUELTO

---

## 3. Dictamen de revisión

- **Resultado:** **APROBADO CON OBSERVACIONES CERRADAS**
- **Observaciones abiertas:** Ninguna (0).
- **Firma / conformidad del revisor:** `Katia Luz Mansilla Arce` — `2026-12-19`