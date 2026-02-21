import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'beautybook.settings')
django.setup()

from core.models import InventoryItem, InventoryTransaction, Branch, Staff, User

def fix_inventory_data():
    items = InventoryItem.objects.all()
    print(f"Checking {items.count()} inventory items...")
    
    for item in items:
        # 1. 處理誤將數量填入「單位」的情況
        # 如果 initial_stock 是 0，但 unit 看起來像數字，則嘗試修復
        try:
            val = int(item.unit)
            if item.initial_stock == 0 and val > 0:
                print(f"  Fixing item '{item.name}': Moving unit '{item.unit}' to initial_stock")
                item.initial_stock = val
                item.unit = "件" # 給個預設單位
                item.save()
        except ValueError:
            pass
            
        # 2. 檢查是否已有「初始庫存」的異動記錄
        has_init = InventoryTransaction.objects.filter(
            item=item, 
            type=InventoryTransaction.TYPE_IN, 
            note__contains='初始'
        ).exists()
        
        if not has_init and item.initial_stock > 0:
            # 建立記錄
            # 決定要入庫到哪裡：根據 item.branch
            target_branch = item.branch
            location_name = target_branch.name if target_branch else "總倉庫"
            
            # 使用建立者作為操作人，若不知是誰則用超級管理員
            operator = item.created_by or User.objects.filter(is_superuser=True).first()
            
            print(f"  Creating initial record for '{item.name}': {item.initial_stock} units -> {location_name}")
            InventoryTransaction.objects.create(
                item=item,
                branch=target_branch,
                type=InventoryTransaction.TYPE_IN,
                qty=item.initial_stock,
                operator=operator,
                note='初始庫存入庫 (系統修正補回)'
            )

    print("Fix completed.")

if __name__ == "__main__":
    fix_inventory_data()
