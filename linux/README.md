# SafeLine-PLC Linux on PIC64GX1000

## Hardware and OS
- Board: PIC64GX1000 Curiosity Kit
- OS: Ubuntu Linux
- Kernel: 6.11.0-8-generic
- Architecture: riscv64
- Compiler: GCC 14.2.0

## Native Linux verifier
Compiled on the board from:
- firmware/crypto/verify_pkg.c
- firmware/crypto/monocypher.c
- firmware/crypto/monocypher-ed25519.c

## Board test results

| Test | Expected | Result |
|---|---|---|
| Valid signed package | Accept | PASS |
| Tampered payload | Reject, exit 14 | PASS |
| Wrong signer | Reject, exit 15 | PASS |
| Replayed version | Reject, exit 16 | PASS |

Total: 4/4 PASS.

## Evidence
- validation.log: board environment and test output.
- test_verifier.py: reproducible package test harness.

## Reproduction
Compile from firmware/crypto:

    gcc -std=c11 -O2 -Wall -Wextra -I. verify_pkg.c monocypher.c monocypher-ed25519.c -o ~/safeline-linux/verify_pkg

Run from repository root:

    python3 ~/safeline-linux/test_verifier.py

## Inspection of the supplied Ubuntu image (verified on the board)
- Ubuntu 24.10 (Oracular, development branch), kernel 6.11.0-8-generic, riscv64.
- Linux owns all 4 U54 cores (`nproc` = 4; `lscpu`: 4x sifive,u54-mc).
- `/sys/class/remoteproc` is empty; `dmesg` shows no remoteproc or rpmsg lines (only `hss-buffer` and `mmode_resv0` reserved memory).
- So this image cannot run a bare-metal controller beside Linux.
- Microchip's AMP image (Linux on harts 1-3, program on hart 4) is the intended route; not yet booted.
- Log: `logs/01-inspection.txt` (dmesg and os-release output only).

## Limitations
This validates native Linux compilation and Ed25519 package verification.
Linux and the real-time controller have NOT yet been demonstrated running
concurrently. Hart isolation, remoteproc, RPMsg and AMP remain future work.
