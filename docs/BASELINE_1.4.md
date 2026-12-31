# Phase 0 baseline of version 1.4

Nothing visible was changed. Everything here can be repeated.

## How to repeat it
- `npm run build`, serve `dist/`, open `?capture`: all 27 stills (2560 x 1440) and `report.json` arrive as one zip. Options: `&only=A,G`, `&sky=day,storm`, `&god=mars`, `&w=`, `&h=`, `&seed=`, `&time`.
- `node tools/capture.mjs OUT A,B day 1280 720` does the same without a window. `tools/facts.mjs`: detail, texture slots, memory. `tools/same.mjs OLD NEW`: compares two builds. `tools/onoff.mjs`: checks the switches restore the picture.
- Files: `src/early.ts` (seed, memory count; idle unless `?capture`), `src/capture.ts` (scenes, timing), `src/cinematicKit.ts` (as supplied, only its timer is used), two lines in `src/main.ts`.

## Frame time, MacBook Pro M3 Pro, Chrome, charger in, battery 22-25%
Ultra, 3024 x 1720 canvas, scene drawn at 1512 x 860 (the 50% floor, which is what the game picks on this machine). "Running" is what a player gets: processor and graphics chip work side by side.

| Scene | Running, ms | Game logic, median / p95 |
|---|---|---|
| A face | 9.9 | 1.9 / 2.6 |
| B fight | 14.6 | 2.2 / 3.4 |
| C hand | 11.9 | 2.0 / 3.4 |
| D chest | 12.5 | 1.9 / 3.1 |
| E shaded wall | 11.0 | 1.4 / 2.5 |
| F grazing floor | 14.6 | 1.7 / 3.0 |
| G six gods | 17.7 and 19.5 (window covered for part of the second) | 6.6 / 10.5 |
| H hell altar | 10.2 (window covered for part) | 2.3 / 3.5 |
| I after the blast | 17.7 and 34.3 in two runs | 12.4 / 18.5 |

High for comparison: B 12.4, G 15.3.

**Correction:** the timings published with 1.4 (fights 11 ms, gods 14-16, blasts 17-22) were labelled Ultra. The test page had asked for quality 2, which is High.

## What each pass costs (one thing off at a time, median of 3, ms)
| | B fight | G six gods | I blast |
|---|---|---|---|
| Moving things in the shadow map | 1.6 | 1.8 | 1.8 |
| Floor mirror | 1.7 | 1.7 | 1.3 |
| Sea mirror | 0.6 | ~0 | 0.4 |
| Ambient occlusion, all | 0.8 | 2.0 | 1.8 |
| of which its see-through pass | ~0 | 1.3 | 1.3 |
| Contact shadows | 0.7 | 0.7 | 1.1 |
| Dust and shafts | 0.4 | 0.2 | 0.8 |
| Bloom | 0.5 | 0.2 | 0.5 |
| SMAA | 0.5 | 0.5 | 0.4 |
| Upscale and sharpen (drawn twice, difference) | 1.3 | 1.5 | not run |
| Particles | 0.1 | 2.0 | 2.1 |
| Two fighters | 2.0 | 1.4 | 0.3 |
| Six onlookers | - | 2.2 | 0.8 |
| Half the pixels | 3.7 | 4.0 | 2.3 |

Differences below about 0.3 ms are noise. Mirrors take turns, so each is averaged over two pictures.

**The kit's GpuTimer cannot split passes on Apple chips.** The extension exists, but passes overlap: they summed to 132-353 ms in frames of 20-27 ms. The on/off method replaces it.

## Work and memory
| Scene | Draw calls | Triangles, millions |
|---|---|---|
| A | 145 | 1.89 |
| B | 195 | 2.34 |
| C | 166 | 1.96 |
| D | 164 | 2.03 |
| E | 180 | 1.98 |
| F | 197 | 2.42 |
| G | 460 | 2.62 |
| H | 118 | 0.77 |
| I | 508 | 3.88 |

- Textures on this Mac: about 0.9 GB with two gods, 1.9 GB with eight. At 2560 x 1440: 2.08 GB.
- Each god: 139 MB (Mars and Minerva 155). Arena 422 MB, of which floor 171 and gate about 77. Render targets 324 MB.
- **Leak:** every new match keeps about 6 MB of textures and 3 MB of render buffers. The old sky reflection is not fully released in `setSky`.

## Picture detail (pixels per metre)
| Surface | Colour | Normal |
|---|---|---|
| Jupiter head, hair, crown (7.9% of the map) | 1746 | 873 |
| Jupiter chest | 1743 | 871 |
| Mars head / chest | 1648 / 1636 | 824 / 818 |
| Hands | 614 | 614 |
| Plaza floor, main map | 100 | 100 |
| Plaza floor, stone detail layer | 1382 | - |
| Columns and blocks (triplanar) | 532 | 532 |

## Texture slots (limit on this Mac: 16)
| Surface | Used |
|---|---|
| Plaza floor | 12 |
| Terrain | 9-10 |
| Blocks and columns | 9 |
| Character body | 9, of which roughness and metal are one image in two slots |
| Shields | 8 |
| Hands, thighs | 6 |

Probes (1), private shadow (1) and an occlusion map (1) take the body to 12 and the floor to 13. They fit.

## The kit against this game: to fix when used
1. `patchMaterial` handles instanced meshes but not `BatchedMesh`. All blocks and columns are batched, so probes would be read at the wrong place.
2. Its skin alpha subtracts fog through `USE_FOG`. The game has its own height fog, so highlights in alpha would be too strong at a distance.
3. `VelocityPass` leaves batched rubble, cape and skirt motion, hair ripple, grass and ivy to us, as the brief says.
4. All the shader text it searches for exists unchanged in this build.

## Repeatability
Same scene, same seed: identical in every byte, in any order. Normal game against the 1.4 commit: storm fight identical in every byte; day fight differs by 3% of bytes, and 1.4 differs from itself by 2% there.
