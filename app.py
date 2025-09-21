from flask import Flask, request, send_file, jsonify
from pyembroidery import EmbPattern, write_dst, write_dse, write_dsb
from PIL import Image
import io, os, base64

app = Flask(__name__)

def image_to_pattern(image_stream, stitch_gap=10):
    img = Image.open(image_stream).convert("L")
    img = img.point(lambda x: 0 if x < 128 else 255, '1')

    pattern = EmbPattern()
    pixels = img.load()
    width, height = img.size

    points = []  # نقاط للـ SVG

    for y in range(0, height, stitch_gap):
        for x in range(0, width, stitch_gap):
            if pixels[x, y] == 0:
                pattern.add_stitch_absolute("stitch", x, y)
                points.append((x, y))

    pattern.end()
    return pattern, points, (width, height)

def pattern_to_blob(pattern, fmt="dst"):
    buf = io.BytesIO()
    if fmt == "dst":
        write_dst(pattern, buf)
    elif fmt == "dse":
        write_dse(pattern, buf)
    elif fmt == "dte":
        write_dsb(pattern, buf)  # DTE = DSB في pyembroidery
    buf.seek(0)
    return buf

def points_to_svg(points, size):
    width, height = size
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" style="background:#f5f5dc">'
    ]
    for (x, y) in points:
        svg.append(f'<circle cx="{x}" cy="{y}" r="1" fill="red"/>')
    svg.append("</svg>")
    return "\n".join(svg)

@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return "لا يوجد ملف", 400

    file = request.files["file"]
    pattern, points, size = image_to_pattern(file.stream)

    files = {}
    for fmt in ["dst", "dse", "dte"]:
        blob = pattern_to_blob(pattern, fmt)
        b64 = base64.b64encode(blob.read()).decode("utf-8")
        files[fmt] = b64

    # أضف الـ SVG
    files["svg"] = points_to_svg(points, size)

    return jsonify(files)

@app.route("/")
def home():
    return open("index.html", "r", encoding="utf-8").read()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))