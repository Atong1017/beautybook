path = r'd:\Python\system_project\beautybook\web\core\views.py'
with open(path, 'rb') as f:
    lines = f.readlines()
    if len(lines) >= 10:
        print(f"Line 10 hex: {lines[9].hex()}")
