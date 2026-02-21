from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import Permission, User
from django.utils.translation import gettext_lazy as _
from django import forms
from .models import *

# --- 1. 定義 Staff 內嵌 (Inline) 介面 ---
class StaffInline(admin.StackedInline):
    model = Staff
    can_delete = False
    verbose_name_plural = 'BeautyBook 職位角色與分店設定'
    # 加入 company 欄位，用於處理不綁定分店的總部管理員
    fields = ('role', 'company', 'branch', 'skills')
    extra = 1
    max_num = 1

from django.contrib.auth.forms import UserCreationForm, UserChangeForm

# --- 1.2 自定義新增帳號表單 (補上姓名與 Email) ---
class CustomUserCreationForm(UserCreationForm):
    first_name = forms.CharField(label='名字', required=False)
    last_name = forms.CharField(label='姓氏', required=False)
    email = forms.EmailField(label='電子郵件', required=False)

    class Meta(UserCreationForm.Meta):
        fields = ('username', 'first_name', 'last_name', 'email')

# --- 2. 自定義 UserAdmin 接管使用者管理頁面 ---
class UserAdmin(BaseUserAdmin):
    inlines = (StaffInline,)
    
    # 修改列表顯示
    list_display = ('username', 'email', 'get_staff_role', 'is_staff', 'is_superuser')
    readonly_fields = ('quota_management',)
    
    def get_staff_role(self, obj):
        try:
            return obj.staff.get_role_display()
        except:
            return "尚未設定"
    get_staff_role.short_description = '目前角色等級'
    
    def quota_management(self, obj):
        """生成配額管理表格 (僅老闆帳號顯示)"""
        from django.utils.safestring import mark_safe
        if not hasattr(obj, 'staff') or not obj.staff.company:
            return "此帳號尚未綁定公司。"
        
        if obj.staff.role != Staff.ROLE_COMPANY_OWNER:
            return "配額管理僅限「公司負責人」帳號使用。"
            
        company = obj.staff.company
        limits = company.feature_limits or {}
        
        # 取得基本配額
        branches_limit = company.get_limit('branches')
        staff_total_limit = company.get_limit('staff_total')
        staff_per_branch = company.get_limit('staff_per_branch')
        
        # 取得分店列表
        branches = company.branches.all()
        overrides = limits.get('staff_overrides', {})
        
        # 構建 HTML 表格
        html = f"""
        <div class="quota-container" style="background: #f8f9fa; padding: 20px; border-radius: 8px; border: 1px solid #dee2e6;">
            <h4 style="margin-top:0; color:#333;"><i class="fas fa-chart-line"></i> 集團資源配額設定</h4>
            <table style="width:100%; border-collapse: collapse; margin-bottom: 20px;">
                <tr style="border-bottom: 1px solid #ddd;">
                    <th style="padding: 10px; text-align: left; width: 200px;">項目</th>
                    <th style="padding: 10px; text-align: left;">配額上限 (請輸入數字)</th>
                    <th style="padding: 10px; text-align: left;">說明</th>
                </tr>
                <tr>
                    <td style="padding: 10px;"><b>分店總數上限</b></td>
                    <td style="padding: 10px;"><input type="number" name="q_branches" value="{branches_limit}" style="width: 80px; padding: 5px;"> 間</td>
                    <td style="padding: 10px; color: #666;">該集團最多可開設的分店數量</td>
                </tr>
                <tr>
                    <td style="padding: 10px;"><b>集團員工總人數</b></td>
                    <td style="padding: 10px;"><input type="number" name="q_staff_total" value="{staff_total_limit}" style="width: 80px; padding: 5px;"> 名</td>
                    <td style="padding: 10px; color: #666;">全集團加總員工配額 (不可超過此數)</td>
                </tr>
                <tr>
                    <td style="padding: 10px;"><b>分店員工預設上限</b></td>
                    <td style="padding: 10px;"><input type="number" name="q_staff_per_branch" value="{staff_per_branch}" style="width: 80px; padding: 5px;"> 名</td>
                    <td style="padding: 10px; color: #666;">新分店或未特別設定的分店預設人數</td>
                </tr>
            </table>

            <h4 style="color:#007bff;"><i class="fas fa-store"></i> 分店別單獨上限設定</h4>
            <table style="width:100%; border-collapse: collapse;">
                <tr style="background: #e9ecef;">
                    <th style="padding: 8px; text-align: left;">分店名稱</th>
                    <th style="padding: 8px; text-align: left;">專屬名額 (留空則套用預設值)</th>
                </tr>
        """
        
        for b in branches:
            b_val = overrides.get(str(b.id)) or overrides.get(b.name, "")
            html += f"""
                <tr style="border-bottom: 1px solid #eee;">
                    <td style="padding: 8px;">{b.name} <small class="text-muted">(ID: {b.id})</small></td>
                    <td style="padding: 8px;">
                        <input type="number" name="q_override_staff_{b.id}" value="{b_val}" placeholder="{staff_per_branch}" style="width: 80px; padding: 3px;"> 名
                    </td>
                </tr>
            """
            
        html += """
            </table>
            <p style="margin-top: 15px; font-size: 0.9em; color: #dc3545;">* 修改後請點擊頁面最下方的「儲存」按鈕以生效。</p>
        </div>
        """
        return mark_safe(html)
    quota_management.short_description = "集團方案配額控管"

    # 強制修正：確保「新增使用者」流程正確
    add_form = CustomUserCreationForm
    form = UserChangeForm # 編輯時使用標準 ChangeForm

    # 修正：使用正確的密碼欄位名稱 (password1, password2)
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'password1', 'password2'),
        }),
        ('基本資訊', {
            'fields': ('first_name', 'last_name', 'email'),
        }),
    )

    def get_inlines(self, request, obj=None):
        """新增或編輯使用者時，皆顯示職位角色下拉選單"""
        return self.inlines

    def get_fieldsets(self, request, obj=None):
        """編輯使用者時，顯示權限管理表格"""
        fieldsets = list(super().get_fieldsets(request, obj))
        
        # 只有在編輯「公司負責人」時加入配額管理區塊
        if obj and hasattr(obj, 'staff') and obj.staff.role == Staff.ROLE_COMPANY_OWNER:
            fieldsets.append(
                ('集團資源配置 (License Quota)', {
                    'fields': ('quota_management',),
                })
            )
            
        if obj:  # 編輯頁
            for fieldset in fieldsets:
                # 判定權限區塊並過濾欄位 (不再依賴翻譯，直接看 fields 內容)
                fs_fields = fieldset[1].get('fields', [])
                if 'is_staff' in fs_fields or 'is_superuser' in fs_fields:
                    fields = list(fs_fields)
                    for f in ['is_staff', 'is_superuser']:
                        if f in fields:
                            fields.remove(f)
                    fieldset[1]['fields'] = tuple(fields)
        return tuple(fieldsets)

    def save_related(self, request, form, formsets, change):
        """儲存後處理角色同步與「配額表格」數據"""
        super().save_related(request, form, formsets, change)
        obj = form.instance
        
        # 處理配額表格儲存邏輯
        if hasattr(obj, 'staff') and obj.staff.role == Staff.ROLE_COMPANY_OWNER:
            company = obj.staff.company
            if company:
                # 讀取 POST 中的 q_ 系列數據
                limits = company.feature_limits or {}
                
                # 1. 儲存全域數值
                try:
                    limits['branches'] = int(request.POST.get('q_branches', 1))
                    limits['staff_total'] = int(request.POST.get('q_staff_total', 20))
                    limits['staff_per_branch'] = int(request.POST.get('q_staff_per_branch', 5))
                except (ValueError, TypeError):
                    pass
                
                # 2. 儲存分店 Override 數值
                staff_overrides = {}
                for key, value in request.POST.items():
                    if key.startswith('q_override_staff_') and value.strip():
                        b_id = key.replace('q_override_staff_', '')
                        try:
                            staff_overrides[b_id] = int(value)
                        except ValueError:
                            pass
                
                limits['staff_overrides'] = staff_overrides
                company.feature_limits = limits
                company.save()
        
        if hasattr(obj, 'staff'):
            staff = obj.staff
            
            # 自動同步公司資訊：如果選了分店但沒選公司，自動填入分店的公司
            if staff.branch and not staff.company:
                staff.company = staff.branch.company
                staff.save()
            
            is_super = (staff.role == Staff.ROLE_SUPER_ADMIN)
            # 全體員工設為 is_staff=True，超級角色連動 is_superuser
            if obj.is_superuser != is_super or not obj.is_staff:
                obj.is_staff = True
                obj.is_superuser = is_super
                obj.save()

