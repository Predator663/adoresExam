@echo off
rem ---------------------------------------------------------------------------------------------
rem  Local testing settings. Used by setup.bat and start.bat. Edit PGPASSWORD to YOUR PostgreSQL password.
rem  These values are for your own computer only: never use them on a real server.
rem ---------------------------------------------------------------------------------------------
set PGUSER=postgres
set PGPASSWORD=aa128cFd13
set PGHOST=localhost
set PGPORT=5433
set DBNAME=amani_exams_local

set DATABASE_URL=postgres://%PGUSER%:%PGPASSWORD%@%PGHOST%:%PGPORT%/%DBNAME%
set DJANGO_DEBUG=1
set DJANGO_SSL_REDIRECT=0
set DJANGO_SECRET_KEY=local-testing-only-not-a-secret
set CONTROLROOM_OWNERS=owner
rem  A new school approved in the control room gets  <name>.localhost  (browsers open *.localhost on this computer without any setup)
set SCHOOL_BASE_DOMAIN=localhost
set NEXT_PUBLIC_SCHOOL_BASE_DOMAIN=localhost
rem  Outgoing e-mail is printed in the API window instead of being sent.
set EMAIL_HOST=
