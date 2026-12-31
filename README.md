# Wrath of the Gods

A 3D arena fighter for Mac and Windows (keyboard and mouse, or any controller). Three.js, TypeScript, Jolt, Recast.

## Play
Download the Mac or Windows zip from https://www.rohaniyer.com/wrath-of-zeus/ and open the app inside. It uses the computer's own graphics chip and needs no internet.
In a computer browser: https://www.rohaniyer.com/wrathofgods/ (`site/play/index.html` with the files of `dist/`).
To run the web build instead: `npm run build`, then `node tools/serve.mjs` style static hosting of `dist/` (any local server; browsers block game files opened straight from disk).

## New in 1.5
- Light: bounced light from a baked grid of probes, reflections of the plaza on armour, a private sun shadow for each fighter, drifting cloud shade (`src/light.ts`, `tools/bake/probes.py`)
- Picture: temporal anti-aliasing with motion vectors, skin scattering in close-ups (`src/cinematicKit.ts`), a film lens in staged scenes only
- Faces: painted light removed from the colour maps (`blender/delight.py`), blinking lids, wet moving eyes, brows and cheeks that follow the fight
- The sea is a real wave spectrum (`src/ocean.ts`). Hell has deeper blacks, flickering light, falling ash and heat shimmer
- Settings: Gentle flashes, for people who are sensitive to flashing light
- Every one of these has a switch in `FX15` (`src/visuals.ts`)
- Speed: far trees behind the camera are not drawn, large rubble falls are worked out at 30 steps a second and drawn in between, a memory leak between matches is fixed. `?capture` makes comparison stills and timings (`docs/BASELINE_1.4.md`)

## New in 1.4
- Gates of Heaven, re-paced to 65 seconds on 35 moves keyed by hand in Blender (`blender/gates_anim.py`): the seizure, the lift, the floor breaking open, the fall, the blows in the air, the altar and the return
- Hell rebuilt (`src/hell.ts`): a shaft with molten falls, rock lit from the lake below it, giants, storm light, the same grade under every sky
- No camera shake: a blow leans the camera once and it settles (`tools/steady.mjs`). Pieces turned past a quarter turn no longer flip between steps, which made the doors flash (`tools/flick.mjs`)
- Faster at the same look: lighter bodies in shadows and reflections, one matrix pass a picture, cheaper rubble, smoke that skips its empty parts (`tools/passes.mjs`, `gprof2.mjs`, `hitch.mjs`)

## New in 1.3
- Much faster at the same look, measured on a MacBook Pro (M3 Pro): noise read from a texture instead of computed, haze drawn at half size, lights that are off cost nothing, still shadows kept, cloth solved on plain arrays, reaching hands thinned from 87,000 triangles
- The picture is rebuilt at the screen's own resolution with an edge-following upscaler (after AMD FidelityFX Super Resolution 1, MIT), and the drawing size is chosen by timing the machine while loading
- Gates of Heaven, 24.5 seconds: every god walks in his own way and leaves his element on the stone, strikes in turn with his own power, then the sky splits; hell is now a cavern with a lake of fire (`src/hell.ts`)
- Tools: `ab.mjs` compares two builds, `cpu.mjs` profiles the processor, `late.mjs` names shaders built mid-move, `hellquit.mjs` checks that leaving mid-move restores the arena

## New in 1.2
- The Gates of Heaven rebuilt as a 21-second sequence: a marble gate and stair that assemble stone by stone, bronze doors carved with the gods (`blender/gate_tex.py`), every god walking down tread by tread (`src/gates.ts`), a joint strike, the plunge into hell and the return
- `tools/gait.mjs` measures the walk: planted feet must not slide or sink into the stone

## New in 1.1
- Jupiter's Gates of Heaven: fill his Surge twice (the bar turns gold), then use the ultimate (`src/gates.ts`)
- Ultimates blend between game steps, effects are prepared while loading, steady frame timing on fast screens
- Legs hold on broken ground, new flying stance, props and rocks break, roll and get pushed

## Desktop apps
`desktop/`: `app/` is the Electron shell, `pack.mjs` builds the three zips. It needs `@electron/packager`, the Electron 45.8.3 zips in `zips/`, `rcodesign` for the Mac signature and a copy of `dist/` at `app/game/`.
The apps are not signed with a paid certificate: Mac users press Open Anyway once in Privacy & Security, Windows users press More info, Run anyway.

## Website
`site/`: the download page (`src/scene.js` is the temple, `src/site.js` the page). `tools/clips.mjs` records the gods' motions for it, `frieze.mjs` and `frieze.py` paint the vase band.

## Trailer
`node tools/trailer.mjs` films the shots from the game, `tools/film/mix.mjs` renders the sound with the game's own engine, `tools/film/cut.py` edits.

## Keys
WASD move, mouse left light, mouse right heavy (hold to charge), S + right mouse launcher, Shift dash or chase, F block (tap just before a blow to parry), Q and E powers, G transform, R ultimate, H resolve, C charge spirit, Tab lock, V fly, Space jump or rise, X descend, X + right mouse in the air to dive, Esc pause, F3 collider view, F4 greybox with measured references. All rebindable.

## Build
`npm install`, `npm run build`, output in `dist/`. Tests: `npx tsx tools/accept.ts`, `npx tsx tools/balance.ts 5`, `node tools/t5.mjs`, `node tools/t6.mjs`, `node tools/t9.mjs`, `node tools/slide.mjs`, `node tools/grey.mjs`, `node tools/valid.mjs public/gods/*.glb`.
Blender: `python3 blender/build_god.py mars` (skeleton, hands, weapons), then `blender/rig_ai.py mars` (final figure), `blender/env_photo.py`, `blender/env_maps.py`, `blender/env_build.py` (bpy 5.3). They read MakeHuman data from `MH_ASSETS` and `MH_RAW`.

## Graphics
`docs/GRAPHICS_PROMPT.md`: every technique, setting and lesson, written as one prompt.

## Sources
- Figures: images made with Nano Banana 3 and meshes with Tripo H3.1 on the owner's Higgsfield account; check Higgsfield's terms before selling them. The original photographs are put back on the meshes by `blender/reproject.py`; rigged by `blender/rig_ai.py`
- Hands and skeleton: MakeHuman, CC0 1.0 (npm package `ara3d-data`)
- Motion: Quaternius Universal Animation Library 1 and 2, CC0 1.0, retargeted to the 17-bone rig
- Skies: Poly Haven, CC0: Evening Road 01 Puresky, Umhlanga Sunrise, The Sky Is On Fire (the moonlit sky is generated by the code)
- Rock, cliff and grass scans: Poly Haven, CC0: Rock Face 03, Aerial Rocks 02, Aerial Grass Rock, Sparse Grass
- Gravel and worn metal: cgbookcase, CC0: Sandy Gravel 01, Dirty Gold 01
- Special-move sculptures (rocks, basalt, serpent, forge hammer, owl), moon, runes and energy textures: made in code by `blender/fx_models.py`, `fx_tex.py`; marble statues are the eight figures, by `blender/statues.py`
- Smoke and fire sheets: rendered by `blender/fx_sheets.py`
- Everything else (armour, weapons, architecture, terrain, skies, effects, sound) is generated by the code here
- Code libraries keep their own licences: three, n8ao, jolt-physics, recast-navigation, meshoptimizer (MIT-type), fastnoise-lite (MIT)
