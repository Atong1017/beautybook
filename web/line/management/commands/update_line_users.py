#!/usr/bin/env python3
"""
Django 管理命令：更新所有 LINE 用戶的資料
從 LINE API 獲取最新的用戶資料並更新到資料庫
"""

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from line.models import LineUser, LineBotConfig
try:
    from line_bot_sdk import LineBotApi
except ImportError:
    from linebot import LineBotApi
from line.views import get_line_user_profile


class Command(BaseCommand):
    help = '從 LINE API 更新所有 LINE 用戶的資料'

    def add_arguments(self, parser):
        parser.add_argument(
            '--company',
            type=str,
            help='指定公司代碼，只更新該公司的用戶',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='只顯示會更新的資料，不實際執行更新',
        )

    def handle(self, *args, **options):
        company_code = options.get('company')
        dry_run = options.get('dry_run', False)
        
        # 獲取要更新的用戶
        queryset = LineUser.objects.filter(is_active=True)
        if company_code:
            try:
                from core.models import Company
                company = Company.objects.get(code=company_code)
                queryset = queryset.filter(company=company)
                self.stdout.write(f"📋 更新公司: {company.name}")
            except Company.DoesNotExist:
                raise CommandError(f"❌ 找不到公司代碼: {company_code}")
        
        if not queryset.exists():
            self.stdout.write(self.style.WARNING("⚠️ 沒有找到需要更新的用戶"))
            return
        
        self.stdout.write(f"📊 找到 {queryset.count()} 個用戶需要檢查")
        
        if dry_run:
            self.stdout.write(self.style.WARNING("🔍 乾跑模式 - 不會實際更新資料"))
        
        # 按公司分組處理
        companies = queryset.values_list('company', flat=True).distinct()
        
        total_updated = 0
        total_errors = 0
        
        for company_id in companies:
            company_users = queryset.filter(company_id=company_id)
            company = company_users.first().company
            
            self.stdout.write(f"\n🏢 處理公司: {company.name}")
            
            # 獲取 LINE Bot 配置
            try:
                line_bot_config = LineBotConfig.objects.get(
                    company=company,
                    is_active=True
                )
                line_bot_api = LineBotApi(line_bot_config.access_token)
                
            except LineBotConfig.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f"❌ 找不到 {company.name} 的 LINE Bot 配置")
                )
                total_errors += company_users.count()
                continue
            
            # 處理該公司的所有用戶
            company_updated = 0
            company_errors = 0
            
            for line_user in company_users:
                try:
                    if dry_run:
                        # 乾跑模式：只顯示會更新的資料
                        profile_data = get_line_user_profile(line_bot_api, line_user.line_user_id)
                        
                        changes = []
                        if line_user.display_name != profile_data['display_name']:
                            changes.append(f"顯示名稱: {line_user.display_name} → {profile_data['display_name']}")
                        if line_user.picture_url != profile_data['picture_url']:
                            changes.append(f"頭像網址: {line_user.picture_url} → {profile_data['picture_url']}")
                        if line_user.status_message != profile_data['status_message']:
                            changes.append(f"狀態訊息: {line_user.status_message} → {profile_data['status_message']}")
                        
                        if changes:
                            self.stdout.write(f"  📝 {line_user.display_name} ({line_user.line_user_id})")
                            for change in changes:
                                self.stdout.write(f"    {change}")
                            company_updated += 1
                        else:
                            self.stdout.write(f"  ℹ️ {line_user.display_name} - 無變更")
                    else:
                        # 實際更新模式
                        from line.views import update_line_user_profile
                        if update_line_user_profile(line_user, line_bot_api):
                            company_updated += 1
                        else:
                            company_errors += 1
                            
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f"  ❌ 更新用戶 {line_user.display_name} 失敗: {str(e)}")
                    )
                    company_errors += 1
            
            self.stdout.write(f"  ✅ 成功更新: {company_updated} 個用戶")
            if company_errors > 0:
                self.stdout.write(f"  ❌ 更新失敗: {company_errors} 個用戶")
            
            total_updated += company_updated
            total_errors += company_errors
        
        # 總結
        self.stdout.write(f"\n📊 更新總結:")
        self.stdout.write(f"  ✅ 成功更新: {total_updated} 個用戶")
        if total_errors > 0:
            self.stdout.write(f"  ❌ 更新失敗: {total_errors} 個用戶")
        
        if dry_run:
            self.stdout.write(self.style.SUCCESS("🔍 乾跑完成，使用 --dry-run 查看會更新的內容"))
        else:
            self.stdout.write(self.style.SUCCESS("✅ 所有用戶資料更新完成"))
