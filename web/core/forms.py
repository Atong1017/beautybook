from django import forms
from .models import Customer, Service, Room, InventoryItem, InventoryTransaction, InventoryTransfer, Appointment, PaymentMethod, PointRecord, Branch, Staff
from django.contrib.auth.models import User

class CustomerForm(forms.ModelForm):
    class Meta:
        model = Customer
        fields = ['name', 'phone', 'email', 'balance', 'points']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'balance': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'readonly': True}),
            'points': forms.NumberInput(attrs={'class': 'form-control', 'readonly': True}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 設置 balance 欄位為只讀
        self.fields['balance'].widget.attrs['readonly'] = True
        self.fields['balance'].help_text = '此欄位只供查看，無法在此修改。請使用「會員點數管理」功能進行點數操作。'

class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ['name', 'duration_min', 'price', 'points_required', 'buffer_min', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'duration_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'points_required': forms.NumberInput(attrs={'class': 'form-control'}),
            'buffer_min': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.company = kwargs.pop('company', None)
        self.branch = kwargs.pop('branch', None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name and self.company:
            # 檢查是否存在相同名稱的服務（排除目前正在編輯的物件）
            queryset = Service.objects.filter(
                company=self.company,
                branch=self.branch,
                name=name
            )
            if self.instance and self.instance.pk:
                queryset = queryset.exclude(pk=self.instance.pk)
            
            if queryset.exists():
                branch_name = self.branch.name if self.branch else "總公司"
                raise forms.ValidationError(f"「{branch_name}」已存在名為「{name}」的服務，請換個名稱。")
        return name

class RoomForm(forms.ModelForm):
    class Meta:
        model = Room
        fields = ['name', 'allow_double']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'allow_double': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class InventoryItemForm(forms.ModelForm):
    class Meta:
        model = InventoryItem
        fields = ['name', 'sku', 'unit', 'initial_stock', 'branch', 'threshold', 'is_active', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'sku': forms.TextInput(attrs={'class': 'form-control'}),
            'unit': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '例如：瓶、個'}),
            'initial_stock': forms.NumberInput(attrs={'class': 'form-control'}),
            'branch': forms.Select(attrs={'class': 'form-control'}),
            'threshold': forms.NumberInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
        labels = {
            'branch': '所屬分店',
            'is_active': '是否啟用',
        }
    
    def __init__(self, *args, **kwargs):
        company = kwargs.pop('company', None)
        staff = kwargs.pop('staff', None)
        super().__init__(*args, **kwargs)
        
        if company:
            # 限制只能選該公司的分店
            branches = Branch.objects.filter(company=company)
            # 加入「總倉庫」選項（branch=None）
            self.fields['branch'].queryset = branches
            self.fields['branch'].required = False
            self.fields['branch'].empty_label = '總倉庫'
        
        # 分店管理員：自動帶入自己的分店且不可更改
        if staff and staff.role == Staff.ROLE_BRANCH_ADMIN and staff.branch:
            self.fields['branch'].initial = staff.branch.id
            self.fields['branch'].widget = forms.HiddenInput()
            # 增加一個顯示用的唯讀欄位
            self.fields['branch_display'] = forms.CharField(
                label='所屬分店',
                initial=staff.branch.name,
                widget=forms.TextInput(attrs={'class': 'form-control', 'readonly': True}),
                required=False,
            )


class InventoryTransactionForm(forms.Form):
    """庫存異動表單（入庫/出庫/使用）"""
    TYPE_CHOICES = [
        (InventoryTransaction.TYPE_IN, '入庫'),
        (InventoryTransaction.TYPE_OUT, '出庫'),
        (InventoryTransaction.TYPE_USE, '使用（員工取用）'),
        (InventoryTransaction.TYPE_ADJUST, '盤點調整'),
    ]
    
    transaction_type = forms.ChoiceField(
        choices=TYPE_CHOICES,
        label='異動類型',
        widget=forms.Select(attrs={'class': 'form-control', 'onchange': 'toggleFields()'}),
    )
    branch = forms.ModelChoiceField(
        queryset=Branch.objects.none(),
        label='分店',
        required=False,
        empty_label='總倉庫',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )
    adjust_direction = forms.ChoiceField(
        choices=[('add', '增加 (+)'), ('subtract', '減少 (-)')],
        label='調整方向',
        required=False,
        initial='add',
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text='僅「盤點調整」時有效'
    )
    qty = forms.IntegerField(
        label='數量',
        min_value=1,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '請輸入正整數'}),
    )
    used_by = forms.ModelChoiceField(
        queryset=Staff.objects.none(),
        label='使用者（員工）',
        required=False,
        widget=forms.Select(attrs={'class': 'form-control'}),
        help_text='僅「使用」類型需要填寫',
    )
    lot_no = forms.CharField(
        label='批次號',
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '選填'}),
    )
    note = forms.CharField(
        label='備註',
        required=False,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
    )
    
    def __init__(self, *args, **kwargs):
        company = kwargs.pop('company', None)
        staff = kwargs.pop('staff', None)
        super().__init__(*args, **kwargs)
        
        if company:
            self.fields['branch'].queryset = Branch.objects.filter(company=company)
            # used_by 顯示該公司所有員工
            from django.db.models import Q
            self.fields['used_by'].queryset = Staff.objects.filter(
                Q(company=company) | Q(branch__company=company)
            ).select_related('user').distinct()
        
        # 分店管理員：自動鎖定分店
        if staff and staff.role == Staff.ROLE_BRANCH_ADMIN and staff.branch:
            self.fields['branch'].initial = staff.branch.id
            self.fields['branch'].widget = forms.HiddenInput()



