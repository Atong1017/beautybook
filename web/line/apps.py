from django.apps import AppConfig

class LineConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'line'
    verbose_name = 'LINE Bot管理'
    
    def ready(self):
        """應用程式準備就緒時執行"""
        # 導入定時訊息管理Admin配置
        try:
            from . import admin_scheduled
        except ImportError:
            pass