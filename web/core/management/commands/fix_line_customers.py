from django.core.management.base import BaseCommand
from core.models import Customer, Appointment
from line.models import LineUser

class Command(BaseCommand):
    help = '修復「LINE預約客戶」記錄'

    def handle(self, *args, **options):
        self.stdout.write('🔍 開始修復「LINE預約客戶」記錄...')
        
        # 找到所有名為「LINE預約客戶」的客戶
        line_customers = Customer.objects.filter(name='LINE預約客戶')
        self.stdout.write(f'📊 找到 {line_customers.count()} 個「LINE預約客戶」記錄')
        
        fixed_count = 0
        
        for customer in line_customers:
            self.stdout.write(f'\n🔍 處理客戶 ID: {customer.id}')
            
            # 檢查是否有對應的 LINE 用戶
            try:
                line_user = LineUser.objects.get(customer=customer)
                self.stdout.write(f'   ✅ 找到對應的 LINE 用戶: {line_user.line_user_id}')
                
                # 更新客戶姓名
                old_name = customer.name
                new_name = f'LINE用戶_{line_user.line_user_id[-6:]}'
                
                customer.name = new_name
                customer.save()
                
                self.stdout.write(f'   ✅ 更新客戶姓名: {old_name} -> {new_name}')
                fixed_count += 1
                
            except LineUser.DoesNotExist:
                self.stdout.write(f'   ❌ 找不到對應的 LINE 用戶記錄')
                
                # 創建假的 LINE 用戶記錄
                fake_line_user_id = f'U{1000000000000 + customer.id}'
                
                LineUser.objects.create(
                    line_user_id=fake_line_user_id,
                    customer=customer,
                    company=customer.company
                )
                
                # 更新客戶姓名
                old_name = customer.name
                new_name = f'歷史客戶_{customer.id}'
                
                customer.name = new_name
                customer.save()
                
                self.stdout.write(f'   ✅ 創建假 LINE 用戶記錄: {fake_line_user_id}')
                self.stdout.write(f'   ✅ 更新客戶姓名: {old_name} -> {new_name}')
                fixed_count += 1
                
            except LineUser.MultipleObjectsReturned:
                self.stdout.write(f'   ⚠️  找到多個 LINE 用戶記錄，跳過')
        
        self.stdout.write(f'\n🎉 修復完成！共修復了 {fixed_count} 個客戶記錄')
        
        # 顯示修復後的結果
        self.stdout.write('\n📋 修復後的客戶列表：')
        all_customers = Customer.objects.all()
        for customer in all_customers:
            appointments = Appointment.objects.filter(customer=customer)
            self.stdout.write(f'  - {customer.name} (ID: {customer.id}) - {appointments.count()} 個預約')
