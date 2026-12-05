# 【建置入口】建立輸出目錄，再執行主繪圖程式；本檔不調整構圖或顏色。

from pathlib import Path
import os, runpy

P = Path(__file__).resolve().parent
# 【工作目錄】讓相對路徑以專案為基準。
os.chdir(P)
(P / 'outputs').mkdir(exist_ok=True)
# 【開始繪圖】實際圖樣與參數請到此處指定的主程式修改。
runpy.run_path(str(P / 'create_orbital_planetary.py'), run_name='__main__')
print('PNG / SVG: ' + str(P / 'outputs'))
