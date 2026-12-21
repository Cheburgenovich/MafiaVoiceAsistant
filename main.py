import sys
import time
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sounddevice as sd
import pygame
from recognition import listen

def main():
    root = tk.Tk()
    root.title("Mafia Voice Assistant")
    root.geometry("720x510")
    events = queue.SimpleQueue()
    stop = threading.Event()
    worker = None
    phase = None
    last = -100
    fade = None
    test = tk.BooleanVar(value="--test" in sys.argv)
    status = tk.StringVar(value="Ожидание")
    devices = [(i, d["name"]) for i,d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
    combo = ttk.Combobox(root, state="readonly", values=[f"{i}: {n}" for i,n in devices], width=70)
    combo.pack(pady=8)
    if devices:
        combo.current(next((j for j,(i,n) in enumerate(devices) if i == sd.default.device[0]),0))
    ttk.Label(root, textvariable=status, font=("Arial", 18)).pack()
    ttk.Checkbutton(root, text="Тест: без управления музыкой", variable=test).pack()
    log = tk.Text(root, height=15, wrap="word")
    def write(msg):
        log.insert("end", str(msg)+"\n")
        log.see("end")
    def music():
        if test.get():
            return
        path = filedialog.askopenfilename(filetypes=[("Audio", "*.mp3 *.wav *.ogg"), ("All", "*.*")])
        if path:
            try:
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(.85 if phase == "night" else .15)
                pygame.mixer.music.play(-1)
            except Exception as e:
                messagebox.showerror("Audio", str(e))
    def command(value, manual=False):
        nonlocal phase, last, fade
        if not manual and (value == phase or time.monotonic()-last < 2):
            write("Повтор или пауза защиты")
            return
        phase, last = value, time.monotonic()
        status.set("НОЧЬ — 85%" if value == "night" else "ДЕНЬ — 15%")
        if not test.get() and pygame.mixer.get_init():
            fade = (last, pygame.mixer.music.get_volume(), .85 if value == "night" else .15)
    def start():
        nonlocal worker, stop
        if worker and worker.is_alive():
            return
        if combo.current() < 0:
            messagebox.showerror("Микрофон", "Выберите устройство")
            return
        stop = threading.Event()
        device = devices[combo.current()][0]
        def run():
            try:
                listen(device, stop, events.put)
            except Exception as e:
                events.put(("log", "Ошибка: "+str(e)))
            finally:
                events.put(("log", "Распознавание остановлено"))
        worker = threading.Thread(target=run, daemon=True)
        worker.start()
        write("Загрузка моделей...")
    def tick():
        nonlocal fade
        while not events.empty():
            kind, value = events.get()
            if kind == "command":
                command(value)
            else:
                write(value)
        if fade:
            t, a, b = fade
            k = min(1, (time.monotonic()-t)/2.5)
            if not test.get():
                pygame.mixer.music.set_volume(a+(b-a)*k)
            if k == 1 or test.get():
                fade = None
        root.after(30, tick)
    buttons = ttk.Frame(root)
    buttons.pack(pady=10)
    for label, action in [("Музыка",music),("Старт",start),("Стоп",lambda:stop.set()),
                          ("День",lambda:command("day",True)),("Ночь",lambda:command("night",True))]:
        ttk.Button(buttons,text=label,command=action).pack(side="left",padx=3)
    log.pack(fill="both",expand=True,padx=10,pady=10)
    def close():
        stop.set()
        pygame.mixer.quit()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    tick()
    root.mainloop()

if __name__ == "__main__":
    main()
