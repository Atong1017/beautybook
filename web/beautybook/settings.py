import os
from pathlib import Path
from datetime import timedelta

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY","insecure")
DEBUG = os.getenv("DJANGO_DEBUG","True") == "True"

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "core",
    "multi_tenant",
    "line",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    # 物理權限隔離：優先於 Session 處理
    "beautybook.middleware_auth.DualSessionMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # 公司代碼驗證：確認 URL 中的 company_code 有效且使用者有權存取
    "beautybook.middleware_company.CompanyCodeValidationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # 多租戶中間件
    "multi_tenant.middleware.MultiTenantMiddleware",
    "beautybook.middleware_domain.DomainRouterMiddleware",
    # LINE 用戶身份識別中間件
    "line.middleware.LineUserMiddleware",
]

ROOT_URLCONF = "beautybook.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.company_context",
            ],
        },
    },
]

WSGI_APPLICATION = "beautybook.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB","beautybook"),
        "USER": os.getenv("POSTGRES_USER","beautyuser"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD","beautypass"),
        "HOST": os.getenv("POSTGRES_HOST","db"),
        "PORT": "5432", # Docker 內部連線始終使用 5432，忽略外部映射端口
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME":"django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME":"django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME":"django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME":"django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hant"
TIME_ZONE = "Asia/Taipei"
USE_I18N = True
USE_TZ = True

# 國際化設置
LANGUAGES = [
    ('zh-hant', '繁體中文'),
    ('en', 'English'),
]

LOCALE_PATHS = [
    BASE_DIR / 'locale',
]

# LINE Bot設置
LINE_BOT_CHANNEL_ID = os.getenv('LINE_BOT_CHANNEL_ID', '2008112537')
LINE_BOT_CHANNEL_SECRET = os.getenv('LINE_BOT_CHANNEL_SECRET', '1969f0fe6f28b3af4b64ebdd04c7c364')
LINE_BOT_ACCESS_TOKEN = os.getenv('LINE_BOT_ACCESS_TOKEN', '')

# 基礎URL設置（用於生成Webhook URL）
BASE_URL = os.getenv('BASE_URL', 'https://your-domain.com')

# 日誌設置
LOGS_DIR = BASE_DIR / 'logs'
os.makedirs(LOGS_DIR, exist_ok=True)

# 獲取容器名稱或主機名，用於區分布署環境下的日誌，避免檔案鎖定衝突
import socket
container_id = socket.gethostname()
# 優先嘗試使用 SERVICE_TYPE 環境變數，如果沒有則使用容器 ID
service_type = os.getenv('SERVICE_TYPE', container_id)
LOG_FILE_PATH = LOGS_DIR / f'django_{service_type}.log'

# 測試日誌檔案是否可寫，若不可寫則自動回退到僅 Console 模式，確保啟動不崩潰
HAS_LOG_PERMISSION = False
try:
    with open(LOG_FILE_PATH, 'a'):
        pass
    HAS_LOG_PERMISSION = True
except:
    print(f"⚠️ 無法寫入日誌檔 {LOG_FILE_PATH}，將僅使用控制台輸出。")

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'core.line_views': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
    },
}

# 如果有權限，才加入檔案日誌
if HAS_LOG_PERMISSION:
    LOGGING['handlers']['file'] = {
        'level': 'INFO',
        'class': 'logging.FileHandler',
        'filename': str(LOG_FILE_PATH),
        'formatter': 'verbose',
    }
    LOGGING['loggers']['core.line_views']['handlers'].append('file')
    LOGGING['loggers']['django']['handlers'].append('file')

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# 靜態檔案目錄
STATICFILES_DIRS = [
    BASE_DIR / "static",
]
# 媒體檔案設置
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

CORS_ALLOW_ALL_ORIGINS = os.getenv("CORS_ALLOW_ALL_ORIGINS","True") == "True"

CELERY_BROKER_URL = os.getenv("REDIS_URL","redis://redis:6379/0")
CELERY_RESULT_BACKEND = os.getenv("REDIS_URL","redis://redis:6379/0")
CELERY_TIMEZONE = TIME_ZONE

# Celery Beat 定時任務配置
try:
    from .celery_beat_schedule import CELERY_BEAT_SCHEDULE as CBS, CELERY_TASK_ROUTES as CTR
    CELERY_BEAT_SCHEDULE = CBS
    CELERY_TASK_ROUTES = CTR
except (ImportError, ModuleNotFoundError):
    CELERY_BEAT_SCHEDULE = {}
    CELERY_TASK_ROUTES = {}

# 登入相關設置
# 前端登入頁面（給一般客戶使用）
LOGIN_URL = '/login/'
# 後台管理頁面已在各視圖中使用 superuser_required 裝飾器，會重導至 /admin/login/

