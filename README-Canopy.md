# Rumble Run • Veil Falls — Canopy

## Play

Serve the extracted directory as a static website. For a local preview on a computer with Python 3, run `python3 -m http.server 8000` in the extracted folder and open http://localhost:8000 in a WebGL browser. On a phone, use landscape orientation. Opening the HTML directly from disk can prevent model loading.

## Upgrade an existing copy

This is based on the Rumble-run main page whose Git blob was e561cb30f82ab21f32ee728786149dc2940e7816. If you have since changed that page, merge your edits before replacing it. The hosted game needs the updated index.html, assets/models/rumble/classic.glb and the assets/atlas folder alongside the existing assets, icons, manifest and tools/blender/data folder. The separate Rumble-Run-Canopy.html download embeds all five upgraded assets so it can also replace the existing index.html on its own. Both options rely on the original game assets.

## Edit the models

Import assets/atlas/Trail.glb into Blender. Each named mesh uses vertex colours. The game clones the pieces by name and adds surface properties at runtime. Keep the mesh names and bake transforms into the geometry before export. Save the result at the same path. The title image is a render of the game in assets/atlas/Trailhead.jpg.

To regenerate the original mesh library, run `node tools/atlas/forge.js` from this directory. It overwrites Trail.glb. The generator uses the included Three.js r128 build. You do not need Node or Blender to play.

## Scope

The new models cover scenery, equipment and selected pickups and crates. Rumble retains his animated skeleton and facial rig. Enemies and bosses retain their existing models. Gameplay logic, save keys and level routes are preserved. Test Levels are separate from campaign progression.

## Bloom terrain pass

The route mesh now samples each end of a segment. Side banks use a separate smoothing pass and the same triangles for rendering and height queries. Buildings along the route use rotated ground samples and two-part plinths. The game skips placements on steep banks or inside the trail. Arena and test scenery use their own placements. The model file contains 36 named meshes including the new equipment and street lights. 

## Bloom
Settings offers Auto, Low, Medium, High and Ultra. Auto selects a starting tier for the device and retains dynamic resolution on phones. Low uses contact shadows without a sun shadow map. Medium, High and Ultra use 1024, 2048 and 4096 pixel shadow maps respectively. Particle density also follows this choice. Reload a stage to refresh vegetation density. Ultra is intended for powerful hardware.

The five new meshes are Heliconia, Aloe, SeaGlass, Snowdrift and Escapement. Alongside this scenery the build adds moving airships, chimney smoke, rotating gears, light filtering through foliage, landing and spin effects and hand-drawn interface icons. The standalone replacement page embeds the new model bundle and cover. It still needs the other original asset directories on the server.

## Classic character

The new hero is in assets/models/rumble/classic.glb. The textured mesh was refined from the original game model. The 15 clips are carried forward from the original rig. Eye tracking, blinks, facial expressions, ear springs, tail motion, scarf simulation, pose adjustments and the finish camera run inside index.html. Import the model into Blender to edit its meshes and base animations. Preserve joint names, face node names and scale for compatibility.

The packaged site can be served as-is. The separate Rumble-Run-Canopy.html file is intended for replacing index.html on a site with the original Rumble Run assets already installed. For testing on mobile, use landscape orientation. Auto is the recommended starting graphics setting.

## Phase 3 • 1-1 Lumen Trail

Follow the apples through the grove. Spin checkpoint crates to activate them. The lower path at Twin Banks is easier. The upper path has extra crates and one of three optional golden paws. The two paths meet before Skybridge. At the sinking causeway there is also a footbridge on the left. The three star challenges are 178 apples, the golden apple and a finish under 3 minutes 35 seconds. Paws add bonus points during the run.

The layout is in buildLevel_1_1_LumenTrail in index.html. The window.Valley object holds the active paths, chapters, scenery and collectibles. The level uses the existing controls and save slots. Previous records for the shorter course may still appear.

Automated Chromium movement tests reached the gate via both branches and collected all three paws in one exploratory run. Timing is simulated and device performance will vary. Physical iPhone playtesting remains outstanding.

## Jaguar environment pack

This visual pass applies to 1-1 only. The model pack in assets/atlas/Jaguar.glb contains StranglerFig, Birdnest, Basalt, Outcrop, Stele and JaguarSun. It includes an embedded original AI-generated texture atlas. The jaguar face is a textured relief. All six assets are placed together for storage, so isolate a mesh by name to inspect it in Blender. Preserve mesh names, origins and scale. The path edge uses the upper-right quarter of the Basalt material texture.

Run `node tools/atlas/jaguar.js` from the project root to regenerate Jaguar.glb from the mesh definitions and tools/atlas/Jaguar.jpg. This overwrites the model file. Placement, visibility grouping and water animation are in window.valleyArt in index.html. If the new GLB fails to load, the previous scenery remains in place.

## Canopy environment pass

Level 1-1 uses RiverPalm and Kapok in the foreground and the lighter EmeraldRidge model on distant slopes. The tree placements use instancing and distance groups. Tree shadows are baked into the bank vertex colours when the level loads. The bridge, cave and daylight sections have lighting transitions. Movement, scoring, save keys and level geometry follow the Jaguar build.

Canopy.glb in assets/atlas contains the three meshes and the embedded AI-generated texture sheet. Keep the mesh names when editing in Blender. The textures for the trail and temple floor come from the two left panels of the sheet. Regenerate the model from the project root with `node tools/atlas/canopy.js` using tools/atlas/Canopy.jpg. This replaces assets/atlas/Canopy.glb. The separate replacement HTML embeds the new assets but requires the original site files.
