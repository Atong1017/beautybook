import os
import time
from django.db import models
from django.contrib.auth.models import User
from core.models import Branch, Customer, Appointment

# 導入通知模型
from .notification_models import NotificationTemplate, NotificationLog, NotificationSettings

def rich_menu_template_upload_path(instance, filename):
    """自訂 Rich Menu Template 上傳路徑，確保檔名不會太長"""
    # 取得檔案副檔名
    ext = filename.split('.')[-1].lower()
    # 生成簡短的檔名
    timestamp = str(int(time.time()))[-8:]  # 取最後8位時間戳
    new_filename = f"rm_{timestamp}.{ext}"
    return f"rm_tpl/{new_filename}"

def rich_menu_template_preview_upload_path(instance, filename):
    """自訂 Rich Menu Template 預覽圖上傳路徑"""
    ext = filename.split('.')[-1].lower()
    timestamp = str(int(time.time()))[-8:]
    new_filename = f"prev_{timestamp}.{ext}"
    return f"rm_tpl/prev/{new_filename}"

class LineUser(models.Model):
    """LINE用戶模型 - 按集團管理"""
    line_user_id = models.CharField(max_length=100, verbose_name="LINE用戶ID")
    display_name = models.CharField(max_length=100, verbose_name="顯示名稱")
    picture_url = models.URLField(blank=True, null=True, verbose_name="頭像網址")
    status_message = models.TextField(blank=True, null=True, verbose_name="狀態訊息")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, null=True, blank=True, verbose_name="關聯客戶")
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, null=True, blank=True, verbose_name="所屬集團")
    preferred_branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="偏好分店")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    
    # LIFF 相關欄位
    access_token = models.TextField(blank=True, null=True, verbose_name="Access Token", help_text="用於調用 LINE API")
    id_token = models.TextField(blank=True, null=True, verbose_name="ID Token", help_text="用於身份驗證")
    token_verified = models.BooleanField(default=False, verbose_name="Token 已驗證", help_text="是否已通過後端驗證")
    token_expires_at = models.DateTimeField(blank=True, null=True, verbose_name="Token 過期時間")
    last_liff_login = models.DateTimeField(blank=True, null=True, verbose_name="最後 LIFF 登入時間")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")

    class Meta:
        verbose_name = "LINE用戶"
        verbose_name_plural = "LINE用戶"
        ordering = ['-created_at']
        # 同一個 LINE 用戶在每個集團只能有一個記錄
        unique_together = ['line_user_id', 'company']

    def __str__(self):
        return f"{self.display_name} ({self.line_user_id})"


class LineMessage(models.Model):
    """LINE訊息記錄"""
    MESSAGE_TYPE_CHOICES = [
        ('text', '文字訊息'),
        ('image', '圖片訊息'),
        ('sticker', '貼圖訊息'),
        ('location', '位置訊息'),
        ('postback', 'Postback'),
        ('follow', '加好友'),
        ('unfollow', '取消好友'),
    ]
    
    line_user = models.ForeignKey(LineUser, on_delete=models.CASCADE, verbose_name="LINE用戶")
    message_type = models.CharField(max_length=20, choices=MESSAGE_TYPE_CHOICES, verbose_name="訊息類型")
    message_text = models.TextField(blank=True, null=True, verbose_name="訊息內容")
    message_data = models.JSONField(default=dict, verbose_name="訊息資料")
    is_from_user = models.BooleanField(default=True, verbose_name="是否來自用戶")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")

    class Meta:
        verbose_name = "LINE訊息"
        verbose_name_plural = "LINE訊息"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.line_user.display_name} - {self.get_message_type_display()}"
    
    def get_image_url(self):
        """獲取圖片訊息的完整 URL"""
        if self.message_type == 'image':
            # 用戶傳給我們的圖片（本地路徑）
            if self.message_data.get('image_path'):
                from django.conf import settings
                return f"{settings.MEDIA_URL}{self.message_data['image_path']}"
            # 我們發送給用戶的圖片（外部 URL）
            elif self.message_data.get('original_content_url'):
                return self.message_data['original_content_url']
        return None
    
    def has_image(self):
        """檢查是否有圖片"""
        if self.message_type == 'image':
            return (self.message_data.get('image_path') or 
                    self.message_data.get('original_content_url'))
        return False


class LineAppointment(models.Model):
    """LINE預約記錄"""
    STATUS_CHOICES = [
        ('pending', '待確認'),
        ('confirmed', '已確認'),
        ('cancelled', '已取消'),
        ('completed', '已完成'),
    ]
    
    line_user = models.ForeignKey(LineUser, on_delete=models.CASCADE, verbose_name="LINE用戶")
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, null=True, blank=True, verbose_name="關聯預約")
    service_name = models.CharField(max_length=200, verbose_name="服務名稱")
    appointment_date = models.DateField(verbose_name="預約日期")
    appointment_time = models.TimeField(verbose_name="預約時間")
    customer_name = models.CharField(max_length=100, verbose_name="客戶姓名")
    customer_phone = models.CharField(max_length=20, verbose_name="客戶電話")
    notes = models.TextField(blank=True, null=True, verbose_name="備註")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="狀態")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")

    class Meta:
        verbose_name = "LINE預約"
        verbose_name_plural = "LINE預約"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.customer_name} - {self.service_name} ({self.appointment_date})"


