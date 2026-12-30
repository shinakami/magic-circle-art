# Magic Circle Art

Seven reproducible mathematical art projects built with Python, SVG, and GLSL. Includes Chinese source comments, editing guides, PNG/SVG artwork, and MP4/GIF loops.

七個非生成式數學魔法陣藝術專案，包含中文程式註解、參數修改說明，以及每個作品的 PNG／SVG 成圖樣版。

## Quick start / 執行方式

1. Download or clone this repository on Windows with Python 3.12 installed.
2. Open one folder under `projects/` and double-click `Run.cmd`.
3. The launcher checks pinned dependencies and installs them into a local `.venv` if needed. Initial setup may require network access.
4. The default build creates PNG, SVG, a 12-second 3840×2160 / 25fps MP4, and a 1280×720 / 12.5fps looping GIF. Use `Run.cmd --static` for stills or `Run.cmd --animation` to animate an existing SVG.
5. New renders are written to that project's `outputs/` folder. Committed examples are kept separately in `samples/`.

也可以在各專案資料夾執行 `py -3 launch.py`。完整素材用途、構圖、線條、顏色參數及 GLSL 切換方式，請閱讀各專案 `README.txt`。

## Rendering architecture / 繪圖分工

Python computes geometry, straight connections, particles, labels, and SVG composition. `resvg_py` renders the SVG to PNG. Six projects use ModernGL to run GLSL background shaders. Original Reference uses Python/SVG for its static artwork. All seven projects use GLSL for animation.

Christmas Tree renders its background directly from GLSL on each static build. Euler Identity reuses its Golden Nebula background and renders it again when the PNG is missing or the shader or Python renderer has changed. Sidereal Atlas, Tree of Life, Orbital Station, and Planetary Grimoire default to bundled Adobe-adjusted backgrounds. Changing GLSL alone does not automatically replace those backgrounds. The per-project guides explain how to render and use a new shader background. Planetary Grimoire regenerates its static shader background only with `--background`; its animation shaders run normally in the default build.

GLSL rendering requires an OpenGL 3.3-capable driver. SVG geometry and labels are editable; bundled raster backgrounds are embedded images, not vector paths. Planetary positions and VIS/NIR values are artistic models rather than measured spectra or astronomical scale diagrams.

## Gallery / 作品樣版

### Original Reference / 原始參考圖

![Original Reference](projects/original-reference/samples/preview.jpg)

[Project](projects/original-reference) · [PNG](projects/original-reference/samples/Arcadia_orbital_dense.png) · [SVG](projects/original-reference/samples/Arcadia_orbital_dense.svg) · [Editing guide](projects/original-reference/README.txt)

### Sidereal Atlas / 星辰銀河

![Sidereal Atlas](projects/sidereal-atlas/samples/preview.jpg)

[Project](projects/sidereal-atlas) · [PNG](projects/sidereal-atlas/samples/Sidereal_Atlas.png) · [SVG](projects/sidereal-atlas/samples/Sidereal_Atlas.svg) · [Editing guide](projects/sidereal-atlas/README.txt)

### Tree of Life / 生命樹

![Tree of Life](projects/tree-of-life/samples/preview.jpg)

[Project](projects/tree-of-life) · [PNG](projects/tree-of-life/samples/Tree_of_Life.png) · [SVG](projects/tree-of-life/samples/Tree_of_Life.svg) · [Editing guide](projects/tree-of-life/README.txt)

### Orbital Station / 衛星太空站

![Orbital Station](projects/orbital-station/samples/preview.jpg)

[Project](projects/orbital-station) · [PNG](projects/orbital-station/samples/Orbital_Station.png) · [SVG](projects/orbital-station/samples/Orbital_Station.svg) · [Editing guide](projects/orbital-station/README.txt)

### Planetary Grimoire / 八大行星

![Planetary Grimoire](projects/planetary-grimoire/samples/preview.jpg)

[Project](projects/planetary-grimoire) · [PNG](projects/planetary-grimoire/samples/Planetary_Grimoire.png) · [SVG](projects/planetary-grimoire/samples/Planetary_Grimoire.svg) · [Editing guide](projects/planetary-grimoire/README.txt)

### Christmas Tree / 聖誕樹

![Christmas Tree](projects/christmas-tree/samples/preview.jpg)

[Project](projects/christmas-tree) · [PNG](projects/christmas-tree/samples/Christmas_Tree.png) · [SVG](projects/christmas-tree/samples/Christmas_Tree.svg) · [Editing guide](projects/christmas-tree/README.txt)

### Euler Identity / 歐拉恆等式

![Euler Identity](projects/euler-identity/samples/preview.jpg)

[Project](projects/euler-identity) · [PNG](projects/euler-identity/samples/Euler_Identity.png) · [SVG](projects/euler-identity/samples/Euler_Identity.svg) · [Editing guide](projects/euler-identity/README.txt)

## Animation samples / 動態樣版

Each loop uses original SVG layers with periodic rotation, breathing light, orbital particles and GLSL background movement. No generated imagery is used.

- **original-reference**: [4K MP4](projects/original-reference/samples/Arcadia_orbital_dense_Loop.mp4) · [GIF](projects/original-reference/samples/Arcadia_orbital_dense_Loop.gif)
- **sidereal-atlas**: [4K MP4](projects/sidereal-atlas/samples/Sidereal_Atlas_Loop.mp4) · [GIF](projects/sidereal-atlas/samples/Sidereal_Atlas_Loop.gif)
- **tree-of-life**: [4K MP4](projects/tree-of-life/samples/Tree_of_Life_Loop.mp4) · [GIF](projects/tree-of-life/samples/Tree_of_Life_Loop.gif)
- **orbital-station**: [4K MP4](projects/orbital-station/samples/Orbital_Station_Loop.mp4) · [GIF](projects/orbital-station/samples/Orbital_Station_Loop.gif)
- **planetary-grimoire**: [4K MP4](projects/planetary-grimoire/samples/Planetary_Grimoire_Loop.mp4) · [GIF](projects/planetary-grimoire/samples/Planetary_Grimoire_Loop.gif)
- **christmas-tree**: [4K MP4](projects/christmas-tree/samples/Christmas_Tree_Loop.mp4) · [GIF](projects/christmas-tree/samples/Christmas_Tree_Loop.gif)
- **euler-identity**: [4K MP4](projects/euler-identity/samples/Euler_Identity_Loop.mp4) · [GIF](projects/euler-identity/samples/Euler_Identity_Loop.gif)
