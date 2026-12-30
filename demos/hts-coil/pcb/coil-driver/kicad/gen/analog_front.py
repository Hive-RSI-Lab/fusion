"""coil-driver analog_front sheet: coil taps, shunt sense, Hall, REF, RTD.

Blocks (architecture/blocks.md, analog_front):
- Coil taps: COIL_P/CT/N -> 10k series (R303-R305) -> BAV99 clamp to
  +5V_A/GND (D301-D303) -> two INA333 (G = 100, Rg 1.01k 0.1 %).
  U301 = full coil (TAP_P - TAP_N), U302 = half coil (TAP_CT - TAP_N),
  per the parts-phase ADS #1 map (AIN0-AIN2 full, AIN1-AIN2 half).
  INA REF pins on REF_2V5 (REF3325 output, low impedance), the same node
  U303 AIN2 measures, so the INA REF and the ADC return track each other
  (P4 decision; the U505B buffer feeds only the safety thresholds). TAP_SHLD tied to GND here only (R336 0R).
- U303 ADS1220 #1: AIN0 INA1_OUT, AIN1 INA2_OUT, AIN2 REF_2V5, AIN3 HALL.
- U304 ADS1220 #2: AIN0-1 shunt 1, AIN2-3 shunt 2, 1k + 100 nF RC each.
  Both: REFP0/REFN0 = REF_2V5/GND, CLK to GND (internal oscillator),
  47R series on SCLK/DIN/DOUT/CS/DRDY at the ADC.
- U305 REF3325 on +5V_A, 1 uF in, 1 uF out.
- U306 OPA2333 x40 difference amps (4.99k / 200k 0.1 %) on +3V3 through an
  RC branch (R337 10R, C318 1 uF), outputs OC1_AMP/OC2_AMP and through
  1k + 10 nF to I1_MON/I2_MON.
- COIL_FAST = INA1_OUT x 0.6 (10k/15k) + 10 nF; HALL = HALL_RAW x 0.75
  (10k/30k), also on U303 AIN3; VREF_MON = REF_2V5 via 10k.
- U307 MAX31865, 4-wire PT100: RREF 400R 0.1 %, FORCE2 to GND, GND2 to GND1,
  100 nF across RTDIN+/RTDIN-.
- U308 SRV05-4 on RTD_FP/SP/SN/FN (cable ESD), REF pin open.

Pinouts from parts/<lcsc>.json; values from design/calcs.d/analog_front.yaml.
Refdes range 301-399, pwr_base=301.

Rebuild flat: python kicad/gen/analog_front.py OUT_DIR [PROJECT_DIR]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.expanduser("~/modules/pcb-flow/scripts"))

import schlib  # noqa: E402

# ICs: lib_id (footprint and LCSC come from the library symbol)
INA = "aiee:INA333AIDGKR"          # VSSOP-8
ADS = "aiee:ADS1220IPWR"           # C48263, TSSOP-16
REF = "aiee:REF3325AIDBZR"         # C69039, SOT-23-3
OPA = "aiee:OPA2333AIDR"           # C38732, SOIC-8, 2 units
RTD = "aiee:MAX31865ATP+T"         # C118474, TQFN-20 + EP
SRV = "aiee:SRV05-4-P-T7"          # C85364, SOT-23-6 4-line ESD
BAV99 = ("aiee:BAV99,215", "BAV99", "C2500")   # 1 A, 2 K, 3 K/A

# passives: (lib_id, value, LCSC part[, footprint])
R10K = ("aiee:0603WAF1002T5E", "10k", "C25804")
R1K = ("aiee:0603WAF1001T5E", "1k", "C21190")
R2K2 = ("aiee:0603WAF2201T5E", "2.2k", "C4190")
R10 = ("aiee:0603WAF100JT5E", "10", "C22859")
R15K = ("aiee:0603WAF1502T5E", "15k", "C22809")
R30K = ("aiee:0603WAF3002T5E", "30k", "C22984")
R1K01 = ("aiee:RT0603BRD071K01L", "1.01k", "C861188")   # 0.1 %
R4K99 = ("aiee:TC0325B4991T5F", "4.99k", "C2988946")    # 0.1 %
R200K = ("aiee:TD03G2003BT", "200k", "C667179")         # 0.1 %
R400 = ("aiee:PAT0603E4000BST1", "400", "C5841024")     # RREF 0.1 %
R47 = ("aiee:0603WAF470JT5E", "47", "C23182")
R0 = ("aiee:0603WAF0000T5E", "0", "C21189")
C100N = ("aiee:CC0603KRX7R9BB104", "100nF", "C14663")
C1U = ("aiee:CL10A105KB8NNNC", "1uF", "C15849")
C10N = ("aiee:0603B103K500NT", "10nF", "C57112")

INA_EXPECT = {"1": "RG", "2": "VIN-", "3": "VIN+", "4": "V-", "5": "REF",
              "6": "VOUT", "7": "V+", "8": "RG"}
ADS_EXPECT = {"1": "SCLK", "2": "CS", "3": "CLK", "4": "DGND", "5": "AVSS",
              "6": "AIN3", "7": "AIN2", "8": "REFN0", "9": "REFP0",
              "10": "AIN1", "11": "AIN0", "12": "AVDD", "13": "DVDD",
              "14": "DRDY", "15": "DOUT", "16": "DIN"}
OPA_EXPECT = {"1": "OUTA", "2": "INA-", "3": "INA+", "4": "V-",
              "5": "INB+", "6": "INB-", "7": "OUTB", "8": "V+"}
RTD_EXPECT = {"1": "BIAS", "2": "REFIN+", "3": "REFIN-", "4": "ISENSOR",
              "5": "FORCE+", "6": "FORCE2", "7": "RTDIN+", "8": "RTDIN-",
              "9": "FORCE-", "10": "GND2", "11": "SDI", "12": "SCLK",
              "13": "CS", "14": "SDO", "15": "DGND", "16": "GND1",
              "17": "N.C", "18": "DRDY", "19": "DVDD", "20": "VDD",
              "21": "EP"}


def _ads_pins(n: int, ain: dict) -> dict:
    """ADS1220 PW pin -> net; digital lines end on the ADC side of the
    47R series resistors (ADCn_*)."""
    p = f"ADC{n}_"
    pins = {
        "1": p + "SCLK", "2": p + "CS", "3": "GND", "4": "GND", "5": "GND",
        "8": "GND", "9": "REF_2V5", "12": "+5V_A", "13": "+3V3",
        "14": p + "DRDY", "15": p + "DOUT", "16": p + "DIN",
    }
    pins.update(ain)
    return pins


# interface nets (sheets.md) -> hierarchical label shape
HIER = [
    ("COIL_FAST", "output"), ("I1_MON", "output"), ("I2_MON", "output"),
    ("HALL", "output"), ("VREF_MON", "output"),
    # INA2_OUT stays sheet-local (only U302 -> U303 AIN1; no other sheet)
    ("INA1_OUT", "output"),
    ("OC1_AMP", "output"), ("OC2_AMP", "output"),
    ("SPI_MOSI", "input"), ("SPI_SCLK", "input"), ("SPI_MISO", "output"),
    ("CS_ADC1", "input"), ("DRDY_ADC1", "output"),
    ("CS_ADC2", "input"), ("DRDY_ADC2", "output"),
    ("CS_RTD", "input"), ("DRDY_RTD", "output"),
    ("COIL_P", "input"), ("COIL_N", "input"), ("COIL_CT", "input"),
    ("TAP_SHLD", "passive"),
    ("S1_P", "input"), ("S1_N", "input"), ("S2_P", "input"), ("S2_N", "input"),
    ("HALL_RAW", "input"),
    ("RTD_FP", "passive"), ("RTD_FN", "passive"),
    ("RTD_SP", "passive"), ("RTD_SN", "passive"),
]

# global rails: net, power symbol, PWR_FLAG here?  +3V3 and +5V_A are driven
# by power_out LDO pins on the power sheet, REF_2V5 by the REF3325 OUT pin
# (power_out) here. X40_VCC is local: +3V3 through R337, so it needs a flag.
RAILS = [
    ("GND", "power:GND", False),
    ("+3V3", "power:+3V3", False),
    ("+5V_A", "power:+5V", False),
    ("REF_2V5", "power:+2V5", False),
    ("X40_VCC", None, True),
]


def _two_pin(sh, part, ref, at, pins):
    lib_id, value, lcsc = part[:3]
    fp = part[3] if len(part) > 3 else None
    sh.add_component(lib_id, ref, value, at=at, footprint=fp,
                     fields={"LCSC Part": lcsc})
    sh.wire_pins(ref, pins)


def _row(sh, items, x0, y, dx=40.64):
    """Place (part, ref, pins) two-pin parts in a row left to right."""
    for i, (part, ref, pins) in enumerate(items):
        _two_pin(sh, part, ref, (round(x0 + i * dx, 4), y), pins)


def _dec(cap, pin, rail, part):
    return {"cap": cap, "pin": pin, "rail": rail, "value": part[1],
            "lib_id": part[0]}


def _lcsc(sh, *pairs):
    for ref, part in pairs:
        sh.sch.components.get(ref).set_property("LCSC Part", part[2])


def build(project=None) -> schlib.Sheet:
    sh = schlib.Sheet("analog_front",
                      title="coil-driver: analog front end",
                      paper="A2", pwr_base=301, project=project)

    # Three columns: A (x 25-130) coil taps, INAs, dividers, REF3325;
    # B (x 165-280) the two ADS1220s; C (x 315-430) MAX31865 and the x40
    # amps; rails and hierarchical pins at x >= 457.

    # ------------------------------------------------ A: coil taps + clamps
    _row(sh, [
        (R10K, "R303", {"1": "COIL_P", "2": "TAP_P"}),
        (R10K, "R304", {"1": "COIL_CT", "2": "TAP_CT"}),
        (R10K, "R305", {"1": "COIL_N", "2": "TAP_N"}),
    ], 25.4, 30.48)
    # the cable shield's single tie to GND (io only routes TAP_SHLD here)
    _two_pin(sh, R0, "R336", (127.0, 60.96), {"1": "TAP_SHLD", "2": "GND"})
    for i, (ref, net) in enumerate((("D301", "TAP_P"), ("D302", "TAP_CT"),
                                    ("D303", "TAP_N"))):
        sh.add_component(BAV99[0], ref, BAV99[1],
                         at=(round(30.48 + i * 30.48, 4), 60.96),
                         fields={"LCSC Part": BAV99[2]})
        sh.wire_pins(ref, {"1": "GND", "2": "+5V_A", "3": net})

    # ------------------------------------------------ A: INA333 x2
    sh.place_ic_with_decoupling(
        "U301", INA, "INA333", at=(50.8, 106.68), expect=INA_EXPECT,
        pins={"1": "INA1_RGA", "2": "TAP_N", "3": "TAP_P", "4": "GND",
              "5": "REF_2V5", "6": "INA1_OUT", "7": "+5V_A",
              "8": "INA1_RGB"},
        decoupling=[_dec("C301", "7", "+5V_A", C100N)],
        caps_at=(25.4, 137.16), caps_dx=25.4)
    _two_pin(sh, R1K01, "R301", (76.2, 137.16),
             {"1": "INA1_RGA", "2": "INA1_RGB"})
    sh.place_ic_with_decoupling(
        "U302", INA, "INA333", at=(50.8, 175.26), expect=INA_EXPECT,
        pins={"1": "INA2_RGA", "2": "TAP_N", "3": "TAP_CT", "4": "GND",
              "5": "REF_2V5", "6": "INA2_OUT", "7": "+5V_A",
              "8": "INA2_RGB"},
        decoupling=[_dec("C302", "7", "+5V_A", C100N)],
        caps_at=(25.4, 205.74), caps_dx=25.4)
    _two_pin(sh, R1K01, "R302", (76.2, 205.74),
             {"1": "INA2_RGA", "2": "INA2_RGB"})

    # COIL_FAST: INA1_OUT x 0.6 + 10 nF; HALL: HALL_RAW x 0.75; VREF_MON
    _row(sh, [
        (R10K, "R306", {"1": "INA1_OUT", "2": "COIL_FAST"}),
        (R15K, "R307", {"1": "COIL_FAST", "2": "GND"}),
        (C10N, "C313", {"1": "COIL_FAST", "2": "GND"}),
    ], 25.4, 231.14)
    _row(sh, [
        (R10K, "R308", {"1": "HALL_RAW", "2": "HALL"}),
        (R30K, "R309", {"1": "HALL", "2": "GND"}),
        (R10K, "R310", {"1": "REF_2V5", "2": "VREF_MON"}),
    ], 25.4, 251.46)

    # ------------------------------------------------ A: REF3325
    sh.place_ic_with_decoupling(
        "U305", REF, "REF3325", at=(50.8, 284.48),
        expect={"1": "IN", "2": "OUT", "3": "GND"},
        pins={"1": "+5V_A", "2": "REF_2V5", "3": "GND"},
        decoupling=[_dec("C307", "1", "+5V_A", C1U),
                    _dec("C308", "2", "REF_2V5", C1U)],
        caps_at=(25.4, 312.42), caps_dx=25.4)

    # ------------------------------------------------ B: ADS1220 #1
    _row(sh, [
        (R47, "R326", {"1": "SPI_SCLK", "2": "ADC1_SCLK"}),
        (R47, "R327", {"1": "SPI_MOSI", "2": "ADC1_DIN"}),
        (R47, "R328", {"1": "SPI_MISO", "2": "ADC1_DOUT"}),
    ], 165.1, 30.48)
    _row(sh, [
        (R47, "R329", {"1": "CS_ADC1", "2": "ADC1_CS"}),
        (R47, "R330", {"1": "DRDY_ADC1", "2": "ADC1_DRDY"}),
        # CS pull-up: U303 stays deselected while the ESP32 boots
        (R10K, "R338", {"1": "ADC1_CS", "2": "+3V3"}),
    ], 165.1, 50.8)
    sh.place_ic_with_decoupling(
        "U303", ADS, "ADS1220", at=(203.2, 93.98), expect=ADS_EXPECT,
        pins=_ads_pins(1, {"11": "INA1_OUT", "10": "INA2_OUT",
                           "7": "REF_2V5", "6": "HALL"}),
        decoupling=[_dec("C303", "12", "+5V_A", C100N),
                    _dec("C304", "13", "+3V3", C100N)],
        caps_at=(165.1, 137.16), caps_dx=25.4)

    # ------------------------------------------------ B: ADS1220 #2
    _row(sh, [
        (R47, "R331", {"1": "SPI_SCLK", "2": "ADC2_SCLK"}),
        (R47, "R332", {"1": "SPI_MOSI", "2": "ADC2_DIN"}),
        (R47, "R333", {"1": "SPI_MISO", "2": "ADC2_DOUT"}),
    ], 165.1, 165.1)
    _row(sh, [
        (R47, "R334", {"1": "CS_ADC2", "2": "ADC2_CS"}),
        (R47, "R335", {"1": "DRDY_ADC2", "2": "ADC2_DRDY"}),
        (R10K, "R339", {"1": "ADC2_CS", "2": "+3V3"}),
    ], 165.1, 185.42)
    sh.place_ic_with_decoupling(
        "U304", ADS, "ADS1220", at=(203.2, 228.6), expect=ADS_EXPECT,
        pins=_ads_pins(2, {"11": "ADC2_AIN0", "10": "ADC2_AIN1",
                           "7": "ADC2_AIN2", "6": "ADC2_AIN3"}),
        decoupling=[_dec("C305", "12", "+5V_A", C100N),
                    _dec("C306", "13", "+3V3", C100N)],
        caps_at=(165.1, 271.78), caps_dx=25.4)
    # shunt RC: 2.2k per leg (fault current under 10 mA with AVDD dead, u304_dc), 100 nF differential
    _row(sh, [
        (R2K2, "R311", {"1": "S1_P", "2": "ADC2_AIN0"}),
        (R2K2, "R312", {"1": "S1_N", "2": "ADC2_AIN1"}),
        (C100N, "C314", {"1": "ADC2_AIN0", "2": "ADC2_AIN1"}),
    ], 165.1, 292.1)
    _row(sh, [
        (R2K2, "R313", {"1": "S2_P", "2": "ADC2_AIN2"}),
        (R2K2, "R314", {"1": "S2_N", "2": "ADC2_AIN3"}),
        (C100N, "C315", {"1": "ADC2_AIN2", "2": "ADC2_AIN3"}),
    ], 165.1, 312.42)

    # ------------------------------------------------ C: MAX31865
    # CS pull-up: U307 stays deselected while the ESP32 boots
    _two_pin(sh, R10K, "R340", (317.5, 30.48), {"1": "CS_RTD", "2": "+3V3"})
    sh.place_ic_with_decoupling(
        "U307", RTD, "MAX31865", at=(355.6, 76.2), expect=RTD_EXPECT,
        pins={"1": "RTD_BIAS", "2": "RTD_BIAS", "3": "RTD_ISENSE",
              "4": "RTD_ISENSE", "5": "RTD_FP", "6": "GND", "7": "RTD_SP",
              "8": "RTD_SN", "9": "RTD_FN", "10": "GND", "11": "SPI_MOSI",
              "12": "SPI_SCLK", "13": "CS_RTD", "14": "SPI_MISO",
              "15": "GND", "16": "GND", "17": "NC", "18": "DRDY_RTD",
              "19": "+3V3", "20": "+3V3", "21": "GND"},
        decoupling=[_dec("C310", "20", "+3V3", C100N),
                    _dec("C311", "19", "+3V3", C100N)],
        caps_at=(317.5, 132.08), caps_dx=25.4)
    _row(sh, [
        (R400, "R325", {"1": "RTD_BIAS", "2": "RTD_ISENSE"}),
        (C100N, "C312", {"1": "RTD_SP", "2": "RTD_SN"}),
    ], 368.3, 132.08)
    # RTD cable ESD (P8, check_esd): SRV05-4 steering array on all four
    # lines. Pin 5 (REF, the internal TVS cathode) is left open: the TVS
    # still clamps through the steering diodes, and no +3V3 cap or route
    # is needed. SRV05-4 DS 05150.R16 p1: 1 I/O1, 2 GND, 3 I/O2, 4 I/O3,
    # 5 REF, 6 I/O4.
    sh.add_component(SRV, "U308", "SRV05-4", at=(401.32, 76.2),
                     fields={"LCSC Part": "C85364"})
    sh.wire_pins("U308", {"1": "RTD_FP", "2": "GND", "3": "RTD_SP",
                          "4": "RTD_SN", "5": "NC", "6": "RTD_FN"})

    # ------------------------------------------------ C: OPA2333 x40 amps
    # difference amp: S_N -> 4.99k -> -IN, 200k -IN..OUT;
    #                 S_P -> 4.99k -> +IN, 200k +IN..GND
    sh.place_ic_with_decoupling(
        "U306", OPA, "OPA2333", at=(342.9, 177.8), expect=OPA_EXPECT,
        pins={"1": "OC1_AMP", "2": "X40A_INN", "3": "X40A_INP", "4": "GND",
              "5": "X40B_INP", "6": "X40B_INN", "7": "OC2_AMP",
              "8": "X40_VCC"},
        decoupling=[_dec("C309", "8", "X40_VCC", C100N)],
        caps_at=(317.5, 210.82), caps_dx=25.4)
    _row(sh, [
        (R10, "R337", {"1": "+3V3", "2": "X40_VCC"}),
        (C1U, "C318", {"1": "X40_VCC", "2": "GND"}),
    ], 342.9, 210.82)
    _row(sh, [
        (R4K99, "R315", {"1": "S1_N", "2": "X40A_INN"}),
        (R200K, "R316", {"1": "X40A_INN", "2": "OC1_AMP"}),
        (R4K99, "R317", {"1": "S1_P", "2": "X40A_INP"}),
        (R200K, "R318", {"1": "X40A_INP", "2": "GND"}),
    ], 317.5, 236.22)
    _row(sh, [
        (R1K, "R323", {"1": "OC1_AMP", "2": "I1_MON"}),
        (C10N, "C316", {"1": "I1_MON", "2": "GND"}),
    ], 317.5, 256.54)
    _row(sh, [
        (R4K99, "R319", {"1": "S2_N", "2": "X40B_INN"}),
        (R200K, "R320", {"1": "X40B_INN", "2": "OC2_AMP"}),
        (R4K99, "R321", {"1": "S2_P", "2": "X40B_INP"}),
        (R200K, "R322", {"1": "X40B_INP", "2": "GND"}),
    ], 317.5, 281.94)
    _row(sh, [
        (R1K, "R324", {"1": "OC2_AMP", "2": "I2_MON"}),
        (C10N, "C317", {"1": "I2_MON", "2": "GND"}),
    ], 317.5, 302.26)

    _lcsc(sh, ("C301", C100N), ("C302", C100N), ("C303", C100N),
          ("C304", C100N), ("C305", C100N), ("C306", C100N),
          ("C307", C1U), ("C308", C1U), ("C309", C100N),
          ("C310", C100N), ("C311", C100N))

    # ------------------------------------------------ rails + hier pins
    y = 30.48
    for net, sym, flag in RAILS:
        sh.power_flag(net, at=(457.2, y), sym=sym, flag=flag)
        y += 12.7
    for i, (net, shape) in enumerate(HIER):
        col, row = divmod(i, 16)
        sh.hier_pin(net, shape=shape,
                    at=(495.3 + col * 55.88, 30.48 + row * 7.62))
    return sh


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out_dir = Path(argv[0]) if argv else Path(__file__).resolve().parents[1]
    project = argv[1] if len(argv) > 1 else None
    try:
        sh = build(project)
        path = sh.save(out_dir)
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"script": "gen.analog_front", "status": "error",
                          "error": f"{type(exc).__name__}: {exc}"}))
        return 2
    print(json.dumps({"script": "gen.analog_front", "status": "pass",
                      "sheet": str(path),
                      "hier_pins": sorted(sh.hier_pins),
                      "decoupling": len(sh.decoupling)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