class InventoryTransferForm(forms.ModelForm):
    """庫存調撥單表單"""
    class Meta:
        model = InventoryTransfer
        fields = ['item', 'qty', 'from_branch', 'to_branch', 'note']
        widgets = {
            'item': forms.Select(attrs={'class': 'form-control'}),
            'qty': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'from_branch': forms.Select(attrs={'class': 'form-control'}),
            'to_branch': forms.Select(attrs={'class': 'form-control'}),
            'note': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    
    def __init__(self, *args, **kwargs):
        company = kwargs.pop('company', None)
        super().__init__(*args, **kwargs)
        if company:
            # 限制品項與分店為該公司的
            self.fields['item'].queryset = InventoryItem.objects.filter(company=company, is_active=True)
            branches = Branch.objects.filter(company=company)
            self.fields['from_branch'].queryset = branches
            self.fields['to_branch'].queryset = branches
            self.fields['from_branch'].empty_label = '總倉庫'
            self.fields['to_branch'].empty_label = '總倉庫'
    
    def clean(self):
        cleaned_data = super().clean()
        from_b = cleaned_data.get('from_branch')
        to_b = cleaned_data.get('to_branch')
        if from_b and to_b and from_b == to_b:
            raise forms.ValidationError("出貨分店與收貨分店不能相同")
        return cleaned_data


class AppointmentForm(forms.ModelForm):
    # 自定義開始時間欄位
    start_at = forms.DateTimeField(
        label="開始時間",
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control', 
            'type': 'datetime-local'
        }),
        required=True
    )
    
    # 自定義結束時間欄位
    end_at = forms.DateTimeField(
        label="結束時間",
        widget=forms.DateTimeInput(attrs={
            'class': 'form-control', 
            'type': 'datetime-local'
        }),
        required=True
    )
    
    # 使用點數欄位（只讀，由 JavaScript 自動填入）
    points_used = forms.IntegerField(
        widget=forms.NumberInput(attrs={
            'class': 'form-control', 
            'readonly': True,
            'id': 'id_points_used'
        }),
        required=False,
        initial=0
    )
    
    class Meta:
        model = Appointment
        fields = ['customer', 'service', 'staff', 'room', 'start_at', 'end_at', 'status', 'points_used']
        widgets = {
            'customer': forms.Select(attrs={'class': 'form-control'}),
            'service': forms.Select(attrs={'class': 'form-control', 'id': 'id_service'}),
            'staff': forms.Select(attrs={'class': 'form-control'}),
            'room': forms.Select(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 如果有實例（編輯模式），格式化時間為 datetime-local 需要的格式
        if self.instance and self.instance.pk:
            # 處理開始時間
            if self.instance.start_at:
                local_start = self.instance.start_at
                if hasattr(local_start, 'astimezone'):
                    from django.utils import timezone
                    local_start = local_start.astimezone(timezone.get_current_timezone())
                formatted_start = local_start.strftime('%Y-%m-%dT%H:%M')
                self.initial['start_at'] = formatted_start
                self.fields['start_at'].widget.attrs['value'] = formatted_start
            
            # 處理結束時間
            if self.instance.end_at:
                local_end = self.instance.end_at
                if hasattr(local_end, 'astimezone'):
                    from django.utils import timezone
                    local_end = local_end.astimezone(timezone.get_current_timezone())
                formatted_end = local_end.strftime('%Y-%m-%dT%H:%M')
                self.initial['end_at'] = formatted_end
                self.fields['end_at'].widget.attrs['value'] = formatted_end

class PaymentMethodForm(forms.ModelForm):
    class Meta:
        model = PaymentMethod
        fields = ['name', 'payment_type', 'is_active', 'icon', 'description']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'payment_type': forms.Select(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'icon': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

class TopUpForm(forms.ModelForm):
    class Meta:
        model = PointRecord
        fields = ['amount', 'points_received', 'payment_method', 'notes']
        widgets = {
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'placeholder': '金額 (如為手動調整可填0)'}),
            'points_received': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '變動點數 (正數增加，負數扣除)'}),
            'payment_method': forms.Select(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': '備註'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['amount'].label = "交易金額"
        self.fields['points_received'].label = "變動點數"
        self.fields['payment_method'].label = "異動方式"
        self.fields['notes'].label = "備註"

from .models import Staff, Branch, Service

class UserForm(forms.ModelForm):
    """用戶基本資訊表單"""
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}), required=False, label="密碼", help_text="新增時必填；編輯時留空則不修改")
    
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'is_active']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        labels = {
            'username': '使用者帳號',
            'first_name': '姓',
            'last_name': '名',
            'email': '電子郵件',
            'is_active': '是否啟用',
        }

