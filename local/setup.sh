#!/usr/bin/env bash
# Linux / macOS version of setup.bat. Needs: python3, node, a running PostgreSQL you can use as the "postgres" user.
set -e
cd "$(dirname "$0")/.."
export PGUSER=${PGUSER:-postgres} PGPASSWORD=${PGPASSWORD:-postgres} PGHOST=${PGHOST:-localhost} PGPORT=${PGPORT:-5432} DBNAME=${DBNAME:-amani_exams_local}
source local/env.sh
psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DBNAME'" | grep -q 1 || createdb "$DBNAME"
[ -d venv ] || python3 -m venv venv
. venv/bin/activate
pip install -q -r requirements.txt
python manage.py migrate_schemas --shared
DJANGO_SUPERUSER_PASSWORD='Owner#12345' python manage.py createsuperuser --noinput --username owner --email owner@localhost.test || echo "(owner already exists)"
python manage.py seed_local_demo
(cd frontend && npm install)
echo "READY. Run: bash local/start.sh   then open http://localhost:3000/welcome/"
