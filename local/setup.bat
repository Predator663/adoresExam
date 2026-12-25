@echo off
setlocal
cd /d "%~dp0.."
call local\env.bat
echo.
echo === 1/6  Checking tools =====================================================
where python >nul 2>nul || (echo Python is not installed or not on PATH. Install Python 3.11+ from python.org and tick "Add to PATH". & goto :fail)
where node >nul 2>nul || (echo Node.js is not installed. Install the LTS version from nodejs.org. & goto :fail)
set PGBIN=
for /d %%D in ("C:\Program Files\PostgreSQL\*") do set "PGBIN=%%~D\bin"
if defined PGBIN set "PATH=%PGBIN%;%PATH%"
where psql >nul 2>nul || (echo PostgreSQL is not installed. Install it from postgresql.org, remember the password you choose, then put that password in local\env.bat. & goto :fail)

echo.
echo === 2/6  Database "%DBNAME%" ================================================
psql -U %PGUSER% -h %PGHOST% -p %PGPORT% -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='%DBNAME%'" | findstr 1 >nul
if errorlevel 1 (createdb -U %PGUSER% -h %PGHOST% -p %PGPORT% %DBNAME% || (echo Could not create the database. Is the password in local\env.bat right? & goto :fail)) else (echo already exists)

echo.
echo === 3/6  Python packages ====================================================
if not exist venv (python -m venv venv || goto :fail)
call venv\Scripts\activate
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt || goto :fail

echo.
echo === 4/6  Tables for the platform and its schools ============================
python manage.py migrate_schemas --shared || goto :fail
set DJANGO_SUPERUSER_PASSWORD=Owner#12345
python manage.py createsuperuser --noinput --username owner --email owner@localhost.test
if errorlevel 1 echo (the platform owner login already exists, that is fine)

echo.
echo === 5/6  Three sample schools with students =================================
python manage.py seed_local_demo || goto :fail

echo.
echo === 6/6  Web app packages ===================================================
pushd frontend
call npm install || (popd & goto :fail)
popd

echo.
echo ================================  READY  ====================================
echo  Next: double-click local\start.bat
echo  Then open  http://localhost:3000/welcome/   (see docs\LOCAL_TESTING.md for every address and login)
echo =============================================================================
pause
exit /b 0
:fail
echo.
echo *** Setup stopped. Read the message above, fix it, and run setup.bat again (it is safe to repeat). ***
pause
exit /b 1
