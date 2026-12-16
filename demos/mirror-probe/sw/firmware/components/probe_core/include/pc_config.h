/* Every limit and default the probe controller uses, in one place.
 * Volts, amperes, milliseconds. Sources: DESIGN.md section 4 (board) and
 * section 5 (firmware). */
#ifndef PC_CONFIG_H
#define PC_CONFIG_H

/* Sweep driver: DAC80501, 16 bit, 2.5 V full scale; driver out = GAIN * DAC
 * volts + OFFSET. The DAC spans more than a sweep may ask for. */
#define PC_DAC_FULL         65535
#define PC_DAC_FS_V         2.5f
#define PC_DRV_GAIN         29.48f      /* Rf 200k, Rg 26.7k (probe-drv R27) */
#define PC_DRV_OFFSET_V     (-52.47f)
/* The DAC never goes below the -50 V code (0.0838 V). The driver runs out of
 * negative rail near -51.5 V, so this keeps 1.5 V in hand. */
#define PC_DAC_MIN_V        ((-50.0f - PC_DRV_OFFSET_V) / PC_DRV_GAIN)

/* What a sweep may ask for at the driver output. */
#define PC_SET_V_MIN        (-50.0f)
#define PC_SET_V_MAX        (20.0f)
#define PC_V24_FULL         23.3f       /* the 24 V input needed for the whole +20 V */
#define PC_V24_HEADROOM_V   3.3f        /* under that: 19 V, or V24 less this, whichever is lower */
#define PC_SET_V_MAX_LOW24  19.0f

/* Sweep defaults and the bounds `set` enforces. */
#define PC_SWEEP_VSTART     (-50.0f)
#define PC_SWEEP_VSTOP      (20.0f)
#define PC_SWEEP_STEPS      280         /* 0.25 V; the record has steps + 1 points */
#define PC_SWEEP_DWELL_MS   2           /* dwell - 1 ms settle, then 1 ms averaged */
#define PC_SWEEP_N          4
#define PC_STEPS_MIN        10
#define PC_STEPS_MAX        400
#define PC_DWELL_MIN_MS     2
#define PC_DWELL_MAX_MS     20
#define PC_N_MIN            1
#define PC_N_MAX            16
#define PC_PARK_MS          5           /* hold at the start of each sweep and at the park voltage after it */
/* Between sweeps the probe sits at the park voltage, well below the plasma
 * potential, so it draws a little ion current instead of acting as a second
 * anode. `set park` changes it; 0 V is allowed for bench tests. */
#define PC_PARK_V_DEFAULT   (-30.0f)
#define PC_PARK_V_MIN       (-50.0f)
#define PC_PARK_V_MAX       (0.0f)
#define PC_POINTS_MAX       (PC_STEPS_MAX + 1)

/* Trips (DESIGN.md section 5). */
#define PC_I_TRIP_A         8.0e-3f     /* magnitude over this ... */
#define PC_I_TRIP_MS        5           /* ... for this long */
#define PC_VP_LO            (-58.0f)    /* VPROBE window; also the hardware comparator's */
#define PC_VP_HI            (28.0f)
#define PC_RAIL_LO          (-59.0f)    /* VNEG window while the rail is on; nominal -55.6 V */
#define PC_RAIL_HI          (-53.0f)
#define PC_RAIL_DEBOUNCE_MS 3
#define PC_RAIL_SETTLE_MS   20          /* in the window this long before the driver is enabled */
#define PC_RAIL_TIMEOUT_MS  500
#define PC_DRV_FLAG_MS      3           /* driver flag low this long */
#define PC_HOST_LOST_MS     3000        /* in a sweep: trip */
#define PC_HOST_IDLE_MS     10000       /* in READY: back to SAFE, rail and driver off */
#define PC_ADC_STALL_MS     20

/* Current ranges. */
#define PC_I_HIGH_FS_A      12.0e-3f    /* HIGH channel at the ADC's 1.2 V: 0.100 V/mA */
#define PC_I_LOW_FS_A       118.8e-6f   /* LOW channel at 1.2 V: 10.1 mV/uA */
#define PC_LOW_CLAMP_FRAC   0.9f        /* LOW is used while |I| is under this fraction of full scale */
#define PC_I_OVER_A         8.0e-3f     /* flagged 'X' from here: the driver limits at about 9 mA */

/* The VPROBE divider hangs on the probe node, behind the shunt, so its current
 * is in every reading: (V - VMID) / (10 M + 120 k). */
#define PC_VMID_V           1.25f
#define PC_DIV_S            (1.0f / 10.12e6f)

/* Self-test: probe open (glow off). It fits a line to LOW against VPROBE, which
 * is the divider current plus the amplifier offsets, and subtracts that line
 * from every later reading. It passes when the line is the one the board should
 * have and nothing is left over. */
/* The INA149's common-mode error (about 2 uA over the sweep, ~30 nS) lands in
 * the slope, which is stored and subtracted, so the slope bound is wide: 40 nS
 * still catches a 25 Mohm leak. The SMBJ58A's leakage is not a straight line,
 * so the residual bound leaves it 500 nA. */
#define PC_ST_I_MAX_A       500.0e-9f   /* worst distance from the line */
#define PC_ST_SLOPE_TOL_S   40.0e-9f    /* slope against PC_DIV_S; 40 nS is a 25 Mohm leak */
/* The offset is fitted fresh on every run. Worst case on a good board is about
 * 48 uA on both channels (10.75 V of common mode through the four 0.1 %
 * resistors of the HIGH difference stage, plus the INA149 and buffer offsets),
 * so both bounds are 60 uA. LOW still has about +-71 uA of range left. */
#define PC_ST_OFF_MAX_A     60.0e-6f    /* amplifier offset, LOW */
#define PC_ST_OFF_HI_MAX_A  60.0e-6f    /* and HIGH */
#define PC_ST_V_TOL         0.5f
#define PC_ST_STEPS         70          /* 1 V steps over the full range */

/* FAULT_CLR pulse and the time the comparator latch is ignored after it. */
#define PC_CLR_MS           3
#define PC_CLR_GRACE_MS     3

#endif
