#!/usr/bin/env python3
"""
資料庫備份管理工具
支援備份、還原、列出備份檔案等功能
"""

import os
import sys
import subprocess
import datetime
import glob
from pathlib import Path

def get_backup_directory():
    """獲取備份目錄"""
    backup_dir = Path('backups')
    backup_dir.mkdir(exist_ok=True)
    return backup_dir

def list_backups():
    """列出所有備份檔案"""
    backup_dir = get_backup_directory()
    backups = []
    
    # 查找所有備份檔案
    for pattern in ['beautybook_postgresql_*.sql', 'beautybook_postgresql_*.sql.zip', 'beautybook_postgresql_*.sql.gz']:
        backups.extend(backup_dir.glob(pattern))
    
    if not backups:
        print("📭 沒有找到備份檔案")
        return []
    
    # 按修改時間排序
    backups.sort(key=lambda x: x.stat().st_mtime, reverse=True)
    
    print("📋 備份檔案列表:")
    print("-" * 80)
    for i, backup in enumerate(backups, 1):
        size = backup.stat().st_size
        size_mb = size / 1024 / 1024
        mtime = datetime.datetime.fromtimestamp(backup.stat().st_mtime)
        print(f"{i:2d}. {backup.name}")
        print(f"    大小: {size_mb:.2f} MB")
        print(f"    時間: {mtime.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
    
    return backups

def create_backup():
    """創建新的備份"""
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_dir = get_backup_directory()
    backup_file = backup_dir / f'beautybook_postgresql_{timestamp}.sql'
    
    # 偵測是否在容器內部
    is_in_container = os.path.exists('/.dockerenv') or os.environ.get('POSTGRES_HOST') == 'db'
    
    print(f"🔄 開始備份 PostgreSQL 資料庫...")
    
    try:
        if is_in_container:
            # 方案 A: 如果在容器內，直接使用本地安裝的 pg_dump
            print(f"📦 偵測到容器環境，直接使用 pg_dump...")
            db_user = os.getenv('POSTGRES_USER', 'beautyuser')
            db_name = os.getenv('POSTGRES_DB', 'beautybook')
            db_host = os.getenv('POSTGRES_HOST', 'db')
            
            env = os.environ.copy()
            env['PGPASSWORD'] = os.getenv('POSTGRES_PASSWORD', 'beautypass')
            
            result = subprocess.run([
                'pg_dump', '-h', db_host, '-U', db_user, '-d', db_name,
                '--encoding=UTF8', '-f', str(backup_file)
            ], env=env, stderr=subprocess.PIPE, text=True)
        else:
            # 方案 B: 如果在主機端，使用 docker-compose exec
            print(f"💻 偵測到主機環境，使用 docker-compose...")
            temp_container_path = f'/tmp/backup_{timestamp}.sql'
            result = subprocess.run([
                'docker-compose', 'exec', '-T', 'db', 
                'pg_dump', '-U', 'beautyuser', '-d', 'beautybook',
                '--encoding=UTF8', '--no-password', '-f', temp_container_path
            ], stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                subprocess.run(['docker', 'cp', f'beautybook-db-1:{temp_container_path}', str(backup_file)], stderr=subprocess.PIPE)
                subprocess.run(['docker-compose', 'exec', '-T', 'db', 'rm', '-f', temp_container_path], stderr=subprocess.PIPE)
        
        if result.returncode == 0:
            size_mb = backup_file.stat().st_size / 1024 / 1024
            print(f"✅ 備份完成: {backup_file} ({size_mb:.2f} MB)")
            
            compress = input("🗜️ 是否壓縮備份檔案? (y/N): ").lower().strip()
            if compress in ['y', 'yes']:
                compress_backup(backup_file)
            return backup_file
        else:
            print(f"❌ 備份失敗: {result.stderr}")
            return None
            
    except Exception as e:
        print(f"❌ 備份錯誤: {e}")
        return None

def compress_backup(backup_file):
    """壓縮備份檔案"""
    if not backup_file.exists():
        return None
    
    compressed_file = backup_file.with_suffix('.sql.zip')
    
    try:
        print(f"🗜️ 壓縮備份檔案: {compressed_file}")
        
        # 使用 Python 內建的 zipfile 模組進行壓縮
        import zipfile
        with zipfile.ZipFile(compressed_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
            zipf.write(backup_file, backup_file.name)
        
        # 刪除原始檔案
        backup_file.unlink()
        
        print(f"✅ 壓縮完成: {compressed_file}")
        return compressed_file
    except Exception as e:
        print(f"❌ 壓縮失敗: {e}")
        return backup_file

def restore_backup(backup_file):
    """還原備份"""
    if not backup_file.exists():
        print(f"❌ 備份檔案不存在: {backup_file}")
        return False
    
    print(f"🔄 開始還原備份: {backup_file}")
    print("⚠️  警告: 此操作將覆蓋現有資料庫！")
    
    confirm = input("確定要繼續嗎? (yes/NO): ").lower().strip()
    if confirm != 'yes':
        print("❌ 取消還原操作")
        return False
    
    # 偵測是否在容器內部
    is_in_container = os.path.exists('/.dockerenv') or os.environ.get('POSTGRES_HOST') == 'db'

    try:
        # 如果是壓縮檔案，先解壓
        if backup_file.suffix == '.zip':
            print("📦 解壓縮備份檔案...")
            import zipfile
            with zipfile.ZipFile(backup_file, 'r') as zipf:
                zipf.extractall(backup_file.parent)
                backup_file = backup_file.parent / zipf.namelist()[0]
        elif backup_file.suffix == '.gz':
            print("📦 解壓縮備份檔案...")
            subprocess.run(['gunzip', str(backup_file)], check=True)
            backup_file = backup_file.with_suffix('')
        
        # 取得資料庫配置
        db_user = os.getenv('POSTGRES_USER', 'beautyuser')
        db_name = os.getenv('POSTGRES_DB', 'beautybook')
        db_host = os.getenv('POSTGRES_HOST', 'db')
        db_pwd = os.getenv('POSTGRES_PASSWORD', 'beautypass')

        env = os.environ.copy()
        env['PGPASSWORD'] = db_pwd

        if is_in_container:
            # 方案 A: 容器內還原
            print("🗑️  清空現有資料庫...")
            subprocess.run([
                'psql', '-h', db_host, '-U', db_user, '-d', db_name, '-c', 
                "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
            ], env=env, stderr=subprocess.PIPE, text=True)

            print("📥 還原資料庫...")
            restore_result = subprocess.run([
                'psql', '-h', db_host, '-U', db_user, '-d', db_name, '-f', str(backup_file)
            ], env=env, stderr=subprocess.PIPE, text=True, encoding='utf-8')
        else:
            # 方案 B: 主機端還原
            print("🗑️  清空現有資料庫...")
            subprocess.run([
                'docker-compose', 'exec', '-T', 'db', 
                'psql', '-U', db_user, '-d', db_name, '-c', 
                "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
            ], stderr=subprocess.PIPE, text=True)

            print("📥 還原資料庫...")
            temp_path = f'/tmp/restore_{datetime.datetime.now().strftime("%Y%m%d_%H%M%S")}.sql'
            subprocess.run(['docker', 'cp', str(backup_file), f'beautybook-db-1:{temp_path}'], stderr=subprocess.PIPE)
            restore_result = subprocess.run([
                'docker-compose', 'exec', '-T', 'db', 
                'psql', '-U', db_user, '-d', db_name, '-f', temp_path
            ], stderr=subprocess.PIPE, text=True, encoding='utf-8')
            subprocess.run(['docker-compose', 'exec', '-T', 'db', 'rm', '-f', temp_path], stderr=subprocess.PIPE)

        if restore_result.returncode == 0:
            print("✅ 還原完成")
            print("🔧 修復資料庫序列...")
            fix_sequences()
            # 自動執行遷移以確保新欄位兼容
            migrate_database()
            return True
        else:
            print(f"❌ 還原失敗: {restore_result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ 還原錯誤: {e}")
        return False

def fix_sequences():
    """修復資料庫序列問題"""
    is_in_container = os.path.exists('/.dockerenv') or os.environ.get('POSTGRES_HOST') == 'db'
    db_user = os.getenv('POSTGRES_USER', 'beautyuser')
    db_name = os.getenv('POSTGRES_DB', 'beautybook')
    db_host = os.getenv('POSTGRES_HOST', 'db')
    db_pwd = os.getenv('POSTGRES_PASSWORD', 'beautypass')
    
    env = os.environ.copy()
    env['PGPASSWORD'] = db_pwd

    sequences_to_fix = [
        'django_admin_log_id_seq', 'django_content_type_id_seq', 'django_migrations_id_seq',
        'django_session_id_seq', 'auth_user_id_seq', 'auth_group_id_seq',
        'auth_permission_id_seq', 'core_company_id_seq', 'core_customer_id_seq',
        'core_branch_id_seq', 'core_staff_id_seq', 'core_service_id_seq',
        'core_appointment_id_seq', 'core_room_id_seq', 'core_inventoryitem_id_seq',
        'core_stocklot_id_seq', 'core_topuprecord_id_seq', 'core_topupplan_id_seq',
        'core_paymentmethod_id_seq', 'core_memberaccesslog_id_seq',
        'line_lineuser_id_seq', 'line_linebotconfig_id_seq',
        'line_autoreplyrule_id_seq', 'line_richmenu_id_seq', 'line_richmenuarea_id_seq',
        'line_scheduledmessage_id_seq', 'line_menuconfig_id_seq', 'line_systemconfig_id_seq',
        'line_lineusertag_id_seq', 'line_messagetemplate_id_seq', 'line_messagecampaign_id_seq',
    ]
    
    try:
        for seq in sequences_to_fix:
            table_name = seq.replace('_id_seq', '')
            sql = f"SELECT setval('{seq}', COALESCE((SELECT MAX(id) FROM {table_name}), 1));"
            
            if is_in_container:
                result = subprocess.run([
                    'psql', '-h', db_host, '-U', db_user, '-d', db_name, '-c', sql
                ], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            else:
                result = subprocess.run([
                    'docker-compose', 'exec', '-T', 'db',
                    'psql', '-U', db_user, '-d', db_name, '-c', sql
                ], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            
            if result.returncode == 0:
                print(f"  ✅ 修復序列: {seq}")
            else:
                print(f"  ⚠️ 序列修復失敗: {seq}")
        
        print("✅ 序列修復完成")
        return True
    except Exception as e:
        print(f"⚠️ 修復序列警告: {e}")
        return False


def migrate_database():
    """執行資料庫遷移以確保結構最新"""
    print("🔄 執行資料庫遷移...")
    is_in_container = os.path.exists('/.dockerenv') or os.environ.get('POSTGRES_HOST') == 'db'
    
    try:
        if is_in_container:
            # 容器內直接執行 manage.py
            cmd = ['python', 'manage.py', 'migrate']
        else:
            # 主機端透過 docker-compose 執行
            cmd = ['docker-compose', 'exec', '-T', 'web', 'python', 'manage.py', 'migrate']
            
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        if result.returncode == 0:
            print("✅ 資料庫遷移完成")
            return True
        else:
            print(f"❌ 資料庫遷移失敗: {result.stderr}")
            return False
    except Exception as e:
        print(f"❌ 遷移執行錯誤: {e}")
        return False

def cleanup_old_backups(keep_days=7):
    """清理舊的備份檔案"""
    backup_dir = get_backup_directory()
    cutoff_date = datetime.datetime.now() - datetime.timedelta(days=keep_days)
    
    deleted_count = 0
    for backup_file in backup_dir.glob('beautybook_postgresql_*'):
        if backup_file.is_file():
            file_time = datetime.datetime.fromtimestamp(backup_file.stat().st_mtime)
            if file_time < cutoff_date:
                print(f"🗑️ 刪除舊備份: {backup_file.name}")
                backup_file.unlink()
                deleted_count += 1
    
    if deleted_count > 0:
        print(f"✅ 已刪除 {deleted_count} 個舊備份檔案")
    else:
        print("📭 沒有需要清理的舊備份檔案")

def main():
    """主函數"""
    # 支援命令行參數
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        if cmd == 'backup':
            # 在容器內運行時，我們直接使用 pg_dump
            import subprocess
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_dir = get_backup_directory()
            backup_file = backup_dir / f'beautybook_postgresql_{timestamp}.sql'
            
            print(f"🔄 開始備份 PostgreSQL 資料庫 (非互動模式)...")
            
            # 取得環境變數
            db_user = os.getenv('POSTGRES_USER', 'beautyuser')
            db_name = os.getenv('POSTGRES_DB', 'beautybook')
            db_host = os.getenv('POSTGRES_HOST', 'db')
            
            try:
                # 直接使用本機的 pg_dump (假設在容器內已有安裝)
                env = os.environ.copy()
                env['PGPASSWORD'] = os.getenv('POSTGRES_PASSWORD', 'beautypass')
                
                result = subprocess.run([
                    'pg_dump', '-h', db_host, '-U', db_user, '-d', db_name,
                    '--encoding=UTF8', '-f', str(backup_file)
                ], env=env, stderr=subprocess.PIPE, text=True)
                
                if result.returncode == 0:
                    print(f"✅ 備份成功: {backup_file}")
                    # 預設自動壓縮
                    compress_backup(backup_file)
                    return
                else:
                    print(f"❌ 備份失敗: {result.stderr}")
                    sys.exit(1)
            except Exception as e:
                print(f"❌ 錯誤: {e}")
                sys.exit(1)
        
        elif cmd == 'list':
            list_backups()
            return

    while True:
        print("\n" + "="*50)
        print("🗄️  資料庫備份管理工具")
        print("="*50)
        print("1. 創建新備份")
        print("2. 列出備份檔案")
        print("3. 還原備份")
        print("4. 清理舊備份")
        print("5. 退出")
        print("-"*50)
        
        try:
            choice = input("請選擇操作 (1-5): ").strip()
        except EOFError:
            print("\n偵測到非互動環境，正在自動退出...")
            break
        
        if choice == '1':
            create_backup()
        elif choice == '2':
            list_backups()
        elif choice == '3':
            backups = list_backups()
            if backups:
                try:
                    index = int(input("請選擇要還原的備份編號: ")) - 1
                    if 0 <= index < len(backups):
                        restore_backup(backups[index])
                    else:
                        print("❌ 無效的編號")
                except ValueError:
                    print("❌ 請輸入有效的數字")
        elif choice == '4':
            try:
                days = int(input("保留最近幾天的備份? (預設7天): ") or "7")
                cleanup_old_backups(days)
            except ValueError:
                print("❌ 請輸入有效的數字")
        elif choice == '5':
            print("👋 再見！")
            break
        else:
            print("❌ 無效的選擇")

if __name__ == '__main__':
    main()
