"""Descarga los cuatro splits ibéricos de wikimedia/wikisource en el commit del registro.

  python scripts/descargar_ds015.py

Deja los Parquet (unos 231 MB) en datos/wikisource/20231201.{es,ca,gl,eu}/.
"""
from pathlib import Path

from huggingface_hub import hf_hub_download

REVISION = "f31a033f5f3d2107b3e864e578710df104a00baa"
DESTINO = Path(__file__).resolve().parent.parent / "datos" / "wikisource"

for lengua in ["es", "ca", "gl", "eu"]:
    ruta = hf_hub_download("wikimedia/wikisource", f"20231201.{lengua}/train-00000-of-00001.parquet",
                           repo_type="dataset", revision=REVISION, local_dir=DESTINO)
    print(ruta)
