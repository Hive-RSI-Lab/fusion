def brentq(f,a,b,tol=1e-10):
    fa=f(a)
    for _ in range(200):
        m=0.5*(a+b); fm=f(m)
        if (fm>0)==(fa>0): a,fa=m,fm
        else: b=m
        if b-a<tol: break
    return 0.5*(a+b)
