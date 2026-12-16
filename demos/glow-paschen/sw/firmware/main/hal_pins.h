/* Pin map, DESIGN.md 4.3. Spare: 35 36 37 40 41 42 47 48 on the ESP32-S3-WROOM-1-N8
 * (no PSRAM) this board uses. On modules with octal PSRAM (R8, R16V) 35 36 37 carry
 * the PSRAM bus and are not usable: spare there is only 40 41 42 47 48.
 * Never use: 0 3 45 46 (strapping), 19 20 (USB), 26-34 (flash/PSRAM), 43 44 (UART0). */
#ifndef HAL_PINS_H
#define HAL_PINS_H

/* inputs */
#define PIN_VIN_MON     1   /* ADC1 */
#define PIN_VPS_MON     2   /* ADC1 */
#define PIN_LOOP_OK     4   /* high = loop closed */
#define PIN_WDOG_OK     9   /* high while the watchdog is being kicked */
#define PIN_MISO        13
#define PIN_ADC_DRDY    14

/* outputs */
#define PIN_DUMP_EN     5   /* high = dump open (needs WDOG_OK and VPS) */
#define PIN_ARM_EN      6   /* high = relay closed (needs WDOG_OK) */
#define PIN_SDN_HOLD    7   /* pull-up: high holds the module off; driven low to run */
#define PIN_WDOG_KICK   8
#define PIN_ADC_CS      10
#define PIN_MOSI        11
#define PIN_SCLK        12
#define PIN_ADC_SYNC_RST 15
#define PIN_DAC_CS      16
#define PIN_SOL1_EN     17
#define PIN_SOL2_EN     18
#define PIN_BUZZER      21
#define PIN_LED_ARMED   38
#define PIN_LED_FAULT   39

#endif