class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ['company', 'code', 'name', 'address', 'phone']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '留空將自動生成'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # 預設隱藏 Company，視圖中會根據權限決定是否顯示或填充
        if 'company' in self.fields:
             self.fields['company'].widget = forms.HiddenInput()

class StaffForm(forms.ModelForm):
    """員工擴展資訊表單"""
    class Meta:
        model = Staff
        fields = ['company', 'branch', 'role', 'skills']
        widgets = {
            'company': forms.HiddenInput(),
            'branch': forms.Select(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-control'}),
            'skills': forms.SelectMultiple(attrs={'class': 'form-control', 'id': 'id_skills'}),
        }
        labels = {
            'company': '所屬公司',
            'branch': '所屬分店',
            'role': '角色權限',
            'skills': '擅長技能',
        }
    
    def __init__(self, *args, **kwargs):
        self.company_context = kwargs.pop('company', None)
        request_staff = kwargs.pop('request_staff', None)
        is_superuser = kwargs.pop('is_superuser', False)
        request_user = kwargs.pop('request_user', None)
        super().__init__(*args, **kwargs)
        
        company = self.company_context
        # 取得當前關連公司 (由 View 傳入或從實例自動獲取)
        if not company and self.instance and self.instance.pk and getattr(self.instance, 'branch', None):
            company = self.instance.branch.company
            
        if company:
            from django.db.models import Q
            # 限制分店與技能只能選該公司的
            self.fields['branch'].queryset = Branch.objects.filter(company=company)
            # 修正過濾邏輯：
            # 1. 總部服務 (branch is None) 是大家都能選的
            # 2. 如果是分店管理員，只能選「總部服務」或「自己分店的服務」
            # 3. 如果是總部管理員，可以看到該公司下所有的服務 (方便管理)
            hq_services_q = Q(company=company, branch__isnull=True)
            
            if request_staff and request_staff.role == Staff.ROLE_BRANCH_ADMIN:
                # 分店管理員：總部服務 + 自己分店服務 (且必須確保屬於該公司)
                self.fields['skills'].queryset = Service.objects.filter(
                    company=company
                ).filter(
                    hq_services_q | Q(branch=request_staff.branch)
                ).distinct()
            else:
                # 總部管理員或其他：該公司下所有服務 (含所有分店)
                # 嚴格過濾：服務標記的公司必須是當前公司，且如果有关連分店，該分店也必須屬於同一個公司
                self.fields['skills'].queryset = Service.objects.filter(
                    company=company
                ).filter(
                    Q(branch__isnull=True) | Q(branch__company=company)
                ).distinct()
        else:
            # 安全保護：如果不具備任何公司內容，則清空可選列表，避免越權顯示
            try:
                self.fields['branch'].queryset = Branch.objects.none()
                self.fields['skills'].queryset = Service.objects.none()
            except:
                pass
        
        # 實作角色等級過濾邏輯
        # 定義等級順序 (數值越小等級越高)
        ROLE_LEVELS = {
            Staff.ROLE_SUPER_ADMIN: 0,
            Staff.ROLE_COMPANY_OWNER: 10,  # 公司負責人(老闆)
            Staff.ROLE_COMPANY_ADMIN: 20,  # 公司管理員
            Staff.ROLE_BRANCH_ADMIN: 30,  # 分店管理員
            Staff.ROLE_STAFF: 40,         # 一般員工
        }
        
        current_role_level = 99 # 預設最低
        
        # 優先判定：如果是公司直接登入帳號 (公司超級管理員) 或 Staff 記錄是老闆，等級皆視為 10
        if request_user and request_user.username.startswith('company_'):
            current_role_level = 10
        elif request_staff and request_staff.role == Staff.ROLE_COMPANY_OWNER:
            current_role_level = 10
        elif is_superuser:
            # 只有純粹的系統帳號 (非公司帳號) 才是 Level 0
            current_role_level = 0
        elif request_staff:
            current_role_level = ROLE_LEVELS.get(request_staff.role, 99)
            
        # 過濾角色選項：只能看到比自己「等級低」的角色 (數值比較大)
        filtered_choices = []
        for role_val, role_name in Staff.ROLE_CHOICES:
            target_level = ROLE_LEVELS.get(role_val, 99)
            # 只有超級管理員可以看到「公司最高管理員」(Level 1)，其他以此類推
            if target_level > current_role_level:
                filtered_choices.append((role_val, role_name))
        
        # 如果是編輯現有帳號，且當前用戶等級不夠「管理」該對象，則鎖定角色或僅顯示當前值
        if self.instance and self.instance.pk:
            instance_level = ROLE_LEVELS.get(self.instance.role, 99)
            # 如果要編輯的人等級比自己高或一樣，但不具備超級管理員權限，則應該限制
            if not is_superuser and instance_level <= current_role_level:
                # 這種情況下，角色通常不應被修改
                self.fields['role'].disabled = True
        
        if filtered_choices:
            self.fields['role'].choices = filtered_choices
        else:
            # 如果沒有可選角色，預設只能選一般員工（或根據實例保留）
            if not self.instance.pk:
                self.fields['role'].choices = [(Staff.ROLE_STAFF, '一般員工')]

    def save(self, commit=True):
        instance = super().save(commit=False)
        # 確保 Company 欄位有正確的值
        if not instance.company:
            if instance.branch:
                instance.company = instance.branch.company
            else:
                instance.company = self.company_context
        
        if commit:
            instance.save()
            self.save_m2m()
        return instance
