@echo off
rem Runs the automated tests for the multi-school work (needs the database from setup.bat).
cd /d "%~dp0.."
call local\env.bat
call venv\Scripts\activate
python manage.py test accounts.test_gender controlroom.test_overview schools notifications.test_push_schema guardians accounts.test_parent_upload
set RUN_TENANT_TESTS=1
echo.
echo --- Two real schools side by side (takes about a minute) ---
python manage.py test schools.test_isolation
pause
