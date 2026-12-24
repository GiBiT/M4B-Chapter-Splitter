M4B Chapter Splitter
====================
Splits M4B/M4A/MP4 audiobooks into one MP3 per chapter.

FIRST-TIME SETUP (Windows 10/11, internet needed)
1. Install Python 3.9 or newer from python.org. Tick "Add python.exe to PATH".
2. Double-click build.bat. It creates M4B_Splitter.exe and downloads ffmpeg into bin\.

After that, Python is not needed. To move or share the app, keep these together:
    M4B_Splitter.exe
    bin\ffmpeg.exe
    bin\ffprobe.exe
    README.txt

USE
- Drag one or more files onto the window (or click the grey area). They run in order.
- You can add more while it is working.
- "Remove selected" removes waiting or finished items. "Stop all" cancels the queue.
  Add a file again to retry it.
- Output goes to a "<book name>-chapters" folder next to the source file.
  Existing files with the same names are overwritten.
- If "<book name>.cue" sits next to the book, its track titles are used.
- cover.jpg is saved if the book has embedded artwork.

MANUAL FFMPEG INSTALL
If the download fails, get a Windows build from https://ffmpeg.org/download.html
and copy ffmpeg.exe and ffprobe.exe into bin\.

RUN WITHOUT BUILDING
    python -m pip install tkinterdnd2
    python m4b_splitter.py
