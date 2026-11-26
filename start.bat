@echo off
REM Serve Scripture Atlas locally, then open http://localhost:8080
cd /d "%~dp0"
set PORT=8080
start "" http://localhost:%PORT%
where python >nul 2>nul && (python -m http.server %PORT% & goto :eof)
where py >nul 2>nul && (py -3 -m http.server %PORT% & goto :eof)
where npx >nul 2>nul && (npx --yes serve -l %PORT% . & goto :eof)
echo Python or Node.js is needed. Install Python from https://www.python.org/downloads/ and run this again.
pause
