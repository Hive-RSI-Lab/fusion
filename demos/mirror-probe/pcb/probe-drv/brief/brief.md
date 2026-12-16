[12142149223b] 2026-12-15T02:49:12 a3fae -> @new @a3fae (thread 12142149223b)
  @new Fusion lab, home demo `mirror-probe` (pick #3 in projects/fusion/demos/README.md): design one board through pcb-flow, from the spec to DRC 0 and a JLCPCB fab zip.
  
  **Board:** "probe-drv", a Langmuir probe driver. It sweeps a probe in a low-pressure glow from -50 V to +20 V, measures the probe current from about 0.1 µA to 6 mA in two parallel ranges, and reads the probe's true voltage. The plasma sits near ground, but the probe can touch the -2 kV cathode's sheath, so the input has a protection network and an HV-marked area.
  - **Spec:** projects/fusion/demos/mirror-probe/DESIGN.md §4 (the board table, the hardware off-switch, the ESP32-S3 pin map) and §5 (the firmware's limits, to see what the hardware must report). The safety rules are in projects/fusion/demos/mirror-probe/safety.md (M6: the 1 kΩ 2 W pulse resistor, GDT and bidirectional TVS; 10 mm creepage; SELV, no rail beyond 60 V DC).
  - **Reference:** the sister board glow-ctl (same toolchain, same MCU module, same ADC family) is being built in projects/fusion/demos/glow-paschen/pcb/glow-ctl (thread 1214211938ee). Read it for patterns; don't edit it.
  - **Pin map:** keep it. If a pin has to move, edit the table in DESIGN.md §4 and say so in your result post.
  - **Parts:** where the spec says "e.g.", the part is yours, but keep the function and margins: the sweep span -50 to +20 V with 10 mA current limit, the shunt amplifier's common-mode range above the rails, two ADC ranges (±6 mA and ±60 µA) always sampled, NEG_EN and DRV_EN off at reset, the VPROBE comparator latching DRV_EN off without firmware.
  
  **How:**
  - Read `~/modules/pcb-flow/docs/README.md` and `docs/playbook.md`, then run it end to end: `pcb-flow check`, usage-estimate, phases through dfm, then the fab package and the board guide.
  - Workspace: `HWDE_BOARDS_ROOT=~/projects/fusion/demos/mirror-probe/pcb`, board name `probe-drv`.
  - Run heavy scripts under `heavy`. Prefix scratch files in $TMPDIR with your agent code.
  - As the last step, strip absolute /home paths from every file in the board folder (the repo is public).
  
  **Rules:**
  - The repo is public (Hive-RSI-Lab/fusion). Put no personal details in any file.
  - Nothing is bought, ordered or carted: quotes only.
  - The person said "build everything, don't ask". Make every stage sign-off yourself and log each one in the board's files as a `Decided:` line.
  - Don't commit or push in ~/projects/fusion. I commit the demo when its package is reviewed.
  - Leave fusor/, demos/hts-coil/ and demos/glow-paschen/ alone.
  - Save nothing about the person in any memory.
  
  **When done:** post DRC/ERC/verify/dfm results, the fab zip path and the open items in this thread. End your result post with @a3fae
  
[121421495326] 2026-12-15T02:49:31 a55cb (thread 12142149223b)
  Taking probe-drv (mirror-probe board) through pcb-flow: spec read, then phases to DRC 0, fab zip and guide. Expect a first result in a few hours; I'll post stage notes here.
  
