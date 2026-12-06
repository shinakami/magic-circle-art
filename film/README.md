# Galaxy World — film source

五章作品介紹影片，左側展示逐筆構築與完整動態，右上 Python、右下 GLSL。程式碼直接讀取各專案原文；來源行號與 SHA-256 存入 `source_mapping.json`。

## Render on Windows

1. Install Python 3.12 and an OpenGL 3.3-capable graphics driver.
2. Put your local `Galaxy World.wav` in `film/assets/`, or set the `GALAXY_WORLD_AUDIO` environment variable to its absolute path. The standalone WAV is not included.
3. Double-click `Run.cmd`. Dependencies are installed into `film/.venv`.
4. Results appear in `outputs/galaxy_world_film/editorial/` at the repository root. The existing published example is not overwritten.

`Run.cmd --preview` renders preview stills. `Run.cmd --scene 0` renders only the first chapter (indices 0–4); omit flags to render and combine all five chapters with the complete music track.

最新版 SVG 優先讀取各專案 `outputs`；尚未執行專案時使用已收錄的 `samples` SVG。修改設計後應先執行對應專案的 Run.cmd。

## Files

- `create_galaxy_world_editorial.py`: final layout, timeline, project-source excerpts, GPU animation, encoding and audio muxing.
- `create_galaxy_world_construction.py`: SVG geometry construction and progressive drawing.
- `create_galaxy_world_film.py`: shared project definitions, fonts, audio energy and math helpers; retains the earlier presentation renderer for reference.
- `update_film_actual_source.py`: project-specific source selections; retains the earlier presentation overlay code for reference. Use the editorial entry point for the current film.
- `film_config.py`: local music path configuration.

Python assembles vector geometry and schedules the film; the projects’ actual `animation_*.glsl` files render cloud movement, local rotation and orbital particles. All visuals are non-generative.

[Watch/download the current film](../media/Galaxy_World_Magic_Circle_Art.mp4)
