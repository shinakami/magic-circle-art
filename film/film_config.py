"""音樂素材路徑；不綁定原作者的桌面或磁碟機。"""

from pathlib import Path
import os

AUDIO = (
    Path(
        os.environ.get(
            "GALAXY_WORLD_AUDIO",
            str(Path(__file__).resolve().parent / "assets" / "Galaxy World.wav"),
        )
    )
    .expanduser()
    .resolve()
)
if not AUDIO.is_file():
    raise FileNotFoundError(
        "Place Galaxy World.wav in film/assets, or set GALAXY_WORLD_AUDIO to its absolute path."
    )
