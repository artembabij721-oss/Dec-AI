"""Local Dec AI bridge. Run with Python 3.10+ while Geometry Dash is open."""
import json
import math
import random
import re
import hashlib
import colorsys
from functools import lru_cache
from styles import STYLES, STYLE_NAMES, PROFILES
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
                    "layout": {"type": "string", "enum": ["scatter", "bottom", "waves", "edges", "grid", "outline", "ribbons"]},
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

COLOR_NAMES = {
    "blue": "#247BFF", "cyan": "#42E5FF", "aqua": "#42E5FF",
    "turquoise": "#22C8C8", "teal": "#008C91", "white": "#FFFFFF",
    "black": "#10121C", "red": "#FF3048", "orange": "#FF852B",
    "yellow": "#FFE34D", "green": "#38D96B", "purple": "#9855FF",
    "pink": "#FF69B4", "magenta": "#FF33CC",
    "синий": "#247BFF", "голубой": "#42E5FF", "белый": "#FFFFFF",
    "красный": "#FF3048", "зелёный": "#38D96B", "зеленый": "#38D96B",
    "фиолетовый": "#9855FF", "розовый": "#FF69B4",
}


def normalize_palette(colors, description):
    """Convert common model color formats to three valid RGB strings."""
    text = description.casefold()
    if any(word in text for word in ("water", "aquarium", "ocean", "вод", "аквари", "океан")):
        fallback = ["#1479B8", "#42E5FF", "#C5F7FF"]
    elif any(word in text for word in ("lava", "fire", "огон", "лав", "огнен")):
        fallback = ["#A51D23", "#FF652B", "#FFD45A"]
    elif any(word in text for word in ("space", "cosmic", "косм", "звезд", "звёзд")):
        fallback = ["#302269", "#9855FF", "#83DFFF"]
    else:
        fallback = ["#3468CC", "#42D6D0", "#D5EEFF"]

    result = []
    for value in colors[:3] if isinstance(colors, list) else []:
        color = None
        if isinstance(value, str):
            raw = value.strip().casefold()
            color = COLOR_NAMES.get(raw)
            digits = raw.removeprefix("#").removeprefix("0x")
            if color is None and re.fullmatch(r"[0-9a-f]{6}", digits):
                color = "#" + digits.upper()
            elif color is None and raw.startswith("#") and re.fullmatch(r"[0-9a-f]{3}", digits):
                color = "#" + "".join(c * 2 for c in digits).upper()
        elif (isinstance(value, list) and len(value) == 3
              and all(type(v) is int and 0 <= v <= 255 for v in value)):
            color = "#{:02X}{:02X}{:02X}".format(*value)
        result.append(color)
    return [(result[i] if i < len(result) and result[i] else fallback[i]) for i in range(3)]

def normalize_layer_numbers(layers):
    """Keep model-generated parameters within the supported ranges."""
    if not isinstance(layers, list):
        return layers
    for layer in layers:
        if not isinstance(layer, dict):
            continue
        for key, low, high, default, integer in (
            ("count", 1, 45, 12, True),
            ("color", 0, 2, 0, True),
            ("scale", 0.15, 3, 0.8, False),
            ("duration", 0.2, 5, 2, False),
            ("amount", 1, 90, 12, False),
        ):
            try:
                raw = layer.get(key)
                value = float(raw) if not isinstance(raw, bool) else default
                if not math.isfinite(value):
                    value = default
            except (TypeError, ValueError, OverflowError):
                value = default
            value = max(low, min(high, value))
            layer[key] = round(value) if integer else value
    return layers


def resolve_style(name, description):
    if name in STYLE_NAMES and name != "Auto":
        return next(row for row in STYLES if row[0] == name)
    words = description.casefold()
    for terms, target in (
        (("aquarium", "underwater", "аквари", "подвод"), "Underwater"),
        (("water", "ocean", "вода", "воды", "океан"), "Ocean"),
        (("space", "galaxy", "космос", "галактик"), "Space"),
        (("lava", "fire", "лава", "огонь"), "Hell"),
        (("cyber", "кибер"), "Cyberpunk"), (("tech", "техно"), "Tech"),
        (("forest", "лес", "nature", "природ"), "Nature"),
        (("pixel", "пиксель"), "Pixel Art"), (("neon", "неон"), "Neon"),
        (("ice", "snow", "лед", "лёд", "снег"), "Frozen"),
        (("horror", "страш"), "Horror"),
    ):
        if any(term in words for term in terms):
            return next(row for row in STYLES if row[0] == target)
    return STYLES[0]


