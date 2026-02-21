#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Docker 內執行修復腳本
使用方法：docker exec beautybook-web-1 python /app/core/repair_docker.py
"""

import sys

def repair_file():
    file_path = '/app/core/views.py'
    
    try:
        # 讀取文件（二進制模式）
        with open(file_path, 'rb') as f:
            data = f.read()
        
        # 找到第一個 null byte 的位置
        null_pos = data.find(b'\x00')
        if null_pos == -1:
            print("文件沒有找到 null bytes")
            return
        
        print(f"找到 null byte 在第 {null_pos} 個字節位置")
        
        # 移除 null bytes 之前的所有內容並重新讀取
        with open(file_path, 'rb') as f:
            content = f.read(null_pos)
        
        # 找到損壞的 return 語句並修復
        lines = content.split(b'\n')
        fixed_lines = []
        
        for i, line in enumerate(lines):
            # 檢查是否是損壞的 return 語句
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
        
        print(f"文件已修復，共 {len(fixed_lines)} 行")
        
    except Exception as e:
        print(f"錯誤: {e}")
        sys.exit(1)

if __name__ == '__main__':
    repair_file()

