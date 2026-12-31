# Wrath of the Gods: the complete graphics prompt

Paste everything below the line into an AI tool, or hand it to a developer. It describes what was really built in version 1.5: techniques, settings, order of work and the bugs that were solved. Values come from the source code.

To have the game explained instead of built, replace the ROLE section with: "Explain the graphics of my game, Wrath of the Gods, to a technical reader, using only the facts below."

---

## ROLE

You are a senior real-time graphics engineer, technical artist and animation programmer. Build, or continue building, the game described here to the same standard. Treat the numbers as proven starting values. Never gain speed by visibly lowering quality: remove work the player cannot see instead.

## 1. THE GAME

- A photoreal 3D arena fighter for computers: keyboard and mouse, or any controller. One player against the computer, or two on one screen.
- Eight Roman gods: Jupiter, Neptune, Pluto, Mars, Mercury, Vulcan, Diana, Minerva. Each has two powers, a transformation and a staged ultimate. Jupiter also has a second, longer ultimate, the Gates of Heaven.
- Fighters walk, dash, chase, fly, dive, block, parry, launch and combo.
- Setting: a circular marble plaza on a ruined island, with temple columns, block walls, ivy, eight marble statues, braziers, jars, fallen column drums, cypress and olive trees, mountains, a bay with boats, a town and a distant colossus.
- Four skies: day, sunset, storm, moon.
- Art direction: warm travertine and marble, bronze, linen and leather, natural sunlight, cinematic grading. Realistic, never cartoon or plastic.

## 2. TECHNOLOGY

- Three.js (r180) on WebGL 2, TypeScript, Vite, hand-written GLSL. Standard materials are extended through `onBeforeCompile`, so custom surfaces keep correct PBR lighting.
- Jolt Physics (WebAssembly) for rubble, with a small built-in solver as a fallback.
- Recast navigation mesh for the computer opponent's routes.
- N8AO for ambient occlusion, meshoptimizer for mesh simplification, FastNoiseLite for wind.
- Electron wraps the same build as Mac (Apple silicon, Intel) and Windows apps.
- Blender 5.3 driven by Python (`bpy`) for rigs, animation, architecture and effect sculptures.

## 3. FRAME PIPELINE, IN ORDER

1. Read input. Advance the simulation in fixed 1/60 s steps, at most 4 per picture.
2. Blend positions, staged objects and cameras between the last two steps, so motion is smooth at any refresh rate.
3. Pose the characters, then solve foot and hand IK, ragdoll and cloth.
4. Update all world matrices once for the whole frame.
5. Shadow map: start from the kept copy of still objects and add only what moves.
6. Planar mirror of the sea, then planar mirror of the wet paving.
7. Main HDR picture into half-float targets with a depth texture, with ambient occlusion.
8. Bloom.
9. Half-size air pass: ray-marched dust and light shafts.
10. Final pass: shockwave bending, contact shadows, air, exposure, grading, tone mapping, vignette, grain.
11. High and Ultra: temporal anti-aliasing (step order: jittered picture, motion vectors, skin scattering in close-ups, ambient occlusion, contact shadows and air, temporal resolve, film lens in staged scenes, bloom, grade). Medium: none. SMAA stays as the fallback.
12. Upscale to the screen's own pixels (EASU), then sharpen (RCAS).

## 4. SURFACES AND MATERIALS

**Model:** physically based rendering, metallic-roughness. Linear lighting, sRGB colour maps, trilinear mipmaps, 8x anisotropic filtering.

**Characters.** One shader, in variants for skin, armour, cloth, cape and straps:
- Colour, normal and roughness/metal maps, plus procedural detail that appears only up close.
- Skin: pores from noise (about 620 cycles per metre), softened colour, and in close-ups (more than half a pixel per millimetre) screen-space scattering that spreads red furthest and leaves the shine sharp. Warm light through thin edges when backlit.
- Light painted into the generated colour maps was measured and divided out (`blender/delight.py`).
- Faces: one mesh and one picture, so life is added in the shader: lids that draw down with a lash line, wet eyes that turn and catch the sky, brows and cheeks that move. Driven by what the fighter is doing.
- Cloth: a woven thread pattern (430 threads per metre) that bends the normal and darkens the gaps, fading out before it can shimmer.
- Metal: triplanar scratches and wear, grime in the recesses, broken-up roughness.
- Hair and plumes ripple slightly in the vertex shader.
- The same shader handles wetness in rain, petrification (a slow mix to stone), a glow for transformations, a white-hot hit flash, and a dithered fade in and out.

**Architecture:** triplanar scanned stone and rock, marble veins, rain streaks, moss at the foot, painted plaster bands and painted key patterns. Triplanar means the texture is projected from three sides, so nothing stretches.

**Plaza floor:** 4096 x 4096 colour and normal maps, puddle masks, planar reflection sampled through mipmaps so rough stone gives blurred reflections and puddles give sharp ones. Damage swaps in exposed rock and earth.

**Molten rock:** scanned rock split by glowing seams, coloured by a blackbody ramp (dark red, orange, yellow, white) according to a heat value.

**Texture sources:** scanned CC0 surfaces, code-generated maps and baked maps. Main surface maps are 1024 to 4096 pixels, delivered as WebP.

## 5. LIGHTING

- One directional sun or moon per sky, one hemisphere light (sky above, bounce below), and a pool of 4 moving point lights that powers and impacts borrow.
- Image-based lighting: each sky panorama is prefiltered with PMREM. Fighters reflect the plaza itself: a cubemap taken in its middle, corrected for where they stand.
- Bounced light: a grid of 17 x 7 x 17 probes over the plaza (first-order spherical harmonics, one set for each sky), path-traced offline (`tools/bake/probes.py`).
- Each fighter has a private sun shadow map, so sockets, chin and collar throw real shadows.
- Slow cloud shade drifts over the island, lighter over the plaza.
- Sky panoramas are stored compressed and expanded back to HDR in the shader, with a sun disc added on top.
- Lights that are off, and faces turned away from the sun, skip their lighting work.

| Sky | Sun height | Sun strength | Exposure | Mood |
|---|---|---|---|---|
| Day | 34° | 9.2 | 0.74 | Clear warm sun, blue fill |
| Sunset | 15° | 9.6 | 0.98 | Long orange light, strongest shafts |
| Storm | 38° | 2.6 | 1.45 | Cold, wet paving, rain, distant lightning |
| Moon | 32° | 2.6 | 1.45 | Blue light, lit windows, heavier haze |

**Shadows**
- Sun shadow map up to 4096 pixels over a 48 m area.
- PCSS-style soft shadows: 10 blocker-search samples, then 18 filter samples on a rotated spiral. Shadows are sharp where feet touch the floor and soften with distance.
- Screen-space contact shadows: a 9-step trace toward the sun fills the last gap under feet and stones.
- Ambient occlusion (N8AO): 0.8 m radius, strength 2.4, half resolution.

## 6. REFLECTIONS AND WATER

- Two planar mirrors, one at sea level and one at floor level. Each uses a mirrored camera with an oblique near plane, so nothing below the surface leaks in.
- Sea: a polar grid 1,700 m in radius, dense near the island. Three summed sine waves move the surface, four layers of moving noise shape the small ripples.
- Fresnel reflection (2% facing, near full at grazing angles), depth-based colour from turquoise to deep blue, sun glitter, light through the wave, foam at the shore and on crests.
- Storm raises the chop and wets the paving.

- The sea: two looping patches (90 m and 17 m) of a JONSWAP wind spectrum, worked out once while loading with an FFT, giving height, slope and foam (`src/ocean.ts`).

## 7. ATMOSPHERE

- Exponential height fog, thicker near the sea, tinted toward the sun.
- Volumetric dust: 22 steps through the air per pixel. Each step reads the shadow map, so dust glows only in real sunlight, with forward scattering toward the sun. A jittered start hides the steps.
- Screen-space light shafts: 18 samples toward the sun.
- Both are drawn at half size, then laid back with a depth-aware upsample, so edges stay clean.
- Drifting motes, seeds and embers in the air.

## 8. CAMERA IMAGE AND COLOUR

