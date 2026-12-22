# Linux on PIC64GX1000 (work in progress)

Everything here is about running Linux on the Curiosity Kit and, if possible, beside the bare-metal real-time controller.
Nothing in this folder is claimed until it has a log in `logs/`.

## Verified so far
- An SD card in the kit boots Ubuntu (kernel 6.11.0-8-generic, riscv64) on the serial console (login prompt reached, logged in). Source of the image: unknown (card was in the board).

## Not yet checked
- Core count and ownership (`nproc`, `lscpu`).
- `/sys/class/remoteproc`, `dmesg` for remoteproc/rpmsg/reserved memory.
- Running our bare-metal program beside Linux.
- Linux-to-hart-4 mailbox, update through Linux, timing under Linux load.
