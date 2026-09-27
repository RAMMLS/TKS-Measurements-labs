#!/bin/bash
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
VM_DIR="$ROOT/.full-vm"
STAND_EXE="${1:-LR1_3.exe}"
case "$STAND_EXE" in
    LR*.exe) ;;
    *) echo "Unsupported stand executable: $STAND_EXE" >&2; exit 2 ;;
esac
kernel=("$VM_DIR"/boot/vmlinuz-*)
initrd=("$VM_DIR"/boot/initrd.img-*)
exec qemu-system-i386 -name "TKS-$STAND_EXE" \
    -accel tcg,thread=multi -cpu max -smp 2 -m 1536 \
    -kernel "${kernel[0]}" -initrd "${initrd[0]}" \
    -append "root=/dev/vda rw console=ttyS0 init=/start_stand_vm.sh net.ifnames=0 stand=$STAND_EXE" \
    -drive "file=$VM_DIR/root.img,format=raw,if=virtio,cache=writeback" \
    -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:6084-:6080 \
    -virtfs "local,path=$ROOT/measurements,mount_tag=results,security_model=none" \
    -virtfs "local,path=$ROOT/scripts,mount_tag=scripts,security_model=none,readonly=on" \
    -display none -serial stdio -monitor none
