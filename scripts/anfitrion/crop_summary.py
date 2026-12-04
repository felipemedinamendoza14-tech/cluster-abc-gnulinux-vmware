"""Crop a VMware window capture to the library + device list and the VM details strip."""
import sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src)
W, H = im.size
f = W / 833.0  # coordinates measured on an 833-wide screenshot
top = im.crop((0, int(28 * f), int(470 * f), int(250 * f)))
det = im.crop((int(245 * f), int(448 * f), int(620 * f), int(500 * f)))
out = Image.new('RGB', (max(top.width, det.width), top.height + det.height + 8), (30, 30, 30))
out.paste(top, (0, 0))
out.paste(det, (0, top.height + 8))
out.save(dst)
print('saved', dst, out.size)
