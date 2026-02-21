#!/usr/bin/env python
# -*- coding: utf-8 -*-

# 讀取文件
with open('views.py', 'rb') as f:
    content = f.read()

# 移除 null bytes
while b'\x00' in content:
    content = content.replace(b'\x00', b'')

# 分割成行
lines = content.split(b'\n')

# 找到損壞的行並修復
fixed_lines = []
i = 0
while i < len(lines):
    line = lines[i]
    
    # 檢查是否是損壞的 return 語句（包含 @login_required）
    if b'return render(request' in line and b'@login_required' in line:
        # 只保留 return 語句
        line = line.split(b'@')[0].rstrip()
        fixed_lines.append(line)
        i += 1
        # 跳過後面的空行和不完整的函數定義
        while i < len(lines) and (
            lines[i].strip() == b'' or 
            b'edit_permission' in lines[i] or
            lines[i].strip().startswith(b'"')
        ):
            i += 1
        break  # 結束循環
    else:
        fixed_lines.append(line)
        i += 1

# 寫回文件
with open('views.py', 'wb') as f:
    f.write(b'\n'.join(fixed_lines))

print(f"文件已修復！總共 {len(fixed_lines)} 行")

