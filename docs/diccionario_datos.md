# Diccionario de Datos — Fase A

- **Procedencia:** Kaggle (`nageshsingh/dna-sequence-dataset`: `human.txt`, `chimpanzee.txt`, `dog.txt`) y muestra `example_dna.fa`; integridad respaldada por `datos_sinteticos/manifiesto_sha256.txt` y `resultados/manifiesto_sha256.json`.
- **Campos tabulares (`*.txt`):**
  - `sequence`: cadena de nucleótidos (unidades: bases / pb, sin unidad física adicional).
  - `class`: identificador entero de familia génica (`0`–`6` según el dataset).
- **Campos FASTA (`*.fa`):** cabecera `>` seguida de líneas de secuencia.
- **Reglas de calidad:** rechazar archivos vacíos o corruptos; normalizar a mayúsculas; aplicar corte estricto `ACGT` en modo estricto o registrar explícitamente `N` en modo límite.