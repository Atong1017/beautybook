from django.core.management.base import BaseCommand
from core.models import PaymentMethod

class Command(BaseCommand):
    help = '初始化付款方式'

    def handle(self, *args, **options):
        # 創建付款方式
        payment_methods = [
            {
                'payment_type': 'points',
                'name': '點數付款',
                'is_active': True
            },
            {
                'payment_type': 'cash',
                'name': '現金付款',
                'is_active': True
            },
            {
                'payment_type': 'line_pay',
                'name': 'LINE Pay',
                'is_active': True
            },
            {
                'payment_type': 'credit_card',
                'name': '信用卡',
                'is_active': True
            }
        ]
        
        created_count = 0
        for pm_data in payment_methods:
            payment_method, created = PaymentMethod.objects.get_or_create(
                payment_type=pm_data['payment_type'],
                defaults={
                    'name': pm_data['name'],
                    'is_active': pm_data['is_active']
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'創建付款方式: {payment_method.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'付款方式已存在: {payment_method.name}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'總共創建了 {created_count} 個付款方式')
        )
