@echo off
echo [SafeSQL-Agent] Starting frontend...
cd /d %~dp0..\frontend
if not exist .env if exist .env.example copy .env.example .env >nul
npm run dev
