#!/bin/bash
set -eu
mkdir -p /state /results
Xvfb :99 -screen 0 1280x900x24 -nolisten tcp > /state/xvfb.log 2>&1 &
for attempt in $(seq 1 100); do
    [ -S /tmp/.X11-unix/X99 ] && break
    sleep 0.1
done
fluxbox > /state/fluxbox.log 2>&1 &
x11vnc -display :99 -forever -shared -nopw -rfbport 5900 > /state/x11vnc.log 2>&1 &
websockify --web=/usr/share/novnc 6080 localhost:5900 > /state/websockify.log 2>&1 &
wineboot -u > /state/wineboot.log 2>&1
mkdir -p "$WINEPREFIX/drive_c/Program Files/National Instruments/Shared"
cp -a /ni-shared/. "$WINEPREFIX/drive_c/Program Files/National Instruments/Shared/"
cp -a /lab "$WINEPREFIX/drive_c/Lab"
wine reg add 'HKLM\Software\National Instruments\LabVIEW Run-Time\7.1' \
    /v Path /t REG_SZ /d 'C:\Program Files\National Instruments\Shared\LabVIEW Run-Time\7.1\' /f
cd "$WINEPREFIX/drive_c/Lab/EXE"
wine LR1_3.exe > /state/lr1_3.log 2>&1 &
wait
