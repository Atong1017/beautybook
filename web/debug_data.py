import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import Service, Company, Branch

print("--- Companies ---")
for c in Company.objects.all():
    print(f"ID: {c.id}, Name: {c.name}, Code: {c.code}")

print("\n--- Services ---")
for s in Service.objects.all():
    c_name = s.company.name if s.company else "NONE"
    b_name = s.branch.name if s.branch else "NONE"
    bc_name = s.branch.company.name if s.branch and s.branch.company else "NONE"
    print(f"Name: {s.name}, Company Field: {c_name}, Branch: {b_name}, Branch's Company: {bc_name}")
