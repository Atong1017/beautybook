#!/usr/bin/env python
# -*- coding: utf-8 -*-

# 讀取文件（二進制模式）
with open('views.py', 'rb') as f:
    data = f.read()

# 移除所有 null bytes
data = data.replace(b'\x00', b'')

# 分割成行
lines = data.split(b'\n')

# 處理損壞的行
fixed_lines = []
skip_next = False

for i, line in enumerate(lines):
    # 檢查是否是損壞的 return 語句
    if b'return render(request' in line and b'@login_required' in line:
        # 只保留 return 部分
        line = line.split(b'@')[0].rstrip()
        fixed_lines.append(line)
        skip_next = True
    # 跳過後面的不完整函數定義
    elif skip_next:
        if line.strip() == b'':
            skip_next = False
            continue
        elif b'edit_permission' in line:
            skip_next = False
            break
        else:
            skip_next = False
    else:
        fixed_lines.append(line)

# 寫回文件
with open('views.py', 'wb') as f:
    f.write(b'\n'.join(fixed_lines))

print(f"文件已修復，共 {len(fixed_lines)} 行")

