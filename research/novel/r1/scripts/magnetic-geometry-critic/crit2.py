import numpy as np
e=1.602e-19
Pfus=125e6
# stopping sigma scaling ~ ln(4E/I)/E (Bethe) from 1.2 MeV/u anchor 6e-21 m^2
def sig(Eu):  # MeV/u
    I=15e-6; me_c=0.511
    f=lambda E: np.log(4*E*(0.511/938.27)/I*1)/E   # approximate (2 m_e v^2 / I) ~ 4 E me/mp / I
    return 6e-21*f(Eu)/f(1.2)
n=6e19
for Eu in [1.2,1.5,2.5,3.0]:
    lam=1/(n*sig(Eu)); 
    fa=[1-np.exp(-L/lam) for L in (1.29,1.79)]
    print(f"E={Eu} MeV/u sigma={sig(Eu):.2e} lambda={lam:.2f} m f_abs={fa[0]:.2f}-{fa[1]:.2f}")
print("Q_eng = 0.4*(Pfus+P_inj)/(P_inj/eta)")
for Pabs in [25e6,48e6]:
  for eta in [0.3,0.4,0.6]:
    row=[]
    for fa in [0.25,0.4,0.6,0.9]:
        Pinj=Pabs/fa; row.append(f"{0.4*(Pfus+Pinj)/(Pinj/eta):.2f}")
    print(f"P_abs={Pabs/1e6:.0f} MW eta={eta}: f_abs 0.25/0.4/0.6/0.9 -> {row}")
print("electrode baseline:",0.4*(Pfus+20e6)/(20e6/0.9))
# break-even eta*f_abs for Q_eng=1 at P_abs (ignoring recovered drive heat ~)
for Pabs in [25e6,48e6]:
    # Q=0.4*(Pfus+Pabs/fa)*eta*fa/Pabs =1 -> eta*fa*(Pfus) + eta*Pabs = Pabs/0.4
    # solve for eta*fa assuming eta=0.4 in second term
    for eta in [0.4,0.6]:
        x=(Pabs/0.4-eta*Pabs)/Pfus
        print(f"Q_eng=1 needs eta*f_abs>={x:.2f} (P_abs {Pabs/1e6:.0f} MW, eta {eta}) -> f_abs>={x/eta:.2f}")
# corrected DD power for cusp R=2
n=1e20;V=4/3*np.pi*8;sv=3e-24;E=3.65e6*e
P=0.5*n**2*sv*E*V
print(f"DD fusion power R=2 m sphere n=1e20 T=15 keV: {P/1e6:.2f} MW (sv~3e-24, NRL)")
