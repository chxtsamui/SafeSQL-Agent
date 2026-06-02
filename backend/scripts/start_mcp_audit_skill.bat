@echo off
cd /d %~dp0..
if exist .venv\Scripts\python.exe (
  .venv\Scripts\python.exe mcp_servers\audit_skill_server.py
) else (
  python mcp_servers\audit_skill_server.py
)
