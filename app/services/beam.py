"""Simply supported beam: UDL + one point load (numpy)."""
import numpy as np
def analyse(L,w,P,a,b_mm,h_mm,E_gpa,limit_mpa,defl_div=250,n=400):
    if L<=0 or b_mm<=0 or h_mm<=0 or E_gpa<=0: raise ValueError("L, b, h and E must be positive")
    if not 0<=a<=L: raise ValueError("Point load position must lie within the span")
    b,h,E=b_mm/1e3,h_mm/1e3,E_gpa*1e9; I=b*h**3/12
    R2=(w*L*L/2+P*a)/L; R1=w*L+P-R2
    x=np.linspace(0,L,n+1)
    V=R1-w*x-np.where(x>=a,P,0); M=R1*x-w*x**2/2-np.where(x>=a,P*(x-a),0)
    phi=M*1e3/(E*I); dx=L/n
    th=np.concatenate([[0],np.cumsum((phi[1:]+phi[:-1])/2*dx)]); y=np.concatenate([[0],np.cumsum((th[1:]+th[:-1])/2*dx)])
    y=y-y[-1]*x/L; d=-y*1e3
    Mm,Vm,dm=float(abs(M).max()),float(abs(V).max()),float(abs(d).max())
    sig=Mm*1e3*(h/2)/I/1e6; tau=1.5*Vm*1e3/(b*h)/1e6
    sf=limit_mpa/sig if sig>0 else 1e9; lim=L*1e3/defl_div
    return dict(R1=R1,R2=R2,Mmax=Mm,Vmax=Vm,sigma=sig,tau=tau,deflection=dm,deflection_limit=lim,deflection_ok=bool(dm<=lim),sf=sf,
                x=x.tolist(),V=V.tolist(),M=M.tolist(),defl=d.tolist())
