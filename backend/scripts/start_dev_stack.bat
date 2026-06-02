@echo off
cd /d %~dp0..
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe scripts\dev_stack.py
) else (
  python scripts\dev_stack.py
)
