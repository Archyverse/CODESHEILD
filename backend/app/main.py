"""HTTP boundary. Services own scanning; the database module owns persistence."""

import asyncio
import logging
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import BackgroundTasks, FastAPI, File, Form, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException

from . import database as db
from . import reports, research, services
from .config import ALLOWED_HOSTS, EXTENSIONS, MAX_UPLOAD
from .ml_service import model
from .scanner import capabilities
from .uploads import InputError, validate_files

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_):
    db.initialize()
    services.cleanup()

    async def expire_uploads():
        while True:
            await asyncio.sleep(60)
            await asyncio.to_thread(services.expire_uploads)

    cleanup_task = asyncio.create_task(expire_uploads())
    try:
        yield
    finally:
        cleanup_task.cancel()
        with suppress(asyncio.CancelledError):
            await cleanup_task


app = FastAPI(title="CodeShield", version="0.1.0", lifespan=lifespan)
API = "/api/v1"


@app.middleware("http")
async def request_context(request: Request, call_next):
    request.state.request_id = str(uuid4())
    if request.url.hostname not in ALLOWED_HOSTS:
        return error_response(request, "HOST_REJECTED", "Use an allowed local server address.", 400)
    # Local single-user service: reject cross-origin writes (including browser form CSRF).
    origin = request.headers.get("origin")
    if (
        request.method not in {"GET", "HEAD", "OPTIONS"}
        and origin
        and origin != f"{request.url.scheme}://{request.headers.get('host')}"
    ):
        return JSONResponse(
            {
                "error": {
                    "code": "ORIGIN_REJECTED",
                    "message": "Use the application's own origin.",
                    "details": {},
                    "request_id": request.state.request_id,
                }
            },
            status_code=403,
        )
    length = request.headers.get("content-length", "0")
    if not length.isdigit() or int(length) > MAX_UPLOAD + 1024 * 1024:
        return JSONResponse(
            {
                "error": {
                    "code": "UPLOAD_LIMIT",
                    "message": "Request is too large.",
                    "details": {},
                    "request_id": request.state.request_id,
                }
            },
            status_code=413,
        )
    # Bound actual bytes too: Content-Length can be absent for chunked requests.
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > MAX_UPLOAD + 1024 * 1024:
            return error_response(request, "UPLOAD_LIMIT", "Request is too large.", 413)
    # Starlette's cached request forwards this bounded body to the route parser.
    request._body = bytes(body)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


def error_response(request, code, message, status):
    return JSONResponse(
        {
            "error": {
                "code": code,
                "message": message,
                "details": {},
                "request_id": getattr(request.state, "request_id", "unknown"),
            }
        },
        status_code=status,
    )


@app.exception_handler(InputError)
async def input_error(request, error):
    return error_response(request, error.code, error.message, error.status)


@app.exception_handler(RequestValidationError)
async def validation_error(request, _):
    return error_response(request, "VALIDATION_ERROR", "Check the submitted fields and try again.", 422)


@app.exception_handler(HTTPException)
async def http_error(request, error):
    return error_response(
        request, "HTTP_ERROR", "The requested resource or method is unavailable.", error.status_code
    )


@app.exception_handler(Exception)
async def unexpected(request, error):
    log.exception("Request %s failed", getattr(request.state, "request_id", "unknown"), exc_info=error)
    return error_response(
        request, "INTERNAL_ERROR", "The request could not be completed. Please try again.", 500
    )


class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class PasteInput(BaseModel):
    code: str = Field(min_length=1, max_length=512 * 1024)
    language: Literal["auto", "python", "javascript", "typescript", "html", "sql", "json"] = "python"
    filename: str = Field(default="snippet.py", max_length=200)
    scan_mode: Literal["rules", "hybrid"] = "rules"


class StatusInput(BaseModel):
    status: Literal["open", "fixed", "false_positive", "accepted_risk"]


class NoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


@app.get(API + "/health")
def health():
    return {"status": "ok", "version": "0.1.0"}


@app.get(API + "/scanner/capabilities")
def scanner_capabilities():
    return capabilities()


@app.get(API + "/projects")
def projects():
    return db.listing(db.Project)


@app.post(API + "/projects", status_code=201)
def create_project(body: ProjectInput):
    if not body.name.strip():
        raise InputError("VALIDATION_ERROR", "Project name cannot be blank.", 422)
    return db.create(db.Project, {**body.model_dump(), "name": body.name.strip(), "updated_at": db.now()})


@app.get(API + "/projects/{project_id}")
def project(project_id: str):
    return services.require(db.Project, project_id)


@app.patch(API + "/projects/{project_id}")
def edit_project(project_id: str, body: ProjectInput):
    services.require(db.Project, project_id)
    return db.update(db.Project, project_id, body.model_dump())


@app.delete(API + "/projects/{project_id}", status_code=204)
def delete_project(project_id: str):
    services.remove_project(project_id)


@app.post(API + "/projects/{project_id}/scans/paste", status_code=201)
def paste(project_id: str, body: PasteInput):
    filename = body.filename
    if body.language != "auto":
        suffix = next(ext for ext, lang in EXTENSIONS.items() if lang == body.language)
        filename = str(Path(filename).with_suffix(suffix))
    files = validate_files([(filename, body.code.encode())])
    return services.create_scan(project_id, files, body.scan_mode, "paste")


