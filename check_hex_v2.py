path = r'd:\Python\system_project\beautybook\web\core\views.py'
with open(path, 'rb') as f:
    lines = f.readlines()
    with open('line10.hex', 'w') as f2:
        if len(lines) >= 10:
            f2.write(lines[9].hex())
        else:
            f2.write("Less than 10 lines")
