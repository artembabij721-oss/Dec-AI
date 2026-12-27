"""Local Dec AI bridge. Run with Python 3.10+ while Geometry Dash is open."""
import json
import math
import random
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MODEL = "qwen2.5:3b"
OLLAMA = "http://127.0.0.1:11434/api/chat"
MOTIFS = {
    "bubble": [1840, 1839, 1887],
    "water": [1893, 1011],
    "glow": [1886, 1887, 1888],
    "spark": [1764, 1766],
    "gear": [85, 86, 87],
    "drip": [1853, 1855, 1840],
    "ring": [1839, 1840],
}
SCHEMA = {
    "type": "object",
    "properties": {
        "colors": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 3},
        "layers": {
            "type": "array", "minItems": 1, "maxItems": 5,
            "items": {
                "type": "object",
                "properties": {
                    "motif": {"type": "string", "enum": list(MOTIFS)},
                    "layout": {"type": "string", "enum": ["scatter", "bottom", "waves", "edges"]},
                    "count": {"type": "integer", "minimum": 1, "maximum": 45},
                    "scale": {"type": "number", "minimum": 0.15, "maximum": 3},
                    "color": {"type": "integer", "minimum": 0, "maximum": 2},
                    "motion": {"type": "string", "enum": ["none", "drift", "pulse", "rotate"]},
                    "duration": {"type": "number", "minimum": 0.2, "maximum": 5},
                    "amount": {"type": "number", "minimum": 1, "maximum": 90},
                },
                "required": ["motif", "layout", "count", "scale", "color", "motion", "duration", "amount"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["colors", "layers"],
    "additionalProperties": False,
}


def plan_with_ai(description, objects):
    instruction = (
        "You design decorative scenes for Geometry Dash. Return only JSON matching the schema. "
        "Follow the creator's description. Choose three hex RGB colors (#RRGGBB), then layers. "
        "bubble = expanding rings and small glow; water = wavy slabs and glow; "
        "glow = luminous orbs; spark = small geometric marks; gear = decorative gears; "
        "drip = animated droplets; ring = expanding rings. "
        "Layouts: scatter throughout, bottom along floor, waves in sinusoidal bands, edges along top/bottom. "
        "Motion: drift moves a layer up then down along the player's path, pulse changes its color, "
        "rotate turns a layer once. Duration is seconds; amount is move distance (1–30) "
        "or rotation degrees (1–90). Use several distinct layers when useful. "
        "All objects are background decoration. Do not invent object IDs."
    )
    if not isinstance(objects, list) or not 1 <= len(objects) <= 3000:
        raise ValueError("Invalid selection")
    points = [(finite_number(o["x"], -1000000, 1000000),
               finite_number(o["y"], -1000000, 1000000)) for o in objects]
    left, right = min(x for x, y in points), max(x for x, y in points)
    bottom, top = min(y for x, y in points), max(y for x, y in points)
    stride = max(1, len(points) // 60)
    sample = [[round((x - left) / max(1, right - left), 2),
               round((y - bottom) / max(1, top - bottom), 2)]
              for x, y in points[::stride][:60]]
    geometry = {"width": round(right - left), "height": round(top - bottom),
                "object_count": len(points), "normalized_sample": sample}
    body = json.dumps({
        "model": MODEL,
        "stream": False,
        "format": SCHEMA,
        "options": {"temperature": 0.3},
        "messages": [{"role": "system", "content": instruction},
                     {"role": "user", "content": description + "\nLevel geometry: " + json.dumps(geometry)}],
    }).encode("utf-8")
    req = Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=300) as response:
        answer = json.load(response)["message"]["content"]
    return json.loads(answer)


def finite_number(value, low, high):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("Expected a number")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError("Number outside permitted range")
    return float(value)


def available_ids(used, start, end, count):
    if not isinstance(used, list) or len(used) > 20000:
        raise ValueError("Invalid ID list")
    occupied = {int(v) for v in used if isinstance(v, int) and not isinstance(v, bool)}
    free = [v for v in range(start, end + 1) if v not in occupied]
    if len(free) < count:
        raise ValueError("Not enough free IDs in this level")
    return free[:count]


def object_line(oid, x, y, extra=""):
    return f"1,{oid},2,{x:.2f},3,{y:.2f}{extra};"


def make_scene(request, plan):
    objects = request.get("objects")
    if not isinstance(objects, list) or not 1 <= len(objects) <= 3000:
        raise ValueError("Select a smaller area of the level")
    points = []
    for obj in objects:
        x = finite_number(obj["x"], -1000000, 1000000)
        y = finite_number(obj["y"], -1000000, 1000000)
        w = finite_number(obj["w"], 1, 300)
        h = finite_number(obj["h"], 1, 300)
        points.append((x, y, w, h))
    left = max(30, min(x - w / 2 for x, y, w, h in points))
    right = max(x + w / 2 for x, y, w, h in points)
    bottom = max(15, min(y - h / 2 for x, y, w, h in points))
    top = max(y + h / 2 for x, y, w, h in points)
    if right <= left or top <= bottom or right - left > 6000 or top - bottom > 1800:
        raise ValueError("Select a smaller area of the level")

    colors = plan.get("colors")
    if not isinstance(colors, list) or len(colors) != 3 or any(
        not isinstance(c, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors
    ):
        raise ValueError("Invalid color palette")
    rgb = [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in colors]
    layers = plan.get("layers")
    if not isinstance(layers, list) or not 1 <= len(layers) <= 5:
        raise ValueError("Invalid layers")
    for layer in layers:
        if (not isinstance(layer, dict) or layer.get("motif") not in MOTIFS
                or layer.get("layout") not in ("scatter", "bottom", "waves", "edges")
                or layer.get("motion") not in ("none", "drift", "pulse", "rotate")
                or type(layer.get("count")) is not int or not 1 <= layer["count"] <= 45
                or type(layer.get("color")) is not int or not 0 <= layer["color"] <= 2):
            raise ValueError("Invalid layer")
        finite_number(layer["scale"], 0.15, 3)
        finite_number(layer["duration"], 0.2, 5)
        finite_number(layer["amount"], 1, 90)
    channels = available_ids(request.get("used_colors", []), 900, 999, 3)
    groups = iter(available_ids(request.get("used_groups", []), 100, 9999, len(layers) * 2))
    output = []
    for channel, color in zip(channels, rgb):
        r, g, b = color
        output.append(object_line(899, 1, top + 150,
                                  f",23,{channel},7,{r},8,{g},9,{b},10,0"))
    rng = random.Random(17)
    width, height = right - left, top - bottom
    for layer in layers:
        group, center = next(groups), next(groups)
        count, scale = layer["count"], float(layer["scale"])
        color = channels[layer["color"]]
        coords = []
        for i in range(count):
            t = (i + 0.5) / count
            layout = layer["layout"]
            if layout == "waves":
                x = left + width * t
                y = bottom + height * (0.46 + 0.16 * math.sin(t * math.tau * 2))
            elif layout == "bottom":
                x = left + width * t
                y = bottom + rng.uniform(0.02, 0.16) * height
            elif layout == "edges":
                x = left + width * t
                y = bottom + height * (0.08 if i % 2 else 0.92)
            else:
                x = rng.uniform(left, right)
                y = rng.uniform(bottom, top)
            coords.append((x, y))
            oid = rng.choice(MOTIFS[layer["motif"]])
            membership = f"{group}.{center}" if i == 0 and layer["motion"] == "rotate" else str(group)
            parent = ",34,1" if i == 0 and layer["motion"] == "rotate" else ""
            output.append(object_line(oid, x, y, f",21,{color},22,{color},24,-3,32,{scale:.3f},57,{membership}{parent}"))
        trigger_x = max(1, left - 60)
        trigger_y = top + 90
        motion = layer["motion"]
        duration, amount = layer["duration"], layer["amount"]
        if motion == "drift":
            distance = min(30, round(amount))
            output.append(object_line(901, trigger_x, trigger_y, f",51,{group},28,0,29,{distance},10,{duration:.2f}"))
            output.append(object_line(901, max(trigger_x + 30, right), trigger_y,
                                      f",51,{group},28,0,29,-{distance},10,{duration:.2f}"))
        elif motion == "pulse":
            r, g, b = rgb[(layer["color"] + 1) % 3]
            output.append(object_line(1006, trigger_x, trigger_y,
                                      f",51,{group},52,1,45,{duration * .25:.2f},46,{duration * .25:.2f},47,{duration * .5:.2f},7,{r},8,{g},9,{b}"))
        elif motion == "rotate":
            output.append(object_line(1346, trigger_x, trigger_y,
                                      f",51,{group},71,{center},68,{round(amount)},10,{duration:.2f}"))
    return "".join(output)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, status, text):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if (self.path != "/generate" or self.headers.get("Origin")
                or self.headers.get("Host") != "127.0.0.1:8765"
                or self.headers.get_content_type() != "application/json"):
            self.reply(403, "Request rejected")
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 1 <= size <= 1000000:
                raise ValueError("Request too large")
            request = json.loads(self.rfile.read(size))
            description = request.get("description")
            if not isinstance(description, str) or not 1 <= len(description.strip()) <= 2000:
                raise ValueError("Description must contain 1–2000 characters")
            scene = make_scene(request, plan_with_ai(description.strip(), request.get("objects")))
            self.reply(200, scene)
        except (HTTPError, URLError, TimeoutError):
            self.reply(503, "Ollama is unavailable. Start Ollama and pull qwen2.5:3b.")
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.reply(400, "Could not generate a valid scene. Select a smaller area and try again.")
            print(type(error).__name__, str(error), flush=True)


if __name__ == "__main__":
    print("Dec AI bridge: http://127.0.0.1:8765 — keep this window open.", flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()

