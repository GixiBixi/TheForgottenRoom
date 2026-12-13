# THE FORGOTTEN ROOM — Unreal Engine 5.6 starter project

This is a starter project scaffold for the first room of a horror escape room.
The room is generated inside Unreal Editor from built-in Engine BasicShapes meshes.
No external marketplace assets are bundled.

## Generate the room

1. Extract this folder.
2. Open `The_Forgotten_Room.uproject` in Unreal Engine 5.6.
3. If prompted, enable **Python Editor Script Plugin** and **Editor Scripting Utilities**, then restart the editor.
   (They are also declared as enabled in the project file.)
4. Open **Tools → Execute Python Script**.
5. Select `Content/Python/build_room.py`.
6. Wait for the script to finish. It creates and saves `/Game/Maps/TheForgottenRoom`.
7. Open that map from the Content Browser.

## What is included in this first pass

- One enclosed horror room with an exit door and keypad prop.
- Desk, bookshelf, wardrobe, side table, books, picture frames and scattered debris.
- Dim cold, red and green lighting plus a warm candle light.
- English environmental clue text.
- Player Start.
- A subtle post-process volume when supported by the editor build.

## Important scope note

This first deliverable is the **room/level blockout and atmosphere pass**. The props and clue text are currently environmental set dressing; the keypad, notes and furniture do not yet have interaction logic. The script uses Unreal's built-in primitive meshes as dependable placeholders, not downloaded Marketplace assets. To use polished Marketplace assets, add the selected asset packs to the project and replace the corresponding meshes.

The project scaffold does not contain precompiled `.uasset` Blueprint files. Those are native Unreal assets and must be created/saved by the Unreal Editor. The next implementation pass can add Blueprint interaction (E to inspect, readable note UI, keypad input, puzzle state and door unlock) in the editor.

## Suggested editor settings

- Viewport: Lumen enabled if supported by your hardware.
- Scalability: Medium to start.
- Use a First Person template character/controller when adding the playable interaction layer.
