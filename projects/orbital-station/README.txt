04_衛星太空站_Orbital_Station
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
Orbital Station / 衛星太空站。主程式 create_orbital_station.py；背景著色器 background.glsl。
assets/station_background_adobe.png：非生成式 Adobe 調色背景，預設成圖使用此圖。
輸出 Orbital_Station.png / .svg（3200×1800）、orbital_station_preview.png；viewBox 為 1600×900。

【構圖與透視：修改 Python】
• tilt=radians(53)、roll=radians(-19)：傾角和畫面內旋轉；tilt 越接近 0 越像俯視，越接近 90 越側面。
• project() 的 return 800+...、440+...：投影中心；scale=1400/(1400+depth)：透視距離，數字增大會減弱透視。分母勿接近零。
• central-deck 的 z=[-64,-55,-12,0]：甲板高度層；r=[233,246,254]：外環半徑。
• range(48)、range(144)：立柱與刻度密度。
• wing(theta,root=300,span=230,halfwidth=54)：太陽能翼角度、起始距離、長度、半寬。
• module() 呼叫的 (x,y,z,R) 列表：周邊模組位置、高度、半徑。
• decaying-orbits 的 [340,347,460,590,760,940]：外圍軌道。
• np.random.default_rng(73)、range(1800)、len(chosen)==23：種子、星點候選數、連線候選星數。
• 100<d<310、degree<2、exp(-d/240)、len(edges)==10：星間連線距離、度數、機率、邊數上限。
• clear_region()：中央與程式碼留白；移動主體或文字也要同步修改遮避區。

【線條、衰減與顏色：修改 Python】
decay(r)=exp(-r/490)：490→650 可讓遠端線條更亮；改小則更快淡出。
line()、ring() 在 op=None 時才自動套用 decay；明確傳 op 的中央結構不受此變更影響。
pts_path() 的 width、opacity、col：螢幕線條參數；line()/ring() 的 width 影響投影後描邊。
pts_path 預設 '#c4e0e5'、line '#b6dbe2'、ring '#bddce2'：分別控制不同類型線色；呼叫時指定的色碼會覆寫預設。
中央核心 '#d8c6aa'、天線 '#ecdfc9'、screen_star '#d0e3eb'：暖色核心、天線與星點。
pts_path 的 stroke-linejoin="round" 是折角接合方式；若要更尖角可改為 miter（線段本身一直是直線）。
code()、text() 的 size / fill：文字大小及顏色。底部顯示的 tilt、decay 字串須手動同步。

【GLSL 背景：參數與生效方法】
預設 GLSL 渲染到記憶體 b，但最終圖使用 assets。
將 adobe_background=(ROOT/'assets/station_background_adobe.png').read_bytes()
改為 adobe_background=b.getvalue()，重跑 Run.cmd 即採用新 GLSL。
background.glsl：uv-.5 是中心；vec2(1.,1.6) 的 1.6 控制光暈縱向壓縮。
halo 的 *13.、core 的 *300.：越大光暈／核心越集中。
vec3(.022,.037,.050)：底色；halo*vec3(.016,.040,.052)：環境光；core*vec3(.025,.035,.035)：核心光。

【模組用途與 Python／GLSL 分工】
第三方模組（需依 requirements.txt 安裝）：
• numpy（NumPy）：向量與數值陣列、幾何取樣，以及 GPU 頂點／uniform 資料打包。
• moderngl（ModernGL）：建立 OpenGL context，編譯頂點及片段著色器、設定 uniform、繪製 framebuffer 並讀回像素。
• PIL.Image（套件名稱 Pillow）：將 GPU 像素轉成圖片、翻轉方向、輸出或編碼 PNG，以及縮小預覽圖。
• resvg_py：將 Python 組合的 SVG 渲染為最後的 PNG；不負責執行 GLSL。
固定版本：numpy==2.5.3、moderngl==5.12.0、resvg_py==0.5.0、Pillow==12.3.0。

主繪圖程式的標準函式庫：
• pathlib：定位素材、著色器與輸出。
• math：傾角、旋轉、透視計算及距離衰減。
• base64：嵌入背景圖片。
• io：在記憶體中編碼 GPU 背景，並讀取最後 PNG 製作預覽。
• json：將畫布、傾角、連線數等資訊印到終端機。
• html.escape：轉義程式碼文字。
• shutil：目前只保留 import，未參與繪圖。
本專案的隨機星場使用 numpy.random.default_rng，不使用 Python random 模組。

Python／GLSL 分工：
• Python：建立空間站三維座標，以 project() 計算透視投影，描繪甲板、翼板、模組、星間連線，計算 decay() 線條透明度，再輸出 SVG／PNG。
• background.glsl：逐像素計算深藍底色、橢圓環境光與核心光；透視和向外變淡的結構線條由 Python 負責。
• Python 內嵌 vertex_shader 處理全螢幕頂點；background.glsl 處理片段顏色。
• 每次執行都會渲染 GLSL 並存入記憶體 b，但預設最終背景讀取 assets/station_background_adobe.png。如何改用 b.getvalue() 見本 README 的 GLSL 背景章節。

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
輸出 outputs/Orbital_Station_Loop.mp4、同名 .gif，以及預覽 JPG、animation_validation.json。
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
