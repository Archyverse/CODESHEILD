"""Application workflow: validate, store temporarily, scan, persist evidence, clean up."""

import hashlib
import json
import logging
import shutil
import threading
import time
from datetime import UTC, datetime, timedelta

from . import database as db
from .config import DATA, RETENTION_HOURS, SCAN_SECONDS
from .ml_service import fuse, model
from .scanner import analyze, score
from .uploads import InputError

log = logging.getLogger(__name__)
worker_lock = threading.Lock()  # One CPU scan at a time on low-spec machines.
state_lock = threading.RLock()
ACTIVE = {"queued", "scanning", "ml_processing", "processing"}


def require(cls, ident):
    result = db.get(cls, ident)
    if result is None:
        raise InputError("NOT_FOUND", "The requested item was not found.", 404)
    return result


def create_scan(project_id, files, mode, input_type):
    require(db.Project, project_id)
    metadata = [
        {
            "relative_path": f["relative_path"],
            "language": f["language"],
            "content_hash": hashlib.sha256(f["content"].encode()).hexdigest(),
            "line_count": len(f["content"].splitlines()),
        }
        for f in files
    ]
    scan = db.create(
        db.Scan,
        {
            "status": "uploaded",
            "scan_mode": mode,
            "input_type": input_type,
            "original_filename": files[0]["relative_path"],
            "files": metadata,
            "detected_languages": sorted({f["language"] for f in files}),
            "total_files": len(files),
            "scanned_files": 0,
            "total_lines": sum(f["line_count"] for f in metadata),
            "progress": 0,
            "current_stage": "Ready to scan",
            "security_score": None,
            "ml_enabled": False,
            "ml_model_version": None,
            "ml_status": "not_requested" if mode == "rules" else "pending",
            "error_code": None,
            "error_message": None,
            "started_at": None,
            "completed_at": None,
        },
        project_id=project_id,
    )
    folder = DATA / scan["id"]
    folder.mkdir(mode=0o700)
    try:
        (folder / "source.json").write_text(json.dumps(files), encoding="utf-8")
        (folder / "source.json").chmod(0o600)
    except OSError:
        db.delete(db.Scan, scan["id"])
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return scan


def queue_scan(ident):
    with state_lock:
        scan = require(db.Scan, ident)
        if scan["status"] != "uploaded":
            raise InputError("INVALID_STATE", "Only an uploaded scan can be started.", 409)
        if not (DATA / ident / "source.json").exists():
            raise InputError("SOURCE_EXPIRED", "The temporary upload expired. Please upload it again.", 410)
        return db.update(db.Scan, ident, {"status": "queued", "current_stage": "Waiting for scanner"})


def run_scan(ident):
    with worker_lock:
        started = time.monotonic()
        try:
            scan = require(db.Scan, ident)
            db.update(
                db.Scan,
                ident,
                {"status": "scanning", "started_at": db.now(), "current_stage": "Static analysis"},
            )
            files = json.loads((DATA / ident / "source.json").read_text())
            findings, enriched = [], 0
            for index, file in enumerate(files):
                if time.monotonic() - started > SCAN_SECONDS:
                    raise InputError("SCAN_TIMEOUT", "Scan time limit reached. Try a smaller project.")
                candidates = analyze(file["content"], file["relative_path"], file["language"])
                for finding in candidates:
                    if time.monotonic() - started > SCAN_SECONDS:
                        raise InputError("SCAN_TIMEOUT", "Scan time limit reached. Try a smaller project.")
                    if len(findings) >= 2000:
                        raise InputError("FINDING_LIMIT", "Too many findings. Scan a smaller project.")
                    if scan["scan_mode"] == "hybrid":
                        db.update(
                            db.Scan,
                            ident,
                            {"current_stage": "Local model enrichment", "status": "ml_processing"},
                        )
                        result = model.predict(file["language"], finding)
                        if result:
                            finding = fuse(finding, result)
                            enriched += 1
                    findings.append(finding)
                db.update(
                    db.Scan,
                    ident,
                    {"scanned_files": index + 1, "progress": round(90 * (index + 1) / len(files))},
                )
            for finding in findings:
                db.create(db.Finding, finding, scan_id=ident)
            ml_status = (
                "not_requested"
                if scan["scan_mode"] == "rules"
                else "used"
                if enriched == len(findings) and enriched
                else "partial"
                if enriched
                else "rules_only_fallback"
            )
            db.update(
                db.Scan,
                ident,
                {
                    "status": "completed",
                    "progress": 100,
                    "current_stage": "Complete",
                    "security_score": score(findings),
                    "completed_at": db.now(),
                    "ml_enabled": bool(enriched),
                    "ml_status": ml_status,
                    "ml_model_version": model.status()["model_version"] if enriched else None,
                },
            )
        except Exception as error:
            log.exception("Scan failed: %s", ident)
            db.update(
                db.Scan,
                ident,
                {
                    "status": "failed",
                    "current_stage": "Failed",
                    "completed_at": db.now(),
                    "error_code": error.code if isinstance(error, InputError) else "SCAN_FAILED",
                    "error_message": error.message
                    if isinstance(error, InputError)
                    else "Scan failed. Please try a smaller valid source project.",
                },
            )
        finally:
            shutil.rmtree(DATA / ident, ignore_errors=True)


