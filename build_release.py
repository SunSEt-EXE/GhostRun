import os
import re
import sys
import hashlib
import subprocess

with open("GhostRun.py", "r", encoding="utf-8") as f:
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', f.read(), re.M)
if not m:
    sys.exit("Не найдена __version__ в GhostRun.py")

ver = m.group(1).strip()
parts = [int(x) for x in ver.split(".")[:3]]
while len(parts) < 4:
    parts.append(0)
v_tuple = tuple(parts)
v_str = ".".join(map(str, v_tuple))

vi_text = f"""VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={v_tuple},
    prodvers={v_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo([
      StringTable('040904B0', [
        StringStruct('CompanyName', 'GhostRun'),
        StringStruct('FileDescription', 'GhostRun Console'),
        StringStruct('FileVersion', '{v_str}'),
        StringStruct('InternalName', 'GhostRun'),
        StringStruct('OriginalFilename', 'GhostRun.exe'),
        StringStruct('ProductName', 'GhostRun'),
        StringStruct('ProductVersion', '{v_str}')
      ])
    ]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
with open("version_info.txt", "w", encoding="utf-8") as f:
    f.write(vi_text)

print(f"=== Собираю GhostRun {ver} ===")
subprocess.run(["pyinstaller", "--clean", "--noconfirm", "GhostRun.spec"], check=True)

os.makedirs("release", exist_ok=True)
exe_src = os.path.join("dist", "GhostRun.exe")
exe_dst = os.path.join("release", "GhostRun.exe")

with open(exe_src, "rb") as f:
    data = f.read()
with open(exe_dst, "wb") as f:
    f.write(data)

sha = hashlib.sha256(data).hexdigest()
with open(exe_dst + ".sha256", "w", encoding="utf-8") as f:
    f.write(f"{sha}  GhostRun.exe\n")

print(f"ГОТОВО! Файлы лежат в папке release\\ (версия {ver}, SHA256: {sha[:12]}...)")