# 重新註冊 User 控制台
try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass
admin.site.register(User, UserAdmin)

# --- 3. 原有其他設定 ---

class CompanyForm(forms.ModelForm):
    """公司表單，密碼字段使用密碼輸入框"""
    class Meta:
        model = Company
        fields = '__all__'
        widgets = {
            'password': forms.PasswordInput(attrs={'placeholder': '留空則使用預設密碼 admin123'}),
        }

# 自定義權限翻譯
PERMISSION_TRANSLATIONS = {
    'add_branch': '可以新增分店',
    'change_branch': '可以修改分店', 
    'delete_branch': '可以刪除分店',
    'view_branch': '可以查看分店',
    
    'add_service': '可以新增服務項目',
    'change_service': '可以修改服務項目',
    'delete_service': '可以刪除服務項目', 
    'view_service': '可以查看服務項目',
    
    'add_room': '可以新增房間',
    'change_room': '可以修改房間',
    'delete_room': '可以刪除房間',
    'view_room': '可以查看房間',
    
    'add_customer': '可以新增客戶',
    'change_customer': '可以修改客戶',
    'delete_customer': '可以刪除客戶',
    'view_customer': '可以查看客戶',
    
    'add_staff': '可以新增員工',
    'change_staff': '可以修改員工',
    'delete_staff': '可以刪除員工',
    'view_staff': '可以查看員工',
    
    'add_inventoryitem': '可以新增庫存項目',
    'change_inventoryitem': '可以修改庫存項目',
    'delete_inventoryitem': '可以刪除庫存項目',
    'view_inventoryitem': '可以查看庫存項目',
    
    'add_stocklot': '可以新增庫存批次',
    'change_stocklot': '可以修改庫存批次',
    'delete_stocklot': '可以刪除庫存批次',
    'view_stocklot': '可以查看庫存批次',
    
    'add_servicebillofmaterials': '可以新增服務用料清單',
    'change_servicebillofmaterials': '可以修改服務用料清單',
    'delete_servicebillofmaterials': '可以刪除服務用料清單',
    'view_servicebillofmaterials': '可以查看服務用料清單',
    
    'add_appointment': '可以新增預約',
    'change_appointment': '可以修改預約',
    'delete_appointment': '可以刪除預約',
    'view_appointment': '可以查看預約',
    
    'add_treatmentnote': '可以新增治療記錄',
    'change_treatmentnote': '可以修改治療記錄',
    'delete_treatmentnote': '可以刪除治療記錄',
    'view_treatmentnote': '可以查看治療記錄',
    'view_memberaccesslog': '可以查看會員查詢記錄',
}

class CustomPermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'content_type', 'codename', 'get_translated_name')
    list_filter = ('content_type',)
    search_fields = ('name', 'codename')
    
    def get_translated_name(self, obj):
        """返回翻譯後的權限名稱"""
        if obj.codename in PERMISSION_TRANSLATIONS:
            return PERMISSION_TRANSLATIONS[obj.codename]
        return obj.name
    get_translated_name.short_description = '中文名稱'

# 註冊自定義權限管理
try:
    admin.site.unregister(Permission)
except admin.sites.NotRegistered:
    pass
admin.site.register(Permission, CustomPermissionAdmin)

# 註冊所有模型
@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    form = CompanyForm
    list_display = ['name', 'code', 'company_type', 'branch_count', 'is_active', 'created_at', 'admin_user_status']
    list_filter = ['company_type', 'is_active', 'created_at']
    search_fields = ['name', 'code', 'contact_email', 'contact_phone']
    readonly_fields = ['created_at', 'admin_user_status']
    actions = ['reset_admin_password']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'code', 'company_type', 'is_active'),
        }),
        ('聯絡資訊', {
            'fields': ('contact_email', 'contact_phone', 'description'),
            'classes': ('collapse',)
        }),
        ('功能與配額', {
            'fields': ('feature_limits', 'enable_access_log'),
            'description': '在 JSON 中設定額度，例如：{"branches": 3, "staff": 10}'
        }),
        ('密碼設定', {
            'fields': ('password', 'admin_user_status'),
            'description': '設定公司/集團的密碼，同時也是後台登入密碼。留空則使用預設密碼 admin123'
        }),
        ('時間記錄', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        }),
    )
    
    def branch_count(self, obj):
        return obj.branches.count()
    branch_count.short_description = '分店數量'
    
    def admin_user_status(self, obj):
        """顯示管理員用戶狀態"""
        admin_user = obj.get_admin_user()
        if admin_user:
            return f"✅ 已創建 (用戶名: {admin_user.username})"
        else:
            return "❌ 未創建"
    admin_user_status.short_description = '管理員用戶狀態'
    
    def reset_admin_password(self, request, queryset):
        """批量重置管理員密碼"""
        from django.contrib import messages
        import secrets
        import string
        
        success_count = 0
        for company in queryset:
            # 生成隨機密碼
            new_password = ''.join(secrets.choice(string.ascii_letters + string.digits) for _ in range(8))
            
            if company.reset_admin_password(new_password):
                success_count += 1
                messages.success(request, f"已為 {company.name} 重置密碼為: {new_password}")
            else:
                messages.error(request, f"重置 {company.name} 密碼失敗")
        
        messages.success(request, f"成功重置了 {success_count} 個公司的密碼")
    reset_admin_password.short_description = "重置管理員密碼"
    
    def save_model(self, request, obj, form, change):
        if not change and not obj.code:  # 新建時且沒有填寫代碼時自動生成
            # 根據公司名稱生成 URL 友善的代碼
            import re
            from django.utils.text import slugify
            
            # 先嘗試英文 slug
            base_code = slugify(obj.name)
            
            # 如果 slug 為空（純中文名稱），則使用拼音或預設格式
            if not base_code:
                # 對於中文名稱，生成簡單的代碼格式
                if obj.company_type == 'chain':
                    base_code = f"chain-{Company.objects.filter(company_type='chain').count() + 1:03d}"
                else:
                    base_code = f"studio-{Company.objects.filter(company_type='single').count() + 1:03d}"
            
            # 限制長度並確保唯一性
            base_code = base_code[:20]  # 限制長度
            
            # 檢查代碼是否已存在，如果存在則添加數字後綴
            counter = 1
            code = base_code
            while Company.objects.filter(code=code).exists():
                code = f"{base_code}-{counter:03d}"
                counter += 1
            
            obj.code = code
        super().save_model(request, obj, form, change)

