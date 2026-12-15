# Board day, stage 1 (bare-metal, no Linux)

Bring: the PIC64GX Curiosity Kit, a data-capable USB-C cable, your laptop (driver install needs admin), this repo, the SDK workspace.

1. Install the debug-probe driver from the SDK extension's drivers folder.
2. Connect the board by USB-C. Open Device Manager > Ports and note every COM port.
3. Open a serial terminal at 115200 on each port (PuTTY).
4. In VS Code, open PIC64GX-SDK-Workspace > Run and Debug > debug-PIC64GX.
   Image path: build/secure_amp_plc.elf. Probe: microchip_pic64gx_curiosity.
5. Expect on one port: nominal_v1 PASS, saturated_v3 PASS, ed25519 PASS, plus cycle counts.
6. Save the full output to experiments/board/run1.txt. Record the clock frequency from the user guide.

If nothing prints: try the other COM ports first. If the debugger cannot connect: try load-hss, then paste the error.