def custom_palette(value):
    if not isinstance(value, str) or not re.fullmatch(r"#?[0-9a-fA-F]{6}", value.strip()):
        return None
    raw = value.strip().lstrip("#")
    rgb = [int(raw[i:i + 2], 16) for i in (0, 2, 4)]
    def mix(target, weight):
        return "#" + "".join(f"{round(c * (1 - weight) + target * weight):02X}" for c in rgb)
    return [mix(0, 0.65), "#" + raw.upper(), mix(255, 0.65)]


def preset_plan(style, description):
    name, family, _ = style
    colors, motif, layout, motion, density = PROFILES[family]
    seed = int.from_bytes(hashlib.sha256((name + description).encode()).digest()[:4], "big")
    colors = list(colors)
    if family not in ("mono", "pixel"):
        shift = (int.from_bytes(hashlib.sha256(name.encode()).digest()[:2], "big") % 17 - 8) / 360
        adjusted = []
        for color in colors:
            rgb = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            h, s, v = colorsys.rgb_to_hsv(*rgb)
            adjusted.append("#" + "".join(f"{round(c * 255):02X}" for c in
                            colorsys.hsv_to_rgb((h + shift) % 1, s, v)))
        colors = adjusted
    themes = {
        "Red Theme": "#E53640", "Blue Theme": "#267CFF", "Purple Theme": "#884BEE",
        "Green Theme": "#27B65C", "Orange Theme": "#F87A24", "Golden": "#D9A32F",
        "Underwater": "#187DAA", "Ocean": "#1768A0", "Hell": "#D52C25",
    }
    if name in themes:
        colors = custom_palette(themes[name])
    if name == "Nine Circles":
        motif, layout, motion = "gear", "waves", "rotate"
    elif name in ("1.0 Style", "Minimalistic", "Wireframe", "Outline"):
        density = 12
    elif name in ("1.9 Style", "2.0 Style", "2.1 Style", "2.2 Style"):
        density += ("1.9 Style", "2.0 Style", "2.1 Style", "2.2 Style").index(name) * 4
    elif name in ("Pixel Art", "Voxel", "Digital", "Glitch"):
        layout = "grid"
    secondary = {"water": "bubble", "gear": "spark", "ring": "glow",
                 "drip": "glow", "spark": "glow", "glow": "spark"}[motif]
    return {"colors": list(colors), "layers": [
        {"motif": motif, "layout": layout, "count": density, "scale": 1.15,
         "color": 0, "motion": "none", "duration": 2, "amount": 12},
        {"motif": secondary, "layout": "waves" if seed % 2 else "ribbons",
         "count": min(45, density + 6), "scale": 0.55, "color": 1,
         "motion": motion, "duration": 2.5, "amount": 15},
        {"motif": motif, "layout": "scatter", "count": 12 + seed % 9,
         "scale": 0.28, "color": 2, "motion": "pulse", "duration": 1.5, "amount": 8},
    ]}

def fast_plan(style, description):
    """Build a scene locally using the requested style and prompt cues."""
    plan = preset_plan(style, description)
    text = description.casefold()
    def contains(*terms):
        return any(term in text for term in terms)

    for terms, motif, layout in (
        (("bubble", "пузыр"), "bubble", "scatter"),
        (("water", "ocean", "аквари", "вод", "океан"), "water", "waves"),
        (("gear", "machine", "шестер", "механ"), "gear", "grid"),
        (("star", "space", "звезд", "звёзд", "космос"), "spark", "scatter"),
        (("ring", "circle", "кольц", "круг"), "ring", "outline"),
        (("rain", "drop", "дожд", "капл"), "drip", "ribbons"),
        (("glow", "light", "свет", "свеч"), "glow", "edges"),
    ):
        if contains(*terms):
            plan["layers"][0]["motif"] = motif
            plan["layers"][0]["layout"] = layout
            break
    if contains("dense", "detailed", "много", "детал", "густ"):
        for layer in plan["layers"]:
            layer["count"] = min(45, round(layer["count"] * 1.4))
    elif contains("sparse", "minimal", "мало", "минимал"):
        for layer in plan["layers"]:
            layer["count"] = max(4, round(layer["count"] * .65))
    if contains("no animation", "static", "без анимац", "статич"):
        for layer in plan["layers"]:
            layer["motion"] = "none"
    elif contains("rotate", "вращ"):
        plan["layers"][1]["motion"] = "rotate"
    elif contains("pulse", "пульс"):
        plan["layers"][1]["motion"] = "pulse"
    elif contains("float", "drift", "плав", "движ"):
        plan["layers"][1]["motion"] = "drift"
    for words, color in (
        (("blue", "син", "голуб"), "#258BFF"), (("red", "красн"), "#F23840"),
        (("purple", "фиолет"), "#9855FF"), (("green", "зелён", "зелен"), "#38CC68"),
        (("pink", "розов"), "#FF69B4"), (("orange", "оранж"), "#FF852B"),
        (("gold", "золот"), "#E5B23B"), (("yellow", "жёлт", "желт"), "#FFE34D"),
    ):
        if any(re.search(r"\b" + re.escape(word), text) for word in words):
            plan["colors"] = custom_palette(color)
            break
    return plan


