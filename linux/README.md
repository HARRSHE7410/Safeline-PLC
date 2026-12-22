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

## Limitations
This validates native Linux compilation and Ed25519 package verification.
Linux and the real-time controller have NOT yet been demonstrated running
concurrently. Hart isolation, remoteproc, RPMsg and AMP remain future work.
