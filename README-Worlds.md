# Rumble Run • Worlds

## Play

Serve the extracted folder with a static web server. For a local preview on a computer with Python 3, run `python3 -m http.server 8000` from that folder. Open http://localhost:8000 in a WebGL browser. Landscape orientation and Auto graphics are recommended for phones. Opening the file directly can prevent model loading.

## Update a Canopy installation

Back up your current version. Copy index.html and assets/atlas/Worlds.glb to their matching paths. Preserve the other folders. Alternatively, rename the separate Rumble-Run-Worlds.html to index.html on an existing Rumble Run site. It embeds the six visual upgrade files. Both approaches use original game resources from assets and tools/blender/data. The complete ZIP contains these resources.

## Coverage

This version keeps 1-1 Lumen Trail as the Canopy reference. All remaining 23 regular courses, nine boss encounters and three test maps receive an environment pass. Stage geometry, progression and player controls follow Canopy. The Waterfall Chase hint is shorter to fit mobile screens. Moving and falling platforms retain their original warning designs. The Treetop Trouble concept remains a separate proposal.

Worlds.glb contains nine landmarks and nine terrain pieces with a shared AI-generated texture sheet. Open meshes individually by name in Blender. Assets share the origin. Run `node tools/atlas/worlds.js` from the project root to regenerate the pack from tools/atlas/Worlds.jpg and its mesh definitions. This overwrites assets/atlas/Worlds.glb. Keep names and origins when editing. The game uses the sheet for floor textures too. In index.html, terrainPass places the scenery and worldTile prepares the surfaces. Tree and root meshes come from the Canopy and Jaguar packs.

## Testing

The comparison checks initial stage state in Chromium. It covers spawn points, level lengths, collision boxes, enemy, crate and collectible placements and hazard counts. It does not measure device frame rate or verify every stage through completion. Test on your target phones before publishing.
