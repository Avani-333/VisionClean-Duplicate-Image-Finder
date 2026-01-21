from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import List, Dict

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image, ImageOps, UnidentifiedImageError
import imagehash

app = FastAPI(title="VisionClean Backend", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(str(BASE_DIR / "index.html"))


@app.post("/analyze")
async def analyze(files: List[UploadFile] = File(...)):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    hashes: Dict[str, List[str]] = {}
    errors = []

    for file in files:
        try:
            content = await file.read()
            if not content:
                continue

            img = Image.open(BytesIO(content))
            img = ImageOps.exif_transpose(img).convert("RGB")

            phash = str(imagehash.phash(img))
            hashes.setdefault(phash, []).append(file.filename)

        except UnidentifiedImageError:
            errors.append({"file": file.filename, "error": "Invalid image"})
        except Exception as e:
            errors.append({"file": file.filename, "error": str(e)})

    duplicates = [
        {"hash": h, "files": f}
        for h, f in hashes.items()
        if len(f) > 1
    ]

    singles = [
        {"hash": h, "files": f}
        for h, f in hashes.items()
        if len(f) == 1
    ]

    return JSONResponse({
        "total_files": len(files),
        "duplicate_groups": duplicates,
        "unique_images": singles,
        "errors": errors
    })
