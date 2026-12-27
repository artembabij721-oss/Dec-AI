# Dec AI Decorator 0.3

Windows, Geometry Dash 2.2091, Geode 6.2.0.

## Setup

Close the game and replace the previous Dec AI .geode in geode/mods.
Extract the bridge archive and keep bridge.py and styles.py together.
Open PowerShell in that folder and run:

    python bridge.py

Keep the window open. Open the level editor and press Dec AI.

## Generation

Fast local planning is the default. It uses style presets and prompt keywords
without waiting for a language model. In Settings, enable Ollama planning for
model-generated plans. This requires Ollama and qwen2.5:3b. Identical AI
requests are cached during the bridge session. If the model fails, local
planning is used.

## Credits

The first chat opening grants 50 Credits. Each successfully placed message
costs 25 Credits. Failed or canceled messages are free. Undo does not refund
Credits. Each UTC day adds 0.5 Credits, including days when the game was
closed. The balance is saved locally with the mod.

The editor supports 132 style presets, custom colors and an optional
background color trigger. Styles use a shared set of decorative objects.
Test on a copy of your level.
