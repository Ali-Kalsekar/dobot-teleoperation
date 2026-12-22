"""Draws botswain.ico (a small robot arm). Only needed again to change the icon."""

from pathlib import Path

from PIL import Image, ImageDraw

S = 1024
im = Image.new("RGBA", (S, S))
d = ImageDraw.Draw(im)
d.rounded_rectangle((32, 32, 992, 992), 200, fill="#17324d")
p = [(330, 760), (330, 430), (640, 300), (760, 520)]
d.line(p, fill="#ffffff", width=92, joint="curve")
for x, y in p[:3]:
    d.ellipse((x - 78, y - 78, x + 78, y + 78), fill="#ff8a3d")
d.rounded_rectangle((190, 760, 470, 850), 30, fill="#ffffff")
d.line([(690, 640), (690, 560), (830, 560), (830, 640)], fill="#ff8a3d", width=46, joint="curve")
im.save(Path(__file__).with_name("botswain.ico"), sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