@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'code', 'phone', 'address', 'staff_count']
    list_filter = ['company']
    search_fields = ['name', 'code', 'phone', 'address', 'company__name']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'company', 'code', 'phone', 'address'),
            'description': '分店代碼用於 LINE Bot URL。建議格式：taipei-001, studio-main。留空則根據公司代碼自動生成。'
        }),
    )
    
    def staff_count(self, obj):
        return obj.staffs.count()
    staff_count.short_description = '員工數量'

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'branch', 'price', 'duration_min', 'is_active']
    list_filter = ['company', 'branch', 'is_active']
    search_fields = ['name', 'description', 'company__name', 'branch__name']
    ordering = ['company', 'branch', 'name']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'company', 'branch', 'is_active')
        }),
        ('服務設定', {
            'fields': ('duration_min', 'price', 'buffer_min')
        }),
        ('詳細資訊', {
            'fields': ('description',),
            'classes': ('collapse',)
        })
    )

@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'branch', 'company_name', 'allow_double']
    list_filter = ['branch', 'allow_double']
    search_fields = ['name', 'branch__name', 'branch__company__name']
    
    def company_name(self, obj):
        return obj.branch.company.name if obj.branch and obj.branch.company else '未設定'
    company_name.short_description = '所屬公司'

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['name', 'company_name', 'phone', 'email', 'balance', 'points']
    list_filter = ['company', 'balance', 'points']
    search_fields = ['name', 'phone', 'email']
    
    def company_name(self, obj):
        return obj.company.name if obj.company else '未設定'
    company_name.short_description = '所屬公司'

