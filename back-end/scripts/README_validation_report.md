# Validation Report

Generate the validation metrics report as PNG and PDF:

```powershell
& "c:/Users/jujox/OneDrive/Documentos/Projects/SENTRY TP2/back-end/.venv/Scripts/python.exe" "c:/Users/jujox/OneDrive/Documentos/Projects/SENTRY TP2/back-end/scripts/generate_validation_report.py" --backend-url "https://back-end-production-375b.up.railway.app"
```

Outputs:
- `artifacts/validation_metrics_report.png`
- `artifacts/validation_metrics_report.pdf`

If the backend endpoint is not reachable, the script still generates a fallback report with zeroed metrics and a source error note.
