@echo off
cd /d "%~dp0"
python -m pip install pyinstaller tkinterdnd2 || goto :fail
python -m PyInstaller --noconfirm --onefile --windowed --collect-all tkinterdnd2 --name M4B_Splitter --distpath . m4b_splitter.py || goto :fail

if exist bin\ffmpeg.exe if exist bin\ffprobe.exe goto :done
echo Downloading ffmpeg...
curl -L -o ffmpeg.zip https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip || goto :fail
powershell -NoProfile -Command "Expand-Archive -Force ffmpeg.zip ffmpeg_tmp; Get-ChildItem ffmpeg_tmp -Recurse -Include ffmpeg.exe,ffprobe.exe,LICENSE | Copy-Item -Destination bin" || goto :fail
rmdir /s /q ffmpeg_tmp
del ffmpeg.zip

:done
echo.
echo Done. Run M4B_Splitter.exe
pause
exit /b 0

:fail
echo.
echo Build failed. See the messages above.
pause
exit /b 1
