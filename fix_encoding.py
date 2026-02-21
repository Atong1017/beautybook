import os

path = r'd:\Python\system_project\beautybook\web\core\views.py'

# Try different encodings to read
for enc in ['utf-8-sig', 'utf-16', 'utf-16le', 'utf-16be', 'big5', 'gbk']:
    try:
        with open(path, 'rb') as f:
            raw = f.read()
        content = raw.decode(enc)
        print(f"Successfully read with {enc}")
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        break
    except Exception as e:
        print(f"Failed with {enc}: {e}")
