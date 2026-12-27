# Dec AI Decorator 0.2

For Geometry Dash 2.2091 and Geode 6.2.0 on Windows.

## Install

1. Put the .geode file in the game's geode/mods folder while the game is closed.
2. Extract the bridge archive. Keep bridge.py and styles.py in the same folder.
3. Open PowerShell in that folder and run:

       python bridge.py

4. Keep the PowerShell window open. Open a level in the editor and press Dec AI.

## Using the chat

Select an area in the editor, then send a description in the chat. Each sent
message generates and places decoration. Use the editor's Undo to remove it.
Messages are processed in order. Closing the chat cancels pending placement.

Styles opens the catalog of 132 styles. Auto chooses a style from the prompt.
Settings controls the optional background change and a custom six-digit hex
decoration color. Leave the color empty for automatic palettes. The background
option adds a color trigger at the start of the level.

Ollama with qwen2.5:3b is used when available. Install the model with:

    ollama pull qwen2.5:3b

If Ollama is unavailable or returns an invalid plan, the bridge uses a local
style preset and reports this in the chat. Styles share a limited set of
decoration objects and layouts. They are approximate interpretations.

Use a copy of your level while testing. The bridge supports a maximum of 3000
selected objects, and the generated area must fit within 6000 by 1800 units.
