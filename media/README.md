# Visuals

Rebuilt from the design sources; scripts in `src/`. Nothing here edits a design file.

- `fusor/`: Blender renders of the CAD in `../fusor/cad/`. `src/workshop.py` draws what the CAD leaves out: bolts, the backing pump, cords, hoses and the room.
- `fusor/fusor_assembly.mp4`: the same scene, put together in build order.
- `reactor/tokamak_hall.jpg`: Blender render of our closest power plant design. `src/export_reactor.py` writes out every layer between the plasma and the coils. The number of coils and everything outside them (ring coils, solenoid, legs, pipes and the hall) is drawn by hand.
- `deck/fusion-lab.pdf`: 8 slides with the same words and numbers as the site. Each slide links the files they come from. `src/deck.sh` builds it from `src/deck.py`.
- `boards/`: KiCad ray-traced views of the fusor's four boards, from above (`_top`) and in 3D (`_3d`). `boards.sh` crops each 3D view and centres it on white. It reads `../fusor/pcb/`, which isn't in this repo yet, so run it in a checkout that has the board files.
- `progress/`: pictures for the site's Progress section.
  - `w7x.jpg` is the plasma and magnets of W7-X. The plasma edge is from [DESC](https://github.com/PlasmaControl/DESC) and the magnets from [simsopt](https://github.com/hiddenSymmetries/simsopt), both MIT licensed. The magnets are drawn as round bars, and those on the front two fifths of the ring are left off.
  - `neutrons.png` is cropped from `../reactor/neutronics/figures/bae2022_fast_flux.png`.
  - `first_fusor.jpg` is cropped from the fusor picture of 14 December (`git show e451560:media/fusor/fusor_machine.jpg`).
- `demos/`: Blender renders of the experiments' CAD in `../demos/`. `VIEWS` in `src/demo_stills.py` lists the parts left out so the inside shows.

The scripts for stills save a `.blend` file. The graphics card draws it in a second step, and the picture goes into `media/` as a JPEG under 400 KB. `blender` below has to be an official build.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_fusor.py $TMPDIR/stl
draw() { blender -b --factory-startup $1.blend -o $1_#### -f 1 -- --cycles-device OPTIX; }
blender -b --factory-startup -P media/src/fusor_stills.py -- $TMPDIR/stl $TMPDIR/stills
for s in machine chamber cage cutaway; do draw $TMPDIR/stills/fusor_$s; done
heavy timeout 900 media/src/boards.sh $TMPDIR/boards controller cw-bleeder hv-ballast hv-metering
for d in glow-paschen hts-coil mirror-probe; do
    PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_demo.py $d $TMPDIR/demo/$d
    blender -b --factory-startup -P media/src/demo_stills.py -- $d $TMPDIR/demo/$d $TMPDIR/demo/$d.blend
    draw $TMPDIR/demo/$d
done
media/src/fusor_video.sh $TMPDIR/stl $TMPDIR/film media/fusor/fusor_assembly.mp4
PYTHONDONTWRITEBYTECODE=1 .envs/openmc/bin/python media/src/export_reactor.py $TMPDIR/reactor.json
blender -b --factory-startup -P media/src/reactor_still.py -- $TMPDIR/reactor.json $TMPDIR/reactor.blend 1920 1080 192
draw $TMPDIR/reactor   # goes to media/reactor/tokamak_hall.jpg
python media/src/export_w7x.py $TMPDIR/w7x.json   # needs desc-opt and simsopt
heavy timeout 400 python media/src/w7x_still.py $TMPDIR/w7x.json media/progress/w7x.jpg 1320
media/src/deck.sh
```
