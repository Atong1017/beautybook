import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import InventoryItem, InventoryTransaction, Branch

def debug_inventory():
    items = InventoryItem.objects.all()
    print(f"{'Item Name':<15} | {'Initial':<7} | {'Total':<7} | {'Details'}")
    print("-" * 60)
    for item in items:
        hq_qty, branch_stocks = item.get_all_stock()
        total = hq_qty + sum(bs['total'] for bs in branch_stocks)
        
        txns = InventoryTransaction.objects.filter(item=item)
        txn_summary = ", ".join([f"{t.type}({t.qty})@{t.branch.name if t.branch else 'HQ'}" for t in txns])
        
        print(f"{item.name:<15} | {item.initial_stock:<7} | {total:<7} | {txn_summary}")

if __name__ == "__main__":
    debug_inventory()
