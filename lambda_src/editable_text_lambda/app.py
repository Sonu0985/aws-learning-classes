import base64
import json
import io
import html
from typing import List

import boto3
from PIL import Image

rek = boto3.client('rekognition')


def _escape_text(t: str) -> str:
    return html.escape(t)


def detections_to_svg(image_bytes: bytes, detections: List[dict]) -> bytes:
    """Embed the original image and overlay detected text as editable <text> elements.

    Returns raw SVG bytes.
    """
    image = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
    img_w, img_h = image.size

    # Build data URI for the original image (PNG)
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    img_b64 = base64.b64encode(buffered.getvalue()).decode("utf-8")
    data_uri = f"data:image/png;base64,{img_b64}"

    svg_parts = []
    svg_parts.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{img_w}" height="{img_h}" viewBox="0 0 {img_w} {img_h}">')
    svg_parts.append(f'<image href="{data_uri}" x="0" y="0" width="{img_w}" height="{img_h}" />')

    # Overlay text elements for each detection.
    for det in detections:
        if 'Geometry' not in det or 'BoundingBox' not in det['Geometry']:
            continue
        bbox = det['Geometry']['BoundingBox']
        left = bbox.get('Left', 0) * img_w
        top = bbox.get('Top', 0) * img_h
        bw = bbox.get('Width', 0) * img_w
        bh = bbox.get('Height', 0) * img_h

        text = det.get('DetectedText', '')
        if not text:
            continue

        # Estimate font size to fit into box
        font_size = max(12, int(bh * 0.8))

        # y coordinate for SVG text uses baseline; adjust to be inside box
        y = top + int(bh * 0.75)

        # Make text editable by setting contentEditable-like attribute notes in comments.
        # Consumers can edit the <text> node when opening the SVG in an editor or browser.
        svg_parts.append(
            f'<text x="{int(left)}" y="{int(y)}" font-size="{font_size}" fill="red" '
            f'data-rekognition-confidence="{det.get("Confidence",0):.1f}" '
            f'font-family="Arial,Helvetica,sans-serif">{_escape_text(text)}</text>'
        )

    svg_parts.append('</svg>')
    svg_bytes = "\n".join(svg_parts).encode('utf-8')
    return svg_bytes


def lambda_handler(event, context):
    """
    Expects event JSON with either:
      - { "image_base64": "..." }
    Or (API Gateway proxy): event['body'] containing JSON with that field.

    Returns JSON: { "image_base64": "...", "format": "svg" }
    where image_base64 is a base64-encoded SVG bytes string.
    """
    # Support API Gateway proxy
    if isinstance(event, dict) and 'body' in event and event.get('body'):
        try:
            body = json.loads(event['body'])
        except Exception:
            # body may already be dict
            body = event['body']
    else:
        body = event

    image_b64 = None
    if isinstance(body, dict):
        image_b64 = body.get('image_base64')

    if not image_b64:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': 'Missing image_base64 in request'})
        }

    try:
        image_bytes = base64.b64decode(image_b64)
    except Exception:
        return {
            'statusCode': 400,
            'headers': {'Content-Type': 'application/json'},
            'body': json.dumps({'message': 'image_base64 is not valid base64'})
        }

    # Call Rekognition to detect text
    detections = []
    try:
        resp = rek.detect_text(Image={'Bytes': image_bytes})
        detections = resp.get('TextDetections', [])
    except Exception as e:
        # If Rekognition is not available (local test), leave detections empty but still produce SVG
        detections = []

    svg_bytes = detections_to_svg(image_bytes, detections)
    svg_b64 = base64.b64encode(svg_bytes).decode('utf-8')

    return {
        'statusCode': 200,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps({'image_base64': svg_b64, 'format': 'svg'})
    }
