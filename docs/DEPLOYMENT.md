# Deploy on a small machine

The simplest deployment is one Python process serving the built React files and API, with a local SQLite database. The selected classical model enables Hybrid on a modest CPU; Rules only remains available. A 1–2 GB RAM machine is a reasonable starting target for small projects, but this is not a measured minimum. CodeBERT needs substantially more memory and is not loaded by the scanner.

## Install and run

Use Python 3.12+ and Node 22+. From the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e './backend[ml-inference-classical]'
npm ci --prefix frontend
npm run build --prefix frontend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
```

Node is needed only to build. You can build on your laptop and copy the repository with `frontend/dist` and `ml/artifacts/selected/` to the deployment machine; do not copy `node_modules`, `.venv`, large research checkpoints or your private `data` directory. Create a fresh virtual environment there and install the backend with the classical inference extra. No separate frontend server is needed.

Use the loopback URL directly, or an SSH tunnel for a private server:

```bash
ssh -L 8000:127.0.0.1:8000 your-user@your-server
```

Then open http://127.0.0.1:8000 on your laptop. The app has no authentication, so a public listener is not the intended deployment.

## Configuration

The app reads exported environment variables; `.env.example` documents them but is not auto-loaded. Defaults resolve relative to the repository, not the shell working directory. Explicit relative paths resolve from the process working directory.

| Variable | Default | Purpose |
|---|---:|---|
| `CODESHIELD_DATA` | `<repo>/data` | SQLite and temporary source directory |
| `CODESHIELD_MODEL_DIR` | `<repo>/ml/artifacts/selected` | Trusted local model artifact directory |
| `CODESHIELD_ALLOWED_HOSTS` | `localhost,127.0.0.1,::1` | Accepted request hostnames; rejects DNS-rebinding hostnames |
| `MAX_UPLOAD_BYTES` | 5242880 | Actual uploaded file bytes |
| `MAX_EXTRACTED_BYTES` | 15728640 | ZIP metadata/uncompressed project limit |
| `MAX_FILE_BYTES` | 524288 | Individual source-file limit |
| `MAX_FILES` | 200 | Accepted source count |
| `SCAN_SECONDS` | 45 | Cooperative scan deadline |
| `RETENTION_HOURS` | 24 | Abandoned upload expiration |

Only install model artifacts you trust. The API cannot upload a model or select arbitrary local artifact paths. Restart the server after replacing artifacts; it loads at most once per process.

## Linux service example

Adjust the paths and user before saving this as a systemd unit. Creating the service is optional; running the command above is enough for a college demonstration.

```ini
[Unit]
Description=CodeShield local educational scanner
After=network.target

[Service]
Type=simple
User=codeshield
WorkingDirectory=/opt/codeshield
Environment=CODESHIELD_DATA=/opt/codeshield/data
ExecStart=/opt/codeshield/.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 1
Restart=on-failure
UMask=0077

[Install]
WantedBy=multi-user.target
```

Do not use multiple workers: the job lock and optional model instance are process-local. Do not use development reload on the server. Scan jobs are not a durable queue; an interrupted scan is marked failed on restart and must be resubmitted.

## Backup and privacy

Stop the app before copying the `data` directory, or use SQLite's online backup API. Review snippets and exported reports may contain credentials. Restrict access to this directory. Deleting a project removes its scans/findings/notes and pending sources. Complete uploaded source is automatically removed after success or failure; unstarted source expires after the retention period.

For a clean reset, stop the server and move the `data` directory to a backup location. Restarting creates an empty workspace.

## Troubleshooting

- **Blank frontend / 404 at root:** run `npm run build --prefix frontend`, then restart FastAPI.
- **Port already in use:** stop the existing server or choose another port; adjust Vite's proxy for development.
- **Hybrid unavailable:** install the classical inference extra, keep both files in `ml/artifacts/selected/`, and restart the server. Rules-only mode remains available.
- **Python parse failure:** use syntactically valid Python, including indentation; partial function bodies need their enclosing function.
- **Upload rejected:** use UTF-8 unminified source, remove executable assets, and respect the displayed file limits.
- **Host rejected:** access via the default local addresses or explicitly configure the intended host.
- **Original source expired:** upload again; metadata alone cannot reconstruct the complete source.
