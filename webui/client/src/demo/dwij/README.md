# Dwij's listen-page graphs and sound

`graph_01.png` … `graph_12.png` and `sound_01.mp3` … `sound_12.mp3` are unmodified copies of the `listen/` folder of
Dwij's MycoKit website, <https://github.com/Dwij612/fungikit-website>, commit `20762f9` (9 Dec 2026). Each page there
shows one graph from the lab's "Choose your favourite data" display and plays it as sound. The demo's Seed page shows
them as **Shapes with names** (`../named.tsx`), credited to Dwij on screen. They are bundled only into the NeurIPS
build (`npm run build:neurips`): nothing outside `src/demo/` imports them.

The names (sharkfin, crested wave, furry caterpillar, rolling hill, halfdome, stegosaurus) are the lab catalogue's
shape vocabulary. Graphs 1–10 are cut from M2_aug, the recording the demo calls Oyster: electrode CH1, except graph 10,
which is CH4. Where each one sits is in `scripts/neurips_demo/precompute_named.py`. Graphs 11 and 12 Dwij traced from
the lab's E02 plots, because the raw file was not available to him.

How the clips sound, measured, and why the demo's own Listen now plays the same way: `docs/neurips_demo/DECISIONS.md`,
"2026-12-10".
