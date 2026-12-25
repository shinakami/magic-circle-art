06  聖誕樹 / Christmas Tree
=========================

以 Original Reference 的軌道星圖為構圖參考。深藍黑底搭配灰松綠、霧莓紅和香檳金線條，透明的圓盤由直線串成聖誕樹。
六層共 21 座主體法陣。底層為雙環，再逐層加入刻度、五芒星、七芒星、五尖內擺線和衛星環。
樹頂有 96 根刻度和五個標記點。周圍的 9 座衛星環與畫外大圓構成背景網絡。
沿弧排列的公式保持靜止，各層法陣在原位擺動。

執行
----
Windows 建議使用 64 位元 Python 3.12，顯示卡驅動需支援 OpenGL 3.3。
雙擊 Run.cmd 即可。launch.py 檢查 requirements.txt，版本不合時會在本目錄建立
.venv 並安裝依賴，第一次安裝需要網路。可整個資料夾搬移，不依賴其他作品。

在本資料夾的 PowerShell 中可選擇以下指令。
  .\Run.cmd                         生成靜態圖和動畫
  .\Run.cmd --static                只生成靜態圖
  .\Run.cmd --animation             從既有 SVG 重做動畫
  .\Run.cmd --width 1280 --gif-width 640    較快的動畫預覽，靜態圖維持 4K

GitHub 樣版位於 samples/，新成品寫入 outputs/。首次執行請先產生靜態圖再單獨製作動畫。

outputs 內的成品
----------------
Christmas_Tree.png       3840 × 2160
Christmas_Tree.svg       每個法陣獨立分組，幾何和公式為向量，內嵌 GLSL 點陣背景
Christmas_Tree_Loop.mp4  12 秒，3840 × 2160，25 fps，無聲
Christmas_Tree_Loop.gif  12 秒，1280 × 720，12.5 fps，無限循環
另有預覽、GIF 色盤和 animation_validation.json。重新執行會更新同名輸出。

構圖、顏色與動態
----------------
create_christmas_tree.py
  在 animate.py 的 CENTERS 修改圓心 x、y 和半徑，座標以 1600 × 900 為基準。
  TIERS 由上到下分成六層，每層由左到右排列。
  seal() 的層序 i 自頂端 0 到底端 5。rank = 6 - i，底層無刻度，其餘各層刻度為 16 × rank。
  n 為星形頂點數，step 為跳點步長。五尖內擺線由反向四倍頻和基本頻率的三角函數疊加。
  WEIGHT 控制描邊。structure() 的 outline 控制樹的分枝，orbit() 的 a、b、angle 控制橢圓。
  chart() 的 nodes 控制周邊衛星。code() 的半徑、起始弧度和字級決定公式的位置。
  修改公式後請同步更新 code() 的文字，修改構圖後請執行完整流程。
assets/palette.json
  pine 灰松綠樹形、ruby 霧莓紅星紋與軌道、gold 香檳金刻度與五芒星。
  light 暖白文字與內擺線、mint 淺綠衛星環、ink 為備用色。動畫光色可在 animation_sparks.glsl 修改。
  不依賴外部素材。固定亂數種子 1225 使星空可重現。
background.glsl
  noise 疊加六個尺度。tree 和 halo 控制冷色散光，sky 決定底色。
animate.py 與 loop_renderer.py
  Python 依 SVG 的 data-layer 拆出 21 座法陣，按時間送出旋轉角度與縮放量。
  ROTATION 是擺動的弧度振幅，FLOW 控制背景流動。DURATION 與 FPS 的乘積須為整數。
animation_background.glsl  以週期函數移動夜空。
animation_layer.glsl       繞各自中心旋轉與縮放，掃光由 shine 控制。
animation_sparks.glsl      以 centers 和 radii 計算星點軌跡、光暈與環形脈衝。

依賴
----
ModernGL 編譯 GLSL 並繪製畫面。NumPy 整理頂點和座標陣列。resvg_py 將 SVG 轉成像素。
Pillow 處理背景、預覽及 GIF 驗證。imageio-ffmpeg 提供 MP4 和 GIF 編碼器。
其餘使用 Python 標準函式庫。build.py 串接靜態與動畫兩個步驟。
