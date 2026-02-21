import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import Service, Company

def check_services():
    print(f"{'ID':<3} | {'Name':<15} | {'Company':<15} | {'Branch':<15}")
    print("-" * 55)
    for s in Service.objects.all():
        c_name = s.company.code if s.company else "None"
        b_name = s.branch.name if s.branch else "HQ"
        print(f"{s.id:<3} | {s.name:<15} | {c_name:<15} | {b_name:<15}")

if __name__ == "__main__":
    check_services()
