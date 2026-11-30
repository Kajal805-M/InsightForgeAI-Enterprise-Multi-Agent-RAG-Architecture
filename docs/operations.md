# Deployment and recovery

## Render deployment

`render.yaml` deploys one paid web service. `Dockerfile.render` builds the Vite UI and
FastAPI serves it alongside `/api/v1`. The service needs `GEMINI_API_KEY`; the
Blueprint mounts a persistent disk at `/app/data` for SQLite, uploads, and Chroma.
If an older Blueprint already created `enterprise-rag-frontend`, review and retire
that old service after the new backend URL passes the checks below. The public URL
of `enterprise-rag-backend` is now the app URL.

Render performs a health check at `/api/v1/health/ready`. A 503 means SQLite or
upload storage is unavailable. This check does not call Gemini; quota failures
are visible on document rows and in the service logs.

After each deployment, check:

1. Open `/` and verify that the dashboard loads.
2. Open `/api/v1/health/ready` and expect `{"status":"ready"}`.
3. Upload a small TXT or CSV file and wait for **Ready**.
4. Ask a question in AI Chat, run analytics on a CSV, and generate a report.
5. Check Render logs for `request_failed`, `indexing failed`, and quota warnings.

The new same-origin deployment does not need a frontend API URL or the old Nginx
proxy. Docker Compose remains available for local development.

## Backups

Render takes automatic daily [persistent-disk snapshots](https://render.com/docs/disks),
which can restore the whole disk. Make a separate portable backup regularly as well:

```bash
cd /app/backend
python -m scripts.backup_data --output /tmp/rag-backups
```

Download the resulting ZIP to storage outside the Render disk. It contains a
consistent SQLite snapshot and uploaded source files, including generated
reports. Run it while uploads are idle. It omits Chroma vectors because the app
rebuilds those from source files on startup; rebuilding can take time and consume
Gemini embedding quota.

For recovery, stop writes to the service, preserve the damaged disk for diagnosis,
and restore `enterprise_rag.db` plus `uploads/` from the ZIP to an empty `/app/data`
disk. Set `DATABASE_URL`, `UPLOAD_DIR`, and `CHROMA_DB_DIR` to the Blueprint values,
then restart. Confirm `/api/v1/health/ready` and wait for indexing to complete
before checking chat citations. Test this restore process periodically with a
copy of the data.

## Monitoring

Render uses the readiness endpoint for service health. API request logs include a
request ID, status, and duration without logging file contents or chat prompts.
The `X-Request-ID` response header lets you match a failed request to its log.
Document rows show a readable failure reason and a **Retry indexing** button.
Alert on repeated 503 readiness responses, 5xx requests, and indexing failures.