class StaffInlineForm(forms.ModelForm):
    """員工內聯表單 - 包含用戶創建功能"""
    # 用戶基本資訊
    first_name = forms.CharField(max_length=30, label='姓')
    last_name = forms.CharField(max_length=30, label='名')
    username = forms.CharField(max_length=150, label='用戶名', help_text='用於登入系統，建議格式：wang.meili')
    email = forms.EmailField(label='電子郵件')
    password = forms.CharField(widget=forms.PasswordInput, label='密碼', help_text='至少8個字符')
    
    # 公司選擇（用於過濾分店，不直接儲存）
    company = forms.ModelChoiceField(
        queryset=Company.objects.all(),
        required=False,
        label='所屬公司/集團',
        help_text='先選擇公司，分店選項會自動更新為該公司下的分店。個人工作室可以不選分店。'
    )
    
    class Meta:
        model = Staff
        fields = ['company', 'branch', 'role', 'skills', 'working_days', 'breaks']
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # 如果是編輯現有員工，預填用戶資訊
        if self.instance and self.instance.pk and self.instance.user:
            user = self.instance.user
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['username'].initial = user.username
            self.fields['email'].initial = user.email
            # 編輯時不顯示密碼欄位
            del self.fields['password']
            
            # 預設選擇公司（用於界面顯示）
            if self.instance.company:
                self.fields['company'].initial = self.instance.company
            elif self.instance.branch and self.instance.branch.company:
                self.fields['company'].initial = self.instance.branch.company
        
        # 設定分店選項的初始 queryset（空的，等待公司選擇）
        if 'company' in self.data:
            # 如果已選擇公司，過濾分店
            try:
                company_id = int(self.data.get('company'))
                self.fields['branch'].queryset = Branch.objects.filter(company_id=company_id)
            except (ValueError, TypeError):
                self.fields['branch'].queryset = Branch.objects.none()
        elif self.instance and self.instance.pk and self.instance.branch:
            # 編輯時顯示該員工公司的所有分店
            self.fields['branch'].queryset = Branch.objects.filter(company=self.instance.branch.company)
        else:
            # 新增時預設為空
            self.fields['branch'].queryset = Branch.objects.none()
    
    def clean_username(self):
        username = self.cleaned_data['username']
        # 檢查用戶名是否已存在（編輯時排除自己）
        existing_user = User.objects.filter(username=username)
        if self.instance and self.instance.pk and self.instance.user:
            existing_user = existing_user.exclude(pk=self.instance.user.pk)
        
        if existing_user.exists():
            raise forms.ValidationError('此用戶名已存在，請選擇其他用戶名')
        return username
    
    def save(self, commit=True):
        staff = super().save(commit=False)
        
        # 確保公司欄位正確
        if not staff.company and self.cleaned_data.get('company'):
            staff.company = self.cleaned_data['company']
        elif staff.branch and not staff.company:
            staff.company = staff.branch.company
        
        # 處理個人工作室沒有分店的情況
        if not staff.branch and self.cleaned_data.get('company'):
            company = self.cleaned_data['company']
            if company.company_type == 'single':  # 個人工作室
                # 為個人工作室創建預設分店
                branch, created = Branch.objects.get_or_create(
                    company=company,
                    name=f"{company.name}",
                    defaults={
                        'code': f"{company.code}-main",
                        'address': ""
                    }
                )
                staff.branch = branch
                if created:
                    print(f'為個人工作室 {company.name} 自動創建分店: {branch.name}')
        
        if not staff.user_id:  # 新建員工
            # 創建新用戶
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                email=self.cleaned_data['email'],
                password=self.cleaned_data['password'],
                first_name=self.cleaned_data['first_name'],
                last_name=self.cleaned_data['last_name'],
                is_staff=True,  # 允許登入 admin
                is_active=True
            )
            staff.user = user
        else:  # 編輯現有員工
            # 更新用戶資訊
            user = staff.user
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.username = self.cleaned_data['username']
            user.email = self.cleaned_data['email']
            user.save()
        
        if commit:
            staff.save()
            # 根據角色自動分配權限
            self._assign_permissions_by_role(staff)
        
        return staff
    
    def _assign_permissions_by_role(self, staff):
        """根據員工角色自動分配權限"""
        from django.contrib.auth.models import Permission
        
        user = staff.user
        
        # 清空現有權限
        user.user_permissions.clear()
        
        # 根據角色分配權限
        if staff.role == Staff.ROLE_SUPER_ADMIN:
            # 超級管理員：所有權限
            all_permissions = Permission.objects.all()
            user.user_permissions.set(all_permissions)
        elif staff.role == Staff.ROLE_COMPANY_ADMIN:
            # 公司管理員：所有 view 權限 + 部分 add/change 權限
            permissions = Permission.objects.filter(
                codename__in=[
                    'view_appointment', 'view_customer', 'view_inventoryitem', 
                    'view_service', 'view_room', 'view_paymentmethod',
                    'add_appointment', 'change_appointment', 'add_customer', 
                    'change_customer', 'add_inventoryitem', 'change_inventoryitem',
                    'add_service', 'change_service', 'add_room', 'change_room'
                ]
            )
            user.user_permissions.set(permissions)
        elif staff.role == Staff.ROLE_BRANCH_ADMIN:
            # 分店管理員：view 權限 + 部分 add/change 權限
            permissions = Permission.objects.filter(
                codename__in=[
                    'view_appointment', 'view_customer', 'view_inventoryitem', 
                    'view_service', 'view_room', 'view_paymentmethod',
                    'add_appointment', 'change_appointment', 'add_customer', 
                    'change_customer', 'add_inventoryitem', 'change_inventoryitem',
                    'add_service', 'change_service', 'add_room', 'change_room'
                ]
            )
            user.user_permissions.set(permissions)
        else:
            # 一般員工：只有 view 權限（後續可在權限管理頁面添加更多權限）
            permissions = Permission.objects.filter(
                codename__in=[
                    'view_appointment', 'view_customer', 'view_inventoryitem', 
                    'view_service', 'view_room', 'view_paymentmethod'
                ]
            )
            user.user_permissions.set(permissions)

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    form = StaffInlineForm
    list_display = ['staff_name', 'branch', 'username', 'skills_count']
    list_filter = ['branch', 'skills']
    search_fields = ['user__first_name', 'user__last_name', 'user__username', 'branch__name']
    filter_horizontal = ['skills']
    
    def get_fieldsets(self, request, obj=None):
        """動態調整 fieldsets，編輯時不顯示密碼欄位"""
        if obj:  # 編輯現有員工
            return (
                ('員工基本資訊', {
                    'fields': ('first_name', 'last_name', 'username', 'email'),
                    'description': '修改員工的基本資訊，密碼修改請到「用戶」功能'
                }),
                ('工作資訊', {
                    'fields': ('company', 'branch'),
                    'description': '先選擇公司/集團，再選擇分店。個人工作室如果不選分店，系統會自動創建預設分店。'
                }),
                ('專業技能', {
                    'fields': ('skills',),
                    'description': '選擇該員工能提供的服務項目'
                }),
                ('工作安排', {
                    'fields': ('working_days', 'breaks'),
                    'classes': ('collapse',),
                    'description': '設定員工的工作日和休息時間'
                }),
            )
        else:  # 新增員工
            return (
                ('員工基本資訊', {
                    'fields': ('first_name', 'last_name', 'username', 'email', 'password'),
                    'description': '填寫員工的基本資訊，系統會自動創建對應的用戶帳號'
                }),
                ('工作資訊', {
                    'fields': ('company', 'branch'),
                    'description': '先選擇公司/集團，再選擇分店。個人工作室如果不選分店，系統會自動創建預設分店。'
                }),
                ('專業技能', {
                    'fields': ('skills',),
                    'description': '選擇該員工能提供的服務項目'
                }),
                ('工作安排', {
                    'fields': ('working_days', 'breaks'),
                    'classes': ('collapse',),
                    'description': '設定員工的工作日和休息時間'
                }),
            )
    
    class Media:
        js = ('admin/js/staff_admin.js',)
        css = {
            'all': ('admin/css/staff_admin.css',)
        }
    
    def staff_name(self, obj):
        return f"{obj.user.first_name}{obj.user.last_name}"
    staff_name.short_description = '員工姓名'
    
    def username(self, obj):
        return obj.user.username
    username.short_description = '用戶名'
    
    def skills_count(self, obj):
        return obj.skills.count()
    skills_count.short_description = '技能數量'
    
    # 添加自定義的表單說明
    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        
        # 為分店選擇添加說明文字和自定義顯示
        if 'branch' in form.base_fields:
            form.base_fields['branch'].help_text = (
                "選擇分店會自動決定員工所屬的公司/集團。"
                "如果看不到想要的分店，請先到「分店」功能新增分店。"
            )
            
            # 自定義分店選擇的 queryset，按公司分組顯示
            form.base_fields['branch'].queryset = Branch.objects.select_related('company').order_by('company__name', 'name')
        
        # 為用戶選擇添加說明文字  
        if 'user' in form.base_fields:
            form.base_fields['user'].help_text = (
                "選擇現有用戶帳號。如果需要新增用戶，請先到「用戶」功能新增，"
                "或點擊右側的「+」按鈕快速新增用戶。"
            )
            
        return form

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'branch', 'sku', 'unit', 'threshold', 'is_active']
    list_filter = ['company', 'branch', 'is_active']
    search_fields = ['name', 'sku', 'description', 'company__name', 'branch__name']
    ordering = ['company', 'branch', 'name']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'company', 'branch', 'sku', 'initial_stock', 'is_active')
        }),
        ('庫存設定', {
            'fields': ('unit', 'threshold')
        }),
        ('詳細資訊', {
            'fields': ('description',),
            'classes': ('collapse',)
        })
    )

