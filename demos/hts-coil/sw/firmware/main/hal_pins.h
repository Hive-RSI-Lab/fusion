/* ESP32-S3-WROOM-1 pins on the coil-driver board. The same map is in
 * DESIGN.md 3.3 and the board's netlist (fw pins checks it): change all three. */
#ifndef HAL_PINS_H
#define HAL_PINS_H

/* analog, all on ADC1 */
#define ADC_CH_COIL_FAST    0   /* GPIO1: full in-amp output x0.6 */
#define ADC_CH_I1_MON       1   /* GPIO2: shunt 1 x40 (spare; feeds the OC comparator) */
#define ADC_CH_I2_MON       3   /* GPIO4: shunt 2 x40 (spare) */
#define ADC_CH_HALL         4   /* GPIO5: Hall node, after the 0.75 divider */
#define ADC_CH_NTC_HS       5   /* GPIO6 */
#define ADC_CH_VBAT         6   /* GPIO7 */
#define ADC_CH_VREF_MON     7   /* GPIO8 */

/* SPI2: both ADS1220 and the MAX31865 */
#define PIN_DRDY_ADC1       9
#define PIN_CS_ADC1         10
#define PIN_MOSI            11
#define PIN_SCLK            12
#define PIN_MISO            13
#define PIN_CS_RTD          14
#define PIN_DRDY_RTD        21
#define PIN_CS_ADC2         35
#define PIN_DRDY_ADC2       36

/* I2C: the setpoint DAC */
#define PIN_SDA             17
#define PIN_SCL             18

#define PIN_WDOG_KICK       15  /* toggle; the board's monostable trips after ~50 ms */
#define PIN_TRIP_REQ        16  /* high = trip; pulled up on the board */
#define PIN_SW_SENSE        37  /* high = series switch gate on */
#define PIN_TRIP_SENSE      38  /* high = latch tripped */
#define PIN_HEATER_EN1      39  /* high = heater on */
#define PIN_FAN_PWM         40  /* high = fan PWM line pulled low: inverted duty */
#define PIN_CMP_OT          41  /* open drain, low = heatsink hot or NTC open */
#define PIN_LOOP_OK         42  /* high = key and lid loop closed */
#define PIN_CMP_COIL        47  /* open drain, low = coil voltage out of window */
#define PIN_CMP_OC          48  /* open drain, low = shunt over current */

#endif
