from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .storage import Storage
from .tools import TOOLS, ToolError

logger = logging.getLogger("pdf-studio")


def create_app(storage_root: Path | None = None) -> FastAPI:
    storage = Storage(storage_root or config.DATA_DIR)
    app = FastAPI(title="pdf-studio")

    @app.post("/api/upload")
    async def upload(file: UploadFile = File(...)):
        data = await file.read()
        if not data:
            raise HTTPException(400, "Empty file")
        rec = storage.save_upload(file.filename or "unnamed", data)
        return {"file": {"id": rec.id, "name": rec.name, "size": rec.size}}

    @app.post("/api/process/{tool_id}")
    async def process(tool_id: str, body: dict):
        storage.sweep(config.CLEANUP_AGE_SECONDS)
        spec = TOOLS.get(tool_id)
        if spec is None:
            raise HTTPException(404, f"Unknown tool: {tool_id}")
        file_ids = body.get("file_ids", [])
        if not file_ids:
            raise HTTPException(422, "No files provided")
        records = [storage.get_upload(fid) for fid in file_ids]
        if any(rec is None for rec in records):
            raise HTTPException(404, "One or more files not found")
        try:
            out_paths = spec.handler(
                [rec.path for rec in records],
                body.get("options", {}),
                storage.outputs_dir,
            )
        except ToolError as exc:
            raise HTTPException(exc.status, str(exc))
        except Exception:
            logger.exception("Processing failed for tool %s", tool_id)
            raise HTTPException(500, "Processing failed")
        results = []
        for p in out_paths:
            rec = storage.register_output(p, p.name)
            results.append({"file_id": rec.id, "name": rec.name, "size": rec.size})
        return {"files": results}

    @app.get("/api/download/{file_id}")
    async def download(file_id: str):
        storage.sweep(config.CLEANUP_AGE_SECONDS)
        rec = storage.get_output(file_id)
        if rec is None:
            raise HTTPException(404, "File not found or expired")
        return FileResponse(rec.path, filename=rec.name)

    storage.sweep(config.CLEANUP_AGE_SECONDS)
    app.mount("/", StaticFiles(directory=str(config.STATIC_DIR), html=True), name="static")
    return app


app = create_app()
