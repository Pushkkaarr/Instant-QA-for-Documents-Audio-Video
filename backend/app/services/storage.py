from __future__ import annotations

import shutil
from pathlib import Path

from fastapi import UploadFile


def build_storage_path(storage_dir: Path, document_id: str, filename: str) -> Path:
    safe_name = Path(filename).name.replace(" ", "_")
    return storage_dir / f"{document_id}_{safe_name}"


async def save_upload_file(upload: UploadFile, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as output_file:
        shutil.copyfileobj(upload.file, output_file)
    await upload.close()
    return destination