@lru_cache(maxsize=32)
def cached_ai_plan(description, objects_json, style_name):
    objects = json.loads(objects_json)
    style = resolve_style(style_name, description)
    return json.dumps(plan_with_ai(description, objects, style))


def plan_with_ai(description, objects, style=None):
    style = style or resolve_style("Auto", description)
    instruction = (
        "You design decorative scenes for Geometry Dash. Return only JSON matching the schema. "
        "Follow the creator's description. Choose three hex RGB colors (#RRGGBB), then layers. "
        "bubble = expanding rings and small glow; water = wavy slabs and glow; "
        "glow = luminous orbs; spark = small geometric marks; gear = decorative gears; "
        "drip = animated droplets; ring = expanding rings. "
        "Layouts: scatter throughout, bottom along floor, waves in sinusoidal bands, edges along top/bottom, "
        "grid in rows, outline around the border, ribbons in sweeping curves. "
        "Motion: drift moves a layer up then down along the player's path, pulse changes its color, "
        "rotate turns a layer once. Duration is seconds; amount is move distance (1–30) "
        "or rotation degrees (1–90). Use several distinct layers when useful. "
        "All objects are background decoration. Do not invent object IDs. "
        f"Visual style: {style[0]}. Design guidance: {style[2]}. "
        "Use 3 to 5 complementary layers with a clear foreground and background hierarchy."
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
    with urlopen(req, timeout=120) as response:
        answer = json.load(response)["message"]["content"]
    plan = json.loads(answer)
    if isinstance(plan, dict):
        palette = normalize_palette(plan.get("colors"), description)
        if plan.get("colors") != palette:
            print("Dec AI: normalized the model's color palette.", flush=True)
        plan["colors"] = palette
        plan["layers"] = normalize_layer_numbers(plan.get("layers"))
    return plan


def finite_number(value, low, high, label="Number"):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label}: expected a number")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{label} outside permitted range [{low}, {high}]")
    return float(value)


def available_ids(used, start, end, count):
    if not isinstance(used, list) or len(used) > 20000:
        raise ValueError("Invalid ID list")
    occupied = {int(v) for v in used if isinstance(v, int) and not isinstance(v, bool)}
    free = []
    for value in range(start, end + 1):
        if value not in occupied:
            free.append(value)
            if len(free) == count:
                return free
    raise ValueError("Not enough free IDs in this level")


def object_line(oid, x, y, extra=""):
    return f"1,{oid},2,{x:.2f},3,{y:.2f}{extra};"