@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'item', 'branch_display', 'type', 'qty', 'operator']
    list_filter = ['type', 'created_at', 'branch', 'item__company']
    search_fields = ['item__name', 'note', 'lot_no']
    ordering = ['-created_at']
    readonly_fields = ['created_at']
    
    def branch_display(self, obj):
        return obj.branch.name if obj.branch else '總倉庫'
    branch_display.short_description = '地點'

@admin.register(InventoryTransfer)
class InventoryTransferAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'item', 'qty', 'from_branch_name', 'to_branch_name', 'status', 'requested_by']
    list_filter = ['status', 'created_at', 'from_branch', 'to_branch']
    search_fields = ['item__name', 'note']
    ordering = ['-created_at']
    
    def from_branch_name(self, obj):
        return obj.from_branch.name if obj.from_branch else '總倉庫'
    from_branch_name.short_description = '出貨分店'
    
    def to_branch_name(self, obj):
        return obj.to_branch.name if obj.to_branch else '總倉庫'
    to_branch_name.short_description = '收貨分店'

@admin.register(StockLot)
class StockLotAdmin(admin.ModelAdmin):
    list_display = ['item', 'company', 'branch', 'lot_no', 'qty', 'exp_date']
    list_filter = ['company', 'branch', 'exp_date']
    search_fields = ['item__name', 'lot_no', 'company__name', 'branch__name']
    ordering = ['company', 'item', 'lot_no']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('item', 'company', 'branch', 'lot_no')
        }),
        ('庫存資訊', {
            'fields': ('qty', 'exp_date')
        })
    )

