import io, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
def _png(fig):
    b=io.BytesIO(); fig.savefig(b,format="png",dpi=110,bbox_inches="tight"); plt.close(fig); return b.getvalue()
def beam_charts(r):
    fig,ax=plt.subplots(3,1,figsize=(7,8),sharex=True); x=r["x"]
    ax[0].plot(x,r["V"],color="#c0171d"); ax[0].fill_between(x,r["V"],alpha=.2,color="#c0171d"); ax[0].set_ylabel("Shear V (kN)")
    ax[1].plot(x,r["M"],color="#0b3d6b"); ax[1].fill_between(x,r["M"],alpha=.2,color="#0b3d6b"); ax[1].set_ylabel("Moment M (kN.m)")
    ax[2].plot(x,[-d for d in r["defl"]],color="#2e9e4f"); ax[2].axhline(-r["deflection_limit"],ls="--",color="#e56a00",label="limit"); ax[2].set_ylabel("Deflection (mm)"); ax[2].set_xlabel("x (m)"); ax[2].legend()
    for a in ax: a.axhline(0,color="grey",lw=.6); a.grid(alpha=.3)
    return _png(fig)
def stress_chart(r,h_mm):
    fig,ax=plt.subplots(figsize=(4,4)); y=np.linspace(-h_mm/2,h_mm/2,50); s=r["sigma"]*y/(h_mm/2)
    ax.plot(s,y,color="#0b3d6b"); ax.fill_betweenx(y,0,s,alpha=.3); ax.invert_yaxis(); ax.axvline(0,color="grey"); ax.set_xlabel("Bending stress (MPa)"); ax.set_ylabel("Depth from NA (mm)"); ax.grid(alpha=.3)
    return _png(fig)
def trend_chart(code,rows):
    fig,ax=plt.subplots(figsize=(7,3.6)); rows=[r for r in rows if r["width_mm"] is not None]
    if rows:
        d=[r["created"][:10] for r in rows]; w=[r["width_mm"] for r in rows]; ax.plot(d,w,"o-",color="#0b3d6b")
        for v,c in((.2,"#e0a800"),(.5,"#e56a00"),(1,"#c0171d")): ax.axhline(v,ls="--",color=c,lw=1); ax.text(0,v,f" {v} mm",color=c,va="bottom",transform=ax.get_yaxis_transform())
        for xx,yy in zip(d,w): ax.annotate(f"{yy}",(xx,yy),textcoords="offset points",xytext=(0,6),ha="center")
        ax.set_ylim(0,max(1.15,max(w)*1.15))
    else: ax.text(.5,.5,"No width measurements yet",ha="center",transform=ax.transAxes)
    ax.set_title(f"Crack width over time - {code}"); ax.set_ylabel("Width (mm)"); ax.grid(alpha=.3); fig.autofmt_xdate()
    return _png(fig)
def stats_chart(rows):
    fig,ax=plt.subplots(figsize=(5,3)); o=["Low","Medium","High","Critical"]
    ax.bar(o,[sum(1 for r in rows if r["risk"]==k) for k in o],color=["#2e9e4f","#e0a800","#e56a00","#c0171d"]); ax.set_title("Findings by risk"); return _png(fig)
