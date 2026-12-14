"""Plant power balance: from fusion power and plasma gain to gross and net electricity, Q_eng.

Every input is a named assumption with its source category:
  [M] measured on a built system, [E] extrapolated from measured, [N] new / design target.
Run: python reactor/plant.py            (prints the ARC check and the default design table)
"""
from dataclasses import dataclass, asdict


@dataclass
class Plant:
    P_fus: float                 # MW, D-T fusion power
    P_aux: float                 # MW absorbed by the plasma (heating + current drive)
    M_blanket: float = 1.2       # [E] blanket energy multiplication on neutron power (FLiBe ~1.1-1.3)
    eta_th: float = 0.40         # [E] thermal-to-electric (Brayton/steam at ~600-650 C outlet)
    eta_aux: float = 0.50        # [M/E] wall-plug efficiency of ICRF heating (~0.5-0.6 measured chains)
    pump_frac: float = 0.025     # [E] coolant pumping as a fraction of thermal power (FLiBe low pressure)
    pump_recovered: float = 0.9  # fraction of pumping power deposited back as heat
    P_cryo: float = 10.0         # MW [E] cryoplant for 20 K HTS coils with neutron heating, ~kW-class at 20 K x ~1000x
    P_magnet_ps: float = 1.0     # MW [E] coil power supplies, joints (HTS: small)
    misc_frac: float = 0.04      # [E] tritium plant, vacuum, controls, buildings as fraction of gross

    def balance(self) -> dict:
        P_n = 0.8 * self.P_fus
        P_alpha = 0.2 * self.P_fus
        P_pump = self.pump_frac * (P_n * self.M_blanket + P_alpha + self.P_aux)
        P_th = P_n * self.M_blanket + P_alpha + self.P_aux + self.pump_recovered * P_pump
        P_gross = self.eta_th * P_th
        P_recirc = (self.P_aux / self.eta_aux + P_pump + self.P_cryo + self.P_magnet_ps
                    + self.misc_frac * P_gross)
        return dict(
            Q_plasma=self.P_fus / self.P_aux if self.P_aux else float("inf"),
            P_thermal=P_th, P_gross=P_gross, P_recirc=P_recirc,
            P_net=P_gross - P_recirc, Q_eng=P_gross / P_recirc,
        )


def fmt(d):
    return ", ".join(f"{k} {v:.1f}" if abs(v) >= 10 else f"{k} {v:.2f}" for k, v in d.items())


if __name__ == "__main__":
    # ARC published (Sorbom 2015): P_fus ~525 MW, ICRF ~39 MW, thermal ~708 MW, gross ~283 MWe, net ~190 MWe.
    arc = Plant(P_fus=525, P_aux=38.6, M_blanket=1.34, eta_th=0.40)
    print("ARC check:", fmt(arc.balance()))
    print("published: P_thermal ~708, P_gross ~283, P_net ~190 MW")
    for pf, pa in ((140, 12.7), (300, 25), (525, 38.6), (1000, 50)):
        print(f"P_fus {pf}, P_aux {pa}:", fmt(Plant(pf, pa).balance()))
