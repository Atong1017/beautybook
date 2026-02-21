from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from core.models import Company

class Command(BaseCommand):
    help = '為所有現有的公司創建對應的後台登入帳號'

    def handle(self, *args, **options):
        companies = Company.objects.all()
        created_count = 0
        existing_count = 0
        
        for company in companies:
            username = company.code
            email = company.contact_email
            
            # 檢查用戶是否已存在
            if User.objects.filter(username=username).exists():
                self.stdout.write(
                    self.style.WARNING(f'用戶 {username} 已存在，跳過')
                )
                existing_count += 1
                continue
            
            # 創建用戶
            password = company.password if company.password else 'admin123'
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=company.name,
                is_staff=True,  # 允許訪問 admin
                is_superuser=False  # 不是超級用戶
            )
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ 已為公司 {company.name} 創建管理員帳號: {username}')
            )
            created_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n完成！創建了 {created_count} 個新帳號，跳過了 {existing_count} 個已存在的帳號'
            )
        )
