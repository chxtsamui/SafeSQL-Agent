@echo off
setlocal
echo [SafeSQL-Agent] Running template mode benchmark...
cd /d %~dp0..
if not exist backend\.venv\Scripts\python.exe (
  echo backend\.venv\Scripts\python.exe not found
  exit /b 1
)
backend\.venv\Scripts\python.exe scripts\benchmark_template_modes.py %*
