import os

path = r'd:\Python\system_project\beautybook\web\core\views.py'

with open(path, 'rb') as f:
    data = f.read()

# If it was saved as UTF-8 by PS but was originally Big5 interpreted
try:
    content = data.decode('utf-8')
    # Now encode as latin-1 to get the bytes back, then decode as Big5
    restored = content.encode('cp1252').decode('big5')
    with open(path, 'w', encoding='utf-8') as f:
        f.write(restored)
    print("Likely restored Big5-interpreted-as-Latin1")
except Exception as e:
    print(f"Restoration failed: {e}")

# Try another common PS failure: Utf-16
try:
    content = data.decode('utf-16')
    with open(path + '.utf16.txt', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Saved a UTF-16 version")
except:
    pass
