# ARCANE / SCIENCE — 魔術力学研究所

A local Pygame + ModernGL instrument built from the original SVG geometry and GLSL of [magic-circle-art](https://github.com/shinakami/magic-circle-art). English / Japanese interface. Real-time rendering, not video playback.

![Native zoom interface](screenshots/native-zoom-preview.png)

[3× zoom comparison](screenshots/zoom-comparison.png) · [Before](screenshots/zoom-before.png) · [After](screenshots/zoom-after.png)

## Launch / 起動

Open this `pygame-console/` folder and double-click **Run.cmd**. Requires Windows, Python 3.12 and OpenGL 3.3. Dependencies and source assets need the internet on first setup; subsequent launches work offline. Close older instances before restarting after code updates. The current window title includes **ARCANE 0.5 / Native Zoom - EN / JP**.

```powershell
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe app.py --interval 20
```

## Controls / 操作

| Control | Action / 動作 |
| --- | --- |
| Q–P letter row | Torsion / 回転 |
| A–L letter row | Dilation / 展開 |
| Z–M letter row | Flux / 背景の流れ |
| Number keys 0–9 | Animation speed / 速度 |
| Space | Energy surge / エネルギー解放 |
| Other ordinary keys | Radiance + impulse / 発光・衝撃波 |
| Hold a key | Repeat impulses / 長押しで連続入力 |
| Mouse wheel over artwork | Zoom at pointer, 0.35×–6× / ポインターを中心に拡大・縮小 |
| Hold left mouse button and drag artwork | Pan freely / ドラッグで移動 |
| Right-click artwork or RESET / リセット | Restore original camera / 視点を初期化 |
| F4 (also F11) | Fullscreen toggle, preserving previous window size / 全画面切替 |
| Drag window edges | Resize / ウィンドウサイズ変更 |
| F8 | Hold current specimen or resume random rotation / 自動切替の停止・再開 |
| F5 | Recompile current animation GLSL / シェーダー再コンパイル |
| F6 | Rebuild original Python geometry / 形状の再生成 |
| EXIT / 終了, Esc, Alt+F4 | Close app and stop background build / 終了 |

Click the window to focus it before using the keyboard. The header shows **KEYBOARD / ACTIVE**. The game window bypasses Windows IME composition so letters operate the instrument directly; this does not change other applications' input settings. Physical keys and Unicode-only input are supported with duplicate suppression.

Ordinary keys change the current artwork and never select another specimen. Automatic selection occurs every 32 seconds with a 1.8-second crossfade. Camera zoom/pan affects only the animation and its attached effects, leaving the code panels and controls fixed. Camera position persists when specimens change. The GPU now renders the camera view at the actual displayed artwork size. SVG geometry and labels receive asynchronous high-resolution region patches after the camera settles. The image is not a magnified 960×540 final frame.

キー操作は現在の魔法陣に作用します。作品は通常32秒ごとにランダムで切り替わります。マウス操作ではアニメーションだけを移動・拡大し、コード表示やボタンは固定されます。

## Code and live updates / コードと更新

The Python pane is a typed event trace of the actual parameters, not an editable IDE. The GLSL pane displays the current original shader; source comments are omitted in this EN/JP view. Keyboard events apply immediately, without waiting for the typing animation.

Local sources live in `upstream/projects/<specimen>/`:

- Edit `animation_background.glsl`, `animation_layer.glsl`, or `animation_sparks.glsl`: recompile automatically. A failed compile retains the last valid GPU program; details go to `shader-error.log`.
- Edit original `create_*.py` / `design_*.py`, or press F6: run the original `build.py --static`, then reload its geometry. Errors go to `build.log`.
- Edit literal `CENTERS`, `ROTATION`, or `FLOW` in `animate.py`: reload these settings. Keep `CENTERS` synchronized when moving original geometry.
- Generated SVG in `outputs/` takes precedence over `samples/`. Existing watched SVG edits trigger reload.
- Static `background.glsl` follows the original Python background selection; some specimens retain bundled raster backgrounds. Use `animation_*.glsl` for real-time effects.
- Changes to this application's `.py` files require restart. Changes to the original offline `loop_renderer.py` are not automatically ported to the real-time engine.

For newer GitHub sources, close the app, back up local upstream edits and run **UpdateSource.cmd**. It overwrites matching local source files. The pinned source version is recorded in `upstream/SOURCE.json`. Press F6 after updating if you previously generated static outputs. No remote repository changes are made.

## Files / ファイル

- `app.py`: input routing, live state, source reload and application lifecycle.
- `console_design.py`: English/Japanese observatory interface and impulse visualization.
- `camera.py`: pointer-anchored camera state.
- `detail.py`: asynchronous source-coordinate SVG patches, capped at 96 MiB per detail set.
- `engine.py`: original shaders, geometry and GPU resources.
- `svg_layers.py`: layer partitioning adapted from the original renderer.
- `sync_source.py`: source snapshot download.

## Validation / 検証

```powershell
.\.venv\Scripts\python.exe verify.py
.\.venv\Scripts\python.exe verify_input.py
.\.venv\Scripts\python.exe verify_zoom.py
```

`verification.json` covers original rendering and rebuild checks. `input-camera-verification.json` covers physical/Unicode input, duplicate suppression, repeat/focus handling, F4 state, zoom anchors, drag coordinates and reset. A / Space / wheel / drag were also verified through the actual Windows app. `preview.png` is the current interface preview.

The `.venv` environment is machine-specific. Recreate it after moving the app to another computer.

## Native zoom / 高精細ズーム (v0.5)

- GLSL evaluates the visible camera coordinates directly at the displayed artwork resolution.
- Original SVG shapes and labels are re-rasterized for the visible source regions, including per-layer rotation and breathing transforms.
- After about 0.3 seconds without camera movement, the app requests additional detail in an isolated worker process. **REFINING SVG** means it is preparing; **DETAIL READY** means the current patches are available. In the five-scene 1440×810 test, individual requests took about 2–29 seconds depending on artwork and zoom. The worker is stopped when the app exits.
- While dragging or awaiting a patch, existing textures keep the animation responsive. Areas newly exposed by motion temporarily fall back to the baseline until refreshed.
- Detail patches are bounded to 2560 pixels per side and 96 MiB total per scene. These limits may reduce detail at unusually large window sizes or dense views. Five full-resolution copies of the entire artwork are never kept.
- Raster backgrounds retain the information in the original PNG. Re-rendering SVG cannot invent detail in those backgrounds.
- Window resizing and F4 fullscreen update the rendering resolution; the UI is composited separately so it does not downscale the final animation.

拡大後は元のSVGから可視領域を再描画します。操作中は既存の画像で応答を維持し、準備ができると高精細な線と文字に更新します。元のPNG背景には素材自体の解像度制限があります。

`zoom-comparison.png` shows the same camera and animation phase before/after at 3×. Full-size frames are `zoom-before.png` and `zoom-after.png`; `zoom-verification.json` records five-scene 1×/3×/6× validation and memory use.

## Repository layout / リポジトリ構成

This folder is an independent application. It does not modify the five original artwork projects under `../projects/`.

The local `upstream/` directory is generated by `sync_source.py` on first launch and is intentionally excluded from Git, along with the virtual environment, SVG caches, build logs and machine-specific validation reports. Only artwork sources under the repository's `projects/` directory are downloaded; the console does not download itself. The screenshots above are included for browsing without running the application.
