import os

path = r'd:\Python\system_project\beautybook\web\core\views.py'

# Try to find the encoding that works
encs = ['utf-8', 'big5', 'gbk', 'utf-16', 'latin-1']
content = None

for enc in encs:
    try:
        with open(path, 'rb') as f:
            raw = f.read()
        content = raw.decode(enc)
        print(f"Successfully decoded with {enc}")
        break
    except:
        continue

if content:
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
else:
    print("Could not decode file with any common encoding")
