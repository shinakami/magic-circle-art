05_八大行星_Planetary_Grimoire
============================================================

【執行方式】
1. Windows 安裝 Python 3；本機以 Python 3.12 驗證。雙擊本資料夾的 Run.cmd。
2. Run.cmd 自動切到自身資料夾，優先用 py -3，找不到 py 時改用 python。
3. launch.py 檢查 requirements.txt 的固定版本。符合時直接執行；否則建立本專案 .venv 並用 pip 安裝依賴（首次需要網路）。
4. 成功後 PNG、SVG、MP4、GIF 與預覽位於自動建立的 outputs。再次執行會覆寫同名輸出，保留喜歡的版本請先另存。
命令列替代方式：在此資料夾開啟終端機，執行 py -3 launch.py。
需要手動管理環境時：
  py -3 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install -r requirements.txt
  .\.venv\Scripts\python.exe build.py
請使用 build.py 或 launch.py 建立輸出資料夾，不要將單一主程式搬離專案。

【檔案分工與編輯慣例】
Run.cmd：雙擊入口；launch.py：依賴安裝；build.py：建立 outputs 並執行繪圖程式。
assets：必要素材；requirements.txt：依賴固定版本；主繪圖 Python：幾何、連線、SVG 與 PNG 輸出。
輸出解析度若要變更，請同步修改 W,H（有此變數者）、SVG width/height，以及預覽 resize 等相關尺寸；只改 W,H 不一定會改變最後 PNG 尺寸。
以下列出可在編輯器 Ctrl+F 搜尋的實際變數或片段；不是另有設定檔。
SVG 中的座標、線寬和字級以 viewBox 為單位，不等於輸出 PNG 像素。
角度通常為弧度；0 指向右方，畫面 y 向下。修改一項後重跑比較，再調下一項。
圖上的程式碼註記多為字串，不會隨參數全部自動更新；變更參數後也要同步調整對應文字。
SVG 的線條與文字可編輯；有背景的版本將背景 PNG 內嵌於 SVG，背景本身不是向量。

【設計、素材與輸出】
Planetary Grimoire / 八大行星與太陽。主程式 create_orbital_planetary.py；背景著色器 background.glsl。
assets/complement_nebula_adobe.png：依行星區域設計互補色後保存的非生成式 Adobe 調色星雲。
輸出 Planetary_Grimoire.png / .svg（3840×2160）、orbital_preview.png、參數 JSON 與 label_layout.json；viewBox 為 1600×900。
目前以參考圖構圖為優先，位置與大小不是天文比例；VIS/NIR 是藝術用定性數值，並非實測光譜。衛星為選取的主要衛星，位置也是藝術配置。

【構圖：修改 Python】
• layout 的九組 (x,y,r)：按 Sun、Mercury、Venus、Earth、Mars、Jupiter、Saturn、Uranus、Neptune 順序控制中心與大小。
  使用參考圖 1536×864 座標，程式乘 25/24 轉成 1600×900。
• raw 內原始 x 與 r=70*(d/12756)**.28 會被 layout 覆寫；修改這兩者不會改變目前的最後位置／大小。
• outer_radius 最後使用 radius*(1.06 if name!='Sun' else 1.23)；原本 NIR 外圈公式亦被覆寫。要恢復 NIR 控制應修改這個最後賦值，例如 radius+22+75*(nir_centroid_um-.85)/1.35。
• nodes、ref_edges：參考圖直線連網座標及零起算索引。移動 layout 不會自動移動 nodes。
• spectral_seal()：按 body 分支建立各行星不同法陣；Sun 的 pts 是固定參考座標，移動太陽時也需同步調整。
• moon_angles：各衛星角度；orbit=outer+22+(j%2)*18：軌道距離；mr=3+6*(d/5262.4)**.38：衛星法陣大小。
  raw 中衛星列表與 moon_angles 長度須一致，zip 會略過多出的項目。
• flush_labels()：文字防重疊；width 的 *.64+10、height 的 +9、間隔 +5、搜尋半徑 range(16,241,16) 可調整留白與搜尋範圍。

【線條、幾何與顏色：修改 Python】
• ink='#dfebf3'：公共線色；path()/circ() 的 w*=1.22、op*=1.35：描邊與透明度倍率。
• raw 每筆 vis 為 [450,550,650 nm] 三個相對強度；以反序近似 RGB，並用 .40+.60*rgb 提亮線色。
• star_geometry 的 phase_rad：旋轉；inner_ratio=.23+.36*(1-contrast)：內部比例。spectral_seal 目前主要讀 phase_rad、inner_ratio；layers、family 等欄位不會自動切換此版本造型。
• complement_rgb 的 (hue+.5)%1：色相轉 180 度；.82、.30+sat*.7 控制飽和度，.78 控制亮度。低彩度使用 [.50,.54,.58] 中性灰。
• rng=random.Random(83)、range(2400)：隨機星點樣式與候選數。
注意：修改 vis 或 layout 會改法陣，但保存的背景不會跟著重算，必須依下節重新輸出背景。

