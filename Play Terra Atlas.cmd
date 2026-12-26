@echo off
setlocal
where.exe pythonw.exe >nul 2>nul
if errorlevel 1 (
    echo Python for Windows is missing from PATH. See Guide.md for installation instructions.
    pause
    exit /b 1
)
pythonw.exe "%~dp0TerraAtlas.pyw" %*
exit /b %errorlevel%
