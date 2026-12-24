"""M4B Chapter Splitter: splits audiobooks into one MP3 per chapter."""
import html, json, os, re, shlex, shutil, subprocess, sys, threading, queue

try:
    import tkinter as tk
    from tkinter import ttk, filedialog
except ImportError:
    tk = None  # Terminal mode still works

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
except ImportError:
    TkinterDnD = None

APP_DIR = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
EXTENSIONS = (".m4b", ".m4a", ".mp4")


def find_tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    for root in (getattr(sys, "_MEIPASS", APP_DIR), APP_DIR):  # bundled first
        path = os.path.join(root, "bin", exe)
        if os.path.isfile(path):
            return path
    return shutil.which(name)


def read_cue(path):
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            with open(path, encoding=encoding) as f:
                lines = f.read().splitlines()
            break
        except UnicodeDecodeError:
            continue
    else:
        return {}
    titles, track = {}, None
    for line in lines:
        if m := re.search(r"TRACK\s+(\d+)\s+AUDIO", line, re.I):
            track = int(m[1])
        elif track is not None and (m := re.search(r'TITLE\s+"([^"]+)"', line, re.I)):
            titles[track] = m[1]
    return titles


def normalize_title(title):
    title = html.unescape(title).replace("┬á", " ").replace("\u00a0", " ")
    for chars, repl in (("‘’`´", "'"), ("“”«»", '"'), ("—–―", "-")):
        title = re.sub(f"[{chars}]", repl, title)
    return title


def safe_name(title):
    title = re.sub(r"\s+", " ", title)
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", title).strip()[:150]


class Splitter:
    def __init__(self, log):
        self.log = log
        self.cancel = threading.Event()
        self.proc = None

    def run(self, args):
        if self.cancel.is_set():
            raise InterruptedError
        self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, creationflags=NO_WINDOW)
        try:
            out, err = self.proc.communicate()
        except KeyboardInterrupt:  # Ctrl+C in Terminal
            self.stop()
            self.proc.wait()
            raise InterruptedError
        if self.cancel.is_set():
            raise InterruptedError
        return self.proc.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace").strip()

    def stop(self):
        self.cancel.set()
        if self.proc and self.proc.poll() is None:
            self.proc.kill()

    def split(self, path):
        ffmpeg, ffprobe = find_tool("ffmpeg"), find_tool("ffprobe")
        if not ffmpeg or not ffprobe:
            raise RuntimeError("ffmpeg/ffprobe not found. Put them in the 'bin' folder (Mac: brew install ffmpeg).")
        if not os.path.isfile(path):
            raise RuntimeError("File not found.")

        folder, filename = os.path.split(path)
        base = os.path.splitext(filename)[0]
        out_dir = os.path.join(folder, base + "-chapters")

        code, out, err = self.run([ffprobe, "-v", "error", "-print_format", "json",
                                   "-show_format", "-show_chapters", path])
        if code:
            raise RuntimeError("ffprobe failed: " + err)
        data = json.loads(out)
        tags = {k.lower(): v for k, v in data.get("format", {}).get("tags", {}).items()}
        album = tags.get("album") or tags.get("title") or ""
        artist = tags.get("artist") or tags.get("album_artist") or ""

        os.makedirs(out_dir, exist_ok=True)
        cover = os.path.join(out_dir, "cover.jpg")
        self.run([ffmpeg, "-v", "error", "-y", "-i", path, "-map", "0:v:0", "-frames:v", "1", cover])
        self.log("Cover art saved." if os.path.isfile(cover) else "No embedded artwork found.")

        chapters = data.get("chapters")
        if not chapters:
            raise RuntimeError("No chapters found in file metadata.")

        cue_path = os.path.join(folder, base + ".cue")
        cue = read_cue(cue_path) if os.path.isfile(cue_path) else {}
        if cue:
            self.log(f"Using {len(cue)} titles from the .cue file.")

        total, failed = len(chapters), 0
        width = max(2, len(str(total)))
        for num, ch in enumerate(chapters, 1):
            ch_tags = {k.lower(): v for k, v in ch.get("tags", {}).items()}
            title = normalize_title(cue.get(num) or ch_tags.get("title") or f"Chapter {num}")
            name = f"{num:0{width}d} - {safe_name(title)}.mp3"
            self.log(f"Processing [{num}/{total}]: {name}")
            start = float(ch["start_time"])
            args = [ffmpeg, "-v", "error", "-y", "-ss", str(start),
                    "-t", str(float(ch["end_time"]) - start), "-i", path,
                    "-vn", "-map_chapters", "-1", "-acodec", "libmp3lame", "-q:a", "2",
                    "-id3v2_version", "3"]
            for key, value in (("title", title), ("album", album), ("artist", artist),
                               ("album_artist", artist), ("track", num)):
                args += ["-metadata", f"{key}={value}"]
            target = os.path.join(out_dir, name)
            try:
                code, _, err = self.run(args + [target])
            except InterruptedError:
                if os.path.exists(target):
                    os.remove(target)  # do not leave a half-written chapter
                raise
            if code:
                failed += 1
                self.log(f"[ERROR] Chapter {num}: {err}")
        if failed:
            raise RuntimeError(f"{failed} of {total} chapters failed.")
        self.log(f"Saved to: {out_dir}")


