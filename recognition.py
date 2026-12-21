import json
import queue
import time
from collections import deque
from pathlib import Path
import sounddevice as sd
import webrtcvad
from vosk import Model, KaldiRecognizer, SetLogLevel

COMMANDS = {"город засыпает": "night", "місто засинає": "night",
            "місто засипає": "night", "город просыпается": "day",
            "місто прокидається": "day"}
RATE = 16000
FRAME = 480

def listen(device, stop, emit):
    SetLogLevel(-1)
    models = [Model(str(Path("models") / n)) for n in
              ("vosk-model-small-ru-0.22", "vosk-model-small-uk-v3-small")]
    vad = webrtcvad.Vad(2)
    audio = queue.Queue(maxsize=200)
    def callback(data, frames, timing, status):
        if status:
            emit(("log", str(status)))
        try:
            audio.put_nowait((bytes(data), time.perf_counter()))
        except queue.Full:
            stop.set()
            emit(("log", "Переполнение аудиобуфера; перезапустите распознавание"))
    pre = deque(maxlen=10)
    phrase = []
    silence = voiced = 0
    with sd.RawInputStream(device=device, samplerate=RATE, channels=1,
                           dtype="int16", blocksize=FRAME, callback=callback):
        emit(("log", "Микрофон активен"))
        while not stop.is_set():
            try:
                frame, stamp = audio.get(timeout=.2)
            except queue.Empty:
                continue
            speech = vad.is_speech(frame, RATE)
            if not phrase:
                pre.append(frame)
                if speech:
                    phrase = list(pre)
                    pre.clear()
                    voiced = 1
                    silence = 0
                    last_voice = stamp
                continue
            phrase.append(frame)
            if speech:
                voiced += 1
                silence = 0
                last_voice = stamp
            else:
                silence += 1
            if silence < 15 and len(phrase) < 200:
                continue
            data = b"".join(phrase)
            phrase = []
            if voiced < 10 or silence < 15:
                continue
            start = time.perf_counter()
            candidates = []
            for model in models:
                rec = KaldiRecognizer(model, RATE)
                rec.SetWords(True)
                parts = []
                if rec.AcceptWaveform(data):
                    parts.append(json.loads(rec.Result()))
                parts.append(json.loads(rec.FinalResult()))
                words = [w for p in parts for w in p.get("result", [])]
                txt = " ".join(p.get("text", "") for p in parts).strip()
                conf = min((w["conf"] for w in words), default=0)
                candidates.append((txt, conf))
            elapsed = time.perf_counter() - start
            emit(("log", f"{candidates} | CPU: {elapsed:.3f}s | RTF: {elapsed/(len(data)/32000):.2f} | задержка: {time.perf_counter()-last_voice:.3f}s"))
            matches = {COMMANDS[t] for t,c in candidates if t in COMMANDS and c >= .80}
            if len(matches) == 1:
                emit(("command", matches.pop()))
