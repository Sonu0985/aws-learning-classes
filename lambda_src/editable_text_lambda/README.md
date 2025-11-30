Editable-text Lambda

This Lambda accepts a JSON payload with `image_base64` (base64-encoded image bytes, e.g. PNG/JPEG). It detects text using Amazon Rekognition and returns an SVG (base64-encoded) that embeds the original image and overlays detected text as editable `<text>` elements.

Request (example):

{
  "image_base64": "..."
}

Response (example):

{
  "image_base64": "<base64-of-svg>",
  "format": "svg"
}

Notes:
- The returned SVG embeds the original image as a data URI and overlays `<text>` elements at detected bounding boxes. Opening the SVG in a browser or vector editor allows editing the text nodes.
- The Lambda requires permission to call Rekognition: we add the `AmazonRekognitionReadOnlyAccess` policy in the SAM template.
- For local testing, run `python test_local.py` in the function folder (install dependencies locally: `pip install -r requirements.txt`).
