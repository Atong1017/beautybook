from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.shortcuts import resolve_url

@receiver(user_logged_in)
def set_identity_context(sender, request, user, **kwargs):
    """
    當使用者登入時，根據登入的路徑自動設定 Session 環境標記。
    這解決了「前後台登入綁在一起」的問題。
    """
    path = request.path
    
    # 如果是從 Django Admin 或我們自定義的後台登入頁登入
    if path.startswith('/admin/') or '/admin/login' in path:
        request.session['identity_context'] = 'staff'
        # 確保 is_staff 和 is_member 不互跳
        if 'member_verified' in request.session:
            del request.session['member_verified']
            
    # 如果是從前端登入頁登入
    elif path.startswith('/login/') or '/liff/' in path:
        request.session['identity_context'] = 'member'
        request.session['member_verified'] = True
        # 清除後台標記
        if 'staff_verified' in request.session:
            del request.session['staff_verified']
    
    # 強制保存 Session
    request.session.modified = True