【GLSL 背景：重新輸出與套用】
預設 Run.cmd 僅組合幾何與 assets 背景，不執行背景 GPU 渲染。
完成一次 Run.cmd 安裝依賴後，在專案終端機執行：
  py -3 create_orbital_planetary.py --background
若依賴安裝在專案 .venv，改用：
  .\.venv\Scripts\python.exe create_orbital_planetary.py --background
這一步只產生 outputs/complement_nebula_original.png 並結束，不產生最後成圖。
要採用新背景，將 Python 的 bg=ROOT/'assets/complement_nebula_adobe.png'
改為 bg=OUT/'complement_nebula_original.png'，再雙擊 Run.cmd。
日後更動 GLSL 或 layout/vis/complement 參數時，先重跑 --background，再 Run.cmd。
改回原 bg 行即可恢復保存的 Adobe 背景，不需要覆寫素材。
background.glsl：spine 的 .53、.19、7.2 控制主雲帶中心、幅度、週期；band 的 /.20 控制寬度。
reach=150.+bodies[i].z*.65：行星互補色影響範圍；cloud*neb*3.1、deck*deckColor*2.7：主／次雲層亮度。
filaments 的 pow(...,5.)：細絲銳利度；c*=1.-.65*...：暗塵遮蔽強度。
wave 的 freq=8.+(lambda_mean-450.)*.065：可見光模型對光暈波紋頻率的映射。
所有 vec3 色值均為數值 RGB 強度，互補色是顯示色相設計，不是物理波段反演。

【模組用途與 Python／GLSL 分工】
第三方模組（需依 requirements.txt 安裝）：
• numpy（NumPy）：向量與數值陣列、幾何取樣，以及 GPU 頂點／uniform 資料打包。
• moderngl（ModernGL）：建立 OpenGL context，編譯頂點及片段著色器、設定 uniform、繪製 framebuffer 並讀回像素。
• PIL.Image（套件名稱 Pillow）：將 GPU 像素轉成圖片、翻轉方向、輸出或編碼 PNG，以及縮小預覽圖。
• resvg_py：將 Python 組合的 SVG 渲染為最後的 PNG；不負責執行 GLSL。
固定版本：numpy==2.5.3、moderngl==5.12.0、resvg_py==0.5.0、Pillow==12.3.0。

主繪圖程式的標準函式庫：
• pathlib：定位背景、著色器與輸出。
• math：軌道、幾何相位、法陣及衛星座標。
• random：固定種子的背景星點。
• colorsys：RGB／HSV 轉換，以及互補色的色相偏移。
• base64：將星雲 PNG 嵌入 SVG。
• io：讀取最後 PNG，縮小成預覽。
• json：輸出行星參數及文字避讓後的排版資料。
• sys：判斷 --background，背景渲染完後結束該次程序。
• html.escape：轉義行星、衛星及程式碼標記。
• shutil：目前只保留 import，未參與繪圖。

Python／GLSL 分工：
• Python：建立行星與衛星資料、定性 VIS/NIR 參數、互補 RGB、參考圖排版與連線；繪製各類法陣並避讓標記，組成 SVG，再轉 PNG。
• background.glsl：以 noise/fbm 生成多層星雲、暗塵與細絲；讀取 bodies、vis、complement uniforms，依行星位置混合互補色並調整光暈波紋。
• Python 內嵌 vertex_shader 處理全螢幕頂點；背景片段著色器處理顏色，不負責前景法陣和衛星連線。
• 靜態步驟會讀取 background.glsl，但不執行該背景的 GPU 渲染；只有主程式加 --background 才重建靜態背景。新增的動畫步驟會執行 animation_*.glsl。一般成圖預設使用 assets/complement_nebula_adobe.png。完整重建與套用步驟見本 README 的 GLSL 背景章節。

啟動工具使用的 Python 標準函式庫（不需 pip 安裝）：
• pathlib：以專案位置定位程式、素材、requirements 與虛擬環境。
• importlib.util / importlib.metadata：檢查模組是否可匯入，以及已安裝套件的版本。
• subprocess：呼叫 Python 子程序與 pip。
• sys：取得目前 Python 路徑及回傳執行結果。
• venv：依賴不符合時建立專案內的 .venv。
• os：build.py 切換工作目錄；runpy：執行主繪圖腳本。
流程：Run.cmd → launch.py（依賴檢查／安裝）→ build.py → 主繪圖 Python → animate.py → loop_renderer.py → outputs（PNG / SVG / MP4 / GIF）。
GLSL 是 GPU 著色器語言，不是 Python 模組；ModernGL 是 Python 與 OpenGL 的介面。

