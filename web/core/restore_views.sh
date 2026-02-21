#!/bin/bash
# 在 Docker 容器內執行此腳本來修復文件

echo "修復 views.py 文件..."

# 備份原始文件
cp /app/core/views.py /app/core/views.py.backup

# 使用 Python 清理 null bytes
python3 << 'EOF'
import sys

file_path = '/app/core/views.py'

# 讀取文件
with open(file_path, 'rb') as f:
    data = f.read()

# 找到第一個 null byte
null_pos = data.find(b'\x00')
if null_pos == -1:
    print("沒有找到 null bytes")
    sys.exit(0)

print(f"找到 null byte 在第 {null_pos} 個字節")

# 只保留 null byte 之前的內容
clean_data = data[:null_pos]

# 分割成行並修復
lines = clean_data.split(b'\n')
fixed_lines = []

for i, line in enumerate(lines):
    # 檢查損壞的 return 語句
    if b'return render(request' in line and b'@login_required' in line:
        # 只保留 return 部分
        line = line.split(b'@')[0].rstrip()
        fixed_lines.append(line)
        break
    else:
        fixed_lines.append(line)

# 寫回文件
with open(file_path, 'wb') as f:
    f.write(b'\n'.join(fixed_lines))

print(f"修復完成，共 {len(fixed_lines)} 行")
EOF

echo "完成！"

