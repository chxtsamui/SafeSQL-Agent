@echo off
echo [SafeSQL-Agent] Starting full development stack...
cd /d %~dp0..\backend
scripts\start_dev_stack.bat
