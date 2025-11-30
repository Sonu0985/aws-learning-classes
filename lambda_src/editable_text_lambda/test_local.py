"""
Local test harness to validate SVG generation without deploying to AWS.
This script creates a small PNG with text, encodes it to base64, calls the handler,
and writes out the returned SVG to disk as `out.svg` for inspection.

Requires Pillow installed in your environment.
Run: python test_local.py
"""
import base64
import io
import json
from PIL import Image, ImageDraw, ImageFont

from app import lambda_handler

# Create an example image with text
W, H = 600, 200
img = Image.new('RGB', (W, H), color=(255,255,255))
d = ImageDraw.Draw(img)
# Use a default font
try:
    f = ImageFont.truetype("arial.ttf", 40)
except Exception:
    f = ImageFont.load_default()
d.text((20, 50), "Hello Editable Text", font=f, fill=(0,0,0))

buf = io.BytesIO()
img.save(buf, format='PNG')
img_bytes = buf.getvalue()
img_b64 = base64.b64encode(img_bytes).decode('utf-8')

event = {'image_base64': img_b64}
resp = lambda_handler(event, None)
body = json.loads(resp['body'])
svg_b64 = body['image_base64']
svg = base64.b64decode(svg_b64)
with open('out.svg', 'wb') as f:
    f.write(svg)
print('Wrote out.svg - open it in a browser or editor to inspect editable text overlays')
