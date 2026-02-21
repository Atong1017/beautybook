import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import Branch, Company

def check_branches():
    print(f"{'ID':<3} | {'Name':<15} | {'Company':<15}")
    print("-" * 35)
    for b in Branch.objects.all():
        c_name = b.company.code if b.company else "None"
        print(f"{b.id:<3} | {b.name:<15} | {c_name:<15}")

if __name__ == "__main__":
    check_branches()
