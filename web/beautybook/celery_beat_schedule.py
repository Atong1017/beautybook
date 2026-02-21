"""
Celery Beat 定時任務配置

這個檔案定義了系統的定時任務，包括：
- 每日問候訊息
- 預約提醒
- 生日祝福
- 促銷活動
"""

from celery.schedules import crontab
from celery import Celery

# Celery Beat 定時任務配置
CELERY_BEAT_SCHEDULE = {
    # 每日早上9點發送問候訊息
    'send-daily-greetings': {
        'task': 'core.tasks.send_daily_reminders',
        'schedule': crontab(hour=9, minute=0),  # 每天早上9:00
        'options': {'queue': 'default'}
    },
    
    # 每小時檢查預約提醒
    'send-appointment-reminders': {
        'task': 'core.tasks.send_appointment_reminders',
        'schedule': crontab(minute=0),  # 每小時整點
        'options': {'queue': 'default'}
    },
    
    # 每天早上8點發送生日祝福
    'send-birthday-wishes': {
        'task': 'core.tasks.send_birthday_wishes',
        'schedule': crontab(hour=8, minute=0),  # 每天早上8:00
        'options': {'queue': 'default'}
    },
    
    # 每週一早上10點發送週報
    'send-weekly-report': {
        'task': 'core.tasks.send_weekly_report',
        'schedule': crontab(hour=10, minute=0, day_of_week=1),  # 每週一早上10:00
        'options': {'queue': 'default'}
    },
    
    # 每月1號早上11點發送月報
    'send-monthly-report': {
        'task': 'core.tasks.send_monthly_report',
        'schedule': crontab(hour=11, minute=0, day_of_month=1),  # 每月1號早上11:00
        'options': {'queue': 'default'}
    },
    
    # 每週五下午5點發送週末優惠
    'send-weekend-promotion': {
        'task': 'core.tasks.send_weekend_promotion',
        'schedule': crontab(hour=17, minute=0, day_of_week=5),  # 每週五下午5:00
        'options': {'queue': 'default'}
    },
    
    # 每天下午6點發送營業結束提醒
    'send-closing-reminder': {
        'task': 'core.tasks.send_closing_reminder',
        'schedule': crontab(hour=18, minute=0),  # 每天下午6:00
        'options': {'queue': 'default'}
    },
    
    # 每小時檢查並發送排程訊息
    'process-scheduled-messages': {
        'task': 'core.tasks.process_scheduled_messages',
        'schedule': crontab(minute=0),  # 每小時整點
        'options': {'queue': 'default'}
    },
}

# 時區設定
CELERY_TIMEZONE = 'Asia/Taipei'

# 任務路由配置
CELERY_TASK_ROUTES = {
    'core.tasks.send_line_broadcast_message': {'queue': 'line_messages'},
    'core.tasks.send_scheduled_line_message': {'queue': 'line_messages'},
    'core.tasks.send_daily_reminders': {'queue': 'daily_tasks'},
    'core.tasks.send_appointment_reminders': {'queue': 'reminders'},
    'core.tasks.send_birthday_wishes': {'queue': 'special_events'},
    'core.tasks.send_weekly_report': {'queue': 'reports'},
    'core.tasks.send_monthly_report': {'queue': 'reports'},
    'core.tasks.send_weekend_promotion': {'queue': 'promotions'},
    'core.tasks.send_closing_reminder': {'queue': 'reminders'},
    'core.tasks.process_scheduled_messages': {'queue': 'scheduled'},
}


