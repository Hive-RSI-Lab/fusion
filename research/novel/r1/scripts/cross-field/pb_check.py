import numpy as np
C1,C2,C3,C4,C5,C6,C7=4.4467e-14,-5.9357e-2,2.0165e-1,1.0404e-3,2.7621e-3,-9.1653e-6,9.8305e-7
def nr(T,BG2=22589.,mc=859526.):
    th=T/(1-T*(C2+T*(C4+T*C6))/(1+T*(C3+T*(C5+T*C7))))
    xi=(BG2/(4*th))**(1/3)
    return C1*th*np.sqrt(xi/(mc*T**3))*np.exp(-3*xi)
def res(T): return 5.41e-15*T**-1.5*np.exp(-148/T)
for T in [50,100,123,200,300,400,600,800]:
    print(T, nr(T), res(T), nr(T)*1e-6/(T**0)  )
print("wiki target at 123 keV, m^3/s:",3.01e-27*123**2)
