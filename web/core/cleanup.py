import re

# 讀取文件
with open('views.py', 'rb') as f:
    content = f.read()

# 移除 null bytes
content = content.replace(b'\x00', b'')

# 分割成行
lines = content.split(b'\n')

# 找到並修復損壞的行
fixed_lines = []
for i, line in enumerate(lines):
    # 檢查並修復第 1682 行（索引 1681）
    if i == 1681 and b'return render' in line and b'@login_required' in line:
        # 只保留 return 語句
        line = line.split(b'@')[0].rstrip()
        fixed_lines.append(line)
    # 跳過損壞的不完整函數
    elif i > 1681 and i <= 1687:
        continue
    else:
        fixed_lines.append(line)

# 寫回文件
with open('views.py', 'wb') as f:
    f.write(b'\n'.join(fixed_lines))

print(f"已修復文件，最終有 {len(fixed_lines)} 行")

