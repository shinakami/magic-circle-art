07  歐拉恆等式 / Euler Identity
================================

黃金星雲版以單位圓為畫面中心。星雲由左下和右上環繞主陣，投影點與弧度讀值隨相位同步移動。

雙擊 Run.cmd 會先畫出 PNG、SVG，再依 SVG 圖層輸出 MP4 與 GIF。
Windows 建議安裝 64 位元 Python 3.12 與支援 OpenGL 3.3 的顯示卡驅動程式。
launch.py 會檢查 requirements.txt 的固定版本。若不符，會在本資料夾建立
.venv 並透過 pip 安裝套件，首次安裝需要網路。移動專案請保留整個資料夾。

執行方式（在本資料夾開啟 PowerShell）
---------------------------------------
  .\Run.cmd
  .\Run.cmd --static
  .\Run.cmd --animation
  .\Run.cmd --width 1280 --fps 15 --gif-width 640 --gif-fps 10

--static 只重畫海報。若星雲底圖缺失或已調整星雲程式，會先用 OpenGL 3.3 重算。
--animation 讀取 outputs/ 的
Euler_Identity.svg，若尚未建立，請先執行完整流程。最後一個指令適合快速預覽，
會更新 outputs/ 的同名檔案。samples/ 內的樣版與重新輸出的成品分開存放。

成品
----
  Euler_Identity.png        3840 × 2160，定格於 θ = 0.69π
  Euler_Identity.svg        獨立 SVG，內嵌星雲 PNG，幾何與公式為向量
  Euler_Identity_Loop.mp4   3840 × 2160，25 fps，12 秒，無聲
  Euler_Identity_Loop.gif   1280 × 720，12.5 fps，12 秒，無限循環
  animation_validation.json 記錄尺寸、幀數、循環接點和半圈時間

如何閱讀這張圖
--------------
1. 左上從 e^(iθ) = Σ (iθ)^n / n! 開始，n 從 0 到無窮大。
   複指數冪級數絕對收斂，可以把偶數項和奇數項分開相加。
2. 左上小圓的四個頂點依序對應 1、i、−1、−i。每乘一次 i 就逆時針轉四分之一圈。
   i^(2k) = (−1)^k，i^(2k+1) = i(−1)^k，因此每一組的正負號都交替出現。
3. 上方金色式子表示偶數項相加得到 cos θ。奇數項提出 i，剩下青色的 sin θ。
   合起來就是主圓上方的 e^(iθ) = cos θ + i sin θ。
4. 主圓內的向量長度為 1。虛線從圓上的點投影到實軸與虛軸，左下和右下的
   衛星分別重現兩個投影。主環有 96 格細刻度，每格 π/48。弦網只負責構圖。
5. 右側曲線把 (cos θ, sin θ, θ) 投影到畫面。主圓轉一圈，亮點就沿斜軸走完一個節距。
6. 第 6 秒，主圓的向量指向 −1。這時 cos π = −1 且 sin π = 0。
   因此 e^(iπ) = −1，兩側加 1 得 e^(iπ) + 1 = 0。右上副圓保留半圈的結果，
   主圓繼續到 2π。靜態海報同時呈現第二象限的例子和 θ = π 的特例。

軸上的讀數
----------
主圓下緣標出 θ。左側的 Re(z) = cos θ 與下側的 Im(z) = sin θ 是帶正負號的座標。
RAD 標示角度，保留小數四位。θRe 從正實軸逆時針量起，θIm 從正虛軸逆時針量起。
θRe = θ mod 2π，θIm = (θ − π/2) mod 2π。每次通過對應的正軸，該角度回到 0。

秒數       Re(z)    Im(z)     θ_Re (rad)    θ_Im (rad)
 0          1        0         0.0000        4.7124
 3          0        1         1.5708        0.0000
 6         −1        0         3.1416        1.5708
 9          0       −1         4.7124        3.1416