class LineBotConfig(models.Model):
    """LINE Bot配置 - 按集團配置"""
    company = models.OneToOneField('core.Company', on_delete=models.CASCADE, null=True, blank=True, verbose_name="所屬集團")
    bot_name = models.CharField(max_length=100, verbose_name="Bot名稱", help_text="例如：美麗佳人集團Bot")
    channel_id = models.CharField(max_length=100, verbose_name="Channel ID")
    channel_secret = models.CharField(max_length=100, verbose_name="Channel Secret")
    access_token = models.CharField(max_length=200, verbose_name="Access Token")
    webhook_url = models.URLField(verbose_name="Webhook URL", help_text="根據系統配置自動生成，格式：{系統BaseURL}/line-bot/{集團代碼}/webhook/", blank=True, null=True)
    line_user_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="LINE User ID", help_text="Bot管理員的LINE User ID")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    auto_reply_enabled = models.BooleanField(default=True, verbose_name="啟用自動回覆")
    welcome_message = models.TextField(blank=True, null=True, verbose_name="歡迎訊息", help_text="新用戶加好友時的歡迎訊息")
    liff_app_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="LIFF App ID", help_text="LINE LIFF 應用程式 ID")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")

    class Meta:
        verbose_name = "LINE Bot配置"
        verbose_name_plural = "LINE Bot配置"

    def __str__(self):
        return f"{self.company.name} - {self.bot_name}"
    
    @property
    def dynamic_webhook_url(self):
        """動態生成符合當前系統配置的 Webhook URL"""
        if not self.company:
            return ""
        from utils import get_base_url
        base_url = get_base_url()
        return f"{base_url.rstrip('/')}/line-bot/{self.company.code}/webhook/"

    def get_liff_url(self, page=""):
        """
        統一生成 LIFF 連結的入口，具備備援機制：
        1. 優先使用正式 LIFF 網址 (https://liff.line.me/...)
        2. 若未設定 LIFF ID，則回饋系統網域的 Web 網址作為備援
        """
        if self.liff_app_id:
            base = f"https://liff.line.me/{self.liff_app_id}"
            return f"{base}?page={page}" if page else base
        
        # 備援：使用系統網域網址
        if not self.company:
            return ""
        from utils import get_base_url
        base_url = get_base_url()
        path = f"liff/{self.company.code}/"
        if page:
            path += f"{page}/"
        return f"{base_url.rstrip('/')}/{path}"

    @property
    def booking_url(self):
        return self.get_liff_url("booking")

    @property
    def member_url(self):
        return self.get_liff_url("appointments")

    @property
    def profile_url(self):
        return self.get_liff_url("profile")

    def save(self, *args, **kwargs):
        # 儲存時順便更新欄位數值，保持資料庫數據的基本準確性
        if self.company:
            self.webhook_url = self.dynamic_webhook_url
        super().save(*args, **kwargs)