def remove_scan(ident):
    with state_lock:
        scan = require(db.Scan, ident)
        if scan["status"] in ACTIVE:
            raise InputError("SCAN_BUSY", "Wait for the running scan to finish before deleting it.", 409)
        db.delete(db.Scan, ident)
        shutil.rmtree(DATA / ident, ignore_errors=True)


def remove_project(ident):
    with state_lock:
        require(db.Project, ident)
        scans = db.listing(db.Scan, project_id=ident)
        if any(scan["status"] in ACTIVE for scan in scans):
            raise InputError("SCAN_BUSY", "Wait for this project's scans to finish before deleting it.", 409)
        for scan in scans:
            remove_scan(scan["id"])
        db.delete(db.Project, ident)


def cleanup():
    cutoff = datetime.now(UTC) - timedelta(hours=RETENTION_HOURS)
    for scan in db.listing(db.Scan):
        if scan["status"] in ACTIVE:
            db.update(
                db.Scan,
                scan["id"],
                {
                    "status": "failed",
                    "error_code": "INTERRUPTED",
                    "error_message": "Server restarted during scan. Upload and scan again.",
                },
            )
            shutil.rmtree(DATA / scan["id"], ignore_errors=True)
        elif datetime.fromisoformat(scan["created_at"]) < cutoff:
            shutil.rmtree(DATA / scan["id"], ignore_errors=True)


def compare(first_id, second_id):
    first, second = require(db.Scan, first_id), require(db.Scan, second_id)
    if first["project_id"] != second["project_id"]:
        raise InputError("DIFFERENT_PROJECTS", "Choose two scans from the same project.")
    if first["status"] != "completed" or second["status"] != "completed":
        raise InputError("SCAN_INCOMPLETE", "Both scans must be complete.", 409)
    old = {f["fingerprint"]: f for f in db.listing(db.Finding, scan_id=first_id)}
    new = {f["fingerprint"]: f for f in db.listing(db.Finding, scan_id=second_id)}
    reopened = {key for key in old.keys() & new.keys() if old[key]["status"] == "fixed"}
    return {
        "old_scan": first,
        "new_scan": second,
        "fixed": [old[k] for k in old.keys() - new.keys()],
        "new": [new[k] for k in new.keys() - old.keys()],
        "unchanged": [new[k] for k in old.keys() & new.keys() - reopened],
        "reopened": [new[k] for k in reopened],
        "score_change": second["security_score"] - first["security_score"],
    }


def expire_uploads():
    """Remove abandoned source uploads; retain scan metadata for useful recovery."""
    cutoff = datetime.now(UTC) - timedelta(hours=RETENTION_HOURS)
    with state_lock:
        for scan in db.listing(db.Scan):
            if scan["status"] == "uploaded" and datetime.fromisoformat(scan["created_at"]) < cutoff:
                shutil.rmtree(DATA / scan["id"], ignore_errors=True)
                db.update(
                    db.Scan,
                    scan["id"],
                    {
                        "status": "rejected",
                        "current_stage": "Upload expired",
                        "error_code": "SOURCE_EXPIRED",
                        "error_message": "The temporary source expired. Upload it again.",
                    },
                )
