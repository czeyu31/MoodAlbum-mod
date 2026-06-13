import sys

def replace_in_file(filepath, old, new):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    count = content.count(old)
    if count > 0:
        content = content.replace(old, new)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"{filepath}: replaced {count} occurrences")
    else:
        print(f"{filepath}: no matches found")

replace_in_file(r'D:\MoodAlbum\src\App.jsx', '好友', '亲朋')
replace_in_file(r'D:\MoodAlbum\server\index.js', '好友', '亲朋')
