@echo off
echo [SafeSQL-Agent] Starting backend...
cd /d %~dp0..\backend
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
) else (
  python -m uvicorn app.main:app --reload --port 8000
)
