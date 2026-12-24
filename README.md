# M4B Chapter Splitter
 
Split an m4b or m4a file into one MP3 file per chapter. _Note: This breaks up the file nicely for Plex since that software doesn't have m4b chapter support._
 
M4B Chapter Splitter working through a queue of two books

<img width="629" height="578" alt="image" src="https://github.com/user-attachments/assets/2307a929-09de-4184-a894-0e405fd7cd8c" />

 
## [⬇ Download for Windows](../../releases/latest)
 
### Windows
 
1. On the download page, click **M4B_Splitter_Windows.zip**.
2. Right-click the downloaded file and choose **Extract All**.
3. Open the new folder and double-click **M4B_Splitter.exe**.
4. If Windows says it "protected your PC", click **More info**, then **Run anyway**.
 
Keep the `bin` folder next to the app. It needs it to work.
 
### Mac (Apple Silicon, macOS 15 or newer)
 
1. On the download page, click **M4B_Splitter_Mac.zip**.
2. Double-click the downloaded file, then drag **M4B_Splitter** into **Applications**.
3. Double-click it. macOS will block it the first time.
4. Open **System Settings → Privacy & Security**, scroll down and click **Open Anyway**.
 
## How to use it
 
1. Drag your audiobooks onto the grey box, or click the box to browse.
2. Wait until each book says **Done**.
3. Find your MP3s next to the original book, in a folder ending in `-chapters`.
 
## Good to know
 
- Works with `.m4b`, `.m4a` and `.mp4` files that have chapters.
- You can add more books while it is working. They run one at a time.
- **Remove selected** removes books that are waiting or finished.
- **Stop all** cancels the queue. Add a book again to retry it.
- Running a book again overwrites the earlier MP3s.
- Cover art is saved as `cover.jpg` if the book has it.
- To use your own chapter titles, put a `.cue` file with the same name next to the book.
 
## For developers
 
**Build it:** install Python 3.9 or newer (tick "Add python.exe to PATH"), then double-click `build.bat`. It creates the app and downloads FFmpeg into `bin`.
 
If the download fails, get a Windows build from [ffmpeg.org](https://ffmpeg.org/download.html) and copy `ffmpeg.exe` and `ffprobe.exe` into `bin`.
 
**Run without building** (FFmpeg must be in `bin` or on your PATH):
 
```
python -m pip install tkinterdnd2
python m4b_splitter.py
```
 
## Credits
 
Uses [FFmpeg](https://ffmpeg.org). The Windows build comes from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/) and is licensed under the GPL.
 
