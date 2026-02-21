#!/bin/bash
set -e

echo "🐳 Docker環境啟動中..."

# 獲取服務類型並導出到環境變數，用於區分日誌檔案
export SERVICE_TYPE=$1

# 確保日誌目錄存在且可寫
mkdir -p logs 2>/dev/null || true
chmod 777 logs 2>/dev/null || true
touch logs/django.log 2>/dev/null || true
chmod 666 logs/*.log 2>/dev/null || true

# 等待資料庫就緒
echo "⏳ 等待PostgreSQL資料庫..."
python -u - <<'PY'
import os, time, sys
import psycopg2
# 強制輸出不緩衝
sys.stdout.reconfigure(line_buffering=True)
host = os.getenv("POSTGRES_HOST","db")
port = 5432
user = os.getenv("POSTGRES_USER","beautyuser")
pwd  = os.getenv("POSTGRES_PASSWORD","beautypass")
db   = os.getenv("POSTGRES_DB","beautybook")
print(f"嘗試連接資料庫: host={host} port={port} user={user} db={db}", flush=True)

for i in range(60):
    try:
        conn = psycopg2.connect(host=host, port=port, user=user, password=pwd, dbname=db)
        conn.close()
        print("✅ PostgreSQL資料庫已就緒", flush=True)
        sys.exit(0)
    except Exception as e:
        if i % 5 == 0:  # 每5次顯示一次詳細錯誤，避免洗版但能除錯
             print(f"⏳ 等待PostgreSQL... ({i+1}/60) Error: {str(e)}", flush=True)
        else:
             print(f"⏳ 等待PostgreSQL... ({i+1}/60)", flush=True)
        time.sleep(2)

print("❌ PostgreSQL資料庫連接超時", flush=True)
sys.exit(1)
PY

# 等待Redis就緒
echo "⏳ 等待Redis服務..."
python - <<'PY'
import os, time, sys
import redis
host = os.getenv("REDIS_HOST", "redis")
port = int(os.getenv("REDIS_PORT", "6379"))
for i in range(30):
    try:
        r = redis.Redis(host=host, port=port, db=0)
        r.ping()
        print("✅ Redis服務已就緒")
        break
    except Exception as e:
        print(f"⏳ 等待Redis... ({i+1}/30)")
        time.sleep(2)
else:
    print("❌ Redis服務連接超時")
    sys.exit(1)
PY

# 檢查是否為 web 服務，只有 web 服務負責執行遷移與初始化
if [ "$1" = "web" ]; then
    # 執行資料庫遷移
    echo "📊 執行資料庫遷移..."
    python manage.py makemigrations
    python manage.py makemigrations line
    python manage.py makemigrations core
    python manage.py migrate

    # 建立超級用戶（如果不存在）
    echo "👤 檢查超級用戶..."
    python - <<'PY'
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE","beautybook.settings")
import django
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
email = os.getenv("DJANGO_SUPERUSER_EMAIL","admin@example.com")
username = os.getenv("DJANGO_SUPERUSER_USERNAME","admin")
password = os.getenv("DJANGO_SUPERUSER_PASSWORD","admin123")
if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(username=username, email=email, password=password)
    print(f"✅ 建立超級用戶: {username}")
else:
    print(f"✅ 超級用戶已存在: {username}")
PY

    # 初始化系統配置
    echo "⚙️ 初始化系統配置..."
    python manage.py shell -c "
from django.contrib.auth import get_user_model
from core.models import Company, Branch, Staff, PaymentMethod
from line.models import LineBotConfig, MenuConfig
import os

User = get_user_model()
username = os.getenv('DJANGO_SUPERUSER_USERNAME', 'admin')
super_user = User.objects.filter(username=username).first()

# 1. 檢查是否有預設公司
company = Company.objects.first()
if not company:
    print('📝 建立預設公司...')
    company = Company.objects.create(
        name='BeautyBook 總部',
        code='beautybook',
        contact_email='admin@example.com',
        contact_phone='02-1234-5678',
        company_type='chain'
    )
    print(f'✅ 建立預設公司: {company.name}')

# 2. 建立預設分店 (如果沒有分店)
branch = Branch.objects.filter(company=company).first()
if not branch:
    print('🏢 建立預設分店...')
    branch = Branch.objects.create(
        company=company,
        name='安雲旗艦店',
        code='anyun-001',
        address='台北市信義區忠孝東路',
        phone='02-8765-4321'
    )
    print(f'✅ 建立預設分店: {branch.name}')

# 3. 關聯超級管理員到 Staff 角色
if super_user and not Staff.objects.filter(user=super_user).exists():
    print('👤 連結超級管理員至員工角色...')
    Staff.objects.create(
        user=super_user,
        company=company,
        branch=branch,
        role=Staff.ROLE_SUPER_ADMIN
    )
    print(f'✅ 已將 {username} 設為超級管理員角色')

# 4. 建立預設付款方式
if not PaymentMethod.objects.exists():
    print('💳 建立預設付款方式...')
    PaymentMethod.objects.create(name='現金支付', payment_type='cash', is_active=True, icon='fas fa-money-bill-wave')
    PaymentMethod.objects.create(name='點數扣款', payment_type='points', is_active=True, icon='fas fa-coins')
    PaymentMethod.objects.create(name='LINE Pay', payment_type='line_pay', is_active=True, icon='fab fa-line')
    print('✅ 已建立基礎付款方式')

# 5. LINE 基礎配置
if not LineBotConfig.objects.filter(company=company).exists():
    LineBotConfig.objects.create(
        company=company,
        bot_name=f'{company.name} Bot',
        channel_id='-',
        channel_secret='-',
        access_token='-'
    )

if not MenuConfig.objects.filter(company=company).exists():
    MenuConfig.objects.create(company=company)

print('🎉 系統初始化完成')
"

    # 收集靜態檔案
    echo "📁 收集靜態檔案..."
    python manage.py collectstatic --noinput
else
    echo "⏳ 此為非 Web 服務，跳過資料庫遷移..."
fi

# 根據服務類型執行不同命令
if [ "$1" = "web" ]; then
    echo "🌐 啟動Django開發伺服器..."
    exec python manage.py runserver 0.0.0.0:${PORT:-8000}
elif [ "$1" = "worker" ]; then
    echo "👷 啟動Celery Worker..."
    exec celery -A beautybook.celery_app worker --loglevel=info --concurrency=4
elif [ "$1" = "beat" ]; then
    echo "⏰ 啟動Celery Beat..."
    exec celery -A beautybook.celery_app beat --loglevel=info
else
    echo "🚀 啟動完整服務..."
    exec "$@"
fi

