# Does the (n, T) grid step hide a pass?

Written by `scan/what_if.py grid`. The machines nearest the gate and those with the highest nominal Q_eng, POPCON re-run on a finer and hotter grid: density in steps of 0.0125 of the Greenwald density (scan: 0.035) and temperature in steps of 0.5 keV up to 40 keV (scan: 1 keV up to 30). Same gate, same limits.

| machine | highest nominal Q_eng, scan grid (IPB98 / 2026 fit) | same, fine grid | closest design on the fine grid | nominal Q_eng | adverse Q_eng, loads held | n, T of the nominal points | passes on both |
|---|---|---|---|---|---|---|---|
| PT R10.0 B8.0 q*2.6 | 2.93 / none | 2.94 / 2.99 | pulsed 75 MW | 2.94 / 2.99 | 2.19 / 2.71 | 7.0, 25.0 / 6.2, 38.5 | 0 |
| PT R10.0 B10.0 q*3.36 | 2.92 / none | 2.92 / 2.92 | pulsed 75 MW | 2.92 / 2.92 | 2.34 / 2.54 | 6.8, 25.0 / 6.2, 36.5 | 0 |
| PT R8.5 B9.0 q*3.0 | 2.55 / 2.92 | 2.93 / 2.92 | pulsed 50 MW | 2.93 / 2.92 | 1.96 / 2.55 | 8.2, 20.5 / 7.1, 30.0 | 0 |
| PT R7.0 B9.0 q*3.0 | 2.83 / 2.79 | 2.89 / 2.91 | pulsed 75 MW | 2.89 / 2.91 | 1.10 / 1.13 | 10.6, 16.0 / 8.6, 22.0 | 0 |
| PT R8.0 B9.0 q*3.0 | 2.87 / 2.78 | 2.88 / 2.92 | pulsed 50 MW | 2.88 / 2.92 | 1.71 / 1.90 | 8.6, 19.0 / 7.5, 27.5 | 0 |
| PT R7.0 B12.0 q*3.36 | 2.91 / none | 2.88 / 2.85 | pulsed 50 MW | 2.88 / 2.85 | 2.52 / 2.54 | 8.8, 22.0 / 7.6, 33.0 | 0 |
| PT R9.5 B9.0 q*3.36 | 2.86 / 2.79 | 2.85 / 2.98 | pulsed 50 MW | 2.85 / 2.91 | 1.50 / 1.52 | 7.5, 20.0 / 6.7, 27.5 | 0 |
| PT R6.5 B9.0 q*2.6 | 2.81 / 2.75 | 2.84 / 2.87 | pulsed 30 MW | 2.84 / 2.87 | 1.95 / 2.20 | 10.2, 18.0 / 8.4, 28.0 | 0 |
| PT R10.0 B7.0 q*2.6 | 2.47 / 2.92 | 2.84 / 2.97 | pulsed 75 MW | 2.84 / 2.97 | 1.38 / 1.91 | 7.8, 20.5 / 6.7, 30.0 | 0 |
| PT R9.5 B7.0 q*2.6 | 2.70 / 2.89 | 2.81 / 2.94 | pulsed 75 MW | 2.81 / 2.94 | 1.36 / 1.63 | 7.5, 19.0 / 7.0, 28.0 | 0 |
| PT R8.5 B10.0 q*3.36 | 2.71 / 2.76 | 2.80 / 2.94 | pulsed 75 MW | 2.80 / 2.94 | 1.89 / 2.36 | 8.3, 21.0 / 7.2, 29.5 | 0 |
| PT R7.5 B11.0 q*3.36 | 2.80 / 2.86 | 2.79 / 2.88 | pulsed 50 MW | 2.79 / 2.88 | 2.39 / 2.60 | 8.8, 21.0 / 7.1, 30.0 | 0 |
| PT R8.0 B9.0 q*3.36 | 2.76 / 2.84 | 2.79 / 2.86 | pulsed 100 MW | 2.79 / 2.86 | 0.98 / 0.95 | 9.1, 16.0 / 8.6, 21.0 | 0 |
| PT R8.0 B10.0 q*3.36 | 2.39 / 2.91 | 2.78 / 2.94 | pulsed 50 MW | 2.78 / 2.94 | 1.69 / 1.73 | 8.9, 19.5 / 7.6, 27.0 | 0 |
| PT R9.0 B7.0 q*2.6 | 2.72 / 2.83 | 2.78 / 2.87 | pulsed 75 MW | 2.78 / 2.87 | 1.10 / 1.37 | 8.7, 18.0 / 7.4, 26.0 | 0 |
| PT R7.5 B10.0 q*3.36 | 2.76 / 2.73 | 2.77 / 2.90 | pulsed 50 MW | 2.77 / 2.90 | 1.33 / 1.16 | 9.6, 18.0 / 8.1, 24.5 | 0 |
| PT R9.0 B9.0 q*3.36 | 2.73 / 2.73 | 2.76 / 2.91 | pulsed 75 MW | 2.76 / 2.91 | 1.22 / 1.31 | 8.5, 19.0 / 7.4, 25.5 | 0 |
| PT R8.5 B8.0 q*3.0 | 2.69 / 2.91 | 2.75 / 2.89 | pulsed 75 MW | 2.75 / 2.89 | 0.99 / 1.02 | 9.1, 17.0 / 7.9, 23.0 | 0 |
| PT R10.0 B8.0 q*3.0 | 2.67 / 2.73 | 2.73 / 2.91 | pulsed 100 MW | 2.73 / 2.91 | 1.42 / 1.81 | 7.7, 21.0 / 6.6, 29.5 | 0 |
| PT R9.0 B8.0 q*3.0 | 2.71 / 2.92 | 2.68 / 2.93 | pulsed 50 MW | 2.68 / 2.93 | 1.26 / 1.08 | 7.5, 18.0 / 7.2, 25.0 | 0 |
| PT R8.0 B7.0 q*2.6 | 2.37 / 2.95 | 2.60 / 2.93 | pulsed 100 MW | 2.57 / 2.93 | 0.86 / 0.99 | 9.6, 15.5 / 8.5, 21.0 | 0 |
| PT R7.5 B9.0 q*3.36 | 2.54 / 2.96 | 2.59 / 2.98 | pulsed 150 MW | 2.50 / 2.81 | 0.83 / 0.93 | 9.8, 15.0 / 8.8, 18.0 | 0 |

Designs passing on both scalings: 0 on the scan grid, 0 on the fine grid, over 25 machines (machines with no point inside the limits on the fine grid are left out of the table).

"none": no operating point inside the plasma limits on that grid. Under the 2026 fit these machines are over-ignited or outside the limits at every point up to 30 keV; their only points sit at 33 to 39 keV.
