from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.conf import settings
from django import forms
from django.core.exceptions import ValidationError
import json
from .models import LineUser, LineMessage, LineBotConfig, MenuConfig, AutoReplyRule, StickerPack, StickerItem, ImagemapTemplate, ImagemapArea, RichMenu, RichMenuArea, RichMenuTemplate, RichMenuTemplateArea, SystemConfig
from .notification_models import NotificationTemplate, NotificationLog, NotificationSettings

# 嘗試導入定時訊息模型
try:
    from .scheduled_message_models import ScheduledMessage, MessageTemplate, LineUserTag, MessageCampaign
    SCHEDULED_MODELS_AVAILABLE = True
except ImportError:
    SCHEDULED_MODELS_AVAILABLE = False
from core.models import Company

class LineBotConfigForm(forms.ModelForm):
    """LINE Bot 配置表單"""
    
    class Meta:
        model = LineBotConfig
        fields = '__all__'

class MenuConfigForm(forms.ModelForm):
    """主選單配置表單"""
    
    class Meta:
        model = MenuConfig
        fields = '__all__'
        widgets = {
            'menu_title': forms.Textarea(attrs={
                'rows': 6,
                'cols': 80,
                'style': 'width: 100%; max-width: 800px;'
            }),
            'menu_items': forms.Textarea(attrs={
                'rows': 12,
                'cols': 80,
                'style': 'width: 100%; max-width: 800px; font-family: monospace;'
            }),
        }
    
    def clean_menu_items(self):
        """驗證主選單項目格式 - 支援連結和文字訊息"""
        items = self.cleaned_data.get('menu_items', [])
        
        if not items:
            # 如果沒有設定，使用預設項目
            return [
                {"label": "預約服務", "text": "預約", "action_type": "message"},
                {"label": "我的預約", "text": "我的預約", "action_type": "message"},
                {"label": "服務項目", "text": "服務項目", "action_type": "message"},
                {"label": "營業時間", "text": "營業時間", "action_type": "message"},
                {"label": "聯絡我們", "text": "聯絡我們", "action_type": "message"},
                {"label": "幫助", "text": "幫助", "action_type": "message"},
            ]
        
        # 驗證格式
        if not isinstance(items, list):
            raise ValidationError("主選單項目必須是陣列格式")
        
        for i, item in enumerate(items):
            if not isinstance(item, dict):
                raise ValidationError(f"第 {i+1} 個項目必須是物件格式")
            
            # 檢查必要的 label 欄位
            if 'label' not in item:
                raise ValidationError(f"第 {i+1} 個項目必須包含 'label' 欄位")
            
            if not item['label']:
                raise ValidationError(f"第 {i+1} 個項目的 'label' 不能為空")
            
            # 根據 action_type 驗證其他欄位
            action_type = item.get('action_type', 'message')
            
            if action_type == 'uri':
                # 連結項目需要 uri 欄位
                if 'uri' not in item:
                    raise ValidationError(f"第 {i+1} 個項目是連結類型，必須包含 'uri' 欄位")
                
                if not item['uri']:
                    raise ValidationError(f"第 {i+1} 個項目的 'uri' 不能為空")
                    
            else:
                # 文字訊息項目需要 text 欄位
                if 'text' not in item:
                    raise ValidationError(f"第 {i+1} 個項目是文字類型，必須包含 'text' 欄位")
                
                if not item['text']:
                    raise ValidationError(f"第 {i+1} 個項目的 'text' 不能為空")
        
        return items

@admin.register(LineUser)
class LineUserAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'line_user_id', 'company', 'preferred_branch', 'is_active', 'created_at']
    list_filter = ['company', 'preferred_branch', 'is_active', 'created_at']
    search_fields = ['display_name', 'line_user_id', 'customer__name']
    readonly_fields = ['line_user_id', 'created_at', 'updated_at']
    actions = ['update_user_profiles_from_line']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('line_user_id', 'display_name', 'picture_url', 'status_message')
        }),
        ('關聯資訊', {
            'fields': ('customer', 'company', 'preferred_branch')
        }),
        ('狀態', {
            'fields': ('is_active',)
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def update_user_profiles_from_line(self, request, queryset):
        """從 LINE API 更新選中的用戶資料"""
        from line_bot_sdk import LineBotApi
        from django.contrib import messages
        
        updated_count = 0
        error_count = 0
        
        for line_user in queryset:
            try:
                # 獲取對應的 LINE Bot 配置
                line_bot_config = LineBotConfig.objects.get(
                    company=line_user.company,
                    is_active=True
                )
                
                # 創建 LINE Bot API 實例
                line_bot_api = LineBotApi(line_bot_config.access_token)
                
                # 更新用戶資料
                from .views import update_line_user_profile
                if update_line_user_profile(line_user, line_bot_api):
                    updated_count += 1
                else:
                    error_count += 1
                    
            except LineBotConfig.DoesNotExist:
                self.message_user(
                    request,
                    f"❌ 找不到 {line_user.company.name} 的 LINE Bot 配置",
                    level=messages.ERROR
                )
                error_count += 1
            except Exception as e:
                self.message_user(
                    request,
                    f"❌ 更新用戶 {line_user.display_name} 失敗: {str(e)}",
                    level=messages.ERROR
                )
                error_count += 1
        
        if updated_count > 0:
            self.message_user(
                request,
                f"✅ 成功更新 {updated_count} 個用戶的資料",
                level=messages.SUCCESS
            )
        
        if error_count > 0:
            self.message_user(
                request,
                f"⚠️ {error_count} 個用戶更新失敗",
                level=messages.WARNING
            )
    
    update_user_profiles_from_line.short_description = "從 LINE API 更新用戶資料"

@admin.register(LineMessage)
class LineMessageAdmin(admin.ModelAdmin):
    list_display = ['line_user', 'message_type', 'message_text_short', 'image_preview', 'is_from_user', 'created_at']
    list_filter = ['message_type', 'is_from_user', 'created_at', 'line_user__company']
    search_fields = ['line_user__display_name', 'message_text']
    readonly_fields = ['created_at', 'image_preview']
    
    def message_text_short(self, obj):
        return obj.message_text[:50] + '...' if obj.message_text and len(obj.message_text) > 50 else obj.message_text
    message_text_short.short_description = '訊息內容'
    
    def image_preview(self, obj):
        """顯示圖片預覽"""
        if obj.has_image():
            from django.utils.html import format_html
            image_url = obj.get_image_url()
            return format_html(
                '<img src="{}" style="max-width: 100px; max-height: 100px;" />',
                image_url
            )
        return '-'
    image_preview.short_description = '圖片預覽'
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('line_user', 'message_type', 'message_text')
        }),
        ('圖片內容', {
            'fields': ('image_preview',),
            'classes': ('collapse',)
        }),
        ('訊息資料', {
            'fields': ('message_data',),
            'classes': ('collapse',)
        }),
        ('狀態', {
            'fields': ('is_from_user',)
        }),
        ('時間記錄', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )

@admin.register(MenuConfig)
class MenuConfigAdmin(admin.ModelAdmin):
    form = MenuConfigForm
    list_display = ['company', 'is_active', 'menu_title_preview', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['company__name', 'menu_title']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('基本設定', {
            'fields': ('company', 'is_active')
        }),
        ('主選單內容', {
            'fields': ('menu_title', 'menu_items'),
            'description': '設定主選單的標題和按鈕項目，可使用 {company_name} 變數'
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def menu_title_preview(self, obj):
        """顯示主選單標題預覽"""
        if obj.menu_title:
            preview = obj.menu_title.format(company_name=obj.company.name)
            if len(preview) > 50:
                preview = preview[:50] + "..."
            return preview
        return "-"
    menu_title_preview.short_description = "標題預覽"

# LineAppointment admin 已移除，統一使用 core.Appointment 模型

@admin.register(LineBotConfig)
class LineBotConfigAdmin(admin.ModelAdmin):
    form = LineBotConfigForm
    list_display = ['company', 'bot_name', 'channel_id', 'booking_url_display', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['company__name', 'bot_name', 'channel_id']
    readonly_fields = ['created_at', 'updated_at', 'webhook_url_display', 'booking_url_display', 'member_url_display', 'profile_url_display']
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context['companies'] = Company.objects.all()
        return super().changelist_view(request, extra_context)
    
    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['companies'] = Company.objects.all()
        return super().changeform_view(request, object_id, form_url, extra_context)
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('company', 'bot_name', 'is_active')
        }),
        ('LIFF 設定', {
            'fields': ('liff_app_id',)
        }),
        ('LINE Bot設定', {
            'fields': ('channel_id', 'channel_secret', 'access_token', 'line_user_id')
        }),
        ('Webhook 設定', {
            'fields': ('webhook_url_display',),
            'description': 'Webhook URL 會根據系統配置自動動態生成'
        }),
        ('網頁連結管理', {
            'fields': ('booking_url_display', 'member_url_display', 'profile_url_display'),
            'description': '這些網址可用於 Rich Menu 或自動回覆中'
        }),
        ('功能設定', {
            'fields': ('auto_reply_enabled', 'welcome_message')
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def webhook_url_display(self, obj):
        """顯示動態生成的 Webhook URL"""
        if obj and obj.company:
            webhook_url = obj.dynamic_webhook_url
            from django.utils.html import format_html
            return format_html(
                '<div style="background: #f8f9fa; padding: 10px; border-left: 4px solid #007cba; margin: 5px 0;">'
                '<code>{}</code>'
                '<button type="button" class="btn btn-sm btn-outline-primary ml-2" onclick="copyToClipboard(\'{}\')" style="margin-left: 10px;">'
                '📋 複製'
                '</button>'
                '<div style="font-size: 0.85em; color: #666; margin-top: 5px;">'
                '<i class="fas fa-sync-alt"></i> 此網址根據系統網域設定即時生成，不需手動更新'
                '</div>'
                '</div>',
                webhook_url, webhook_url
            )
        return "-"
    webhook_url_display.short_description = 'Webhook URL'
    
    class Media:
        js = ()  # 移除外部 JavaScript 文件引用
    
    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path('liff-management/', self.admin_site.admin_view(self.liff_management_view), name='line_linebotconfig_liff_management'),
        ]
        return custom_urls + urls
    
    def liff_management_view(self, request):
        """LIFF 管理頁面"""
        from django.shortcuts import redirect
        return redirect('/admin/liff-management/')
    
    def booking_url_display(self, obj):
        """顯示預約網址"""
        if obj and obj.company:
            url = obj.booking_url
            is_liff = bool(obj.liff_app_id)
            title = "預約網址 (LIFF)" if is_liff else "預約網址 (備援 Web)"
            alert_class = "" if is_liff else '<div class="alert alert-warning mt-2 small"><i class="fas fa-exclamation-triangle"></i> 未設定 LIFF ID，正使用 Web 備援網址</div>'
            
            return format_html(
                '<div style="margin-bottom: 10px;">'
                '<strong>🔗 {}:</strong><br>'
                '<a href="{}" target="_blank" style="color: #007cba; word-break: break-all;">{}</a><br>'
                '<button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard(\'{}\')">📋 複製網址</button>'
                '{}'
                '</div>',
                title, url, url, url, format_html(alert_class) if alert_class else ""
            )
        return "-"
    booking_url_display.short_description = '預約網址'
    
    def member_url_display(self, obj):
        """顯示會員中心網址"""
        if obj and obj.company:
            url = obj.member_url
            is_liff = bool(obj.liff_app_id)
            title = "會員中心 (LIFF)" if is_liff else "會員中心 (備援 Web)"
            
            return format_html(
                '<div style="margin-bottom: 10px;">'
                '<strong>👤 {}:</strong><br>'
                '<a href="{}" target="_blank" style="color: #007cba; word-break: break-all;">{}</a><br>'
                '<button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard(\'{}\')">📋 複製網址</button>'
                '</div>',
                title, url, url, url
            )
        return "-"
    member_url_display.short_description = '會員中心網址'
    
    def profile_url_display(self, obj):
        """顯示個人資料網址"""
        if obj and obj.company:
            url = obj.profile_url
            is_liff = bool(obj.liff_app_id)
            title = "個人資料 (LIFF)" if is_liff else "個人資料 (備援 Web)"
            
            return format_html(
                '<div style="margin-bottom: 10px;">'
                '<strong>📝 {}:</strong><br>'
                '<a href="{}" target="_blank" style="color: #007cba; word-break: break-all;">{}</a><br>'
                '<button type="button" class="btn btn-sm btn-outline-primary mt-1" onclick="copyToClipboard(\'{}\')">📋 複製網址</button>'
                '</div>',
                title, url, url, url
            )
        return "-"
    profile_url_display.short_description = '個人資料網址'
    
    def get_queryset(self, request):
        """根據用戶權限過濾集團"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        # 這裡需要實現基於用戶權限的集團過濾
        return qs
    
    class Media:
        js = ('admin/js/url_management.js',)

@admin.register(AutoReplyRule)
class AutoReplyRuleAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'trigger_type', 'trigger_content_short', 'reply_type', 'has_image', 'is_active', 'priority']
    list_filter = ['company', 'trigger_type', 'reply_type', 'is_active']
    search_fields = ['name', 'trigger_content', 'reply_content']
    list_editable = ['is_active', 'priority']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('company', 'name', 'is_active', 'priority')
        }),
        ('觸發條件', {
            'fields': ('trigger_type', 'trigger_content'),
            'description': '關鍵字用逗號分隔，例如：預約,booking,約時間'
        }),
        ('回覆設定', {
            'fields': ('reply_type', 'reply_content'),
            'description': '''
            回覆類型說明：
            • 文字訊息：直接輸入文字內容
            • 圖片訊息：使用下方的圖片上傳功能，或填入回覆內容
            • 貼圖訊息：JSON 格式 {"package_id": "446", "sticker_id": "1988"}
            • LIFF 連結：輸入完整的 LIFF URL
            • 快速回覆：JSON 格式 [{"label": "預約", "text": "我要預約"}]
            • 輪播訊息：JSON 格式的輪播卡片
            • Flex 訊息：LINE Flex Message JSON 格式 (選擇此類型時會出現輔助工具)
            • 互動式圖片：Imagemap Message，填入範本 ID 或完整 JSON
            '''
        }),
        ('圖片設定 (圖片訊息專用)', {
            'fields': ('reply_image', 'reply_image_url'),
            'description': '''
            🖼️ 圖片訊息專用設定：
            • 直接上傳圖片：選擇圖片檔案，系統會自動填入網址
            • 或手動填入外部圖片網址
            • 優先使用上傳的圖片，如果沒有則使用網址
            • 如果都沒有，則使用回覆內容中的設定
            '''
        }),
    )
    
    class Media:
        js = ('admin/js/reply_image_admin.js', 'admin/js/flex_message_helper.js')
    
    def trigger_content_short(self, obj):
        return obj.trigger_content[:30] + '...' if len(obj.trigger_content) > 30 else obj.trigger_content
    trigger_content_short.short_description = '觸發內容'
    
    def has_image(self, obj):
        if obj.reply_image:
            return "📁 已上傳"
        elif obj.reply_image_url:
            return "🔗 外部網址"
        else:
            return "❌ 無圖片"
    has_image.short_description = '圖片狀態'
    
    def get_queryset(self, request):
        """根據用戶權限過濾集團"""
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        # 這裡需要實現基於用戶權限的集團過濾
        return qs


@admin.register(SystemConfig)
class SystemConfigAdmin(admin.ModelAdmin):
    list_display = ['name', 'environment', 'base_url_display', 'is_active', 'created_at']
    list_filter = ['environment', 'is_active', 'created_at']
    search_fields = ['name', 'domain', 'server_ip']
    list_editable = ['is_active']
    
    fieldsets = (
        ('基本設定', {
            'fields': ('name', 'environment', 'is_active')
        }),
        ('網域設定', {
            'fields': ('domain', 'use_https'),
            'description': '設定網域和協議'
        }),
        ('伺服器設定', {
            'fields': ('server_ip', 'port'),
            'description': '如果沒有設定網域，將使用伺服器 IP 和端口'
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at']
    
    def base_url_display(self, obj):
        """顯示生成的 Base URL"""
        if obj.base_url:
            return format_html(
                '<div style="margin-bottom: 10px;">'
                f'<strong>{obj.base_url}</strong>'
                '</div>'
            )
        return "-"
    base_url_display.short_description = "生成的 Base URL"


@admin.register(StickerPack)
class StickerPackAdmin(admin.ModelAdmin):
    list_display = ['name', 'package_id', 'sticker_count', 'is_active']
    list_filter = ['is_active']
    search_fields = ['name', 'package_id']
    list_editable = ['is_active']
    
    def sticker_count(self, obj):
        return obj.stickers.count()
    sticker_count.short_description = '貼圖數量'

@admin.register(StickerItem)
class StickerItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'pack', 'sticker_id', 'preview_image']
    list_filter = ['pack']
    search_fields = ['name', 'sticker_id']
    
    def preview_image(self, obj):
        if obj.preview_url:
            return f'<img src="{obj.preview_url}" style="max-height: 50px;">'
        return "無預覽"
    preview_image.allow_tags = True
    preview_image.short_description = '預覽'


class ImagemapAreaInline(admin.TabularInline):
    """Imagemap 區域內嵌編輯"""
    model = ImagemapArea
    extra = 1
    fields = ['name', 'action_type', 'x', 'y', 'width', 'height', 'action_uri', 'action_text', 'action_data', 'is_active', 'sort_order']
    ordering = ['sort_order']


@admin.register(ImagemapTemplate)
class ImagemapTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'base_width', 'base_height', 'area_count', 'is_active', 'created_at']
    list_filter = ['company', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'alt_text']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ImagemapAreaInline]
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('company', 'name', 'description', 'is_active')
        }),
        ('圖片設定', {
            'fields': ('base_image', 'base_image_url', 'base_width', 'base_height', 'alt_text'),
            'description': '''
            📋 Imagemap 圖片設定說明：
            • 基礎圖片：上傳 1040px 寬的圖片，系統會自動處理
            • 圖片網址：或填入外部圖片 URL（不含尺寸和副檔名）
            • 基礎高度：必須填寫圖片的實際高度
            • LINE 需要 5 種尺寸：240, 300, 460, 700, 1040px 寬
            '''
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def area_count(self, obj):
        """顯示互動區域數量"""
        return obj.areas.filter(is_active=True).count()
    area_count.short_description = '互動區域'
    
    class Media:
        js = ('admin/js/reply_image_admin.js', 'admin/js/imagemap_helper.js')


@admin.register(ImagemapArea)
class ImagemapAreaAdmin(admin.ModelAdmin):
    list_display = ['template', 'name', 'action_type', 'x', 'y', 'width', 'height', 'is_active', 'sort_order']
    list_filter = ['template__company', 'template', 'action_type', 'is_active']
    search_fields = ['name', 'action_uri', 'action_text', 'action_data']
    list_editable = ['is_active', 'sort_order']
    ordering = ['template', 'sort_order']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('template', 'name', 'is_active', 'sort_order')
        }),
        ('區域座標', {
            'fields': ('x', 'y', 'width', 'height'),
            'description': '座標以 1040px 寬度為基準，左上角為 (0,0)'
        }),
        ('動作設定', {
            'fields': ('action_type', 'action_uri', 'action_text', 'action_data'),
            'description': '''
            動作類型說明：
            • 開啟網址：填寫 action_uri
            • 發送訊息：填寫 action_text
            • Postback：填寫 action_data
            '''
        }),
    )


class RichMenuAreaInline(admin.TabularInline):
    """Rich Menu 區域內嵌編輯"""
    model = RichMenuArea
    extra = 1
    fields = ['name', 'action_type', 'x', 'y', 'width', 'height', 'action_data', 'action_text', 'action_uri', 'is_active', 'sort_order']
    ordering = ['sort_order']


@admin.register(RichMenu)
class RichMenuAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'chat_bar_text', 'size_type', 'area_count', 'is_default', 'is_active', 'sync_status', 'created_at']
    list_filter = ['company', 'size_type', 'is_default', 'is_active', 'created_at']
    search_fields = ['name', 'chat_bar_text']
    readonly_fields = ['line_rich_menu_id', 'created_at', 'updated_at']
    inlines = [RichMenuAreaInline]
    actions = ['sync_to_line', 'set_as_default', 'unset_from_line', 'unset_default', 'download_image', 'bulk_set_for_users', 'sync_from_line']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('company', 'name', 'chat_bar_text', 'is_active', 'is_default')
        }),
        ('圖片設定', {
            'fields': ('size_type', 'menu_image', 'menu_image_url', 'width', 'height'),
            'description': '''
            📋 Rich Menu 圖片設定說明：
            • 全版面：2500x1686 像素
            • 半版面：2500x843 像素
            • 圖片格式：JPG 或 PNG，檔案大小不超過 1MB
            • 建議使用高解析度圖片以確保在各種裝置上的顯示品質
            '''
        }),
        ('LINE API 狀態', {
            'fields': ('line_rich_menu_id',),
            'classes': ('collapse',)
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def area_count(self, obj):
        """顯示互動區域數量"""
        return obj.areas.filter(is_active=True).count()
    area_count.short_description = '互動區域'
    
    def sync_status(self, obj):
        """顯示同步狀態"""
        if obj.line_rich_menu_id:
            return "✅ 已同步"
        return "❌ 未同步"
    sync_status.short_description = 'LINE 同步狀態'
    
    def sync_to_line(self, request, queryset):
        """同步到 LINE（更新模式）"""
        from .services import RichMenuService
        success_count = 0
        update_count = 0
        create_count = 0
        
        for rich_menu in queryset:
            try:
                service = RichMenuService(rich_menu.company)
                
                # 記錄是否為預設選單（在刪除舊的之前記錄）
                was_default = rich_menu.is_default
                
                # 檢查是否為更新還是新增
                if rich_menu.line_rich_menu_id:
                    self.message_user(request, f'🔄 更新 {rich_menu.name} (刪除舊版本並重新建立)', level='INFO')
                    update_count += 1
                else:
                    self.message_user(request, f'🆕 新增 {rich_menu.name} 到 LINE', level='INFO')
                    create_count += 1
                
                service.create_rich_menu(rich_menu)
                
                # 如果原本是預設選單，同步後自動設為預設
                if was_default:
                    try:
                        service.set_default_rich_menu(rich_menu.line_rich_menu_id)
                        self.message_user(request, f'✅ {rich_menu.name} 已自動設為預設選單', level='INFO')
                    except Exception as e:
                        self.message_user(request, f'⚠️ {rich_menu.name} 同步成功但設為預設選單失敗: {str(e)}', level='WARNING')
                
                success_count += 1
                
            except Exception as e:
                self.message_user(request, f'❌ 同步 {rich_menu.name} 失敗: {str(e)}', level='ERROR')
        
        if success_count > 0:
            summary = f'✅ 成功同步 {success_count} 個 Rich Menu 到 LINE'
            if update_count > 0:
                summary += f' (更新 {update_count} 個'
            if create_count > 0:
                summary += f', 新增 {create_count} 個' if update_count > 0 else f' (新增 {create_count} 個'
            if update_count > 0 or create_count > 0:
                summary += ')'
            
            self.message_user(request, summary)
    sync_to_line.short_description = "🔄 同步到 LINE (已存在的會先刪除再重新建立)"
    
    def set_as_default(self, request, queryset):
        """設為預設選單"""
        from .services import RichMenuService
        import requests
        
        for rich_menu in queryset:
            if rich_menu.line_rich_menu_id:
                try:
                    service = RichMenuService(rich_menu.company)
                    
                    # 首先檢查圖片是否已上傳
                    try:
                        service.download_rich_menu_image(rich_menu.line_rich_menu_id)
                        self.message_user(request, f'✅ {rich_menu.name} 圖片已存在')
                    except:
                        # 圖片不存在，需要重新上傳
                        self.message_user(request, f'⚠️ {rich_menu.name} 圖片不存在，正在重新上傳...')
                        
                        if rich_menu.menu_image:
                            # 使用本地圖片
                            try:
                                with open(f"media/{rich_menu.menu_image}", 'rb') as f:
                                    image_data = f.read()
                                service._upload_rich_menu_image(rich_menu.line_rich_menu_id, image_data)
                                self.message_user(request, f'✅ {rich_menu.name} 已重新上傳本地圖片')
                            except Exception as e:
                                self.message_user(request, f'❌ {rich_menu.name} 上傳本地圖片失敗: {str(e)}', level='ERROR')
                                continue
                                
                        elif rich_menu.menu_image_url:
                            # 使用外部圖片 URL（直接傳入 URL）
                            try:
                                service._upload_rich_menu_image(rich_menu.line_rich_menu_id, rich_menu.menu_image_url)
                                self.message_user(request, f'✅ {rich_menu.name} 已重新上傳外部圖片')
                            except Exception as e:
                                self.message_user(request, f'❌ {rich_menu.name} 上傳外部圖片失敗: {str(e)}', level='ERROR')
                                continue
                        else:
                            self.message_user(request, f'❌ {rich_menu.name} 沒有可用的圖片來源', level='ERROR')
                            continue
                    
                    # 現在設為預設
                    service.set_default_rich_menu(rich_menu.line_rich_menu_id)
                    self.message_user(request, f'✅ {rich_menu.name} 已設為預設選單')
                    
                except Exception as e:
                    self.message_user(request, f'❌ 設定 {rich_menu.name} 為預設選單失敗: {str(e)}', level='ERROR')
            else:
                self.message_user(request, f'⚠️ {rich_menu.name} 尚未同步到 LINE，請先同步', level='WARNING')
    set_as_default.short_description = "設為預設 Rich Menu"
    
    def unset_from_line(self, request, queryset):
        """從 LINE 移除"""
        from .services import RichMenuService
        for rich_menu in queryset:
            if rich_menu.line_rich_menu_id:
                try:
                    service = RichMenuService(rich_menu.company)
                    service.delete_rich_menu(rich_menu)
                    self.message_user(request, f'{rich_menu.name} 已從 LINE 移除')
                except Exception as e:
                    self.message_user(request, f'移除 {rich_menu.name} 失敗: {str(e)}', level='ERROR')
    unset_from_line.short_description = "從 LINE 移除選中的 Rich Menu"
    
    def unset_default(self, request, queryset):
        """取消預設 Rich Menu"""
        from .services import RichMenuService
        # 只需要一個公司的服務即可
        if queryset.exists():
            company = queryset.first().company
            try:
                service = RichMenuService(company)
                service.unset_default_rich_menu()
                
                # 更新資料庫狀態
                RichMenu.objects.filter(company=company).update(is_default=False)
                
                self.message_user(request, '已取消所有預設 Rich Menu')
            except Exception as e:
                self.message_user(request, f'取消預設 Rich Menu 失敗: {str(e)}', level='ERROR')
    unset_default.short_description = "取消預設 Rich Menu (所有用戶)"
    
    def download_image(self, request, queryset):
        """下載 Rich Menu 圖片"""
        from .services import RichMenuService
        from django.http import HttpResponse
        
        for rich_menu in queryset:
            if rich_menu.line_rich_menu_id:
                try:
                    service = RichMenuService(rich_menu.company)
                    image_data = service.download_rich_menu_image(rich_menu.line_rich_menu_id)
                    
                    # 這裡可以儲存圖片或提供下載
                    self.message_user(request, f'已下載 {rich_menu.name} 的圖片 ({len(image_data)} bytes)')
                except Exception as e:
                    self.message_user(request, f'下載 {rich_menu.name} 圖片失敗: {str(e)}', level='ERROR')
            else:
                self.message_user(request, f'{rich_menu.name} 尚未同步到 LINE', level='WARNING')
    download_image.short_description = "從 LINE 下載 Rich Menu 圖片"
    
    def bulk_set_for_users(self, request, queryset):
        """為指定用戶批次設置 Rich Menu"""
        # 這個功能需要用戶選擇目標用戶，可以在後續實現更複雜的介面
        self.message_user(request, '批次用戶設置功能開發中，請使用「設為預設 Rich Menu」功能', level='INFO')
    bulk_set_for_users.short_description = "為指定用戶批次設置 Rich Menu (開發中)"
    
    def sync_from_line(self, request, queryset):
        """從 LINE 同步 Rich Menu (檢測官方後台建立的新選單)"""
        from .services import RichMenuService
        from django.core.files.base import ContentFile
        
        # 使用第一個選中項目的公司，或使用預設公司
        if queryset.exists():
            company = queryset.first().company
        else:
            from core.models import Company
            company = Company.objects.first()
            
        if not company:
            self.message_user(request, '找不到公司資料', level='ERROR')
            return
            
        try:
            service = RichMenuService(company)
            
            # 獲取 LINE 上所有的 Rich Menu
            rich_menus_data = service.get_rich_menu_list()
            line_menus = rich_menus_data.get('richmenus', [])
            
            # 獲取本地已有的 Rich Menu ID
            existing_ids = set(RichMenu.objects.filter(
                company=company,
                line_rich_menu_id__isnull=False
            ).values_list('line_rich_menu_id', flat=True))
            
            # 找出新的 Rich Menu
            new_menus = [menu for menu in line_menus if menu['richMenuId'] not in existing_ids]
            
            if not new_menus:
                self.message_user(request, f'沒有發現新的 Rich Menu (LINE 上共 {len(line_menus)} 個，本地已有 {len(existing_ids)} 個)')
                return
            
            # 匯入新的 Rich Menu
            imported_count = 0
            for menu in new_menus:
                try:
                    rich_menu_id = menu['richMenuId']
                    name = menu.get('name', '從 LINE 匯入')
                    
                    # 獲取詳細配置
                    menu_content = service.get_rich_menu_content(rich_menu_id)
                    
                    # 下載圖片
                    image_data = service.download_rich_menu_image(rich_menu_id)
                    
                    # 建立 Rich Menu 記錄
                    rich_menu = RichMenu.objects.create(
                        company=company,
                        name=f"{name} (從 LINE 匯入)",
                        chat_bar_text=menu_content.get('chatBarText', '選單'),
                        size_type='full' if menu_content.get('size', {}).get('height', 0) > 1000 else 'half',
                        width=menu_content.get('size', {}).get('width', 2500),
                        height=menu_content.get('size', {}).get('height', 1686),
                        line_rich_menu_id=rich_menu_id,
                        is_active=True,
                        is_default=False
                    )
                    
                    # 儲存圖片
                    filename = f'imported_rich_menu_{rich_menu_id}.jpg'
                    rich_menu.menu_image.save(
                        filename,
                        ContentFile(image_data),
                        save=True
                    )
                    
                    # 建立互動區域
                    areas = menu_content.get('areas', [])
                    for i, area in enumerate(areas):
                        bounds = area.get('bounds', {})
                        action = area.get('action', {})
                        
                        area_name = f'區域 {i+1}'
                        action_type = action.get('type', 'message')
                        
                        # 根據動作類型設定相應欄位
                        action_data = action.get('data', '') if action_type == 'postback' else None
                        action_text = action.get('text', '') if action_type == 'message' else None
                        action_uri = action.get('uri', '') if action_type == 'uri' else None
                        
                        RichMenuArea.objects.create(
                            rich_menu=rich_menu,
                            name=area_name,
                            action_type=action_type,
                            x=bounds.get('x', 0),
                            y=bounds.get('y', 0),
                            width=bounds.get('width', 100),
                            height=bounds.get('height', 100),
                            action_data=action_data,
                            action_text=action_text,
                            action_uri=action_uri,
                            is_active=True,
                            sort_order=i + 1
                        )
                    
                    imported_count += 1
                    self.message_user(request, f'✅ 成功匯入: {name} (包含 {len(areas)} 個互動區域)')
                    
                except Exception as e:
                    self.message_user(request, f'❌ 匯入 {menu.get("name", "未知")} 失敗: {str(e)}', level='ERROR')
            
            if imported_count > 0:
                self.message_user(request, f'🎉 成功從 LINE 匯入 {imported_count} 個新的 Rich Menu！')
            else:
                self.message_user(request, '沒有成功匯入任何 Rich Menu', level='WARNING')
                
        except Exception as e:
            self.message_user(request, f'同步失敗: {str(e)}', level='ERROR')
    
    sync_from_line.short_description = "🔄 從 LINE 同步新的 Rich Menu (檢測官方後台建立的)"
    
    def get_form(self, request, obj=None, **kwargs):
        """自訂表單，添加網址快速設定"""
        form = super().get_form(request, obj, **kwargs)
        
        # 為動作網址欄位添加幫助文字
        if 'action_uri' in form.base_fields:
            company = obj.company if obj else None
            if company:
                # 檢查是否有 LIFF App ID
                liff_app_id = obj.liff_app_id if obj else None
                if liff_app_id:
                    # 使用 LIFF 網址
                    help_text = f'''
                    <div class="mt-2">
                        <strong>🔗 常用網址快速設定 (LIFF)：</strong><br>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('https://liff.line.me/{liff_app_id}?page=booking')">📅 預約網址</button>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('https://liff.line.me/{liff_app_id}?page=appointments')">👤 會員中心</button>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('https://liff.line.me/{liff_app_id}?page=profile')">📝 個人資料</button>
                        <div class="alert alert-success mt-2">
                            <i class="fas fa-check-circle"></i> 使用 LIFF 網址，適合在 LINE 環境中使用
                        </div>
                    </div>
                    '''
                else:
                    # 使用 ngrok 網址作為備用
                    base_url = getattr(settings, 'BASE_URL', 'http://localhost:8000')
                    help_text = f'''
                    <div class="mt-2">
                        <strong>🔗 常用網址快速設定 (備用)：</strong><br>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('{base_url}/liff/{company.code}/booking/')">📅 預約網址</button>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('{base_url}/liff/{company.code}/appointments/')">👤 會員中心</button>
                        <button type="button" class="btn btn-sm btn-outline-info mt-1" onclick="setActionUrl('{base_url}/liff/{company.code}/profile/')">📝 個人資料</button>
                        <div class="alert alert-warning mt-2">
                            <i class="fas fa-exclamation-triangle"></i> 建議設定 LIFF App ID 以使用正式的 LIFF 網址
                        </div>
                    </div>
                    '''
                form.base_fields['action_uri'].help_text = help_text
        
        return form
    
    class Media:
        js = ('admin/js/reply_image_admin.js', 'admin/js/rich_menu_helper.js', 'admin/js/rich_menu_image_auto_url.js', 'admin/js/rich_menu_visual_editor.js', 'admin/js/url_management.js')


@admin.register(RichMenuArea)
class RichMenuAreaAdmin(admin.ModelAdmin):
    list_display = ['rich_menu', 'name', 'action_type', 'x', 'y', 'width', 'height', 'is_active', 'sort_order']
    list_filter = ['rich_menu__company', 'rich_menu', 'action_type', 'is_active']
    search_fields = ['name', 'action_data', 'action_text', 'action_uri']
    list_editable = ['is_active', 'sort_order']
    ordering = ['rich_menu', 'sort_order']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('rich_menu', 'name', 'is_active', 'sort_order')
        }),
        ('區域座標', {
            'fields': ('x', 'y', 'width', 'height'),
            'description': '座標相對於 Rich Menu 圖片尺寸，左上角為 (0,0)'
        }),
        ('動作設定', {
            'fields': ('action_type', 'action_data', 'action_text', 'action_uri'),
            'description': '''
            動作類型說明：
            • Postback：填寫 action_data
            • 發送訊息：填寫 action_text
            • 開啟網址：填寫 action_uri
            • 日期時間選擇器：填寫 action_data 和下方的日期時間設定
            '''
        }),
        ('日期時間選擇器設定', {
            'fields': ('datetime_mode', 'datetime_initial', 'datetime_max', 'datetime_min'),
            'classes': ('collapse',),
            'description': '僅當動作類型為「日期時間選擇器」時需要設定'
        }),
    )


class RichMenuTemplateAreaInline(admin.TabularInline):
    """範本互動區域內嵌編輯"""
    model = RichMenuTemplateArea
    extra = 1
    fields = ['name', 'action_type', 'x', 'y', 'width', 'height', 'action_data', 'action_text', 'action_uri', 'is_active', 'sort_order']
    ordering = ['sort_order']


@admin.register(RichMenuTemplate)
class RichMenuTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'size_type', 'area_count', 'is_featured', 'download_count', 'template_preview', 'is_active', 'created_at']
    list_filter = ['category', 'size_type', 'is_featured', 'is_active', 'created_at']
    search_fields = ['name', 'description', 'design_tags', 'designer']
    list_editable = ['is_featured', 'is_active']
    readonly_fields = ['download_count', 'created_at', 'updated_at']
    inlines = [RichMenuTemplateAreaInline]
    actions = ['clone_to_rich_menu', 'export_template']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'category', 'description', 'size_type')
        }),
        ('圖片檔案', {
            'fields': ('template_image', 'template_image_url', 'preview_image'),
            'description': '''
            📋 圖片上傳說明：
            • 範本圖片：完整的 Rich Menu 圖片 (2500x1686 或 2500x843)
            • 範本圖片網址：上傳圖片後會自動生成，或手動填入外部網址
            • 預覽圖片：可選，用於縮圖顯示，建議 300x200 左右
            • 格式：JPG 或 PNG，檔案大小不超過 1MB
            '''
        }),
        ('設計資訊', {
            'fields': ('designer', 'design_tags', 'recommended_layout'),
            'classes': ('collapse',)
        }),
        ('狀態設定', {
            'fields': ('is_featured', 'is_active', 'download_count')
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def template_preview(self, obj):
        """顯示範本預覽"""
        if obj.get_preview_image_url:
            return f'<img src="{obj.get_preview_image_url}" style="max-height: 60px; max-width: 100px; border-radius: 4px;">'
        return "無預覽"
    template_preview.allow_tags = True
    template_preview.short_description = '預覽'
    
    def area_count(self, obj):
        """顯示互動區域數量"""
        return obj.template_areas.filter(is_active=True).count()
    area_count.short_description = '互動區域'
    
    def clone_to_rich_menu(self, request, queryset):
        """複製範本為 Rich Menu"""
        from core.models import Company
        
        for template in queryset:
            try:
                # 假設使用第一個公司，實際使用時可能需要讓用戶選擇
                company = Company.objects.first()
                
                # 建立新的 Rich Menu
                rich_menu = RichMenu.objects.create(
                    company=company,
                    name=f"{template.name} (複製)",
                    chat_bar_text="選單",
                    size_type=template.size_type,
                    width=template.width,
                    height=template.height,
                    menu_image_url=template.get_template_image_url,
                    is_active=True,
                    is_default=False
                )
                
                # 複製互動區域
                for template_area in template.template_areas.filter(is_active=True):
                    RichMenuArea.objects.create(
                        rich_menu=rich_menu,
                        name=template_area.name,
                        action_type=template_area.action_type,
                        x=template_area.x,
                        y=template_area.y,
                        width=template_area.width,
                        height=template_area.height,
                        action_data=template_area.action_data,
                        action_text=template_area.action_text,
                        action_uri=template_area.action_uri,
                        datetime_mode=template_area.datetime_mode,
                        datetime_initial=template_area.datetime_initial,
                        datetime_max=template_area.datetime_max,
                        datetime_min=template_area.datetime_min,
                        is_active=True,
                        sort_order=template_area.sort_order
                    )
                
                self.message_user(request, f'已將範本「{template.name}」複製為 Rich Menu「{rich_menu.name}」')
                
            except Exception as e:
                self.message_user(request, f'複製範本「{template.name}」失敗: {str(e)}', level='ERROR')
    clone_to_rich_menu.short_description = "複製選中的範本為 Rich Menu"
    
    def export_template(self, request, queryset):
        """匯出範本配置"""
        import json
        from django.http import JsonResponse
        
        templates_data = []
        for template in queryset:
            template_data = {
                'name': template.name,
                'category': template.category,
                'description': template.description,
                'size_type': template.size_type,
                'template_image_url': template.get_template_image_url,
                'designer': template.designer,
                'design_tags': template.design_tags,
                'recommended_layout': template.recommended_layout,
                'areas': []
            }
            
            for area in template.template_areas.filter(is_active=True).order_by('sort_order'):
                area_data = {
                    'name': area.name,
                    'action_type': area.action_type,
                    'x': area.x,
                    'y': area.y,
                    'width': area.width,
                    'height': area.height,
                    'action_data': area.action_data,
                    'action_text': area.action_text,
                    'action_uri': area.action_uri,
                    'sort_order': area.sort_order
                }
                template_data['areas'].append(area_data)
            
            templates_data.append(template_data)
        
        self.message_user(request, f'已匯出 {len(templates_data)} 個範本的配置資料')
    export_template.short_description = "匯出範本配置"
    
    class Media:
        js = ('admin/js/reply_image_admin.js', 'admin/js/rich_menu_template_auto_url.js', 'admin/js/rich_menu_template_visual_editor.js')


# 通知相關 Admin
@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'notification_type', 'channel', 'is_active', 'created_at']
    list_filter = ['notification_type', 'channel', 'is_active', 'created_at']
    search_fields = ['name', 'subject', 'content']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'notification_type', 'channel', 'is_active')
        }),
        ('內容設定', {
            'fields': ('subject', 'content')
        }),
        ('時間資訊', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = ['template', 'recipient_type', 'recipient_email', 'status', 'created_at', 'sent_at']
    list_filter = ['status', 'recipient_type', 'template__notification_type', 'template__channel', 'created_at']
    search_fields = ['recipient_email', 'recipient_phone', 'subject', 'content']
    readonly_fields = ['created_at', 'sent_at', 'delivered_at']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('template', 'recipient_type', 'recipient_id', 'recipient_email', 'recipient_phone')
        }),
        ('內容資訊', {
            'fields': ('subject', 'content')
        }),
        ('狀態資訊', {
            'fields': ('status', 'error_message', 'sent_at', 'delivered_at')
        }),
        ('關聯資訊', {
            'fields': ('appointment', 'company')
        }),
        ('時間資訊', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )


@admin.register(NotificationSettings)
class NotificationSettingsAdmin(admin.ModelAdmin):
    list_display = ['company', 'email_enabled', 'line_bot_enabled', 'sms_enabled', 'updated_at']
    list_filter = ['email_enabled', 'line_bot_enabled', 'sms_enabled', 'created_at']
    search_fields = ['company__name']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('基本設定', {
            'fields': ('company',)
        }),
        ('Email 設定', {
            'fields': ('email_enabled', 'email_smtp_host', 'email_smtp_port', 'email_username', 'email_password', 'email_use_tls'),
            'classes': ('collapse',)
        }),
        ('LINE Bot 設定', {
            'fields': ('line_bot_enabled', 'line_bot_channel_access_token'),
            'classes': ('collapse',)
        }),
        ('簡訊設定', {
            'fields': ('sms_enabled', 'sms_api_key', 'sms_api_url'),
            'classes': ('collapse',)
        }),
        ('通知偏好', {
            'fields': ('notify_appointment_created', 'notify_appointment_modified', 'notify_appointment_cancelled', 
                      'notify_appointment_reminder', 'notify_birthday_wish', 'notify_promotion'),
            'classes': ('collapse',)
        }),
        ('提醒時間設定', {
            'fields': ('reminder_1day', 'reminder_2hours'),
            'classes': ('collapse',)
        }),
        ('時間資訊', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )