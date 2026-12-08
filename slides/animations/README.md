# Plot animations (block 3: how each plot is built)

- `anim_settings.xlsx`: every choice (colours, fonts, sizes, timing, captions, columns, axis ranges). Edit the blue cells, then re-render.
- `anim_common.py`: reads the settings and the data; shared by all scripts.
- `<plot>_build.py`: one manim script per plot. `<plot>_build.mp4`: the rendered video (1920×1080, 30 fps).
- `penguins.csv`, `penguins_raw.csv`: Palmer Penguins (CC0).

Render one plot:  `manim -qh --fps 30 scatter_build.py ScatterBuild`  (needs `pip install manim`)
`make_settings.py` only creates a fresh settings file; don't run it once you've edited the Excel file, it would overwrite your changes.
