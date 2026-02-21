import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import InventoryItem, InventoryTransaction, Branch, User

def force_fix():
    items = InventoryItem.objects.all()
    print(f"Checking {items.count()} items...")
    
    for item in items:
        # 確保初始庫存大於 0
        if item.initial_stock > 0:
            # 檢查是否有任何 'in' 類型的記錄（不論備註）
            # 或者乾脆看有沒有備註包含 '初始' 的
            has_init = InventoryTransaction.objects.filter(
                item=item,
                type='in',
                note__contains='初始'
            ).exists()
            
            if not has_init:
                # 決定入庫位置
                target_branch = item.branch
                loc = target_branch.name if target_branch else "總倉庫"
                
                # 操作人
                operator = item.created_by or User.objects.filter(is_superuser=True).first()
                if not operator:
                    # 建立一個暫時的或是找第一個 user
                    operator = User.objects.first()
                
                txn = InventoryTransaction.objects.create(
                    item=item,
                    branch=target_branch,
                    type='in',
                    qty=item.initial_stock,
                    operator=operator,
                    note='初始庫存入庫 (系統修正補回)'
                )
                print(f"CREATED: {item.name} | Qty: {item.initial_stock} | To: {loc} | ID: {txn.id}")
            else:
                print(f"EXISTS: {item.name} already has initial record.")
        else:
            print(f"SKIP: {item.name} has 0 initial stock.")

if __name__ == "__main__":
    force_fix()
