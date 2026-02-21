from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User
from .models import Company

class CompanyCodeBackend(ModelBackend):
    """使用公司代碼作為登入帳號的自定義認證後端"""
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None:
            return None
        
        try:
            # 首先嘗試通過公司代碼查找公司
            company = Company.objects.get(code=username, is_active=True)
            
            # 檢查公司密碼
            if company.password and company.password == password:
                # 創建或獲取對應的 User 帳號
                user, created = User.objects.get_or_create(
                    username=f"company_{company.code}",
                    defaults={
                        'first_name': company.name,
                        'last_name': '',
                        'email': company.contact_email,
                        'is_staff': True,
                        'is_superuser': False,
                    }
                )
                
                if created:
                    print(f"✅ 為公司 {company.name} 創建了 User 帳號: {user.username}")
                else:
                    # 更新現有用戶資訊
                    user.first_name = company.name
                    user.email = company.contact_email
                    user.is_staff = True
                    user.save()
                    print(f"✅ 更新了公司 {company.name} 的 User 帳號資訊")
                
                return user
            else:
                print(f"❌ 公司 {company.name} 密碼錯誤")
                return None
                
        except Company.DoesNotExist:
            print(f"❌ 找不到公司代碼: {username}")
            return None
        except Exception as e:
            print(f"❌ 認證過程中發生錯誤: {e}")
            return None
    
    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None
