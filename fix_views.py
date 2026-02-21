import os

path = r'd:\Python\system_project\beautybook\web\core\views.py'
with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
for i, line in enumerate(lines):
    new_lines.append(line)
    # Target line 2345 in original (approx)
    if "'content': content" in line and i > 1500:
        # Check if it already has company_code
        if i + 1 < len(lines) and "'company_code': company_code" not in lines[i+1]:
            new_lines.append("        'company_code': company_code,\n")
            print(f"Added company_code after line {i+1}")

with open(path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)
