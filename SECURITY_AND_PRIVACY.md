# Security & Privacy — LabSense

## Privacy-by-Design Monitoring Boundaries
LabSense collects **aggregate machine-health metrics only**:
- CPU %, Memory %, Disk %, Disk I/O MB/s, Network aggregate kbps, Boot uptime, 1m load average, optional hardware temperature, and integer process count.
- **Strictly Prohibited / Never Collected:** Personal files, directory listings, passwords, tokens, browser history, messages, keystrokes, or per-process command-line strings.
- **Opt-In Local Agent:** `local_monitoring_enabled` defaults to `False`. Calling `/api/telemetry/local/snapshot` returns HTTP `403` unless explicitly enabled in Settings.

## Application Security Controls
1. **Input Validation & Sanitization:** Pydantic v2 schemas constrain ranges/lengths; `sanitize_text()` strips control characters and HTML-escapes unsafe markup before persistence.
2. **File Upload Hardening:** CSV uploads enforce `.csv` extension allowlisting, filename sanitization, 5 MB payload ceiling (`MAX_UPLOAD_MB`), and max 25,000 rows per upload.
3. **Optional API Token Auth:** Setting `LABSENSE_API_TOKEN` enforces constant-time token verification (`secrets.compare_digest`) via `X-LabSense-Token` or `Authorization: Bearer` on mutating endpoints. In `LABSENSE_ENV=production`, auth defaults to required unless explicitly disabled for local Docker compose demos.
4. **Error Masking & CORS:** Global exception handler catches unhandled exceptions without leaking Python tracebacks to HTTP responses; CORS restricts origins via `CORS_ORIGINS`.
5. **Simulator Safety:** The What-If Simulator is strictly read-only against real hosts and runs zero OS commands.
