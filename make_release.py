"""Собирает папку release: exe, документы, SHA256 и zip. """
import hashlib
import os
import shutil
import sys
import zipfile

VER = sys.argv[1] if len(sys.argv) > 1 else "1.0.0"
ROOT = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(ROOT, "dist", "GhostRun.exe")
REL = os.path.join(ROOT, "release")
OUT = os.path.join(REL, f"GhostRun-{VER}-win64")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def write_sha(path):
    with open(path + ".sha256", "w", encoding="ascii") as f:
        f.write(sha256(path) + "\n")


def main():
    if not os.path.isfile(EXE):
        print("нет dist\\GhostRun.exe — сначала собери")
        return 1
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(REL, exist_ok=True)

    shutil.copy2(EXE, os.path.join(OUT, "GhostRun.exe"))
    for doc in ("README.md", "LICENSE", "CHANGELOG.md"):
        src = os.path.join(ROOT, doc)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(OUT, doc))

    # автообновление ищет именно эту пару файлов в ассетах релиза
    bare = os.path.join(REL, "GhostRun.exe")
    shutil.copy2(EXE, bare)
    write_sha(bare)

    zip_path = os.path.join(REL, f"GhostRun-{VER}-win64.zip")
    if os.path.isfile(zip_path):
        os.remove(zip_path)
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in sorted(os.listdir(OUT)):
            z.write(os.path.join(OUT, name), name)
    write_sha(zip_path)

    print(f"  release\\GhostRun.exe          {os.path.getsize(bare) // 1048576} МБ, sha256 {sha256(bare)[:16]}...")
    print(f"  release\\GhostRun-{VER}-win64.zip  {os.path.getsize(zip_path) // 1048576} МБ")
    return 0


if __name__ == "__main__":
    sys.exit(main())