class MenuConfig(models.Model):
    """主選單配置模型"""
    company = models.OneToOneField('core.Company', on_delete=models.CASCADE, verbose_name="所屬公司")
    
    # 主選單標題
    menu_title = models.TextField(
        verbose_name="主選單標題",
        help_text="主選單顯示的標題文字，可使用 {company_name} 變數",
        default="歡迎來到 {company_name}！\n\n請選擇您需要的服務："
    )
    
    # 主選單項目
    menu_items = models.JSONField(
        default=list,
        verbose_name="主選單項目",
        help_text="主選單按鈕項目設定，格式：文字訊息 [{'label': '顯示文字', 'text': '觸發文字', 'action_type': 'message'}] 或 連結 [{'label': '顯示文字', 'uri': '網址', 'action_type': 'uri'}]"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    
    # 觸發關鍵字 (以逗號分隔)
    trigger_keywords = models.TextField(
        verbose_name="觸發關鍵字",
        help_text="使用者輸入這些字眼時會跳出主選單，請以逗號分隔",
        default="選單,menu,主選單,功能,幫助,help"
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "主選單配置"
        verbose_name_plural = "主選單配置"
    
    def __str__(self):
        return f"{self.company.name} - 主選單配置"
    
    def save(self, *args, **kwargs):
        # 如果沒有設定主選單項目，使用預設項目
        if not self.menu_items:
            self.menu_items = [
                {"label": "預約服務", "text": "預約"},
                {"label": "我的預約", "text": "我的預約"},
                {"label": "服務項目", "text": "服務項目"},
                {"label": "營業時間", "text": "營業時間"},
                {"label": "聯絡我們", "text": "聯絡我們"},
                {"label": "幫助", "text": "幫助"},
            ]
        
        # 確保有預設關鍵字
        if not self.trigger_keywords:
            self.trigger_keywords = "選單,menu,主選單,功能,幫助,help"
            
        super().save(*args, **kwargs)

class AutoReplyRule(models.Model):
    """自動回覆規則"""
    TRIGGER_TYPE_CHOICES = [
        ('keyword', '關鍵字'),
        ('regex', '正則表達式'),
        ('default', '預設回覆'),
    ]
    
    REPLY_TYPE_CHOICES = [
        ('text', '文字訊息'),
        ('image', '圖片訊息'),
        ('sticker', '貼圖訊息'),
        ('liff', 'LIFF 連結'),
        ('quick_reply', '快速回覆'),
        ('carousel', '輪播訊息'),
        ('flex', 'Flex 訊息'),
        ('imagemap', '互動式圖片'),
    ]
    
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬集團")
    name = models.CharField(max_length=100, verbose_name="規則名稱")
    trigger_type = models.CharField(max_length=10, choices=TRIGGER_TYPE_CHOICES, default='keyword', verbose_name="觸發類型")
    trigger_content = models.TextField(verbose_name="觸發內容", help_text="關鍵字或正則表達式")
    reply_type = models.CharField(max_length=15, choices=REPLY_TYPE_CHOICES, default='text', verbose_name="回覆類型")
    reply_content = models.TextField(blank=True, verbose_name="回覆內容")
    
    # 新增：直接在規則中上傳圖片
    reply_image = models.ImageField(
        upload_to='auto_reply_images/%Y/%m/', 
        blank=True, 
        null=True, 
        verbose_name="回覆圖片",
        help_text="直接上傳圖片，系統會自動處理"
    )
    reply_image_url = models.URLField(
        blank=True, 
        null=True, 
        verbose_name="回覆圖片網址",
        help_text="或填入外部圖片網址"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    priority = models.IntegerField(default=0, verbose_name="優先級", help_text="數字越大優先級越高")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "自動回覆規則"
        verbose_name_plural = "自動回覆規則"
        ordering = ['-priority', '-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    @property
    def get_reply_image_url(self):
        """取得回覆圖片的完整 URL（優先使用上傳的圖片）"""
        if self.reply_image:
            from utils import get_base_url
            return f"{get_base_url().rstrip('/')}{self.reply_image.url}"
        elif self.reply_image_url:
            return self.reply_image_url
        return None
    
    def clean(self):
        """驗證回覆內容"""
        from django.core.exceptions import ValidationError
        
        if self.reply_type == 'image':
            # 圖片訊息必須有圖片或內容
            if not self.reply_image and not self.reply_image_url and not self.reply_content:
                raise ValidationError('圖片訊息必須上傳圖片、填入圖片網址或填寫回覆內容')
        elif self.reply_type == 'text':
            # 文字訊息必須有內容
            if not self.reply_content:
                raise ValidationError('文字訊息必須填寫回覆內容')
    
    def save(self, *args, **kwargs):
        """保存時自動更新圖片 URL"""
        # 如果有上傳圖片但沒有填寫 URL，自動生成 URL
        if self.reply_image and not self.reply_image_url:
            from utils import get_base_url
            base_url = get_base_url().rstrip('/')
            
            # 生成預期的檔案路徑
            import os
            from datetime import datetime
            now = datetime.now()
            expected_path = f"/media/auto_reply_images/{now.year}/{now.month:02d}/{os.path.basename(self.reply_image.name)}"
            self.reply_image_url = base_url + expected_path
        
        super().save(*args, **kwargs)


class ReplyImage(models.Model):
    """回覆圖片管理"""
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬集團")
    name = models.CharField(max_length=100, verbose_name="圖片名稱")
    image = models.ImageField(upload_to='reply_images/%Y/%m/', blank=True, null=True, verbose_name="上傳圖片")
    image_url = models.URLField(blank=True, null=True, verbose_name="外部圖片網址", help_text="如果不上傳圖片，可以填入外部圖片網址")
    description = models.TextField(blank=True, verbose_name="圖片描述")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="上傳時間")
    
    class Meta:
        verbose_name = "回覆圖片"
        verbose_name_plural = "回覆圖片"
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    @property
    def get_image_url(self):
        """取得圖片的完整 URL（優先使用上傳的圖片）"""
        if self.image:
            from utils import get_base_url
            return f"{get_base_url().rstrip('/')}{self.image.url}"
        elif self.image_url:
            return self.image_url
        return None
    
    def clean(self):
        """驗證至少要有一個圖片來源"""
        from django.core.exceptions import ValidationError
        if not self.image and not self.image_url:
            raise ValidationError('請上傳圖片或填入圖片網址')
    
    def save(self, *args, **kwargs):
        """保存時自動更新圖片 URL"""
        # 如果有上傳圖片但沒有填寫 URL，自動生成 URL
        if self.image and not self.image_url:
            from utils import get_base_url
            base_url = get_base_url().rstrip('/')
            
            # 生成預期的檔案路徑
            import os
            from datetime import datetime
            now = datetime.now()
            expected_path = f"/media/reply_images/{now.year}/{now.month:02d}/{os.path.basename(self.image.name)}"
            self.image_url = base_url + expected_path
        
        super().save(*args, **kwargs)


class StickerPack(models.Model):
    """貼圖包管理"""
    name = models.CharField(max_length=100, verbose_name="貼圖包名稱")
    package_id = models.CharField(max_length=50, verbose_name="Package ID")
    description = models.TextField(blank=True, verbose_name="描述")
    preview_url = models.URLField(blank=True, null=True, verbose_name="預覽圖片")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    
    class Meta:
        verbose_name = "貼圖包"
        verbose_name_plural = "貼圖包"
    
    def __str__(self):
        return self.name


class StickerItem(models.Model):
    """貼圖項目"""
    pack = models.ForeignKey(StickerPack, on_delete=models.CASCADE, related_name="stickers", verbose_name="貼圖包")
    sticker_id = models.CharField(max_length=50, verbose_name="Sticker ID")
    name = models.CharField(max_length=100, verbose_name="貼圖名稱")
    preview_url = models.URLField(blank=True, null=True, verbose_name="預覽圖片")
    
    class Meta:
        verbose_name = "貼圖項目"
        verbose_name_plural = "貼圖項目"
    
    def __str__(self):
        return f"{self.pack.name} - {self.name}"


class ImagemapTemplate(models.Model):
    """Imagemap 範本"""
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬集團")
    name = models.CharField(max_length=100, verbose_name="範本名稱")
    description = models.TextField(blank=True, verbose_name="範本描述")
    
    # 圖片設定
    base_image = models.ImageField(upload_to='imagemap_images/%Y/%m/', blank=True, null=True, verbose_name="基礎圖片", 
                                   help_text="上傳 1040px 寬的圖片，系統會自動生成其他尺寸")
    base_image_url = models.URLField(blank=True, null=True, verbose_name="基礎圖片網址", 
                                     help_text="或填入外部圖片網址（不含尺寸和副檔名）")
    
    # 圖片尺寸
    base_width = models.IntegerField(default=1040, verbose_name="基礎寬度", help_text="固定為 1040px")
    base_height = models.IntegerField(verbose_name="基礎高度", help_text="圖片的實際高度")
    
    # 替代文字
    alt_text = models.CharField(max_length=400, verbose_name="替代文字", help_text="無法顯示圖片時的文字")
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "Imagemap 範本"
        verbose_name_plural = "Imagemap 範本"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    @property
    def get_base_image_url(self):
        """獲取基礎圖片 URL（不含尺寸）"""
        if self.base_image:
            from utils import get_base_url
            # 移除檔案副檔名，LINE Imagemap 需要無副檔名的 URL
            import os
            file_path = self.base_image.url
            name_without_ext = os.path.splitext(file_path)[0]
            return f"{get_base_url().rstrip('/')}{name_without_ext}"
        return self.base_image_url
    
    def save(self, *args, **kwargs):
        # 自動生成圖片 URL
        if self.base_image and not self.base_image_url:
            from utils import get_base_url
            import os, datetime
            now = datetime.datetime.now()
            file_name = os.path.splitext(os.path.basename(self.base_image.name))[0]
            expected_path = f"/media/imagemap_images/{now.year}/{now.month:02d}/{file_name}"
            self.base_image_url = f"{get_base_url().rstrip('/')}{expected_path}"
        super().save(*args, **kwargs)


class ImagemapArea(models.Model):
    """Imagemap 互動區域"""
    ACTION_TYPE_CHOICES = [
        ('uri', '開啟網址'),
        ('message', '發送訊息'),
        ('postback', 'Postback'),
    ]
    
    template = models.ForeignKey(ImagemapTemplate, on_delete=models.CASCADE, related_name='areas', verbose_name="所屬範本")
    name = models.CharField(max_length=100, verbose_name="區域名稱")
    action_type = models.CharField(max_length=10, choices=ACTION_TYPE_CHOICES, verbose_name="動作類型")
    
    # 區域座標 (相對於 1040px 寬度)
    x = models.IntegerField(verbose_name="X 座標", help_text="左上角 X 座標")
    y = models.IntegerField(verbose_name="Y 座標", help_text="左上角 Y 座標") 
    width = models.IntegerField(verbose_name="寬度")
    height = models.IntegerField(verbose_name="高度")
    
    # 動作設定
    action_uri = models.URLField(blank=True, null=True, verbose_name="目標網址", help_text="當動作類型為「開啟網址」時填寫")
    action_text = models.CharField(max_length=300, blank=True, null=True, verbose_name="訊息文字", help_text="當動作類型為「發送訊息」時填寫")
    action_data = models.CharField(max_length=300, blank=True, null=True, verbose_name="Postback 資料", help_text="當動作類型為「Postback」時填寫")
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    sort_order = models.IntegerField(default=0, verbose_name="排序")
    
    class Meta:
        verbose_name = "Imagemap 互動區域"
        verbose_name_plural = "Imagemap 互動區域"
        ordering = ['template', 'sort_order']
    
    def __str__(self):
        return f"{self.template.name} - {self.name}"
    
    def clean(self):
        """驗證動作設定"""
        from django.core.exceptions import ValidationError
        
        if self.action_type == 'uri' and not self.action_uri:
            raise ValidationError({'action_uri': '開啟網址動作需要填寫目標網址'})
        elif self.action_type == 'message' and not self.action_text:
            raise ValidationError({'action_text': '發送訊息動作需要填寫訊息文字'})
        elif self.action_type == 'postback' and not self.action_data:
            raise ValidationError({'action_data': 'Postback 動作需要填寫資料'})
    
    @property
    def action_json(self):
        """轉換為 LINE API 格式"""
        area_data = {
            "x": self.x,
            "y": self.y, 
            "width": self.width,
            "height": self.height
        }
        
        if self.action_type == 'uri':
            area_data["action"] = {
                "type": "uri",
                "uri": self.action_uri
            }
        elif self.action_type == 'message':
            area_data["action"] = {
                "type": "message", 
                "text": self.action_text
            }
        elif self.action_type == 'postback':
            area_data["action"] = {
                "type": "postback",
                "data": self.action_data
            }
        
        return area_data


class RichMenu(models.Model):
    """LINE Rich Menu 圖文選單"""
    SIZE_CHOICES = [
        ('full', '全版面 (2500x1686)'),
        ('half', '半版面 (2500x843)'),
    ]
    
    company = models.ForeignKey('core.Company', on_delete=models.CASCADE, verbose_name="所屬集團")
    name = models.CharField(max_length=300, verbose_name="選單名稱")
    chat_bar_text = models.CharField(max_length=14, verbose_name="聊天欄文字", help_text="聊天室下方顯示的文字，最多14個字元")
    
    # 圖片設定
    menu_image = models.ImageField(upload_to='rich_menu_images/%Y/%m/', blank=True, null=True, verbose_name="選單圖片", 
                                   help_text="上傳圖文選單圖片")
    menu_image_url = models.URLField(blank=True, null=True, verbose_name="選單圖片網址", 
                                     help_text="或填入外部圖片網址")
    
    # 尺寸設定
    size_type = models.CharField(max_length=10, choices=SIZE_CHOICES, default='full', verbose_name="選單尺寸")
    width = models.IntegerField(default=2500, verbose_name="寬度")
    height = models.IntegerField(default=1686, verbose_name="高度")
    
    # LINE Rich Menu ID (由 LINE API 回傳)
    line_rich_menu_id = models.CharField(max_length=100, blank=True, null=True, verbose_name="LINE Rich Menu ID")
    
    # 狀態
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    is_default = models.BooleanField(default=False, verbose_name="是否為預設選單", help_text="每個集團只能有一個預設選單")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "Rich Menu 圖文選單"
        verbose_name_plural = "Rich Menu 圖文選單"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.company.name} - {self.name}"
    
    @property
    def get_menu_image_url(self):
        """獲取選單圖片 URL"""
        if self.menu_image:
            from utils import get_base_url
            return f"{get_base_url().rstrip('/')}{self.menu_image.url}"
        return self.menu_image_url
    
    def save(self, *args, **kwargs):
        # 自動設定尺寸
        if self.size_type == 'full':
            self.width = 2500
            self.height = 1686
        elif self.size_type == 'half':
            self.width = 2500
            self.height = 843
            
        # 自動生成圖片 URL
        if self.menu_image and not self.menu_image_url:
            from utils import get_base_url
            import os, datetime
            now = datetime.datetime.now()
            file_name = os.path.basename(self.menu_image.name)
            expected_path = f"/media/rich_menu_images/{now.year}/{now.month:02d}/{file_name}"
            self.menu_image_url = f"{get_base_url().rstrip('/')}{expected_path}"
            
        # 確保只有一個預設選單
        if self.is_default:
            RichMenu.objects.filter(company=self.company, is_default=True).exclude(id=self.id).update(is_default=False)
            
        super().save(*args, **kwargs)
        
        # 如果已同步到 LINE 且設為預設選單，自動設為預設選單（在 save 後執行避免循環）
        if self.is_default and self.line_rich_menu_id:
            try:
                from .services import RichMenuService
                service = RichMenuService(self.company)
                # 直接呼叫 LINE API，不透過 set_default_rich_menu 避免循環
                url = f'https://api.line.me/v2/bot/user/all/richmenu/{self.line_rich_menu_id}'
                headers = {
                    'Authorization': f'Bearer {service.channel_access_token}',
                }
                import requests
                response = requests.post(url, headers=headers)
                if response.status_code != 200:
                    raise Exception(f"LINE API 錯誤: {response.status_code} - {response.text}")
            except Exception as e:
                # 記錄錯誤但不阻止保存
                import logging
                logger = logging.getLogger(__name__)
                logger.error(f"自動設定預設 Rich Menu 失敗: {str(e)}")
    
    def clean(self):
        """驗證資料"""
        from django.core.exceptions import ValidationError
        
        if len(self.chat_bar_text) > 14:
            raise ValidationError({'chat_bar_text': '聊天欄文字不能超過14個字元'})


class RichMenuArea(models.Model):
    """Rich Menu 互動區域"""
    ACTION_TYPE_CHOICES = [
        ('postback', 'Postback'),
        ('message', '發送訊息'),
        ('uri', '開啟網址'),
        ('datetime', '日期時間選擇器'),
    ]
    
    rich_menu = models.ForeignKey(RichMenu, on_delete=models.CASCADE, related_name='areas', verbose_name="所屬選單")
    name = models.CharField(max_length=100, verbose_name="區域名稱")
    action_type = models.CharField(max_length=15, choices=ACTION_TYPE_CHOICES, verbose_name="動作類型")
    
    # 區域座標 (相對於選單圖片尺寸)
    x = models.IntegerField(verbose_name="X 座標", help_text="左上角 X 座標")
    y = models.IntegerField(verbose_name="Y 座標", help_text="左上角 Y 座標") 
    width = models.IntegerField(verbose_name="寬度")
    height = models.IntegerField(verbose_name="高度")
    
    # 動作設定
    action_data = models.CharField(max_length=300, blank=True, null=True, verbose_name="Postback 資料", help_text="當動作類型為 Postback 時填寫")
    action_text = models.CharField(max_length=300, blank=True, null=True, verbose_name="訊息文字", help_text="當動作類型為發送訊息時填寫")
    action_uri = models.URLField(blank=True, null=True, verbose_name="目標網址", help_text="當動作類型為開啟網址時填寫")
    
    # 日期時間選擇器設定
    datetime_mode = models.CharField(max_length=10, blank=True, null=True, verbose_name="日期時間模式", 
                                     help_text="date, time, datetime")
    datetime_initial = models.CharField(max_length=20, blank=True, null=True, verbose_name="初始值")
    datetime_max = models.CharField(max_length=20, blank=True, null=True, verbose_name="最大值")
    datetime_min = models.CharField(max_length=20, blank=True, null=True, verbose_name="最小值")
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    sort_order = models.IntegerField(default=0, verbose_name="排序")
    
    class Meta:
        verbose_name = "Rich Menu 互動區域"
        verbose_name_plural = "Rich Menu 互動區域"
        ordering = ['rich_menu', 'sort_order']
    
    def __str__(self):
        return f"{self.rich_menu.name} - {self.name}"
    
    def clean(self):
        """驗證動作設定"""
        from django.core.exceptions import ValidationError
        
        if self.action_type == 'postback' and not self.action_data:
            raise ValidationError({'action_data': 'Postback 動作需要填寫資料'})
        elif self.action_type == 'message' and not self.action_text:
            raise ValidationError({'action_text': '發送訊息動作需要填寫訊息文字'})
        elif self.action_type == 'uri' and not self.action_uri:
            raise ValidationError({'action_uri': '開啟網址動作需要填寫目標網址'})
        elif self.action_type == 'datetime' and not self.datetime_mode:
            raise ValidationError({'datetime_mode': '日期時間選擇器需要設定模式'})
    
    @property
    def action_json(self):
        """轉換為 LINE API 格式"""
        bounds = {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height
        }
        
        if self.action_type == 'postback':
            action = {
                "type": "postback",
                "data": self.action_data
            }
        elif self.action_type == 'message':
            action = {
                "type": "message",
                "text": self.action_text
            }
        elif self.action_type == 'uri':
            action = {
                "type": "uri",
                "uri": self.action_uri
            }
        elif self.action_type == 'datetime':
            action = {
                "type": "datetimepicker",
                "data": self.action_data or f"datetime_{self.id}",
                "mode": self.datetime_mode
            }
            if self.datetime_initial:
                action["initial"] = self.datetime_initial
            if self.datetime_max:
                action["max"] = self.datetime_max
            if self.datetime_min:
                action["min"] = self.datetime_min
        else:
            action = {"type": "postback", "data": "unknown"}
        
        return {
            "bounds": bounds,
            "action": action
        }


class RichMenuTemplate(models.Model):
    """Rich Menu 範本圖片庫"""
    CATEGORY_CHOICES = [
        ('beauty', '美容美髮'),
        ('restaurant', '餐飲美食'),
        ('retail', '零售購物'),
        ('business', '商業服務'),
        ('healthcare', '醫療保健'),
        ('education', '教育培訓'),
        ('entertainment', '娛樂休閒'),
        ('basic', '基本樣式'),
    ]
    
    SIZE_CHOICES = [
        ('full', '全版面 (2500x1686)'),
        ('half', '半版面 (2500x843)'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="範本名稱")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, verbose_name="範本分類")
    description = models.TextField(verbose_name="範本描述")
    size_type = models.CharField(max_length=10, choices=SIZE_CHOICES, verbose_name="尺寸類型")
    
    # 圖片檔案
    template_image = models.ImageField(upload_to=rich_menu_template_upload_path, blank=True, null=True, verbose_name="範本圖片")
    template_image_url = models.URLField(blank=True, null=True, verbose_name="範本圖片網址", help_text="或填入外部圖片網址")
    preview_image = models.ImageField(upload_to=rich_menu_template_preview_upload_path, blank=True, null=True, verbose_name="預覽圖片")
    
    # 設計資訊
    designer = models.CharField(max_length=100, blank=True, verbose_name="設計師")
    design_tags = models.CharField(max_length=200, blank=True, verbose_name="設計標籤", help_text="用逗號分隔，如：簡約,現代,粉色")
    
    # 推薦區域配置
    recommended_layout = models.CharField(max_length=20, blank=True, verbose_name="推薦佈局", 
                                          help_text="如：2x2, 2x1, 1x2, 3x1")
    
    # 狀態
    is_featured = models.BooleanField(default=False, verbose_name="是否精選")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    download_count = models.IntegerField(default=0, verbose_name="下載次數")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "Rich Menu 範本"
        verbose_name_plural = "Rich Menu 範本庫"
        ordering = ['-is_featured', '-download_count', '-created_at']
    
    def __str__(self):
        return f"{self.get_category_display()} - {self.name}"
    
    @property
    def get_template_image_url(self):
        """獲取範本圖片 URL"""
        if self.template_image:
            from utils import get_base_url
            return f"{get_base_url().rstrip('/')}{self.template_image.url}"
        return self.template_image_url
    
    @property
    def get_preview_image_url(self):
        """獲取預覽圖片 URL"""
        if self.preview_image:
            from utils import get_base_url
            return f"{get_base_url().rstrip('/')}{self.preview_image.url}"
        elif self.template_image:
            # 如果沒有專門的預覽圖，使用原圖
            return self.get_template_image_url
        return None
    
    def increment_download_count(self):
        """增加下載次數"""
        self.download_count += 1
        self.save(update_fields=['download_count'])
    
    @property
    def width(self):
        return 2500
    
    @property 
    def height(self):
        return 1686 if self.size_type == 'full' else 843


class RichMenuTemplateArea(models.Model):
    """Rich Menu 範本互動區域"""
    ACTION_TYPE_CHOICES = [
        ('postback', 'Postback'),
        ('message', '發送訊息'),
        ('uri', '開啟網址'),
        ('datetime', '日期時間選擇器'),
    ]
    
    template = models.ForeignKey(RichMenuTemplate, on_delete=models.CASCADE, related_name='template_areas', verbose_name="所屬範本")
    name = models.CharField(max_length=100, verbose_name="區域名稱")
    action_type = models.CharField(max_length=15, choices=ACTION_TYPE_CHOICES, verbose_name="動作類型")
    
    # 區域座標 (相對於範本圖片尺寸)
    x = models.IntegerField(verbose_name="X 座標", help_text="左上角 X 座標")
    y = models.IntegerField(verbose_name="Y 座標", help_text="左上角 Y 座標") 
    width = models.IntegerField(verbose_name="寬度")
    height = models.IntegerField(verbose_name="高度")
    
    # 動作設定
    action_data = models.CharField(max_length=300, blank=True, null=True, verbose_name="Postback 資料", help_text="當動作類型為 Postback 時填寫")
    action_text = models.CharField(max_length=300, blank=True, null=True, verbose_name="訊息文字", help_text="當動作類型為發送訊息時填寫")
    action_uri = models.URLField(blank=True, null=True, verbose_name="目標網址", help_text="當動作類型為開啟網址時填寫")
    
    # 日期時間選擇器設定
    datetime_mode = models.CharField(max_length=10, blank=True, null=True, verbose_name="日期時間模式", 
                                     help_text="date, time, datetime")
    datetime_initial = models.CharField(max_length=20, blank=True, null=True, verbose_name="初始值")
    datetime_max = models.CharField(max_length=20, blank=True, null=True, verbose_name="最大值")
    datetime_min = models.CharField(max_length=20, blank=True, null=True, verbose_name="最小值")
    
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    sort_order = models.IntegerField(default=0, verbose_name="排序")
    
    class Meta:
        verbose_name = "範本互動區域"
        verbose_name_plural = "範本互動區域"
        ordering = ['template', 'sort_order']
    
    def __str__(self):
        return f"{self.template.name} - {self.name}"
    
    def clean(self):
        """驗證動作設定"""
        from django.core.exceptions import ValidationError
        
        if self.action_type == 'postback' and not self.action_data:
            raise ValidationError({'action_data': 'Postback 動作需要填寫資料'})
        elif self.action_type == 'message' and not self.action_text:
            raise ValidationError({'action_text': '發送訊息動作需要填寫訊息文字'})
        elif self.action_type == 'uri' and not self.action_uri:
            raise ValidationError({'action_uri': '開啟網址動作需要填寫目標網址'})
        elif self.action_type == 'datetime' and not self.datetime_mode:
            raise ValidationError({'datetime_mode': '日期時間選擇器需要設定模式'})
    
    @property
    def action_json(self):
        """轉換為 LINE API 格式"""
        bounds = {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height
        }
        
        if self.action_type == 'postback':
            action = {
                "type": "postback",
                "data": self.action_data
            }
        elif self.action_type == 'message':
            action = {
                "type": "message",
                "text": self.action_text
            }
        elif self.action_type == 'uri':
            action = {
                "type": "uri",
                "uri": self.action_uri
            }
        elif self.action_type == 'datetime':
            action = {
                "type": "datetimepicker",
                "data": self.action_data or f"datetime_{self.id}",
                "mode": self.datetime_mode
            }
            if self.datetime_initial:
                action["initial"] = self.datetime_initial
            if self.datetime_max:
                action["max"] = self.datetime_max
            if self.datetime_min:
                action["min"] = self.datetime_min
        else:
            action = {"type": "postback", "data": "unknown"}
        
        return {
            "bounds": bounds,
            "action": action
        }


class SystemConfig(models.Model):
    """系統配置模型 - 管理全域系統設定"""
    
    # 基本設定
    name = models.CharField(max_length=100, unique=True, verbose_name="配置名稱", default="default")
    
    # 網域設定
    domain = models.CharField(
        max_length=255, 
        verbose_name="網域",
        help_text="例如: your-domain.com 或 ngrok.io 的網址",
        blank=True
    )
    
    # 伺服器設定
    server_ip = models.GenericIPAddressField(
        verbose_name="伺服器 IP",
        help_text="伺服器的 IP 地址",
        blank=True,
        null=True
    )
    
    port = models.PositiveIntegerField(
        verbose_name="Port",
        help_text="伺服器端口號",
        default=8000
    )
    
    # 協議設定
    use_https = models.BooleanField(
        default=True,
        verbose_name="使用 HTTPS",
        help_text="是否使用 HTTPS 協議"
    )
    
    # 環境設定
    environment = models.CharField(
        max_length=20,
        choices=[
            ('development', '開發環境'),
            ('staging', '測試環境'),
            ('production', '生產環境'),
        ],
        default='development',
        verbose_name="環境"
    )
    
    # 狀態
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "系統配置"
        verbose_name_plural = "系統配置"
    
    def __str__(self):
        return f"{self.name} ({self.get_environment_display()})"
    
    @property
    def base_url(self):
        """生成完整的 Base URL"""
        if self.domain:
            # 檢查 domain 是否已經包含協議
            if self.domain.startswith(('http://', 'https://')):
                # 如果已經包含協議，直接使用
                return self.domain
            else:
                # 如果沒有協議，根據 use_https 添加
                protocol = 'https' if self.use_https else 'http'
                # 對於 ngrok 等服務，通常不需要添加端口號
                if 'ngrok' in self.domain or 'localhost' in self.domain:
                    return f"{protocol}://{self.domain}"
                # 其他情況才檢查端口號
                elif self.port and ((self.use_https and self.port != 443) or (not self.use_https and self.port != 80)):
                    return f"{protocol}://{self.domain}:{self.port}"
                else:
                    return f"{protocol}://{self.domain}"
        elif self.server_ip:
            protocol = 'https' if self.use_https else 'http'
            return f"{protocol}://{self.server_ip}:{self.port}"
        else:
            return f"http://localhost:{self.port}"
    
    def save(self, *args, **kwargs):
        # 確保只有一個配置是啟用的
        if self.is_active:
            SystemConfig.objects.filter(is_active=True).exclude(id=self.id).update(is_active=False)
        super().save(*args, **kwargs)
