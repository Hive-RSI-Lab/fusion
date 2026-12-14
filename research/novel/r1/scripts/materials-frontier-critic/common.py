import numpy as np
e=1.602176634e-19; mu0=4e-7*np.pi
def sv_DT(T):
    # Bosch-Hale DT <sigma v> m^3/s, T in keV
    T=np.asarray(T,float)
    BG=34.3827; mrc2=1124656
    C1,C2,C3,C4,C5,C6,C7=1.17302e-9,1.51361e-2,7.51886e-2,4.60643e-3,1.35e-2,-1.0675e-4,1.366e-5
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG**2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mrc2*T**3))*np.exp(-3*xi)*1e-6
EF=17.59e6*e
