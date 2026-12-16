# probe-drv power tree

```
J_PWR 24 V ─ F1 1.1 A PTC ─ AO3401A reverse FET ─ SMBJ24A ─ +24V
  +24V ─ LMR16030 buck (FB 56.2k/10k) ─ +5V (4.97 V)
  │        +5V ─ LDL1117S33R ─ +3V3
  │        +5V ─ REF5025 ─ VREF (2.500 V) ─ 10k/10k + OPA4388 follower ─ VMID (1.250 V)
  │        +5V ─ DAC80501 VDD, spectrometer header
  +24V ─ LM5164 inverting buck-boost (EN from NEG_EN via MMBT3904/MMBTA92) ─ VNEG_RAW ─ 10 Ω ─ VNEG (−55.6 V)
  +24V ─ 470 Ω + BZT52C27 ─ V12_IN ─ CJ78L12 ─ +12V_REF (INA149 REF, HIGH amp reference input; 4.7k load)
```

| Rail | Volts | Load (est.) | Source | Notes |
|---|---|---|---|---|
| +24V | 24 | ≈ 0.15 A | input | OPA455 V+ (×2), INA149, CJ78L12, both converters |
| VNEG | −55.6 | ≈ 30 mA (OPA455 Iq ≈ 2 × 3 mA + 10 mA drive + bleed) | LM5164 | off at reset; firmware window on VNEG_MON (DESIGN.md §5 sets the numbers) |
| +5V | 4.97 | ≈ 50 mA (+ 100 mA header budget) | LMR16030 | |
| +3V3 | 3.3 | ≈ 0.4 A peak (ESP32 Wi-Fi off) | LDL1117 (1.2 A) | |
| VREF | 2.500 | ≈ 0.6 mA | REF5025 | sweep offset (9.53k), thresholds, VMID, VNEG_MON |
| VMID | 1.250 | µA | OPA4388 | ADC N inputs, divider bottoms |
| +12V_REF | 12 | 2.6 mA | CJ78L12 | the INA149's REF; the HIGH amp subtracts the same node |

No rail exceeds 60 V DC: the largest potential difference on the board in normal use is
+24 V to −55.6 V = 79.6 V *between* rails, each rail within 60 V of ground (SELV per safety.md).
