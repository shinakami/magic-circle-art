02_星辰銀河_Sidereal_Atlas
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
Sidereal Atlas / 星辰銀河。主程式 create_cosmos.py；背景著色器 background.glsl。
assets/galaxy_adobe_gamma.png：先前非生成式 Adobe 調色的銀河背景；預設優先採用此檔。
輸出 Sidereal_Atlas.png / .svg（3200×1800）、preview.png；viewBox 為 1600×900。

【構圖：修改 Python】
• cx,cy=385,455：主法陣中心。結尾 seal-clearance 遮罩的 cx="385"、cy="455" 也是固定值，移動中心時一起修改。
• mathematical-seal 下 (r,op,sw) 列表：主環大小與層級；外環 r=279。
• (n,step,r,rot) 列表：多角星頂點數、跳點、半徑、旋轉角。
• 133 if i%2==0 else 69：六角星外／內半徑，內半徑越小，尖角越深；維持直線 path。
• nodes 的 (x,y,r)：外圍小法陣；anchors、anchor_edges：非對稱連線骨架。
• order=[order[(2*k)%len(nodes)] ...] 的 2：週期連線跳點。步長須與節點數互質，才能遍歷全部節點。
• scale=2.20：銀河與其星盤共同放大倍率；galaxy_transform 的 918,441 是縮放中心。
• 星盤生成式中的 918,441 與 -.38：粒子中心和旋轉，移動銀河時需同步調整。
• range(20000)、range(2900)、range(4500)：星盤、暈層、全畫面星點的候選數量；不等於最後可見數量。
• random.seed(71)、halo_rng=random.Random(417)：固定隨機種子。
• seal_code、galaxy_code、code_on_path：文字半徑、位置及字級；text_masks 會保護文字周圍。

【線條與顏色：修改 Python】
circle() 的 sw / op / color、line() 與 path() 的 sw / op：線寬、透明度、顏色。
line 的 stroke="#c6d9dd"、path 的 stroke="#bcd1d6" 是各自固定線色，改一處不會改全部。
starfield 與粒子迴圈的 fill 色碼：星點色；rect fill="#050b0e"：底色。
例如週期連線 line(*start,*end,opacity,.65) 最後 .65→.9 可加粗此類連線。

【GLSL 背景：參數與生效方法】
預設雖會執行 GLSL，但成圖採用 assets 的調色背景，因此只改 background.glsl 不會改變最終背景。
要直接採用 GLSL，將 Python 的：
  b64=base64.b64encode(adobe_background.read_bytes() if adobe_background.exists() else buf.getvalue()).decode()
改為：
  b64=base64.b64encode(buf.getvalue()).decode()
再執行 Run.cmd；保留 assets 原檔即可隨時改回。
background.glsl：vec2(.574,.49) 是背景中心；a=.38 是旋轉；q.y/=.38 是盤面壓扁程度。
phase=t*2.-8.*log(r+.055)+n*2.7：2 控制旋臂週期，8 控制纏繞，2.7 控制擾動。
arm 的 pow(...,5.)：數字越大旋臂越窄；exp(-r*6.5)：數字越大銀河衰減越快。
core=exp(-r*35.)：核心半徑；vec3(.36,.48,.55) 與 vec3(.66,.70,.66)：雲層與核心 RGB 強度。
注意 smoothstep(.67,.40,r) 使用反向邊界，在不同驅動上結果可能有差異；如需可攜版本可改成 1.-smoothstep(.40,.67,r)，再比較視覺。

【模組用途與 Python／GLSL 分工】
第三方模組（需依 requirements.txt 安裝）：
• numpy（NumPy）：向量與數值陣列、幾何取樣，以及 GPU 頂點／uniform 資料打包。
• moderngl（ModernGL）：建立 OpenGL context，編譯頂點及片段著色器、設定 uniform、繪製 framebuffer 並讀回像素。
• PIL.Image（套件名稱 Pillow）：將 GPU 像素轉成圖片、翻轉方向、輸出或編碼 PNG，以及縮小預覽圖。
• resvg_py：將 Python 組合的 SVG 渲染為最後的 PNG；不負責執行 GLSL。
固定版本：numpy==2.5.3、moderngl==5.12.0、resvg_py==0.5.0、Pillow==12.3.0。

主繪圖程式的標準函式庫：
• pathlib：讀背景、著色器與寫入輸出。
• math：極座標、旋臂、週期連線與衰減。
• random：以固定種子產生星點、暈層與節點細節。
• base64：將背景 PNG 編碼後嵌入 SVG。
• io：以 BytesIO 在記憶體內儲存 GLSL 背景 PNG，並讀取最後 PNG 製作預覽。
• html.escape：轉義程式碼文字。
• shutil、json：目前只保留 import，未參與本版繪圖。

Python／GLSL 分工：
• Python：設定畫布、呼叫 GPU、建立星點、法陣幾何、週期直線網路、文字及遮罩，最後組合 SVG 並轉 PNG。
• background.glsl：以 hash/noise/fbm、極座標旋臂與指數衰減計算每個背景像素的銀河雲層、核心與顏色；不畫法陣線條和文字。
• Python 內嵌的簡短 vertex_shader：將全螢幕頂點送入 gl_Position；background.glsl 是片段著色器。
• 每次執行皆渲染 GLSL，但預設最終背景優先使用 assets/galaxy_adobe_gamma.png；只有素材不存在時才回退到即時渲染結果。明確切換方式見本 README 的 GLSL 背景章節。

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
輸出 outputs/Sidereal_Atlas_Loop.mp4、同名 .gif，以及預覽 JPG、animation_validation.json。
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