- HDR exposure per sky.
- Separate colour balance for three depth planes: the fight, the plaza, the distance. This keeps the fighters readable.
- AgX tone mapping, so bright fire keeps its colour instead of clipping to white.
- Vibrance (dull colours gain more than vivid ones), a filmic S-curve, tint, lifted shadows.
- Bloom only on very bright areas: threshold 1.25, strength 0.16, radius 0.6.
- Vignette 0.15 and film grain of 1/200, just enough to hide banding.
- Temporal anti-aliasing: eight jittered pictures, history clamped in YCoCg, 10% new when still and 35% when moving, reset on cuts. Textures are read 0.4 of a level finer. Then an upscaler written after AMD FSR 1: EASU follows edges, RCAS restores fine detail.

## 9. CHARACTERS: HOW THEY WERE MADE

1. Front and back concept photographs, generated on the owner's own account.
2. Image-to-3D conversion into dense meshes.
3. The source photographs are aligned and baked back onto each mesh, because conversion softens faces and cloth. Result: a 4096 pixel colour map, with 2048 pixel normal and surface maps.
4. Automatic rigging in Blender: body landmarks, skin weights, hands that grip the weapon, weapons as separate parts.
5. A 17-bone skeleton: hips, spine, chest, neck, head, two arms of three bones, two legs of three bones. Another 36 joints form a grid in the garment and are driven by the cloth simulation.
6. Up to about 90,000 triangles for each fighter, about 37,000 for gods standing in the background, and a light copy of about 14,000 for shadows and reflections.

## 10. ANIMATION

- 136 clips at 30 frames per second in one compact binary file. The base is a CC0 motion library retargeted to the rig.
- 35 clips are hand-keyed in Blender for the Gates of Heaven, on control handles for hips, spine, chest, head, hands, weapon aim, elbows and feet, with Bezier curves.
- Professional timing in every blow: anticipation, fast strike, impact, follow-through, settle. The hips lead; chest, arms and head arrive 0.03 to 0.07 s later.

**Runtime layers, in order**
1. Choose the clip and time for the fighter's state.
2. Inertialization: keep only the difference between old and new motion and let it die on a critically damped curve. New moves start instantly without a pop.
3. Procedural layers: breathing, lean, hit recoil, hip and rib counter-rotation, overlapping arms and head, eyes on the opponent.
4. Motion warping: bend the strike toward where the target really is.
5. Joint limits and maximum turning speed per joint, so no limb snaps, flips or bends backwards. Knees only bend forward. The forearm shares the wrist's twist.
6. Foot IK: soles rest on the true ground, including craters, slabs and stairs. The pelvis settles to a height both legs can reach.
7. Hand IK: the free hand finds the shaft and holds it.
8. Active ragdoll: 22 particles and distance links under gravity, pulled toward the animation by muscles. Muscles stiffen when standing, loosen in the air, and let go at death.

**Cloth:** Verlet simulation on capes and skirts. Five constraint passes per step, collision capsules on the body, wind, inertia carried from the fighter, contact with the ground. Skirts keep their tailored shape through a soft pull to rest.

**Flight:** hovering is upright, chest open, one knee raised and toes pointed. Fast flight stretches out flat with the legs trailing.

## 11. EFFECTS

- One GPU particle system with 14,000 slots in a single draw call. Seven kinds: spark, smoke, glow, drop, shard, leaf, flame. Motion is computed in the vertex shader from birth position, speed, drag and gravity.
- Smoke and fire use 8 x 8 frame sheets, rendered in advance by marching light through a 3D density volume from several sides. In the game they are lit by the real sun direction, blend between frames and fade softly at the ground and near the camera.
- A detonation is built from: flash light, fireball, ground-hugging dust ring, rising column, embers, grit, shockwave, crater.
- Fractal lightning: each halving bends the path again, with branches, a white core and a coloured halo. It crawls while it burns.
- Weapon trails follow the real blade edge and break into fine streaks.
- Up to four shockwaves bend the picture outward.
- Sculpted, not flat, power models: rolling wave and waterspout, sea serpent with overlapping scales, grave hands, basalt spikes, forge hammer, owls with feathered wings, crescent moons, a cratered moon, engraved rune circles.

