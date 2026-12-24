# Visuals

Rebuilt from the design sources; scripts in `src/`. Nothing here edits a design file.

- `fusor/`: Blender renders of the CAD in `../fusor/cad/`. The cage mesh is drawn at 50 mm pitch (design: 12.7 mm) so the inside shows.
- `fusor/fusor_assembly.mp4`: the same CAD assembled in build order. The closing glow is an illustration, not a simulation.
- `reactor/`: tokamak cutaway from the neutronics geometry: a concept at the benchmark point, not the final design. The coil count is drawn for illustration.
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
heavy timeout 900 blender -b -P media/src/reactor_still.py -- $TMPDIR/reactor.json $TMPDIR/reactor.png
ffmpeg -y -i $TMPDIR/reactor.png -vf "drawtext=text='Concept at the benchmark point, not the final design':fontcolor=white@0.8:fontsize=28:x=40:y=h-52" -q:v 2 -map_metadata -1 media/reactor/tokamak_cutaway.jpg
media/src/deck.sh
```