修改指南
--------
  assets/orbits.json
    沿用 05《八大行星》的 25 條直線 ref_edges，重新配置 18 個節點 nodes。座標以
    1536 × 864 為基準，animate.py 乘 25/24 後轉成 1600 × 900 設計座標。
    主圓、右上半圈分別對應節點 8、9。標有 center 的節點直接引用 animate.py 的
    CENTERS 索引，使用 1600 × 900 座標，其餘節點才需要轉換。修改 ref_edges 可改變連線。
  golden_nebula.py、golden_nebula.glsl、assets/golden_nebula.png
    星雲從零使用程式繪製。NumPy 以 SEED = 314159 建立梯度表，ModernGL 執行著色器。
    golden_nebula.glsl 中的 arm 控制斜向雲帶，wreath 控制主陣外環，core 決定圓心的
    暗部範圍。brass、sun、silk 分別指定金色雲氣、中層散射、亮邊的顏色。右上副陣
    背後以 shelter 局部減光。stars() 的 count、size、chance 控制星點分布。
    assets/golden_nebula.png 是 3840 × 2160 預先算好的底圖。SVG 內嵌相同的 PNG，
    可單獨移動。輸入程式較新或找不到此圖時，完整執行或 --static 會自動重畫。
    執行 python golden_nebula.py --preview 可單獨預覽星雲，檔案為 outputs/gold_test.png。
    create_euler_identity.py 的 NEBULA 控制星雲透明度，設為 0 即可輸出黑底純向量圖。
  assets/palette.json
    night 背景、silver 軌道、pearl 文字、gold 實部、ice 虛部、steel 輔助色。
  animate.py
    為配合 pygame-console 讀取，請直接填入數字。
    CENTERS 第一項是主圓 (800, 450, 237.5)，第二、三項為四次循環與半圈。
    DURATION 為一圈秒數，FPS × DURATION 須為整數。ROTATION 控制弦網擺動幅度，
    FLOW 調整星雲漂移與亮度起伏。WIDTH、GIF_WIDTH 控制動畫輸出寬度。
  create_euler_identity.py
    POSTER_PHASE 決定海報定格角度，WEIGHT 調整線條倍率。sky() 畫背景與星點，
    field() 連起參考節點並畫邊界裁切大圓，satellites() 畫相切小圓和兩座投影副陣。
    main_ring() 控制主陣刻度、座標軸、五尖內擺線和不等分弦網。algebra() 負責級數，
    helix() 和 unfold() 畫螺線與點線帶，antipode() 畫右上半圈，poster() 畫靜態投影。
    formula() 把 STIX 公式轉為向量輪廓。annotations() 放置程式碼，arccode() 的
    半徑和角度控制所在弧段，curvecode() 按弧長逐字調整位置與方向。
  arc_labels.py
    text() 設定水平等寬標記。reserve() 預留讀數與公式空間，flush_labels() 針對
    水平標記避讓並輸出 outputs/label_layout.json。沿弧文字需另檢視預覽。
  readout.py
    values() 從相位計算兩個座標和兩個角度。inscription() 逐字排版，
    fragments() 決定三處讀值的位置和大小。移動時請同步調整 REGIONS 的更新區域。
    等寬讀值優先使用 Windows 的 Consolas，找不到時會使用 DejaVu Sans Mono。
  loop_renderer.py
    依 SVG 的 data-layer 分組。動畫以 GLSL 重新繪製 poster 組的動態部分。
    stages 控制各推導步驟亮起的時間和透明度。修改構圖、配色或底圖後需重新執行
    完整流程。只改動態光點或著色器可用 --animation。
  animation_background.glsl  星雲沿切線方向漂移，亮暗隨週期改變。
  animation_layer.glsl       弦網轉動、螺線逐段顯示、角度符號位置與淡入淡出。
  animation_sparks.glsl      每幀的單位向量、虛實部投影、螺線切面和半周亮點。
    gold、ice、ivory 控制光色。投影衛星、螺線和半周的幾何參數若有更動，
    請一起調整 Python 和此檔。主圓位置和半徑由 Python 傳入。

依賴與來源
----------
  NumPy 組織幾何與著色器陣列。Matplotlib 的 MathText 與 TextPath 處理數學排版。
  resvg_py 將 SVG 光柵化。Pillow 讀取圖層、寫出預覽並驗證 GIF。ModernGL 執行 GLSL。
  imageio-ffmpeg 提供 MP4 與 GIF 編碼器。其餘模組來自 Python 標準函式庫。
  水平標記與避讓方式參照同一儲存庫的 projects/planetary-grimoire。
  啟動器、圖層著色器和輸出流程改自 shinakami/magic-circle-art
  的 projects/original-reference（7dff36d）。向量星點使用固定亂數種子 271828。
