from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from core.models import Staff


class Command(BaseCommand):
    help = '更新所有員工的權限，根據他們的角色賦予預設權限'

    def handle(self, *args, **options):
        # 獲取核心模型的 ContentType
        content_types = ContentType.objects.filter(app_label='core')
        
        # 獲取分店管理員和一般員工需要的權限
        branch_admin_permissions = Permission.objects.filter(
            content_type__in=content_types
        ).exclude(
            codename__startswith='delete_'
        )
        
        staff_permissions = Permission.objects.filter(
            content_type__in=content_types,
            codename__startswith='view_'
        )
        
        # 更新所有員工的權限
        updated_count = 0
        for staff in Staff.objects.all():
            if staff.role == 'branch_admin':
                # 分店管理員：給予所有基本的 CRUD 權限
                staff.user.user_permissions.set(branch_admin_permissions)
                self.stdout.write(
                    self.style.SUCCESS(f'✅ 已更新 {staff.user.username} (分店管理員) 的權限')
                )
                updated_count += 1
            elif staff.role == 'staff':
                # 一般員工：給予查看權限
                staff.user.user_permissions.set(staff_permissions)
                self.stdout.write(
                    self.style.SUCCESS(f'✅ 已更新 {staff.user.username} (一般員工) 的權限')
                )
                updated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(f'\n✅ 總共更新了 {updated_count} 個員工的權限')
        )

