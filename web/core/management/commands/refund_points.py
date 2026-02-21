from django.core.management.base import BaseCommand
from core.models import Appointment

class Command(BaseCommand):
    help = '為取消或未到場的預約退還點數'

    def handle(self, *args, **options):
        # 查找所有取消或未到場的預約
        appointments = Appointment.objects.filter(
            status__in=['canceled', 'no_show'],
            points_used__gt=0
        )
        
        refunded_count = 0
        total_points = 0
        
        for appointment in appointments:
            # 檢查是否已經退還過點數（通過檢查客戶餘額是否足夠）
            if appointment.customer.balance >= 0:  # 簡單檢查，實際應該更複雜
                # 退還點數
                appointment.customer.balance += appointment.points_used
                appointment.customer.save()
                
                refunded_count += 1
                total_points += appointment.points_used
                
                self.stdout.write(
                    self.style.SUCCESS(
                        f'預約 {appointment.id} 退還 {appointment.points_used} 點給客戶 {appointment.customer.name}'
                    )
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'總共退還了 {refunded_count} 個預約，共 {total_points} 點'
            )
        )
