from pathlib import Path
from urllib.request import urlretrieve
from zipfile import ZipFile
for name in ("vosk-model-small-ru-0.22", "vosk-model-small-uk-v3-small"):
    root = Path("models")
    root.mkdir(exist_ok=True)
    if (root / name / "am" / "final.mdl").exists():
        continue
    archive = root / (name + ".zip")
    print("Downloading", name, flush=True)
    urlretrieve("https://alphacephei.com/vosk/models/" + archive.name, archive)
    with ZipFile(archive) as z:
        z.extractall(root)
    archive.unlink()
