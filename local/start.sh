#!/usr/bin/env bash
cd "$(dirname "$0")/.."
source local/env.sh
. venv/bin/activate
python manage.py runserver 8000 &
API=$!
trap "kill $API" EXIT
cd frontend && npm run dev
