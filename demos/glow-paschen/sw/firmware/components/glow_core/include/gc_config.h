/* Every limit and fixed constant of the controller (DESIGN.md section 5).
 * Defaults of the settable ones are in gc_core.c; the ceilings are here. */
#ifndef GC_CONFIG_H
#define GC_CONFIG_H

#define GC_MAX_SAMPLES      8       /* ADC samples per 1 ms tick (4 kSPS gives 4) */
#define GC_TICK_HZ          1000

/* HV chain */
#define GC_V_MAX            2000.0f /* setpoint ceiling: the DAC's full scale */
#define GC_RATE_MAX         100.0f  /* V/s */
#define GC_V_PER_CTRL       400.0f  /* module gain, V out per V on CTRL */
#define GC_CTRL_FS          5.0f
#define GC_R_SRC_OHM        100e3f  /* module output impedance (23 ms into 0.23 uF) */
#define GC_V_SUSTAIN        300.0f  /* assumed glow sustaining voltage, for the PI start */

/* settable limits: default and ceiling */
#define GC_ILIM_DEF_A       5e-3f
#define GC_ILIM_MAX_A       10e-3f
#define GC_GLOW_S_DEF       60.0f
#define GC_GLOW_S_MAX       300.0f
#define GC_DEION_DEF_S      5.0f
#define GC_RATE_DEF         50.0f
#define GC_SERIES_N_DEF     5
#define GC_SERIES_N_MAX     100
#define GC_GLOW_I_DEF_A     2e-3f

/* arming and supply */
#define GC_VIN_ARM_MIN      23.0f
#define GC_VIN_ARM_MAX      25.0f
#define GC_VIN_MIN          22.0f   /* trip window while armed */
#define GC_VIN_MAX          26.0f
#define GC_VIN_DEB_MS       20
#define GC_VPS_MIN          20.0f   /* VPS counted as present */
#define GC_VPS_WAIT_MS      200     /* VPS must appear within this, else fault vps */
#define GC_DUMP_OPEN_MS     50      /* after VPS appears */
#define GC_CAL_MS           100     /* divider offset averaging */
#define GC_CAL_MAX_V        20.0f   /* offset above this refuses the arm (fault adc) */
#define GC_OUT_SAFE_V       50.0f
#define GC_DUMP_TEST_V      200.0f
#define GC_DUMP_TEST_MS     300

/* ADC and gauge */
#define GC_ADC_STALE_MS     20
#define GC_ADC_GRACE_MS     500
#define GC_PIR_VALID_MIN_V  2.2f
#define GC_PIR_VALID_MAX_V  8.5f
#define GC_PIR_FAULT_MIN_V  0.5f
#define GC_PIR_FAULT_MAX_V  10.2f
#define GC_PIR_DEB_MS       100
#define GC_PIR_FILT_MS      20
#define GC_PIR_PIN_GAIN     10.0f   /* pin volts to gauge volts (9:1 divider) */
#define GC_G2_FS_PA_DEF     10000.0f /* second gauge: Pa at 10 V (assumed) */

/* breakdown detection */
/* 200 uA: a 1 % divider gain mismatch at 2 kV alone reads as about 100 uA */
#define GC_BD_I_A           200e-6f
#define GC_BD_I_N           2       /* samples in a row */
#define GC_BD_DROP          0.15f
#define GC_BD_WIN           80      /* samples: 20 ms at 4 kSPS */
#define GC_BD_MIN_V         100.0f
#define GC_NOBD_HOLD_MS     1000    /* hold at the cap so the plant's lag can fire */

/* over current, tracking */
#define GC_OC_MS            50
#define GC_OC_BLANK_MS      300
#define GC_TRACK_V          100.0f
#define GC_TRACK_MS         500
/* wrong polarity: OUT below -50 V (signed, after polarity) for 20 ms while driven */
#define GC_POL_WRONG_V      50.0f
#define GC_POL_MS           20
/* open OUT divider: ANODE over 100 V while |OUT| under 20 V for 5 ms, or ANODE more
 * than 20 V + 25 % above OUT for 20 ms (OUT can never sit below ANODE: the ballast
 * only drops volts) */
#define GC_DIV_AN_V         100.0f
#define GC_DIV_OUT_V        20.0f
#define GC_DIV_MS           5
#define GC_DIVP_V           20.0f
#define GC_DIVP_FRAC        0.25f
#define GC_DIVP_MS          20
/* calibration settings: SAFE only, narrow windows around the built parts */
#define GC_BALLAST_MIN      180e3f
#define GC_BALLAST_MAX      230e3f
#define GC_DIV_MIN          1800.0f
#define GC_DIV_MAX          2200.0f

/* glow */
#define GC_GLOW_KI          5000.0f /* CTRL volts per ampere-second */
#define GC_GLOW_KP          100.0f  /* CTRL volts per ampere */
#define GC_GLOW_EXT_I_A     50e-6f
#define GC_GLOW_EXT_MS      1000
#define GC_GLOW_BACKSTOP_MS 1000    /* glow_time trip this long past the limit */

/* fill */
#define GC_P_FILL_LIMIT_PA  3000.0f
#define GC_FILL_MS_DEF      50
#define GC_FILL_MS_MAX      200
#define GC_FILL_GAP_DEF_MS  2000
#define GC_FILL_GAP_MIN_MS  1000
#define GC_FILL_MAX_PULSES  50

/* decay */
#define GC_DECAY_V_MAX      1000.0f
#define GC_DECAY_MS         10000
#define GC_DECAY_SETTLE_V   5.0f
#define GC_DECAY_SETTLE_MS  2000

/* host */
#define GC_HOST_LOST_MS     3000
#define GC_STATUS_NOTE      0

/* bursts */
#define GC_RING             256
#define GC_BURST_PRE_MS     50
#define GC_BURST_TOTAL      200

#endif
