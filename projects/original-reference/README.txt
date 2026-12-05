01_原始參考圖_Original_Reference
============================================================

【執行方式】
1. Windows 安裝 Python 3；本機以 Python 3.12 驗證。雙擊本資料夾的 Run.cmd。
2. Run.cmd 自動切到自身資料夾，優先用 py -3，找不到 py 時改用 python。
3. launch.py 檢查 requirements.txt 的固定版本。符合時直接執行；否則建立本專案 .venv 並用 pip 安裝依賴（首次需要網路）。
4. 成功後 PNG、SVG 與預覽位於自動建立的 outputs。再次執行會覆寫同名輸出，保留喜歡的版本請先另存。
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

【設計與輸出】
Original Reference / 原始參考圖。主程式 design_orbital_dense.py。
純 Python 建立 SVG 幾何，resvg_py 轉 PNG；本專案沒有 GLSL，也不需要外部圖片。
assets 為空資料夾，保留作日後素材位置。
輸出 Arcadia_orbital_dense.png / .svg（3840×2160），另有 orbital_code_dense_preview.png（1536×864）。
設計座標 viewBox="0 0 1280 720"。

【構圖：修改 Python】
• cx,cy=486,409：主法陣中心。
• 主中心後的 (r,w,a) 列表：同心環半徑、線寬、透明度；r=215 是較醒目的主環。
• nodes：外圍節點座標；for indexes in [...]：以節點索引串成直線，改索引即改連線。
• for n,k,r in [(7,2,180),(5,2,126)]：星形頂點數、跳點步長、半徑。n=5,k=2 為五芒星；n 與 k 互質可形成單一閉合路徑。
• Satellite circles 與 Smaller interlocking rings 下的 (x,y,r) 列表：周圍法陣中心及大小。
• Elliptic orbits：x=300*cos(t)、y=(81+shift)*sin(t) 控制長短軸；a=-.61 控制傾斜。
• range(96)：主環刻度數；range(37)、range(60)：兩組點狀波紋密度。
移動中心時，nodes 與其他固定座標不會自動跟著移動，需一併調整。

【線條與顏色：修改 Python】
• path() 的 w=max(.55,w*1.28)：全域線寬下限及倍率。倍率 1.28→1.5 可加粗，但細線可能仍受 .55 下限限制。
• path() 的 a=min(1,a*1.55+.075)：透明度增強；降低 1.55 可柔化線條。
• path() 的 c='#d2d8d9'：預設線色；dot() 的 fill='#e0e3dd'：節點色。
• 開頭 rect 的 fill='#080b0e'：背景色。
• curvecode() 內 color='#ecf1ed' 會覆寫傳入色彩；要改文字色應改這行。
• curvecode() 的 size*=1.10、stride=size*.61*spacing：字級與沿曲線的字距。
• arccode() 呼叫的 r,start,end,size：文字所在圓弧半徑、起迄角度（此處是度數）、字級。
輸出尺寸要同步改 SVG width/height 及兩個 resvg_py.svg_to_bytes 的尺寸；viewBox 可保持不變以維持構圖。

【模組用途與 Python／GLSL 分工】
第三方模組：
• resvg_py==0.5.0：將 Python 組合的 SVG 渲染為 4K PNG 與預覽圖。
主繪圖程式不使用 numpy、moderngl、Pillow；目前共用的 requirements.txt 與 launch.py 仍會檢查／安裝這三者，它們屬於此版本的啟動依賴，不是原始參考圖的繪圖需求。

主繪圖程式的標準函式庫：
• pathlib：定位輸出與 Windows 字體目錄。
• math：三角函數、圓弧、多角星、軌道與字元沿曲線定位。
• html：將文字轉義為合法 SVG 內容。
• os（透過 __import__ 載入）：讀取 WINDIR，以尋找 Consolas 字體。
• random：目前只保留 import，未參與繪圖。

Python／GLSL 分工：
• Python：計算全部圓環、直線、星形、波紋與程式碼文字位置，組成 SVG，再呼叫 resvg_py 輸出 PNG。
• GLSL：本專案沒有使用，也沒有 background.glsl；圖中出現的 GLSL 風格文字只是視覺註記，不會被編譯執行。

啟動工具使用的 Python 標準函式庫（不需 pip 安裝）：
• pathlib：以專案位置定位程式、素材、requirements 與虛擬環境。
• importlib.util / importlib.metadata：檢查模組是否可匯入，以及已安裝套件的版本。
• subprocess：呼叫 Python 子程序與 pip。
• sys：取得目前 Python 路徑及回傳執行結果。
• venv：依賴不符合時建立專案內的 .venv。
• os：build.py 切換工作目錄；runpy：執行主繪圖腳本。
流程：Run.cmd → launch.py（依賴檢查／安裝）→ build.py → 主繪圖 Python → outputs。
GLSL 是 GPU 著色器語言，不是 Python 模組；ModernGL 是 Python 與 OpenGL 的介面。

【排錯】
找不到 Python：安裝 Python 並確認 py -3 --version 可執行。
安裝失敗：保留視窗查看 pip 錯誤，確認網路與目前 Python 是否支援 requirements 的固定版本。
有執行 GLSL 的專案若遇 OpenGL／context 錯誤：使用支援 OpenGL 3.3 的顯示卡驅動；遠端桌面可能無法建立繪圖環境。
找不到素材：確認 assets 完整且名稱未改；路徑以主程式所在資料夾為準。
字體差異：預設使用 Consolas，缺字體時可能替代，影響字寬與排版。
畫面程式碼擠在一起：優先縮小字級或調整文字軌道位置，而非只放大輸出解析度。
