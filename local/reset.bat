@echo off
rem Throws away ALL local test data (every school) and builds it again from scratch.
cd /d "%~dp0.."
call local\env.bat
echo This deletes the local database "%DBNAME%" and everything in it.
choice /M "Continue"
if errorlevel 2 exit /b 0
for /d %%D in ("C:\Program Files\PostgreSQL\*") do set PATH=%%D\bin;%PATH%
dropdb -U %PGUSER% -h %PGHOST% -p %PGPORT% --if-exists --force %DBNAME%
call local\setup.bat