@admin.register(ServiceBillOfMaterials)
class ServiceBillOfMaterialsAdmin(admin.ModelAdmin):
    list_display = ['service', 'item', 'company', 'qty_per_session']
    list_filter = ['company', 'service__branch', 'item__branch']
    search_fields = ['service__name', 'item__name', 'company__name']
    ordering = ['company', 'service', 'item']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('service', 'item', 'company')
        }),
        ('用量設定', {
            'fields': ('qty_per_session',)
        })
    )

@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'customer', 'line_user_display', 'company_name', 'branch', 'staff_name', 'service', 'start_at', 'status']
    list_filter = ['branch__company', 'branch', 'status', 'start_at', 'line_user']
    search_fields = ['customer__name', 'staff__user__first_name', 'staff__user__last_name', 'service__name', 'line_user__display_name', 'line_user__line_user_id']
    
    def staff_name(self, obj):
        return f"{obj.staff.user.first_name}{obj.staff.user.last_name}"
    staff_name.short_description = '服務人員'
    
    def company_name(self, obj):
        if obj.branch and obj.branch.company:
            return obj.branch.company.name
        return '未設定'
    company_name.short_description = '集團/總公司'
    
    def line_user_display(self, obj):
        if obj.line_user:
            return f"{obj.line_user.display_name} ({obj.line_user.line_user_id[:8]}...)"
        return '非LINE預約'
    line_user_display.short_description = 'LINE用戶'

