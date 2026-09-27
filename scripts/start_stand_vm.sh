#!/bin/bash
# PID 1 of a full x86 Linux guest. Avoids qemu-user's signal/exception translation.
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mount -t proc proc /proc 2>/dev/null || true
mount -t sysfs sys /sys 2>/dev/null || true
mount -t devtmpfs dev /dev 2>/dev/null || true
mkdir -p /run /dev/pts /dev/shm /tmp /state /results /task-scripts
mount -t devpts devpts /dev/pts 2>/dev/null || true
mount -t tmpfs tmpfs /dev/shm 2>/dev/null || true
chmod 1777 /tmp /dev/shm
modprobe virtio_net
printf '127.0.0.1 localhost\n' > /etc/hosts
ip link set lo up
ip link set eth0 up
ip addr add 10.0.2.15/24 dev eth0
ip route add default via 10.0.2.2
modprobe 9pnet_virtio
mount -t 9p -o trans=virtio,version=9p2000.L results /results
mount -t 9p -o trans=virtio,version=9p2000.L,ro scripts /task-scripts
export DISPLAY=:99 WINEARCH=win32 WINEPREFIX=/state/wine WINEDEBUG=-all
export WINEDLLOVERRIDES='mscoree,mshtml=d' LANG=ru_RU.UTF-8
ulimit -c 0
bash --noprofile --norc -i </dev/ttyS0 >/dev/ttyS0 2>&1 &
Xvfb :99 -screen 0 1280x900x24 -nolisten tcp >/state/xvfb.log 2>&1 &
sleep 2
fluxbox >/state/fluxbox.log 2>&1 &
x11vnc -display :99 -forever -shared -nopw -rfbport 5900 >/state/x11vnc.log 2>&1 &
websockify --web=/usr/share/novnc 6080 localhost:5900 >/state/websockify.log 2>&1 &
echo 'VM graphics and network started' >/dev/console
wineboot -u >/state/wineboot.log 2>&1
mkdir -p "$WINEPREFIX/drive_c/Program Files/National Instruments/Shared"
cp -a /ni-shared/. "$WINEPREFIX/drive_c/Program Files/National Instruments/Shared/"
mkdir -p "$WINEPREFIX/drive_c/Lab"
cp -a /lab/. "$WINEPREFIX/drive_c/Lab/"
# A new export directory prevents an accidental overwrite of earlier experiments.
RUN_DIR="/results/run-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN_DIR"
ln -sfn "$RUN_DIR" "$WINEPREFIX/dosdevices/a:"
wine reg add 'HKLM\Software\National Instruments\LabVIEW Run-Time\7.1' \
    /v Path /t REG_SZ /d 'C:\Program Files\National Instruments\Shared\LabVIEW Run-Time\7.1\' /f
wine reg add 'HKLM\Software\National Instruments\Common\Installer' /v NISHAREDDIR /t REG_SZ /d 'C:\Program Files\National Instruments\Shared\' /f
export WINEPATH='C:\Program Files\National Instruments\Shared\LabVIEW Run-Time\7.1;C:\Program Files\National Instruments\Shared\MKL'
STAND_EXE="$(sed -n 's/.* stand=\([^ ]*\).*/\1/p' /proc/cmdline)"
STAND_EXE="${STAND_EXE:-LR1_3.exe}"
case "$STAND_EXE" in
    LR*.exe) ;;
    *) echo "Unsupported stand executable: $STAND_EXE" >/dev/console; exit 2 ;;
esac
echo "Launching $STAND_EXE in full x86 guest" >/dev/console
cd "$WINEPREFIX/drive_c/Lab/EXE"
wine "$STAND_EXE" >"/state/${STAND_EXE%.exe}.log" 2>&1 &
while true; do sleep 60; done
