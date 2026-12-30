# 【依賴啟動器】檢查模組版本，必要時建立 .venv；圖樣參數不在此檔。

from pathlib import Path
import importlib.util, importlib.metadata, subprocess, sys, venv

P = Path(__file__).resolve().parent
needed = ["numpy", "moderngl", "resvg_py", "PIL", "imageio_ffmpeg", "matplotlib"]


# 【版本檢查】requirements.txt 的固定版本必須全部符合，且模組能被找到。
def compatible():
    try:
        for spec in (P / "requirements.txt").read_text().splitlines():
            package, wanted = spec.split("==")
            if importlib.metadata.version(package) != wanted:
                return False
        return all(importlib.util.find_spec(m) is not None for m in needed)
    except importlib.metadata.PackageNotFoundError:
        return False


# 【環境可用】直接呼叫 build.py，不重複安裝。
if compatible():
    # 【結束狀態】把子程序結果回傳給 Run.cmd，用於顯示成功或失敗。
    raise SystemExit(
        subprocess.call([sys.executable, str(P / "build.py")] + sys.argv[1:], cwd=P)
    )
# 【獨立環境】依賴不符合時使用本專案 .venv，避免修改其他專案。
env = P / ".venv"
exe = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
if not exe.exists():
    venv.EnvBuilder(with_pip=True).create(env)
# 【安裝依賴】透過此環境的 pip 安裝 requirements；首次可能需要網路。
subprocess.run(
    [str(exe), "-m", "pip", "install", "-r", str(P / "requirements.txt")], check=True
)
# 【結束狀態】把子程序結果回傳給 Run.cmd，用於顯示成功或失敗。
raise SystemExit(subprocess.call([str(exe), str(P / "build.py")] + sys.argv[1:], cwd=P))
