from app.config import DATA

from .test_uploads import zip_bytes


def project(client):
    response = client.post("/api/v1/projects", json={"name": "College demo", "description": "Test"})
    assert response.status_code == 201
    return response.json()["id"]


def scan(client, project_id, code="eval(input())", mode="rules"):
    response = client.post(
        f"/api/v1/projects/{project_id}/scans/paste", json={"code": code, "scan_mode": mode}
    )
    assert response.status_code == 201
    ident = response.json()["id"]
    assert response.json()["status"] == "uploaded"
    assert client.post(f"/api/v1/scans/{ident}/start").status_code == 202
    result = client.get(f"/api/v1/scans/{ident}").json()
    assert result["status"] == "completed", result
    assert not (DATA / ident).exists()
    return ident


def test_project_crud(client):
    ident = project(client)
    assert client.get("/api/v1/projects").json()[0]["id"] == ident
    assert client.patch(f"/api/v1/projects/{ident}", json={"name": "New"}).json()["name"] == "New"
    assert client.delete(f"/api/v1/projects/{ident}").status_code == 204
    assert client.get(f"/api/v1/projects/{ident}").status_code == 404


def test_end_to_end_reports_notes_filter_compare(client):
    pid = project(client)
    old = scan(client, pid, "eval(input())\n# <script>alert(1)</script>", "hybrid")
    assert client.get(f"/api/v1/scans/{old}").json()["ml_status"] == "used"
    items = client.get(f"/api/v1/scans/{old}/findings").json()
    assert items["total"] == 1
    finding = items["items"][0]
    assert finding["ml_label"] in {"SAFE", "VULNERABLE"}
    assert finding["final_confidence"] == finding["rule_confidence"]
    fid = finding["id"]
    assert finding["start_line"] == 1
    assert client.get(f"/api/v1/scans/{old}/findings?severity=Low").json()["total"] == 0
    assert client.get(f"/api/v1/scans/{old}/findings?search=dynamic").json()["total"] == 1
    assert client.patch(f"/api/v1/findings/{fid}/status", json={"status": "fixed"}).status_code == 200
    assert (
        client.post(f"/api/v1/findings/{fid}/notes", json={"content": "Use JSON instead"}).status_code == 201
    )
    assert client.get(f"/api/v1/findings/{fid}/notes").json()[0]["content"] == "Use JSON instead"
    html = client.get(f"/api/v1/scans/{old}/reports/html")
    assert "&lt;script&gt;" in html.text and "<script>" not in html.text
    assert client.get(f"/api/v1/scans/{old}/reports/pdf").content.startswith(b"%PDF")
    assert client.get(f"/api/v1/scans/{old}/reports/json").json()["scan"]["id"] == old
    fixed = scan(client, pid, "json.loads(input())")
    comparison = client.get(f"/api/v1/scans/{old}/compare/{fixed}").json()
    assert len(comparison["fixed"]) == 1 and comparison["score_change"] > 0
    repeated = scan(client, pid)
    assert len(client.get(f"/api/v1/scans/{old}/compare/{repeated}").json()["reopened"]) == 1
    assert client.post(f"/api/v1/scans/{old}/start").status_code == 409


def test_upload_and_errors(client):
    pid = project(client)
    response = client.post(
        f"/api/v1/projects/{pid}/scans/upload",
        files={"files": ("project.zip", zip_bytes("src/main.py"), "application/zip")},
    )
    assert response.status_code == 201
    assert response.json()["files"][0]["relative_path"] == "src/main.py"
    response = client.post(
        f"/api/v1/projects/{pid}/scans/upload",
        files={"files": ("evil.zip", zip_bytes("../main.py"), "application/zip")},
    )
    assert response.status_code == 400
    assert set(response.json()["error"]) == {"code", "message", "details", "request_id"}
    assert client.post("/api/v1/projects", json={"name": ""}).status_code == 422
    assert (
        client.post(
            "/api/v1/projects", json={"name": "a"}, headers={"origin": "https://evil.example"}
        ).status_code
        == 403
    )


def test_upload_report_before_start(client):
    pid = project(client)
    ident = client.post(f"/api/v1/projects/{pid}/scans/paste", json={"code": "print(1)"}).json()["id"]
    assert client.get(f"/api/v1/scans/{ident}/reports/json").status_code == 409
    assert client.delete(f"/api/v1/scans/{ident}").status_code == 204


def test_host_guard_and_invalid_python(client):
    assert client.get("/api/v1/health", headers={"host": "evil.example"}).status_code == 400
    pid = project(client)
    ident = client.post(f"/api/v1/projects/{pid}/scans/paste", json={"code": "def broken(:"}).json()["id"]
    client.post(f"/api/v1/scans/{ident}/start")
    result = client.get(f"/api/v1/scans/{ident}").json()
    assert result["status"] == "failed" and result["error_code"] == "INVALID_PYTHON"
    assert result["security_score"] is None


def test_abandoned_upload_expires(client):
    from datetime import UTC, datetime, timedelta

    from app import database as db
    from app import services

    pid = project(client)
    ident = client.post(f"/api/v1/projects/{pid}/scans/paste", json={"code": "print(1)"}).json()["id"]
    db.update(db.Scan, ident, {"created_at": (datetime.now(UTC) - timedelta(days=2)).isoformat()})
    services.expire_uploads()
    assert not (DATA / ident).exists()
    assert client.get(f"/api/v1/scans/{ident}").json()["error_code"] == "SOURCE_EXPIRED"
