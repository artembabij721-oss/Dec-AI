"""Regenerate the editor's style names after editing styles.py."""
import json
from pathlib import Path
from styles import STYLE_NAMES

header = "#pragma once\n\ninline constexpr char const* DEC_AI_STYLES[] = {\n"
header += "".join("    " + json.dumps(name, ensure_ascii=True) + ",\n" for name in STYLE_NAMES)
header += "};\ninline constexpr int DEC_AI_STYLE_COUNT = sizeof(DEC_AI_STYLES) / sizeof(DEC_AI_STYLES[0]);\n"
Path(__file__).with_name("src").joinpath("styles.hpp").write_text(header, encoding="utf-8")
