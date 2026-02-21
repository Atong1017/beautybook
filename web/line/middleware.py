from django.utils.deprecation import MiddlewareMixin
from .models import LineUser
from core.models import Company


class LineUserMiddleware(MiddlewareMixin):
    """LINE 用戶身份識別中間件"""
    
    def process_request(self, request):
        """處理請求，識別 LINE 用戶身份"""
        
        # 只處理 LIFF 相關的請求
        if not request.path.startswith('/liff/'):
            return
        
        # 從 URL 參數或 session 中獲取 LINE 用戶 ID
        line_user_id = (
            request.GET.get('line_user_id') or 
            request.session.get('line_user_id') or
            request.META.get('HTTP_X_LINE_USER_ID')
        )
        
        if line_user_id:
            # 從 URL 中提取公司代碼
            path_parts = request.path.split('/')
            if len(path_parts) >= 3 and path_parts[1] == 'liff':
                company_code = path_parts[2]
                
                try:
                    company = Company.objects.get(code=company_code)
                    line_user = LineUser.objects.get(
                        line_user_id=line_user_id, 
                        company=company
                    )
                    
                    # 將 LINE 用戶資訊添加到請求中
                    request.line_user = line_user
                    request.customer = line_user.customer
                    request.session['line_user_id'] = line_user_id
                    request.session['identity_context'] = 'member'  # 標記為會員環境
                    
                except (Company.DoesNotExist, LineUser.DoesNotExist):
                    # 如果找不到對應的 LINE 用戶，嘗試創建一個
                    if line_user_id and company:
                        try:
                            from core.models import Customer
                            # 創建客戶記錄
                            customer = Customer.objects.create(
                                name='未知用戶',
                                phone='0000000000',
                                email='line@booking.com',
                                company=company
                            )
                            # 創建 LINE 用戶記錄
                            line_user = LineUser.objects.create(
                                line_user_id=line_user_id,
                                display_name='未知用戶',
                                company=company,
                                customer=customer
                            )
                            # 將 LINE 用戶資訊添加到請求中
                            request.line_user = line_user
                            request.customer = line_user.customer
                            request.session['line_user_id'] = line_user_id
                            request.session['identity_context'] = 'member'
                        except Exception as e:
                            # 如果創建失敗，清除 session
                            request.line_user = None
                            request.customer = None
                            if 'line_user_id' in request.session:
                                del request.session['line_user_id']
                    else:
                        # 如果沒有 line_user_id 或 company，清除 session
                        request.line_user = None
                        request.customer = None
                        if 'line_user_id' in request.session:
                            del request.session['line_user_id']
        else:
            # 沒有 line_user_id，設置標記供前端處理
            request.line_user = None
            request.customer = None
            request.needs_line_user_id = True
