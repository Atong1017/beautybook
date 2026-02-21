"""
工具函數模組
"""
from django.conf import settings

def get_base_url():
    """
    獲取系統的 Base URL
    優先順序：系統配置 > settings.BASE_URL
    """
    try:
        from line.models import SystemConfig
        config = SystemConfig.objects.filter(is_active=True).first()
        if config and config.base_url:
            return config.base_url
    except:
        pass
    
    # 回退到 settings 中的 BASE_URL
    return getattr(settings, 'BASE_URL', 'http://localhost:8000')
