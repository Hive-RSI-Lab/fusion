# H2 report: coil-driver (schematic)

- **What is done.** The schematic is complete and passes ERC with 0 errors and 0 warnings. 290 components, 185 nets, six sheets.
- **Simulation.** 22 benches cover the two current loops, the boost and regulators, the coil window, the overcurrent and overtemperature trips, and the sense filters. No error bound fails.
- **Trip points.**
  - Coil voltage: between 9.5 and 10 mV.
  - Overcurrent: 71.9 mV per shunt, which is 48 A per channel.
  - Board temperature: 78.3 to 79.9 C.
- **Reviews.** Two independent reviews. The one error and all warnings are fixed or answered.
- **Cost.** $58.47 per board at quantity 5 from the P3 quote. Parts added in P4 are not in that figure; the P10 quote replaces it.
- **Known limits.**
  - An R104 short or an open boost FB pin still lets +12V run away.
  - The 47 uF VBUS bulk is over the USB 10 uF attach limit.
  - A 3 A USB-C supply is needed to run the fan and the heater together.
- **Questions.** None. Signed off by the board agent under the lab's "build everything, don't ask" rule. No person reviewed this checkpoint.
