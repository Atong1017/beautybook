#!/usr/bin/env python
# -*- coding: utf-8 -*-

# 讀取文件
with open('views.py', 'rb') as f:
    data = f.read()

# 找到 null bytes 並移除之後的內容
null_pos = data.find(b'\x00')
if null_pos >= 0:
    print(f"找到 null byte 在第 {null_pos} 個字節")
    data = data[:null_pos]

# 找到損壞的 return 語句
lines = data.split(b'\n')
fixed_lines = []
skip_next = False

for i, line in enumerate(lines):
    # 檢查是否包含損壞的 return 語句
    if b'return render(request' in line and b'@login_required' in line:
        # 只保留 return 語句，移除後面的內容
        fixed_line = line.split(b'@')[0].rstrip()
        fixed_lines.append(fixed_line)
        skip_next = True
    elif skip_next:
        # 跳過下一行空行
        if not line.strip():
            skip_next = False
            continue
        # 跳過不完整的函數定義
        if b'def edit_permission' in line:
            skip_next = False
            break
        skip_next = False
    else:
        fixed_lines.append(line)

# 寫回文件
with open('views.py', 'wb') as f:
    f.write(b'\n'.join(fixed_lines))

print("文件已修復完成")

