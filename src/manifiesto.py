from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera manifiesto SHA-256")
    parser.add_argument("--input-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--out-txt", type=Path, default=Path("datos_sinteticos/manifiesto_sha256.txt"))
    parser.add_argument("--out-json", type=Path, default=Path("resultados/manifiesto_sha256.json"))
    args = parser.parse_args()

    files = sorted(p for p in args.input_dir.rglob("*") if p.is_file())
    args.out_txt.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)

    registros = []
    lineas_txt = []

    for p in files:
        digest = sha256_file(p)
        rel = p.relative_to(args.input_dir).as_posix()
        size = p.stat().st_size
        registros.append({"archivo": rel, "bytes": size, "sha256": digest})
        lineas_txt.append(f"{digest}  {rel}")

    args.out_txt.write_text("\n".join(lineas_txt) + ("\n" if lineas_txt else ""), encoding="utf-8")

    payload = {
        "generado_utc": datetime.now(timezone.utc).isoformat(),
        "directorio_base": args.input_dir.as_posix(),
        "total_archivos": len(registros),
        "archivos": registros,
    }
    args.out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Manifiesto generado: {len(registros)} archivo(s) -> {args.out_txt}")


if __name__ == "__main__":
    main()