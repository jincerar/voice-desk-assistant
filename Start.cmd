@echo off
title Voice desk assistant
cd /d "%~dp0"
uv run python -m assistant
echo.
echo The assistant has ended. Press a key to close this window.
pause >nul