【排錯】
找不到 Python：安裝 Python 並確認 py -3 --version 可執行。
安裝失敗：保留視窗查看 pip 錯誤，確認網路與目前 Python 是否支援 requirements 的固定版本。
有執行 GLSL 的專案若遇 OpenGL／context 錯誤：使用支援 OpenGL 3.3 的顯示卡驅動；遠端桌面可能無法建立繪圖環境。
找不到素材：確認 assets 完整且名稱未改；路徑以主程式所在資料夾為準。
字體差異：預設使用 Consolas，缺字體時可能替代，影響字寬與排版。
畫面程式碼擠在一起：優先縮小字級或調整文字軌道位置，而非只放大輸出解析度。


【循環動畫：MP4 + GIF】
雙擊 Run.cmd：依序輸出 PNG、SVG，再以該 SVG 的圖層產生 MP4 和 GIF。
動畫沿用參考影片的局部旋轉、呼吸展開、環形掃光、軌道光點與背景流動；文字固定。
所有幾何均來自本專案 SVG，GLSL 以週期函數處理動態；不使用生成式影像。
預設 12 秒無聲無縫循環；MP4 3840×2160 / 25fps，GIF 1280×720 / 12.5fps。
GIF 無限重播；MP4 需由播放器啟用循環播放。沒有加入音樂。
輸出 outputs/Planetary_Grimoire_Loop.mp4、同名 .gif，以及預覽 JPG、animation_validation.json。
重新執行會更新同名成品；動畫完整完成後才替換正式 MP4/GIF。

命令列（在專案資料夾執行）：
  Run.cmd --static          只重做靜態 PNG / SVG
  Run.cmd --animation       使用現有 outputs SVG，只重做動畫
  Run.cmd --width 1920      完整流程，動畫改為 1920×1080
  py -3 launch.py           不暫停的完整流程，供批次執行
  py -3 animate.py --duration 12 --width 1920 --fps 25 --gif-width 960 --gif-fps 12.5
最後一種須先完成靜態輸出，並已安裝 requirements。duration*fps 須為整數。
首次依賴安裝需要網路；imageio-ffmpeg 內附 FFmpeg，不需要自行設定 PATH。
需支援 OpenGL 3.3 的顯示卡與驅動；4K 分層動畫比靜態繪圖耗時且需要較多顯示記憶體。
若記憶體不足，可使用 --width 1920。各專案獨立，不依賴工作區或其他專案。

【動畫程式與參數】
animate.py：本專案入口。CENTERS 是法陣中心與半徑，修改靜態構圖後請同步修改。
DURATION/FPS/WIDTH：循環秒數、MP4 幀率、寬度；高度維持 16:9。
GIF_WIDTH/GIF_FPS：GIF 尺寸與幀率。ROTATION：旋轉弧度振幅；FLOW：星雲流動幅度。
loop_renderer.py：讀取 SVG，分離背景、連線、文字與局部法陣；上傳 GPU、編碼及驗證。
其中 frame 的 zoom=1+0.012*sin(...) 控制呼吸展開；alpha 與 shine 控制亮度。
長距離連線保留固定位置、以掃光產生亮度變化；文字固定，保持程式碼易讀。
animation_background.glsl：波形位移、星雲亮暗與色光；.028/.016 為位移幅度。
animation_layer.glsl：angle/zoom 控制法陣；shine、sweep 指數控制掃光強度與寬度。
animation_sparks.glsl：centers/radii 軌道、j<3 光點數量、vec3 光色；exp 指數控制光暈。
線條幾何、粗細與基礎色仍在原始繪圖 Python；修改後需重跑完整 Run.cmd。
phase=2*pi*t/DURATION；整數倍 phase 保持循環閉合，改成非整數倍可能產生接縫。

【新增動畫模組與分工】
imageio_ffmpeg（套件 imageio-ffmpeg）：提供內附 FFmpeg，輸出 H.264 MP4 與全片色盤 GIF。
moderngl：建立 OpenGL 3.3 上下文，執行三支動畫 GLSL，逐幀讀回像素。
numpy：整理頂點、法陣中心及半徑陣列。resvg_py：將原始 SVG 各層轉成透明紋理。
Pillow：讀取紋理、輸出預覽、驗證 GIF 幀數、長度及重播標記。
Python 標準庫 pathlib/xml/copy/re/math：路徑、SVG 分層及週期時間；subprocess：編碼流程。
Python 決定構圖分層、參數與時間；GLSL 負責每個像素的變形、旋轉、光暈及合成。