class App:
    def __init__(self, root):
        self.root = root
        self.jobs = []  # [path, status]
        self.lock = threading.Lock()
        self.events = queue.Queue()
        self.worker = None
        self.splitter = Splitter(lambda text: self.events.put(("log", text)))

        root.title("M4B Chapter Splitter")
        root.geometry("640x560")

        hint = "DRAG & DROP M4B FILES HERE\n(or click to browse)" if TkinterDnD else "CLICK TO ADD M4B FILES"
        drop = tk.Label(root, text=hint, bg="#778899", fg="white", height=4,
                        font=("Segoe UI", 12, "bold"), relief="sunken", cursor="hand2")
        drop.pack(fill="x", padx=12, pady=(12, 6))
        drop.bind("<Button-1>", lambda e: self.add(filedialog.askopenfilenames(
            filetypes=[("Audiobooks", "*.m4b *.m4a *.mp4")])))
        if TkinterDnD:
            drop.drop_target_register(DND_FILES)
            drop.dnd_bind("<<Drop>>", lambda e: self.add(root.tk.splitlist(e.data)))

        self.tree = ttk.Treeview(root, columns=("status",), height=6)
        self.tree.heading("#0", text="Queue")
        self.tree.heading("status", text="Status")
        self.tree.column("status", width=100, stretch=False)
        self.tree.pack(fill="x", padx=12)

        bar = ttk.Frame(root)
        bar.pack(fill="x", padx=12, pady=6)
        for text, command in (("Remove selected", self.remove), ("Clear finished", self.clear),
                              ("Stop all", self.stop)):
            ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, 6))

        self.logbox = tk.Text(root, bg="black", fg="light green", font=("Consolas", 10),
                              height=10, state="disabled", wrap="word")
        self.logbox.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.write("Ready. Add files to begin.")
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.poll()

    def write(self, text):
        self.logbox.config(state="normal")
        self.logbox.insert("end", text + "\n")
        self.logbox.see("end")
        self.logbox.config(state="disabled")

    def add(self, paths):
        for path in paths:
            path = os.path.abspath(path)
            if not path.lower().endswith(EXTENSIONS):
                self.write(f"[ERROR] Not an M4B/M4A/MP4 file: {path}")
                continue
            with self.lock:
                if any(j[0] == path and j[1] in ("Queued", "Working") for j in self.jobs):
                    continue
                self.jobs.append([path, "Queued"])
        self.refresh()
        self.start()

    def start(self):
        with self.lock:
            if self.worker or not any(j[1] == "Queued" for j in self.jobs):
                return
            self.splitter.cancel.clear()
            self.worker = threading.Thread(target=self.work, daemon=True)
            self.worker.start()

    def work(self):
        while True:
            with self.lock:
                job = next((j for j in self.jobs if j[1] == "Queued"), None)
                if job is None:
                    break
                job[1] = "Working"
            self.events.put(("refresh", None))
            self.events.put(("log", f"\n=== {os.path.basename(job[0])} ==="))
            try:
                self.splitter.split(job[0])
                job[1] = "Done"
            except InterruptedError:
                job[1] = "Stopped"
            except Exception as e:
                job[1] = "Failed"
                self.events.put(("log", f"[ERROR] {e}"))
        self.events.put(("finished", None))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "log":
                self.write(value)
            elif kind == "finished":
                self.worker = None
                self.write("Queue finished.")
                self.start()  # picks up files added at the last moment
            self.refresh() if kind != "log" else None
        self.root.after(100, self.poll)

    def refresh(self):
        selected = self.tree.selection()
        self.tree.delete(*self.tree.get_children())
        for job in self.jobs:
            self.tree.insert("", "end", iid=str(id(job)), text=os.path.basename(job[0]), values=(job[1],))
        self.tree.selection_set([i for i in selected if self.tree.exists(i)])

    def remove(self):
        ids = set(self.tree.selection())
        with self.lock:
            self.jobs = [j for j in self.jobs if str(id(j)) not in ids or j[1] == "Working"]
        self.refresh()

    def clear(self):
        with self.lock:
            self.jobs = [j for j in self.jobs if j[1] in ("Queued", "Working")]
        self.refresh()

    def stop(self):
        with self.lock:
            for job in self.jobs:
                if job[1] == "Queued":
                    job[1] = "Stopped"
        self.splitter.stop()
        self.refresh()

    def close(self):
        self.stop()
        if self.worker:
            self.worker.join(timeout=5)
        self.root.destroy()


def run_terminal(paths):
    if not paths:
        paths = shlex.split(input("Drag M4B files here, then press Return: "),
                            posix=os.name != "nt")
    splitter = Splitter(lambda text: print(text, flush=True))
    failed = 0
    for path in paths:
        path = os.path.abspath(os.path.expanduser(path.strip('"')))
        print(f"\n=== {os.path.basename(path)} ===")
        try:
            if not path.lower().endswith(EXTENSIONS):
                raise RuntimeError("Not an M4B/M4A/MP4 file.")
            splitter.split(path)
        except InterruptedError:
            print("Stopped.")
            return 130
        except Exception as e:
            failed += 1
            print(f"[ERROR] {e}")
    return 1 if failed else 0


def main():
    args = sys.argv[1:]
    if "--cli" in args or tk is None:
        sys.exit(run_terminal([a for a in args if a != "--cli"]))
    global TkinterDnD
    try:
        root = TkinterDnD.Tk() if TkinterDnD else tk.Tk()
    except RuntimeError:  # drag-and-drop library failed to load
        TkinterDnD = None
        root = tk.Tk()
    app = App(root)
    app.add(args)  # files dragged onto the exe
    root.mainloop()


if __name__ == "__main__":
    main()