@app.post(API + "/projects/{project_id}/scans/upload", status_code=201)
async def upload(
    project_id: str,
    files: Annotated[list[UploadFile], File()],
    scan_mode: Literal["rules", "hybrid"] = Form("rules"),
):
    blobs, size = [], 0
    if len(files) > 200:
        raise InputError("FILE_LIMIT", "Too many uploaded files.", 413)
    for file in files:
        blob = await file.read(MAX_UPLOAD + 1)
        size += len(blob)
        await file.close()
        if size > MAX_UPLOAD:
            raise InputError("UPLOAD_LIMIT", "Upload exceeds the size limit.", 413)
        blobs.append((file.filename or "", blob))
    return services.create_scan(project_id, validate_files(blobs), scan_mode, "upload")


@app.get(API + "/projects/{project_id}/scans")
def scans(project_id: str):
    services.require(db.Project, project_id)
    return db.listing(db.Scan, project_id=project_id)


@app.get(API + "/scans/{scan_id}")
@app.get(API + "/scans/{scan_id}/progress")
def scan(scan_id: str):
    return services.require(db.Scan, scan_id)


@app.post(API + "/scans/{scan_id}/start", status_code=202)
def start(scan_id: str, tasks: BackgroundTasks):
    result = services.queue_scan(scan_id)
    tasks.add_task(services.run_scan, scan_id)
    return result


@app.delete(API + "/scans/{scan_id}", status_code=204)
def delete_scan(scan_id: str):
    services.remove_scan(scan_id)


@app.get(API + "/scans/{scan_id}/compare/{other_scan_id}")
def compare(scan_id: str, other_scan_id: str):
    return services.compare(scan_id, other_scan_id)


@app.get(API + "/scans/{scan_id}/findings")
def findings(
    scan_id: str,
    severity: str | None = None,
    status: str | None = None,
    search: str = "",
    min_confidence: float = Query(0, ge=0, le=1),
    model_disagreement: bool | None = None,
    sort: Literal["severity", "confidence", "file"] = "severity",
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
):
    services.require(db.Scan, scan_id)
    items = db.listing(db.Finding, scan_id=scan_id)
    items = [
        f
        for f in items
        if (not severity or f["severity"] == severity)
        and (not status or f["status"] == status)
        and f["final_confidence"] >= min_confidence
        and (model_disagreement is None or f["model_disagreement"] == model_disagreement)
        and search.casefold() in (f["title"] + f["file_path"] + f["cwe_id"]).casefold()
    ]
    keys = {
        "severity": lambda f: (
            {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}[f["severity"]],
            f["file_path"],
            f["start_line"],
        ),
        "confidence": lambda f: -f["final_confidence"],
        "file": lambda f: (f["file_path"], f["start_line"]),
    }
    items.sort(key=keys[sort])
    return {
        "items": items[(page - 1) * page_size : page * page_size],
        "total": len(items),
        "page": page,
        "page_size": page_size,
    }


@app.get(API + "/findings/{finding_id}")
def finding(finding_id: str):
    return services.require(db.Finding, finding_id)


@app.patch(API + "/findings/{finding_id}/status")
def update_finding(finding_id: str, body: StatusInput):
    services.require(db.Finding, finding_id)
    return db.update(db.Finding, finding_id, body.model_dump())


@app.post(API + "/findings/{finding_id}/notes", status_code=201)
def add_note(finding_id: str, body: NoteInput):
    services.require(db.Finding, finding_id)
    return db.create(db.Note, body.model_dump(), finding_id=finding_id)


@app.get(API + "/findings/{finding_id}/notes")
def notes(finding_id: str):
    services.require(db.Finding, finding_id)
    return db.listing(db.Note, finding_id=finding_id)


@app.get(API + "/model/experiments", response_model=research.ExperimentList)
def experiment_reports():
    return research.experiments()


@app.get(API + "/model/status")
@app.get(API + "/model/metadata")
def model_status():
    return model.warmup()


@app.get(API + "/model/metrics")
def model_metrics():
    return {"metrics": model.warmup()["metrics"]}


@app.post(API + "/model/warmup")
def warmup():
    return model.warmup()


@app.get(API + "/scans/{scan_id}/reports/{format}")
def report(scan_id: str, format: Literal["json", "html", "pdf"]):
    data = reports.snapshot(scan_id)
    headers = {"Content-Disposition": f'attachment; filename="codeshield-{scan_id}.{format}"'}
    if format == "json":
        return JSONResponse(data, headers=headers)
    if format == "html":
        return Response(reports.html_report(data), media_type="text/html", headers=headers)
    return Response(reports.pdf_report(data), media_type="application/pdf", headers=headers)


# A production build needs only one process: FastAPI serves the compiled React app.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}")
    def frontend(path: str):
        if path.startswith("api/"):
            raise InputError("NOT_FOUND", "API endpoint not found.", 404)
        return FileResponse(DIST / "index.html")
