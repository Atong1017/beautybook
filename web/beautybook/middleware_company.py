import re
from django.http import HttpResponse
from core.models import Company, Staff


class CompanyCodeValidationMiddleware:
    """
    驗證 URL 中的 company_code 是否為有效公司代碼，
    以及當前登入使用者是否有權存取該公司。
    
    無效的 company_code → alert('網頁不存在') + 返回上頁
    使用者不屬於該公司 → alert('權限不足') + 導向正確頁面
    """
    
    # 不需要驗證的路徑前綴
    SKIP_PREFIXES = (
        '/admin/',
        '/admin-',
        '/api/',
        '/static/',
        '/media/',
        '/login/',
        '/logout/',
        '/register/',
        '/company/',
        '/line/',
        '/line-bot/',
        '/liff/',
        '/favicon.ico',
    )
    
    def __init__(self, get_response):
        self.get_response = get_response
        # 匹配 /<company_code>/... 的 URL 模式
        self.company_url_pattern = re.compile(r'^/([^/]+)/')
    
    def __call__(self, request):
        path = request.path
        
        # 跳過不需要驗證的路徑
        for prefix in self.SKIP_PREFIXES:
            if path.startswith(prefix):
                return self.get_response(request)
        
        # 嘗試從 URL 中提取 company_code
        match = self.company_url_pattern.match(path)
        if not match:
            return self.get_response(request)
        
        url_company_code = match.group(1)
        
        # 跳過非公司代碼的已知路徑（沒有 company_code 前綴的頁面）
        known_non_company_paths = (
            'admin-dashboard', 'admin-appointments', 'admin-customers',
            'admin-inventory', 'admin-services', 'admin-rooms',
            'admin', 'login', 'logout', 'register', 'static', 'media',
        )
        if url_company_code in known_non_company_paths:
            return self.get_response(request)
        
        # 檢查是否為有效的公司代碼
        target_company = Company.objects.filter(code=url_company_code).first()
        if not target_company:
            return HttpResponse(
                f"<script>alert('網頁不存在：「{url_company_code}」不是有效的公司代碼');window.history.back();</script>",
                content_type='text/html; charset=utf-8'
            )
        
        # 未登入使用者直接放行（交給 @login_required 處理）
        if not request.user.is_authenticated:
            return self.get_response(request)
        
        # 超級管理員可存取任何公司
        if request.user.is_superuser:
            return self.get_response(request)
        
        # 檢查使用者是否屬於該公司
        user_company = self._get_user_company(request.user)
        
        if user_company and user_company.code == target_company.code:
            return self.get_response(request)
        
        # 使用者不屬於該公司
        if user_company:
            redirect_url = path.replace(f'/{url_company_code}/', f'/{user_company.code}/', 1)
            return HttpResponse(
                f"<script>alert('權限不足：您無權存取此公司頁面，將為您導向正確頁面');window.location.href='{redirect_url}';</script>",
                content_type='text/html; charset=utf-8'
            )
        else:
            return HttpResponse(
                "<script>alert('權限不足：您無權存取此公司頁面');window.history.back();</script>",
                content_type='text/html; charset=utf-8'
            )
    
    def _get_user_company(self, user):
        """取得使用者所屬的公司"""
        try:
            staff = Staff.objects.select_related('branch__company', 'company').get(user=user)
            if staff.company:
                return staff.company
            if staff.branch and staff.branch.company:
                return staff.branch.company
        except Staff.DoesNotExist:
            pass
        
        # 嘗試以 username 作為 company code 查找
        return Company.objects.filter(code=user.username).first()
