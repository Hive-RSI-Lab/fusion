exec(open('c3_zpinch.py').read().split('# FuZE-like')[0].split('print(f"E_f=')[0])
for tau in (0.46e-6,1e-6,2e-6,5e-6):
  for etaL in (0.8,0.9):
    try:
        e=brentq(lambda x: ledger(tau,x,etaL)[1]-1,0,0.9999); print(f"tau={tau*1e6:.2f}us etaL={etaL}: eps for Qeng=1 = {e:.3f}")
    except Exception as ex: print(tau,etaL,'no root',ex)