**Powers:** Jupiter: Bolt Javelin, Skyfall. Neptune: Tidal Crest, Maelstrom. Pluto: Grasping Dead, Shade Helm. Mars: Pilum, Shield Charge. Mercury: Wind Blades, Whirlwind. Vulcan: Lava Rocks, Ground Spikes. Diana: Moonlit Blades, Lunar Step. Minerva: Night Owls, Aegis.

## 12. SIGNATURE SEQUENCE: THE GATES OF HEAVEN

A 65.6 second staged ultimate at 60 steps a second. Every shot has a purpose and a readable silhouette.

| Time | What happens |
|---|---|
| 0:00 | Jupiter plants his staff and calls the sky |
| 0:02 | A marble gate assembles stone by stone; at 0:05 its stair follows |
| 0:07 | Bronze doors carved with the gods swing open onto white-gold light |
| 0:10 | Six gods walk down the stair, each with his own walk, each leaving his element on the stone |
| 0:21 | They take their line on the plaza |
| 0:23 | Six strikes, 1.4 s apart, each with its own power |
| 0:30 | The sky splits. The joint blow lands at 0:34 |
| 0:36 | Jupiter walks to his kneeling foe, seizes him by the throat at 0:40 and lifts him at arm's length |
| 0:41 | White-hot cracks run through the floor; it gives way at 0:43 |
| 0:44 | The fall: a 130 m shaft of black rock, molten streams, hands reaching from the walls. Two blows land in mid-air |
| 0:49 | The cavern: they crash onto the altar at 0:51 |
| 0:53 | Jupiter rises, the storm gathers, and he drives it down at 0:59 |
| 1:00 | They burst back up through the floor, land at 1:02, and the gate comes apart |

**Hell set:** a cavern of black rock around a lake of fire, an engraved altar, four stone giants, molten falls, storm light in the gods' colours.
- The lake is cooling crust over bright melt: plates drift, seams glow, and a ring wave runs out from each impact.
- The lake lights the rock from below in the material shader, fading with height, while faint blue light falls from above. That contrast gives depth and stops the scene turning flat orange.
- Hell uses one fixed colour grade, so it looks the same under all four skies.
- The hole in the plaza is real: the floor shader discards pixels inside a jagged outline, and matching slabs fall in.

## 13. DESTRUCTION AND PHYSICS

- Walls, columns and capitals are separate blocks in one batched mesh. Each block knows what it rests on, so knocking one out brings down what it carried.
- Statues topple into pieces, jars shatter, braziers spill, column drums roll when pushed, fighters kick rubble aside.
- Rubble uses convex hulls built once and reused at different sizes. Crumbs under about 17 cm collide with the floor, blocks and fighters but not each other. Resting pieces go to sleep.
- Craters are painted into a 512 x 512 map with a bowl, a rim, exposed earth and scorch or wetness. The same map drives foot height, so legs follow the damage.
- Attacks connect only when the attacker faces the target. Fighters never overlap each other or solid objects.

## 14. VEGETATION AND DISTANCE

- Up to 16,000 instanced ivy leaves climb the walls along simulated runners, and die back with the wall they grew on.
- About 5,900 grass clumps at the highest setting. They sway in the wind and bend away from the fighters' feet.
- Cypress and olive trees near the plaza; up to 945 instanced trees on the far hills.
- The coast comes from hydraulically eroded height maps. Far terrain is 1,400 m wide.

## 15. CAMERA

- Position, target, distance and zoom are critically damped springs: quick, with no overshoot.
- No random shake, ever. A blow lowers and tightens the camera once and lets it settle.
- Cinematic cameras ease in and out and blend between simulation steps. Hard cuts are deliberate and never blended across.
- The camera keeps clear of walls and the ground smoothly, never by jumping.

## 16. PERFORMANCE

**Methods that keep the picture identical**
- Kept shadow map for still objects.
- Light copies of bodies in shadow and mirror passes, and when a figure is tiny on screen.
- Instancing and batching to reduce draw calls. Culling for each pass separately.
- One matrix update per picture instead of one per pass.
- Noise read from a small texture instead of computed.
- Smoke pixels leave the shader before the costly texture reads when they would be invisible.
- Cloth solved on plain number arrays, skipping body capsules out of reach. Background gods use one cloth step per picture.
- Everything is warmed up behind the loading screen: powers and ultimates are played once unseen, so no shader, texture or physics hull is created mid-fight.
- While loading, the game times the player's machine at two sizes and picks an internal resolution between 50% and 100%. The upscaler does the rest.

**Quality settings**

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Shadow map | 1024 | 1536 | 2048 | 4096 |
| Ambient occlusion | no | no | yes | yes |
| Bloom | no | yes | yes | yes |
| Sea mirror scale | off | 0.30 | 0.50 | 0.75 |
| Floor mirror scale | off | 0.35 | 0.50 | 0.80 |
| Contact shadows, dust | no | no | yes | yes |
| Grass amount | 0.25 | 0.6 | 1 | 1.4 |
| Anti-aliasing | no | no | temporal | temporal |

**Measured** on a MacBook Pro (M3 Pro), charger in, low battery. Full figures: `docs/BASELINE_1.4.md`.

| Scene | High | Ultra |
|---|---|---|
| Fight | not measured again | 14.2 ms |
| Face close-up | not measured again | about 11.7 ms at 100% |
| Six gods on screen | not measured again | 16.7 ms |
| A second after the largest blast | not measured again | 14.9 ms for the picture, about 17 to 18 ms with the game logic |
| Hell altar | not measured again | about 10.6 ms at 100% |

In real play on the same machine (window 802 x 820, paced by the screen): fights, the gate and hell hold 60 pictures a second. With six gods, the temple and the great blast on screen it is about 40 to 45, as in 1.4 (measured 38 to 50). There the processor is the limit (about 17 ms a picture for some 400 draw calls), not the graphics chip.

60 fps needs 16.7 ms. Drawn at 1285 x 731 and rebuilt to 3024 x 1720. Version 1.4 took 14.3 and 16.6 ms for the first and third at 1512 x 860. The temporal step makes the smaller picture look cleaner than the larger one did; the new passes cost about 2 ms at equal size.

## 17. PROBLEMS ALREADY SOLVED: DO NOT BRING THEM BACK

- **Doors and spinning pieces flashed.** Reading a rotation back from a quaternion past 90° gives different Euler angles, and writing one of them mirrored the object. Store and restore the original Euler angles when blending between steps.
- **Z-fighting on the stairs.** Never place two surfaces in exactly the same plane.
- **Camera rattle.** Random shake and an undamped wall-avoidance jump. Use damped springs only.
- **Hitches at the start of a move.** Shaders compiled mid-fight. Warm everything up while loading.
- **Triangles wasted on the unseen.** Reaching hands had 87,000 triangles each, and shadows drew full bodies.
- **Feet through stairs and floating legs on broken ground.** Place each sole explicitly on the tread and set the pelvis from both legs.
- **Bodies pressed together in the grab.** Hold the foe at full arm's length.
- **Hell looked flat.** One orange light everywhere. Use dark rock, light from below and a cool light from above.

## 18. NOT USED: DO NOT CLAIM THESE

Hardware ray tracing, path tracing, active screen-space reflections, DLSS, Nanite, Lumen, KTX2 textures, strand or card hair, separate eye and teeth meshes, finger bones, facial blend shapes, motion capture. Motion blur and depth of field are used in staged scenes only, never while the player has control.

## 19. ACCEPTANCE TESTS

- Film the sequence as still frames under every sky, with a tall and a short opponent, and look at every one.
- Camera: the jerk between frames stays at about 0.1 to 0.2° in normal fighting with uneven frame times.
- Flicker map: no pixel flips back and forth between consecutive frames on solid objects.
- Planted feet slide less than 1 cm and never sink into the ground.
- No shader is created after loading ends.
- Leaving in the middle of any move restores lights, sky, floor and camera.
- Fighters never fall through, leave the arena or overlap. Win rates between gods stay near even (45 to 56%).
- No console errors.

## 20. ASSET RULES

Use only original work, assets the owner has rights to, or CC0 sources, and keep a list of credits. Do not copy characters, logos or art from other games. Check the terms of any AI image or 3D service before selling the result.
