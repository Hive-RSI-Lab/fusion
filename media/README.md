# Visuals

Rebuilt from the design sources; scripts in `src/`. Nothing here edits a design file.

- `fusor/`: Blender renders of the CAD in `../fusor/cad/`. The cage mesh is drawn at 50 mm pitch (design: 12.7 mm) so the inside shows.
- `fusor/fusor_assembly.mp4`: the same CAD assembled in build order. The closing glow is an illustration, not a simulation.
- `reactor/tokamak_hall.jpg`: Blender render of our closest power plant design. `src/export_reactor.py` writes out every layer between the plasma and the coils. The number of coils and everything outside them (ring coils, solenoid, legs, pipes and the hall) is drawn by hand.
- `deck/fusion-lab.pdf`: 8-slide overview; each number names its repo file. Built from `src/deck.html`.
- `boards/`: KiCad ray-traced views of the fusor's four boards, from above (`_top`) and in 3D (`_3d`). `boards.sh` crops each 3D view and centres it on white. It reads `../fusor/pcb/`, which isn't in this repo yet, so run it in a checkout that has the board files.
- `demos/`: Blender renders of the experiments' CAD in `../demos/`. `VIEWS` in `src/demo_stills.py` lists the parts left out so the inside shows.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_fusor.py $TMPDIR/stl
heavy timeout 1200 blender -b -P media/src/fusor_stills.py -- $TMPDIR/stl $TMPDIR/stills
heavy timeout 900 media/src/boards.sh $TMPDIR/boards controller cw-bleeder hv-ballast hv-metering
for d in glow-paschen hts-coil mirror-probe; do
    PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_demo.py $d $TMPDIR/demo/$d
    heavy timeout 900 blender -b -P media/src/demo_stills.py -- $d $TMPDIR/demo/$d $TMPDIR/demo/$d.png   # then save it as a jpg in media/demos
done
media/src/fusor_video.sh $TMPDIR/stl $TMPDIR/frames media/fusor/fusor_assembly.mp4   # queues its own heavy jobs
PYTHONDONTWRITEBYTECODE=1 .envs/openmc/bin/python media/src/export_reactor.py $TMPDIR/reactor.json
heavy blender -b --factory-startup -P media/src/reactor_still.py -- $TMPDIR/reactor.json $TMPDIR/reactor.blend 1920 1080 192
blender -b --factory-startup $TMPDIR/reactor.blend -o $TMPDIR/reactor_#### -f 1 -- --cycles-device OPTIX   # then save it as media/reactor/tokamak_hall.jpg, under 400 KB
media/src/deck.sh
```
