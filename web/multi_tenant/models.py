# -*- coding: utf-8 -*-
"""
多租戶模型
用於管理分店和域名配置
"""

from django.db import models
from django.contrib.auth.models import User
from core.models import Branch


class TenantConfig(models.Model):
    """租戶配置模型"""
    
    tenant_name = models.CharField(max_length=100, verbose_name="分店名稱")
    tenant_code = models.CharField(max_length=50, unique=True, verbose_name="分店代碼")
    domain = models.CharField(max_length=100, unique=True, verbose_name="域名")
    admin_username = models.CharField(max_length=50, verbose_name="管理員用戶名")
    admin_email = models.EmailField(verbose_name="管理員郵箱")
    admin_password = models.CharField(max_length=100, verbose_name="管理員密碼")
    is_active = models.BooleanField(default=True, verbose_name="啟用狀態")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="創建時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    # 關聯到分店
    branch = models.OneToOneField(
        Branch, 
        on_delete=models.CASCADE, 
        null=True, 
        blank=True,
        verbose_name="關聯分店"
    )
    
    # 租戶設置
    timezone = models.CharField(max_length=50, default="Asia/Taipei", verbose_name="時區")
    currency = models.CharField(max_length=10, default="TWD", verbose_name="貨幣")
    language = models.CharField(max_length=10, default="zh-hant", verbose_name="語言")
    
    class Meta:
        verbose_name = "租戶配置"
        verbose_name_plural = "租戶配置"
        ordering = ['tenant_name']
    
    def __str__(self):
        return f"{self.tenant_name} ({self.domain})"
    
    def save(self, *args, **kwargs):
        """保存時自動創建關聯的分店和管理員用戶"""
        super().save(*args, **kwargs)
        
        # 創建關聯分店
        if not self.branch:
            self.branch, created = Branch.objects.get_or_create(
                name=self.tenant_name,
                defaults={'address': f'{self.tenant_name}地址'}
            )
            if created:
                print(f"✅ 創建分店: {self.branch.name}")
        
        # 創建管理員用戶
        admin_user, created = User.objects.get_or_create(
            username=self.admin_username,
            defaults={
                'email': self.admin_email,
                'is_staff': True,
                'is_superuser': True
            }
        )
        
        # 設置密碼
        admin_user.set_password(self.admin_password)
        admin_user.save()
        
        if created:
            print(f"✅ 創建管理員用戶: {admin_user.username}")
    
    def delete(self, *args, **kwargs):
        """刪除時清理相關數據"""
        # 刪除關聯的管理員用戶
        try:
            admin_user = User.objects.get(username=self.admin_username)
            admin_user.delete()
            print(f"✅ 刪除管理員用戶: {self.admin_username}")
        except User.DoesNotExist:
            pass
        
        super().delete(*args, **kwargs)


class BusinessHours(models.Model):
    """營業時間配置"""
    
    tenant = models.ForeignKey(
        TenantConfig, 
        on_delete=models.CASCADE, 
        related_name='business_hours',
        verbose_name="租戶"
    )
    
    DAY_CHOICES = [
        ('monday', '星期一'),
        ('tuesday', '星期二'),
        ('wednesday', '星期三'),
        ('thursday', '星期四'),
        ('friday', '星期五'),
        ('saturday', '星期六'),
        ('sunday', '星期日'),
    ]
    
    day = models.CharField(max_length=10, choices=DAY_CHOICES, verbose_name="星期")
    open_time = models.TimeField(null=True, blank=True, verbose_name="開店時間")
    close_time = models.TimeField(null=True, blank=True, verbose_name="關店時間")
    is_closed = models.BooleanField(default=False, verbose_name="休息日")
    
    class Meta:
        verbose_name = "營業時間"
        verbose_name_plural = "營業時間"
        unique_together = ['tenant', 'day']
        ordering = ['day']
    
    def __str__(self):
        if self.is_closed:
            return f"{self.get_day_display()} - 休息"
        return f"{self.get_day_display()} - {self.open_time} ~ {self.close_time}"