def make_scene(request, plan):
    objects = request.get("objects")
    if not isinstance(objects, list) or not 1 <= len(objects) <= 3000:
        raise ValueError("Select a smaller area of the level")
    points = []
    for obj in objects:
        x = finite_number(obj["x"], -1000000, 1000000, "Object X")
        y = finite_number(obj["y"], -1000000, 1000000, "Object Y")
        w = finite_number(obj["w"], 1, 300, "Object width")
        h = finite_number(obj["h"], 1, 300, "Object height")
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
                or layer.get("layout") not in ("scatter", "bottom", "waves", "edges", "grid", "outline", "ribbons")
                or layer.get("motion") not in ("none", "drift", "pulse", "rotate")
                or type(layer.get("count")) is not int or not 1 <= layer["count"] <= 45
                or type(layer.get("color")) is not int or not 0 <= layer["color"] <= 2):
            raise ValueError("Invalid layer")
        finite_number(layer["scale"], 0.15, 3, "Layer scale")
        finite_number(layer["duration"], 0.2, 5, "Layer duration")
        finite_number(layer["amount"], 1, 90, "Layer amount")
    channels = available_ids(request.get("used_colors", []), 900, 999, 3)
    groups = iter(available_ids(request.get("used_groups", []), 100, 9999, len(layers) * 2))
    output = []
    for channel, color in zip(channels, rgb):
        r, g, b = color
        output.append(object_line(899, 1, top + 150,
                                  f",23,{channel},7,{r},8,{g},9,{b},10,0"))
    if request.get("change_background") is True:
        r, g, b = (round(c * 0.35) for c in rgb[0])
        output.append(object_line(899, 1, top + 180, f",23,1000,7,{r},8,{g},9,{b},10,0"))
    seed = hashlib.sha256(str(request.get("_style", "")).encode()).digest()
    rng = random.Random(int.from_bytes(seed[:4], "big"))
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
            elif layout == "grid":
                columns = max(1, math.ceil(math.sqrt(count * width / max(height, 1))))
                rows = math.ceil(count / columns)
                x = left + width * ((i % columns) + 0.5) / columns
                y = bottom + height * ((i // columns) + 0.5) / rows
            elif layout == "outline":
                side = int(t * 4)
                u = (t * 4) % 1
                x, y = ((left + width * u, bottom + height * .07) if side == 0 else
                        (right - width * .07, bottom + height * u) if side == 1 else
                        (right - width * u, top - height * .07) if side == 2 else
                        (left + width * .07, top - height * u))
            elif layout == "ribbons":
                x = left + width * t
                y = bottom + height * (0.15 + 0.7 * t + 0.09 * math.sin(t * math.tau * 2))
            else:
                x = rng.uniform(left, right)
                y = rng.uniform(bottom, top)
            coords.append((x, y))
            oid = rng.choice(MOTIFS[layer["motif"]])
            membership = f"{group}.{center}" if i == 0 and layer["motion"] == "rotate" else str(group)
            parent = ",34,1" if i == 0 and layer["motion"] == "rotate" else ""
            angle = (18 * math.cos(t * math.tau * 2) if layout in ("waves", "ribbons") else 0)
            rotation = f",6,{angle:.2f}" if angle else ""
            output.append(object_line(oid, x, y, f",21,{color},22,{color},24,-3,32,{scale:.3f},57,{membership}{parent}{rotation}"))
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


def generate_scene(request):
    description = request.get("description")
    if not isinstance(description, str) or not 1 <= len(description.strip()) <= 2000:
        raise ValueError("Description must contain 1–2000 characters")
    description = description.strip()
    style = resolve_style(request.get("style", "Auto"), description)
    request["_style"] = style[0] + description
    mode = "fast"
    plan = None
    if request.get("use_ai") is True:
        try:
            objects_json = json.dumps(request.get("objects"), separators=(",", ":"))
            plan = json.loads(cached_ai_plan(description, objects_json, style[0]))
            if not isinstance(plan, dict):
                raise ValueError("Invalid model plan")
            mode = "ai"
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, TypeError, AttributeError) as error:
            print("Dec AI: using fast local planning:", type(error).__name__, str(error), flush=True)
            mode = "preset"
            plan = None
    if plan is None:
        plan = fast_plan(style, description)
    if palette := custom_palette(request.get("custom_color")):
        plan["colors"] = palette
    try:
        return make_scene(request, plan), mode
    except (ValueError, KeyError, TypeError, AttributeError):
        if mode != "ai":
            raise
        plan = fast_plan(style, description)
        if palette := custom_palette(request.get("custom_color")):
            plan["colors"] = palette
        return make_scene(request, plan), "preset"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def reply(self, status, text, mode=None):
        data = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        if mode:
            self.send_header("X-Dec-AI-Mode", mode)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health" and self.headers.get("Host") == "127.0.0.1:8765":
            self.reply(200, "Dec AI bridge v5")
        else:
            self.reply(404, "Not found")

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
            if not isinstance(request, dict):
                raise ValueError("Invalid request")
            scene, mode = generate_scene(request)
            self.reply(200, scene, mode)
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            self.reply(400, "Could not generate a valid scene. Select a smaller area and try again.")
            print(type(error).__name__, str(error), flush=True)


if __name__ == "__main__":
    try:
        server = ThreadingHTTPServer(("127.0.0.1", 8765), Handler)
    except OSError:
        raise SystemExit("Port 8765 is unavailable. Stop the old bridge with Ctrl+C and try again.")
    print("Dec AI bridge v5: http://127.0.0.1:8765 — keep this window open.", flush=True)
    server.serve_forever()

