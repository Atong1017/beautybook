from django.conf import settings

class DualSessionMiddleware:
    """
    物理隔離管理端與前端的認證環境。
    當處於管理路徑時，會將 Session 指向 'admin_sessionid'，
    當處於前端路徑時，使用預設的 'sessionid'。
    
    這確保了：
    1. 後台登入不會影響前端登入。
    2. 後台登出不會導致前端登出。
    3. 同一個瀏覽器可以同時以管理員和會員身分活動。
    """
    def __init__(self, get_response):
        self.get_response = get_response
        self.admin_cookie = 'admin_sessionid'
        self.user_cookie = 'sessionid'

    def __call__(self, request):
        path = request.path
        # 定義哪些路徑屬於「管理端環境」
        is_admin = path.startswith('/admin/') or '/line/admin/' in path or path.startswith('/line/staff-logout/')
        
        # 備份原始 Cookie 狀態，欺騙 Django 的核心認證系統
        if is_admin:
            # 如果是後台路徑，將 admin_sessionid 偽裝成 sessionid 讓 Django 讀取
            admin_val = request.COOKIES.get(self.admin_cookie)
            if admin_val:
                request.COOKIES[self.user_cookie] = admin_val
            elif self.user_cookie in request.COOKIES:
                # 如果進入管理區但沒帶管理員 Cookie，要暫時移除前端的 Cookie 避免誤認
                del request.COOKIES[self.user_cookie]
        
        response = self.get_response(request)
        
        # 處理回傳：如果 Django 嘗試寫入 sessionid，我們要把它攔截並存到對應的抽屜
        if is_admin:
            if self.user_cookie in response.cookies:
                cookie = response.cookies[self.user_cookie]
                # 將 sessionid 的指令轉移到 admin_sessionid
                response.set_cookie(
                    self.admin_cookie,
                    cookie.value,
                    max_age=cookie.get('max_age'),
                    expires=cookie.get('expires'),
                    path='/',
                    domain=settings.SESSION_COOKIE_DOMAIN,
                    secure=settings.SESSION_COOKIE_SECURE,
                    httponly=settings.SESSION_COOKIE_HTTPONLY,
                    samesite=settings.SESSION_COOKIE_SAMESITE,
                )
                # 刪除對原本 sessionid 的變更指令，以免蓋掉前端的登入狀態
                del response.cookies[self.user_cookie]
                
        return response