@admin.register(PointRecord)
class PointRecordAdmin(admin.ModelAdmin):
    list_display = ['customer', 'record_type', 'points_received', 'amount', 'payment_method', 'status', 'created_at']
    list_filter = ['record_type', 'status', 'payment_method', 'created_at']
    search_fields = ['customer__name', 'transaction_id', 'notes']
    readonly_fields = ['created_at', 'completed_at']
    ordering = ['-created_at']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('customer', 'record_type', 'points_received', 'amount')
        }),
        ('付款資訊', {
            'fields': ('payment_method', 'status', 'transaction_id')
        }),
        ('時間資訊', {
            'fields': ('created_at', 'completed_at'),
            'classes': ('collapse',)
        }),
        ('備註', {
            'fields': ('notes',),
            'classes': ('collapse',)
        })
    )

@admin.register(TopUpPlan)
class TopUpPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'company', 'amount', 'points_received', 'bonus_points', 'total_points', 'effective_rate', 'is_active', 'sort_order']
    list_filter = ['company', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    ordering = ['company', 'sort_order', 'amount']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('company', 'name', 'amount', 'is_active', 'sort_order')
        }),
        ('點數設定', {
            'fields': ('points_received', 'bonus_points'),
            'description': '基本點數 + 額外贈送點數 = 總點數'
        }),
        ('方案說明', {
            'fields': ('description',),
            'classes': ('collapse',)
        }),
        ('時間記錄', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    readonly_fields = ['created_at', 'updated_at', 'total_points', 'effective_rate']
    
    def total_points(self, obj):
        return obj.total_points
    total_points.short_description = '總點數'
    
    def effective_rate(self, obj):
        return f"{obj.effective_rate:.2f}"
    effective_rate.short_description = '有效匯率'

@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ['name', 'payment_type', 'is_active', 'allowed_companies_display']
    list_filter = ['payment_type', 'is_active']
    search_fields = ['name', 'description']
    ordering = ['name']
    filter_horizontal = ['allowed_companies']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('name', 'payment_type', 'is_active')
        }),
        ('詳細設定', {
            'fields': ('icon', 'description'),
            'classes': ('collapse',)
        }),
        ('公司限制', {
            'fields': ('allowed_companies',),
            'description': '選擇可以使用此付款方式的公司。留空表示所有公司都可以使用。'
        }),
    )
    
    def allowed_companies_display(self, obj):
        """顯示允許使用的公司"""
        companies = obj.allowed_companies.all()
        if companies.exists():
            return ", ".join([company.name for company in companies])
        return "所有公司"
    allowed_companies_display.short_description = '允許使用的公司'

@admin.register(TreatmentNote)
class TreatmentNoteAdmin(admin.ModelAdmin):
    list_display = ['appointment', 'company', 'branch']
    list_filter = ['company', 'branch']
    search_fields = ['appointment__customer__name', 'note', 'company__name', 'branch__name']
    ordering = ['company', 'branch']
    
    fieldsets = (
        ('基本資訊', {
            'fields': ('appointment', 'company', 'branch')
        }),
        ('治療記錄', {
            'fields': ('note', 'photos')
        })
    )

@admin.register(MemberAccessLog)
class MemberAccessLogAdmin(admin.ModelAdmin):
    list_display = ['created_at', 'staff', 'customer', 'action', 'ip_address']
    list_filter = ['action', 'created_at', 'staff__branch__company', 'staff__branch']
    search_fields = ['staff__user__username', 'customer__name', 'action', 'ip_address']
    readonly_fields = ['created_at', 'staff', 'customer', 'action', 'ip_address', 'user_agent']
    ordering = ['-created_at']

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser