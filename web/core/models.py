from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Company(models.Model):
    """公司/集團模型"""
    COMPANY_TYPE_CHOICES = [
        ('chain', '連鎖集團'),
        ('single', '個人工作室'),
    ]
    
    name = models.CharField(max_length=100, verbose_name="公司名稱")
    company_type = models.CharField(max_length=10, choices=COMPANY_TYPE_CHOICES, default='single', verbose_name="類型")
    code = models.CharField(max_length=50, unique=True, blank=True, verbose_name="公司代碼", 
                           help_text="用於 LINE Bot URL，建議格式：beauty-group, studio-001。留空則自動生成。")
    description = models.TextField(blank=True, verbose_name="公司描述")
    logo_url = models.URLField(blank=True, null=True, verbose_name="Logo網址")
    contact_email = models.EmailField(verbose_name="聯絡信箱")
    contact_phone = models.CharField(max_length=20, verbose_name="聯絡電話")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    enable_access_log = models.BooleanField(default=False, verbose_name="啟用查詢記錄", help_text="是否開放前台查詢記錄功能給此公司使用")
    # 密碼設定
    password = models.CharField(max_length=128, blank=True, verbose_name="密碼", help_text="留空則不設定密碼")
    feature_limits = models.JSONField(
        default=dict, 
        blank=True, 
        verbose_name="功能配額限制",
        help_text="以 JSON 格式儲存配額，例如：{'branches': 3, 'staff': 10}"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "公司/集團"
        verbose_name_plural = "公司/集團"
    
    def __str__(self):
        return f"{self.name} ({self.get_company_type_display()})"
    
    def save(self, *args, **kwargs):
        # 如果沒有設定代碼，自動生成 URL 友善的代碼
        if not self.code:
            from django.utils.text import slugify
            
            # 先嘗試英文 slug
            base_code = slugify(self.name)
            
            # 如果 slug 為空（純中文名稱），則使用預設格式
            if not base_code:
                if self.company_type == 'chain':
                    base_code = f"chain-{Company.objects.filter(company_type='chain').count() + 1:03d}"
                else:
                    base_code = f"studio-{Company.objects.filter(company_type='single').count() + 1:03d}"
            
            # 限制長度並確保唯一性
            base_code = base_code[:20]
            
            # 檢查代碼是否已存在，如果存在則添加數字後綴
            counter = 1
            code = base_code
            while Company.objects.filter(code=code).exists():
                code = f"{base_code}-{counter:03d}"
                counter += 1
            
            self.code = code
        
        # 檢查是否為新建（不是更新）
        is_new = self.pk is None
        
        super().save(*args, **kwargs)
        
        # 如果是新建的公司，自動創建對應的 User 帳號
        if is_new:
            self.create_admin_user()
    
    def create_admin_user(self):
        """為公司創建管理員帳號"""
        from django.contrib.auth.models import User
        from django.contrib.auth.hashers import make_password
        
        # 使用公司代碼作為用戶名
        username = self.code
        email = self.contact_email
        
        # 檢查用戶是否已存在
        if User.objects.filter(username=username).exists():
            return
        
        # 創建用戶
        user = User.objects.create_user(
            username=username,
            email=email,
            password=self.password if self.password else 'admin123',  # 如果沒有設定密碼，使用預設密碼
            first_name=self.name,
            is_staff=True,  # 允許訪問 admin
            is_superuser=False  # 不是超級用戶
        )
        
        print(f"✅ 已為公司 {self.name} 創建管理員帳號: {username}")
        return user
    
    def reset_admin_password(self, new_password=None):
        """重置公司管理員密碼"""
        from django.contrib.auth.models import User
        
        username = self.code
        try:
            user = User.objects.get(username=username)
            if new_password:
                user.set_password(new_password)
                user.save()
                # 同時更新公司的密碼字段
                self.password = new_password
                self.save(update_fields=['password'])
                print(f"✅ 已重置公司 {self.name} 的管理員密碼")
                return True
            else:
                print(f"❌ 新密碼不能為空")
                return False
        except User.DoesNotExist:
            print(f"❌ 找不到用戶 {username}")
            return False
    
    def get_admin_user(self):
        """獲取公司對應的管理員用戶"""
        from django.contrib.auth.models import User
        try:
            return User.objects.get(username=self.code)
        except User.DoesNotExist:
            return None

    def get_limit(self, key, default=0):
        """通用額度檢查：從 JSON 中取得配額，若無則回覆預設值"""
        limits = self.feature_limits or {}
        # 系統全域預設值
        system_defaults = {
            'branches': 1,            # 預設 1 間分店
            'staff_total': 20,        # 預設全集團 20 名員工
            'staff_per_branch': 5,    # 預設每間分店 5 名員工
        }
        return limits.get(key, system_defaults.get(key, default))

    def get_branch_limit(self, branch, key_prefix='staff'):
        """
        分店級別額度檢查 (支援個別分店例外設定)
        邏輯：個別分店設定 > 公司分店預設值 > 系統全域預設值
        JSON 範例：{"staff_per_branch": 5, "staff_overrides": {"branch_id_or_name": 10}}
        """
        limits = self.feature_limits or {}
        
        # 1. 檢查是否有個別分店的例外設定 (Overrides)
        overrides = limits.get(f'{key_prefix}_overrides', {})
        # 嘗試用 ID 或 名稱 尋找 (名稱較方便手動打 JSON)
        branch_limit = overrides.get(str(branch.id)) or overrides.get(branch.name)
        
        if branch_limit is not None:
            return int(branch_limit)
            
        # 2. 回傳該公司的分店預設上限
        return self.get_limit(f'{key_prefix}_per_branch')

class Branch(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="branches", null=True, blank=True, verbose_name="所屬公司")
    name = models.CharField(max_length=80, verbose_name="分店名稱")
    code = models.CharField(max_length=50, unique=True, blank=True, null=True, verbose_name="分店代碼", help_text="用於 LINE Bot Webhook URL，例如：beauty-001")
    address = models.CharField(max_length=255, blank=True, verbose_name="地址")
    phone = models.CharField(max_length=20, blank=True, verbose_name="分店電話")
    
    class Meta:
        verbose_name = "分店"
        verbose_name_plural = "分店"
    
    def __str__(self):
        if self.company:
            return f"{self.name} ({self.company.name})"
        return self.name
    
    def save(self, *args, **kwargs):
        # 如果沒有設定代碼，自動生成 URL 友善的代碼
        if not self.code:
            from django.utils.text import slugify
            
            # 先嘗試英文 slug
            base_code = slugify(self.name)
            
            # 如果 slug 為空（純中文名稱），則使用公司代碼前綴
            if not base_code:
                if self.company and self.company.code:
                    # 使用公司代碼作為前綴
                    company_prefix = self.company.code
                    # 計算該公司下的分店數量
                    branch_count = Branch.objects.filter(company=self.company).count()
                    base_code = f"{company_prefix}-br{branch_count + 1:03d}"
                else:
                    # 沒有公司時使用通用格式
                    base_code = f"branch-{Branch.objects.count() + 1:03d}"
            
            # 限制長度
            base_code = base_code[:30]
            
            # 檢查在同一公司內是否有重複代碼（重要：只在同公司內檢查）
            counter = 1
            code = base_code
            if self.company:
                # 在同一公司內檢查重複
                while Branch.objects.filter(company=self.company, code=code).exclude(pk=self.pk).exists():
                    code = f"{base_code}-{counter:03d}"
                    counter += 1
            else:
                # 沒有公司時全域檢查
                while Branch.objects.filter(code=code).exclude(pk=self.pk).exists():
                    code = f"{base_code}-{counter:03d}"
                    counter += 1
            
            self.code = code
        super().save(*args, **kwargs)

class Service(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="services", verbose_name="所屬公司", null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="services", verbose_name="所屬分店", null=True, blank=True)
    name = models.CharField(max_length=100, verbose_name="服務名稱")
    duration_min = models.PositiveIntegerField(verbose_name="服務時長(分鐘)")
    price = models.DecimalField(max_digits=8, decimal_places=2, verbose_name="價格")
    points_required = models.PositiveIntegerField(default=0, verbose_name="所需點數", help_text="使用此服務需要消耗的點數")
    buffer_min = models.PositiveIntegerField(default=10, verbose_name="緩衝時間(分鐘)")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    description = models.TextField(blank=True, verbose_name="服務描述")
    
    class Meta:
        verbose_name = "服務項目"
        verbose_name_plural = "服務項目"
        unique_together = ['company', 'branch', 'name']  # 同一公司分店內服務名稱不能重複
    
    def __str__(self):
        if self.branch:
            return f"{self.name} ({self.branch.name})"
        elif self.company:
            return f"{self.name} (總公司)"
        else:
            return f"{self.name}"

class Room(models.Model):
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, related_name="rooms", verbose_name="分店")
    name = models.CharField(max_length=50, verbose_name="房間名稱")
    allow_double = models.BooleanField(default=False, verbose_name="允許雙人服務")
    
    class Meta:
        verbose_name = "房間"
        verbose_name_plural = "房間"
    
    def __str__(self):
        if self.branch:
            return f"{self.branch.name}-{self.name}"
        else:
            return f"{self.name} (未設定分店)"

class Customer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name="用戶帳號")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, null=True, blank=True, verbose_name="所屬公司")
    name = models.CharField(max_length=80, verbose_name="客戶姓名")
    phone = models.CharField(max_length=20, blank=True, verbose_name="電話")
    email = models.EmailField(blank=True, null=True, verbose_name="電子郵件")
    points = models.IntegerField(default=0, verbose_name="積分")
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="可使用點數")
    
    class Meta:
        verbose_name = "客戶"
        verbose_name_plural = "客戶"
    
    def __str__(self):
        return self.name

class Staff(models.Model):
    """員工角色類型"""
    ROLE_SUPER_ADMIN = 'super_admin'  # 超級管理員
    ROLE_COMPANY_OWNER = 'company_owner' # 公司負責人(老闆) - 新增
    ROLE_COMPANY_ADMIN = 'company_admin'  # 公司管理員(人資等)
    ROLE_BRANCH_ADMIN = 'branch_admin'  # 分店管理員
    ROLE_STAFF = 'staff'  # 一般員工
    
    ROLE_CHOICES = [
        (ROLE_SUPER_ADMIN, '超級管理員(系統商)'),
        (ROLE_COMPANY_OWNER, '公司負責人'),
        (ROLE_COMPANY_ADMIN, '公司管理員'),
        (ROLE_BRANCH_ADMIN, '分店管理員'),
        (ROLE_STAFF, '一般員工'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="用戶帳號")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="staffs", verbose_name="所屬公司/集團", null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, related_name="staffs", verbose_name="分店", null=True, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STAFF, verbose_name="角色")
    skills = models.ManyToManyField(Service, blank=True, verbose_name="技能")
    working_days = models.JSONField(default=list, verbose_name="工作日")   # e.g. ["Mon","Tue","Thu","Sat"]
    breaks = models.JSONField(default=list, verbose_name="休息時間")         # e.g. [{"start":"12:00","end":"13:00"}]
    
    class Meta:
        verbose_name = "員工"
        verbose_name_plural = "員工"
    
    def __str__(self):
        return self.user.username
    
    def is_super_admin(self):
        """判斷是否為超級管理員"""
        return self.role == self.ROLE_SUPER_ADMIN or self.user.is_superuser
    
    def is_company_admin(self):
        """判斷是否為公司管理員"""
        return self.role == self.ROLE_COMPANY_ADMIN

    def is_company_manager(self):
        """判斷是否為公司負責人或管理員"""
        return self.role in [self.ROLE_COMPANY_OWNER, self.ROLE_COMPANY_ADMIN]
    
    def is_branch_admin(self):
        """判斷是否為分店管理員"""
        return self.role == self.ROLE_BRANCH_ADMIN
    
    def is_staff(self):
        """判斷是否為一般員工"""
        return self.role == self.ROLE_STAFF

    def has_company_permission(self, perm_name):
        """
        擴展權限檢查：借用公司負責人(老闆)的權限
        邏輯：只要老闆帳號擁有該權限，且目前使用者的角色符合基本要求，即視為有權。
        """
        # 超級管理員直接通關
        if self.user.is_superuser:
            return True
            
        if not self.company:
            return False
            
        # 1. 取得老闆帳號
        owner_user = self.company.get_admin_user()
        if not owner_user:
            return False
            
        # 2. 檢查老闆是否有此權限 (例如 'line.change_linebotconfig')
        if not owner_user.has_perm(perm_name):
            return False
            
        # 3. 額外檢查：角色是否具備基本資格 (避免一般員工借用權限看到不該看的)
        # 某些功能限制只有管理職能看 (非 ROLE_STAFF)
        if perm_name in ['line.change_linebotconfig', 'core.view_inventoryitem', 'core.view_memberaccesslog']:
            if self.role == self.ROLE_STAFF:
                return False
                
        return True

    @property
    def can_use_inventory(self):
        return self.has_company_permission('core.view_inventoryitem')

    @property
    def can_use_line_bot(self):
        return self.has_company_permission('line.change_linebotconfig')

    @property
    def can_use_access_logs(self):
        return self.has_company_permission('core.view_memberaccesslog')

class InventoryItem(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="inventory_items", verbose_name="所屬公司", null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="inventory_items", verbose_name="所屬分店", null=True, blank=True, help_text="空白=總倉庫")
    sku = models.CharField(max_length=40, verbose_name="商品編號")
    name = models.CharField(max_length=120, verbose_name="商品名稱")
    unit = models.CharField(max_length=20, verbose_name="單位", help_text="如：瓶、個、件")
    initial_stock = models.IntegerField(default=0, verbose_name="初始庫存")
    threshold = models.IntegerField(default=5, verbose_name="庫存警戒線")
    is_active = models.BooleanField(default=True, verbose_name="是否啟用")
    description = models.TextField(blank=True, verbose_name="商品描述")
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="created_inventory_items", verbose_name="建立者")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間", null=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="updated_inventory_items", verbose_name="最後編輯者")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="最後編輯時間", null=True)
    
    class Meta:
        verbose_name = "庫存項目"
        verbose_name_plural = "庫存項目"
        unique_together = ['company', 'branch', 'sku']
    
    def __str__(self):
        if self.branch:
            return f"{self.name} ({self.branch.name})"
        elif self.company:
            return f"{self.name} (總倉庫)"
        return self.name
    
    def get_stock_qty(self, branch=None):
        """取得指定分店（或總倉庫）的庫存數量"""
        from django.db.models import Sum
        txns = InventoryTransaction.objects.filter(item=self)
        if branch:
            txns = txns.filter(branch=branch)
        else:
            txns = txns.filter(branch__isnull=True)
        result = txns.aggregate(total=Sum('qty'))
        return result['total'] or 0
    
    def get_all_stock(self):
        """取得所有分店（含總倉庫）的庫存數量"""
        from django.db.models import Sum
        txns = InventoryTransaction.objects.filter(item=self)
        # 總倉庫
        hq_qty = txns.filter(branch__isnull=True).aggregate(total=Sum('qty'))['total'] or 0
        # 各分店
        branch_stocks = (
            txns.filter(branch__isnull=False)
            .values('branch__id', 'branch__name')
            .annotate(total=Sum('qty'))
        )
        return hq_qty, list(branch_stocks)

class InventoryTransaction(models.Model):
    """庫存異動記錄"""
    TYPE_IN = 'in'              # 入庫
    TYPE_OUT = 'out'            # 出庫
    TYPE_USE = 'use'            # 使用（員工取用）
    TYPE_TRANSFER_OUT = 'tf_out'  # 調撥出
    TYPE_TRANSFER_IN = 'tf_in'    # 調撥入
    TYPE_SERVICE = 'service'    # 服務扣除（自動）
    TYPE_ADJUST = 'adjust'      # 盤點調整
    
    TYPE_CHOICES = [
        (TYPE_IN, '入庫'),
        (TYPE_OUT, '出庫'),
        (TYPE_USE, '使用'),
        (TYPE_TRANSFER_OUT, '調撥出'),
        (TYPE_TRANSFER_IN, '調撥入'),
        (TYPE_SERVICE, '服務扣除'),
        (TYPE_ADJUST, '盤點調整'),
    ]
    
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name="transactions", verbose_name="庫存項目")
    branch = models.ForeignKey(Branch, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="分店", help_text="空白=總倉庫")
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name="異動類型")
    qty = models.IntegerField(verbose_name="數量", help_text="正數=入庫, 負數=出庫")
    lot_no = models.CharField(max_length=40, blank=True, verbose_name="批次號")
    operator = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="inventory_operations", verbose_name="操作人員")
    used_by = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, blank=True, related_name="inventory_usage", verbose_name="使用者", help_text="僅「使用」類型需要填寫")
    related_appointment = models.ForeignKey('Appointment', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="關聯預約")
    transfer = models.ForeignKey('InventoryTransfer', on_delete=models.SET_NULL, null=True, blank=True, related_name="transactions", verbose_name="關聯調撥單")
    note = models.TextField(blank=True, verbose_name="備註")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="操作時間")
    
    class Meta:
        verbose_name = "庫存異動記錄"
        verbose_name_plural = "庫存異動記錄"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.item.name} {self.get_type_display()} {self.qty:+d} ({self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''})"

class InventoryTransfer(models.Model):
    """分店間庫存調撥單"""
    STATUS_PENDING = 'pending'      # 待審核 (總部)
    STATUS_APPROVED = 'approved'    # 已核准 (待分店確認)
    STATUS_CONFIRMED = 'confirmed'  # 待出貨 (分店已確認)
    STATUS_SHIPPED = 'shipped'      # 已出貨
    STATUS_RECEIVED = 'received'    # 已收貨
    STATUS_REJECTED = 'rejected'    # 已拒絕
    STATUS_CANCELED = 'canceled'    # 已取消
    
    STATUS_CHOICES = [
        (STATUS_PENDING, '待審核'),
        (STATUS_APPROVED, '待分店確認'),
        (STATUS_CONFIRMED, '待出貨'),
        (STATUS_SHIPPED, '已出貨'),
        (STATUS_RECEIVED, '已收貨'),
        (STATUS_REJECTED, '已拒絕'),
        (STATUS_CANCELED, '已取消'),
    ]
    
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name="transfers", verbose_name="庫存項目")
    qty = models.PositiveIntegerField(verbose_name="調撥數量")
    from_branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="transfers_out", verbose_name="出貨分店", null=True, blank=True, help_text="空白=總倉庫")
    to_branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="transfers_in", verbose_name="收貨分店", null=True, blank=True, help_text="空白=總倉庫")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING, verbose_name="狀態")
    requested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="transfer_requests", verbose_name="申請人")
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="transfer_approvals", verbose_name="審核人")
    shipped_at = models.DateTimeField(null=True, blank=True, verbose_name="出貨時間")
    received_at = models.DateTimeField(null=True, blank=True, verbose_name="收貨時間")
    note = models.TextField(blank=True, verbose_name="備註")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "庫存調撥單"
        verbose_name_plural = "庫存調撥單"
        ordering = ['-created_at']
    
    def __str__(self):
        from_name = self.from_branch.name if self.from_branch else '總倉庫'
        to_name = self.to_branch.name if self.to_branch else '總倉庫'
        return f"{self.item.name} x{self.qty} ({from_name} → {to_name}) [{self.get_status_display()}]"

class StockLot(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="stock_lots", verbose_name="所屬公司", null=True, blank=True)
    item = models.ForeignKey(InventoryItem, on_delete=models.CASCADE, related_name="lots", verbose_name="庫存項目")
    lot_no = models.CharField(max_length=40, blank=True, verbose_name="批次號")
    qty = models.IntegerField(verbose_name="數量")
    exp_date = models.DateField(null=True, blank=True, verbose_name="到期日")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name="分店")
    
    class Meta:
        verbose_name = "庫存批次"
        verbose_name_plural = "庫存批次"
        unique_together = ['company', 'item', 'lot_no']
    
    def __str__(self):
        return f"{self.item.name}#{self.lot_no}({self.qty})"

class ServiceBillOfMaterials(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="service_boms", verbose_name="所屬公司", null=True, blank=True)
    service = models.ForeignKey(Service, on_delete=models.CASCADE, verbose_name="服務項目")
    item = models.ForeignKey(InventoryItem, on_delete=models.PROTECT, verbose_name="庫存項目")
    qty_per_session = models.FloatField(verbose_name="每次用量")
    
    class Meta:
        verbose_name = "服務用料清單"
        verbose_name_plural = "服務用料清單"
        unique_together = ['company', 'service', 'item']  # 同一公司服務項目和庫存項目組合不能重複

class Appointment(models.Model):
    PENDING, CONFIRMED, DONE, CANCELED, NO_SHOW = ("pending","confirmed","done","canceled","no_show")
    STATUS_CHOICES = [
        (PENDING, "待確認"),
        (CONFIRMED, "已確認"),
        (DONE, "已完成"),
        (CANCELED, "已取消"),
        (NO_SHOW, "未到場")
    ]
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name="appointments", verbose_name="客戶")
    line_user = models.ForeignKey('line.LineUser', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="LINE用戶", help_text="預約的LINE用戶，如果為空則表示非LINE預約")
    branch = models.ForeignKey(Branch, on_delete=models.PROTECT, verbose_name="分店")
    staff = models.ForeignKey(Staff, on_delete=models.PROTECT, verbose_name="員工")
    room = models.ForeignKey(Room, on_delete=models.PROTECT, verbose_name="房間")
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="服務項目")
    service_name = models.CharField(max_length=100, blank=True, verbose_name="服務名稱快照", help_text="建立預約時的服務名稱，避免服務刪除後找不到資訊")
    start_at = models.DateTimeField(verbose_name="開始時間")
    end_at = models.DateTimeField(verbose_name="結束時間")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING, verbose_name="狀態")
    deposit = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name="訂金")
    payment_method = models.ForeignKey('PaymentMethod', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="付款方式")
    points_used = models.IntegerField(default=0, verbose_name="使用點數")
    cash_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0, verbose_name="現金金額")
    
    # 提醒發送狀態追蹤
    reminded_day_before = models.BooleanField(default=False, verbose_name="已發送前一日提醒")
    reminded_2h_before = models.BooleanField(default=False, verbose_name="已發送2小時前提醒")
    
    class Meta:
        verbose_name = "預約"
        verbose_name_plural = "預約"
        permissions = [
            ("can_sync_google_calendar", "Can sync appointments to Google Calendar"),
        ]

    def save(self, *args, **kwargs):
        # 如果有選擇服務，且快照為空，則自動填入快照
        if self.service and not self.service_name:
            self.service_name = self.service.name
        super().save(*args, **kwargs)

    def cancel(self):
        """
        統一處理預約取消的核心邏輯
        返回: (bool, str) -> (是否成功, 訊息)
        """
        if self.status in [self.DONE, self.CANCELED]:
            return False, f"此預約目前狀態為 {self.get_status_display()}，無法取消"
            
        if self.points_used > 0:
            print(f'[DEBUG] 執行取消邏輯 - 開始退還點數: {self.points_used} 點')
            from django.db.models import F
            Customer.objects.filter(id=self.customer.id).update(balance=F('balance') + self.points_used)
            # 重新從資料庫載入客戶資料，確保內存中的 balance 是最新的
            self.customer.refresh_from_db()
            
            # 建立異動記錄
            PointRecord.objects.create(
                customer=self.customer,
                record_type=PointRecord.REFUND,
                points_received=self.points_used,
                payment_method=PointRecord.POINTS_RETURN,
                status=PointRecord.COMPLETED,
                transaction_id=str(self.id),
                notes=f"取消預約退還 (預約ID: {self.id})"
            )
            print(f'[DEBUG] 點數已退還並紀錄: {self.customer.id}')
        
        # 更新狀態
        self.status = self.CANCELED
        self.save()
        
        return True, "預約已成功取消"

class TreatmentNote(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="treatment_notes", verbose_name="所屬公司", null=True, blank=True)
    branch = models.ForeignKey(Branch, on_delete=models.CASCADE, related_name="treatment_notes", verbose_name="所屬分店", null=True, blank=True)
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, related_name="treatment_note", verbose_name="預約")
    photos = models.JSONField(default=list, blank=True, verbose_name="照片")
    note = models.TextField(blank=True, verbose_name="備註")
    
    class Meta:
        verbose_name = "治療記錄"
        verbose_name_plural = "治療記錄"

class PointRecord(models.Model):
    """點數異動記錄（原儲值記錄）"""
    TOPUP, CONSUME, REFUND, ADJUST = ("topup", "consume", "refund", "adjust")
    RECORD_TYPE_CHOICES = [
        (TOPUP, "儲值點數"),
        (CONSUME, "預約扣點"),
        (REFUND, "預約退還"),
        (ADJUST, "系統調整"),
    ]

    CASH, LINE_PAY, APPLE_PAY, POINTS, POINTS_RETURN, OTHER = ("cash", "line_pay", "apple_pay", "points", "points_return", "other")
    PAYMENT_METHOD_CHOICES = [
        (CASH, "現金"),
        (LINE_PAY, "LINE Pay"),
        (APPLE_PAY, "Apple Pay"),
        (POINTS, "點數扣款"),
        (POINTS_RETURN, "點數回補"),
        (OTHER, "其他"),
    ]
    
    PENDING, COMPLETED, FAILED, CANCELLED = ("pending", "completed", "failed", "cancelled")
    STATUS_CHOICES = [
        (PENDING, "處理中"),
        (COMPLETED, "已完成"),
        (FAILED, "失敗"),
        (CANCELLED, "已取消")
    ]
    
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="point_records", verbose_name="客戶")
    record_type = models.CharField(max_length=10, choices=RECORD_TYPE_CHOICES, default=TOPUP, verbose_name="異動類型")
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="金額")
    points_received = models.IntegerField(verbose_name="變動點數", help_text="正數為增加，負數為扣除")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default=CASH, verbose_name="付款方式")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=COMPLETED, verbose_name="狀態")
    transaction_id = models.CharField(max_length=100, blank=True, verbose_name="交易編號/預約ID")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name="完成時間")
    notes = models.TextField(blank=True, verbose_name="備註")
    
    class Meta:
        verbose_name = "點數異動記錄"
        verbose_name_plural = "點數異動記錄"
        ordering = ['-created_at']
    
    def __str__(self):
        type_name = self.get_record_type_display()
        return f"{self.customer.name} - {type_name}: {self.points_received}點"

class TopUpPlan(models.Model):
    """儲值方案"""
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="topup_plans", verbose_name="公司")
    name = models.CharField(max_length=100, verbose_name="方案名稱")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="儲值金額")
    points_received = models.IntegerField(verbose_name="獲得點數")
    bonus_points = models.IntegerField(default=0, verbose_name="額外贈送點數")
    is_active = models.BooleanField(default=True, verbose_name="啟用狀態")
    sort_order = models.IntegerField(default=0, verbose_name="排序")
    description = models.TextField(blank=True, verbose_name="方案說明")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="建立時間")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="更新時間")
    
    class Meta:
        verbose_name = "儲值方案"
        verbose_name_plural = "儲值方案"
        ordering = ['sort_order', 'amount']
        unique_together = ['company', 'amount']  # 同一公司不能有相同金額的方案
    
    def __str__(self):
        return f"{self.name} - ${self.amount} ({self.points_received}點)"
    
    @property
    def total_points(self):
        """總點數 = 基本點數 + 額外贈送點數"""
        return self.points_received + self.bonus_points
    
    @property
    def effective_rate(self):
        """有效匯率 = 總點數 / 儲值金額"""
        if self.amount > 0:
            return float(self.total_points) / float(self.amount)
        return 0

class PaymentMethod(models.Model):
    """付款方式"""
    CASH, LINE_PAY, APPLE_PAY, GOOGLE_PAY, CREDIT_CARD, POINTS = ("cash", "line_pay", "apple_pay", "google_pay", "credit_card", "points")
    PAYMENT_TYPE_CHOICES = [
        (CASH, "現金"),
        (LINE_PAY, "LINE Pay"),
        (APPLE_PAY, "Apple Pay"),
        (GOOGLE_PAY, "Google Pay"),
        (CREDIT_CARD, "信用卡"),
        (POINTS, "點數扣款")
    ]
    
    name = models.CharField(max_length=50, verbose_name="付款方式名稱")
    payment_type = models.CharField(max_length=20, choices=PAYMENT_TYPE_CHOICES, verbose_name="付款類型")
    is_active = models.BooleanField(default=True, verbose_name="啟用狀態")
    icon = models.CharField(max_length=50, blank=True, verbose_name="圖示")
    description = models.TextField(blank=True, verbose_name="說明")
    # 新增：允許使用的公司（多對多關係）
    allowed_companies = models.ManyToManyField(
        Company, 
        blank=True, 
        related_name="allowed_payment_methods",
        verbose_name="允許使用的公司",
        help_text="選擇可以使用此付款方式的公司，留空表示所有公司都可以使用"
    )
    
    class Meta:
        verbose_name = "付款方式"
        verbose_name_plural = "付款方式"
    
    def __str__(self):
        return self.name
    
    def is_available_for_company(self, company):
        """檢查此付款方式是否對指定公司可用"""
        if not self.is_active:
            return False
        # 如果沒有設定允許的公司，表示所有公司都可以使用
        if not self.allowed_companies.exists():
            return True
        # 檢查指定公司是否在允許列表中
        return self.allowed_companies.filter(id=company.id).exists()

class MemberAccessLog(models.Model):
    """會員資料查詢記錄"""
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, verbose_name="操作員工")
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, verbose_name="被查詢會員")
    action = models.CharField(max_length=50, verbose_name="動作", help_text="例如：查看資料、查看點數、搜尋會員")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP位址")
    user_agent = models.TextField(blank=True, verbose_name="瀏覽器資訊")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="查詢時間")

    class Meta:
        verbose_name = "會員查詢記錄"
        verbose_name_plural = "會員查詢記錄"
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.staff.user.username} 查詢了 {self.customer.name} - {self.action}"
