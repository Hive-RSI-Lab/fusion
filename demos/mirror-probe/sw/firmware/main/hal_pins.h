/* Pin map, DESIGN.md section 4 (ESP32-S3).
 * Spectrometer header, not fitted in v1: 40 CLK, 41 ST, 42 EOS, 47 TRG, 48 spare.
 * Spare, to a test header: 18 21 35 36 37.
 * Never use: 0 3 45 46 (strapping), 19 20 (USB), 26-34 (flash), 43 44 (UART0). */
#ifndef HAL_PINS_H
#define HAL_PINS_H

/* inputs */
#define PIN_V24_MON     1   /* ADC1, 24 V through a divider */
#define PIN_VNEG_MON    2   /* ADC1, -55.6 V through an offset divider */
#define PIN_LOOP_OK     4   /* high = lid closed */
#define PIN_DRV_FLAG    7   /* low = OPA455 thermal or current flag */
#define PIN_HWTRIP      8   /* low = the VPROBE comparator has tripped */
#define PIN_MISO        13
#define PIN_ADC_DRDY    14

/* outputs */
#define PIN_NEG_EN      5   /* high turns the -55.6 V converter on (pull-down) */
#define PIN_DRV_EN      6   /* high enables the OPA455 output (pull-down) */
#define PIN_FAULT_CLR   9   /* a high pulse clears the comparator latch */
#define PIN_ADC_CS      10
#define PIN_MOSI        11
#define PIN_SCLK        12
#define PIN_ADC_SYNC_RST 15
#define PIN_DAC_CS      16
#define PIN_ADC_CLKIN   17  /* 8.192 MHz from LEDC */
#define PIN_LED_STATUS  38
#define PIN_LED_FAULT   39

#endif