# 從環境變數獲取 ALLOWED_HOSTS
allowed_hosts_env = os.getenv("ALLOWED_HOSTS")
if allowed_hosts_env:
    ALLOWED_HOSTS = [h.strip() for h in allowed_hosts_env.split(",")]
else:
    # 使用 * 允許所有主機，避免域名變更時的 ALLOWED_HOSTS 問題
    ALLOWED_HOSTS = ['*']

# 設定 BASE_URL 用於生成完整的圖片 URL
# 優先順序：環境變數 NGROK_HOST > BASE_URL > localhost

def get_base_url_from_system_config():
    """從系統配置獲取 Base URL（延遲加載）"""
    try:
        from line.models import SystemConfig
        config = SystemConfig.objects.filter(is_active=True).first()
        if config:
            return config.base_url
    except:
        pass
    return None

# 先使用環境變數設定，系統配置會在運行時動態獲取
NGROK_HOST = os.getenv('NGROK_HOST')
if NGROK_HOST:
    BASE_URL = f'https://{NGROK_HOST}'
else:
    BASE_URL = os.getenv('BASE_URL', 'http://localhost:8000')

# 如果是開發環境且沒有設定 ngrok，使用預設的 ngrok URL
if 'localhost' in BASE_URL or '127.0.0.1' in BASE_URL:
    # 開發環境預設 ngrok URL（可在這裡修改）
    DEFAULT_NGROK_URL = 'http://localhost:8000'
    BASE_URL = DEFAULT_NGROK_URL

# CSRF 信任來源設定 - 動態從系統配置獲取
def get_csrf_trusted_origins():
    """動態獲取 CSRF 信任來源列表"""
    origins = [
        'http://127.0.0.1:8000',
        'http://localhost:8000',
        'https://127.0.0.1:8000',
        'https://localhost:8000',
        # 新增 Port 1314 的支援
        'http://127.0.0.1:1314',
        'http://localhost:1314',
        'https://127.0.0.1:1314',
        'https://localhost:1314',
        'http://0.0.0.0:1314',
        'http://host.docker.internal:1314',
    ]
    
    try:
        from django.db import connection
        from django.db.utils import OperationalError, ProgrammingError
        
        # 直接使用 SQL 查詢，避免 import model 導致 AppRegistryNotReady
        with connection.cursor() as cursor:
            pass
    except Exception:
        # 如果無法連線資料庫，直接返回預設值（這在 build 階段或尚未 migrate 時很重要）
        pass
    else:
        try:
            with connection.cursor() as cursor:
                # 檢查表是否存在
                cursor.execute("SELECT to_regclass('line_systemconfig');")
                if cursor.fetchone()[0]:
                    cursor.execute("SELECT domain, port, use_https FROM line_systemconfig WHERE is_active = true LIMIT 1;")
                    row = cursor.fetchone()
                    
                    if row:
                        domain, port, use_https = row
                        protocol = 'https' if use_https else 'http'
                        
                        if domain:
                            if domain.startswith(('http://', 'https://')):
                                base_url = domain
                            else:
                                # 判斷是否需要加 port
                                if 'ngrok' in domain or 'localhost' in domain:
                                    base_url = f"{protocol}://{domain}"
                                elif port and ((use_https and port != 443) or (not use_https and port != 80)):
                                    base_url = f"{protocol}://{domain}:{port}"
                                else:
                                    base_url = f"{protocol}://{domain}"
                            
                            origins.append(base_url)
                            
                            # 同時添加 HTTP 和 HTTPS 版本
                            if base_url.startswith('https://'):
                                origins.append(base_url.replace('https://', 'http://'))
                            elif base_url.startswith('http://'):
                                origins.append(base_url.replace('http://', 'https://'))
        except Exception:
            pass
        
    # 添加環境變數中的 BASE_URL
    if BASE_URL and BASE_URL not in origins:
        origins.append(BASE_URL)
        # 同時添加對應的 HTTP/HTTPS 版本
        if BASE_URL.startswith('https://'):
            http_version = BASE_URL.replace('https://', 'http://')
            origins.append(http_version)
        elif BASE_URL.startswith('http://'):
            https_version = BASE_URL.replace('http://', 'https://')
            origins.append(https_version)
    
    # 添加常見的 ngrok 域名模式（必須包含完整 URL）
    ngrok_patterns = [
        'https://*.ngrok-free.app',
        'http://*.ngrok-free.app',
        'https://*.ngrok.io',
        'http://*.ngrok.io',
        'https://*.ngrok.app',
        'http://*.ngrok.app',
    ]
    origins.extend(ngrok_patterns)
    
    return list(set(origins))  # 去重

CSRF_TRUSTED_ORIGINS = get_csrf_trusted_origins()

# CORS 設定
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True

# 如果需要更嚴格的 CORS 設定，可以使用以下設定替代 CORS_ALLOW_ALL_ORIGINS
# CORS_ALLOWED_ORIGINS = CSRF_TRUSTED_ORIGINS
