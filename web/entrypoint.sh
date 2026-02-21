#!/usr/bin/env bash
set -e

python manage.py collectstatic --noinput || true

python - <<'PY'
import os, time, sys
import psycopg2
host = os.getenv("POSTGRES_HOST","db")
port = int(os.getenv("POSTGRES_PORT","5432"))
user = os.getenv("POSTGRES_USER","postgres")
pwd  = os.getenv("POSTGRES_PASSWORD","")
db   = os.getenv("POSTGRES_DB","postgres")
for i in range(60):
    try:
        psycopg2.connect(host=host, port=port, user=user, password=pwd, dbname=db).close()
        print("DB ready"); break
    except Exception as e:
        print("Waiting for DB...", e); time.sleep(2)
else:
    print("DB not ready"); sys.exit(1)
PY

python manage.py migrate

python - <<'PY'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE","beautybook.settings")
import django; django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
email = os.getenv("DJANGO_SUPERUSER_EMAIL","admin@example.com")
username = os.getenv("DJANGO_SUPERUSER_USERNAME","admin")
password = os.getenv("DJANGO_SUPERUSER_PASSWORD","admin123")
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print("Created superuser:", username)
else:
    print("Superuser exists:", username)
PY

exec python manage.py runserver 0.0.0.0:8000
