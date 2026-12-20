"""Собирает docs/social.png 1280x640 для GitHub Social preview."""
import os
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
BG = (24, 24, 27)
FG = (255, 255, 255)
ACCENT = (74, 222, 128)
MUTED = (148, 148, 160)
FONT = r"C:\Windows\Fonts\consola.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT, size)
    except OSError:
        return ImageFont.load_default()


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
d.text((80, 80), "GhostRun", font=font(72), fill=ACCENT)
d.text((80, 175), "Quake-style drop-down terminal for Windows",
       font=font(30), fill=FG)
d.text((80, 220), "one hotkey  ·  any shell  ·  single portable exe",
       font=font(22), fill=MUTED)

shot = Image.open(os.path.join("docs", "screenshot.png")).convert("RGB")
scale = 1120 / shot.width
shot = shot.resize((1120, max(1, int(shot.height * scale))), Image.LANCZOS)
img.paste(shot, ((W - shot.width) // 2, 300))

d.text((80, 570), "] + \\   ·   cmd / PowerShell / bash / WSL / Python / Node",
       font=font(22), fill=MUTED)
out = os.path.join("docs", "social.png")
img.save(out)
print("готово:", out, img.size)