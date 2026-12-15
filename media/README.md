# Visuals

Rebuilt from the design sources; scripts in `src/`. Nothing here edits a design file.

- `fusor/`: Blender renders of the CAD in `../fusor/cad/`. The cage mesh is drawn at 50 mm pitch (design: 12.7 mm) so the inside shows.
- `boards/`: KiCad ray-traced views of the boards in `../fusor/pcb/`.

```sh
PYTHONDONTWRITEBYTECODE=1 ~/modules/mech/bin/mech python media/src/export_fusor.py $TMPDIR/stl
heavy timeout 1200 blender -b -P media/src/fusor_stills.py -- $TMPDIR/stl $TMPDIR/stills
heavy timeout 900 media/src/boards.sh $TMPDIR/boards cw-bleeder hv-ballast hv-metering
```
