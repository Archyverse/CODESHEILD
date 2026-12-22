"""Create a real demo project and two scans without executing sample code."""

from pathlib import Path

from app import database as db
from app import reports, services
from app.uploads import validate_files

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    db.initialize()
    project = db.create(
        db.Project,
        {
            "name": "Campus portal · demo",
            "description": "Educational vulnerable and corrected Flask / Express examples",
            "updated_at": db.now(),
        },
    )
    for kind in ("vulnerable", "corrected"):
        files = validate_files(
            [(p.name, p.read_bytes()) for p in sorted((ROOT / "samples" / kind).iterdir()) if p.is_file()]
        )
        scan = services.create_scan(project["id"], files, "hybrid", "demo")
        services.queue_scan(scan["id"])
        services.run_scan(scan["id"])
        completed = services.require(db.Scan, scan["id"])
        print(kind, completed["id"], completed["status"], completed["security_score"], completed["ml_status"])
        if kind == "vulnerable" and completed["status"] == "completed":
            (ROOT / "docs/sample-report.html").write_text(reports.html_report(reports.snapshot(scan["id"])))
    print(f"Project: {project['id']}")
