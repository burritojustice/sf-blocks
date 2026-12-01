"""how well the bent fit predicts John's hand-placed corners: with the old control points, and leaving each fix out
of a fit that has the others"""
import json, numpy as np
g='/home/claude/sf-blocks/tools/georef/1857/work/'; W0,SC=11297,2
A=np.array(json.load(open(g+'affine_cur.json'))['to_px'])
aff=lambda lon,lat: np.c_[A[0][0]*lon+A[0][1]*lat+A[0][2], A[1][0]*lon+A[1][1]*lat+A[1][2]]
m=json.load(open(g+'matches.json')); ll={r['cnn']:(r['lon'],r['lat']) for r in m}
so=[r for r in json.load(open(g+'soma_fit.json')) if r['in_soma_fit']]
base=[(r['lon'],r['lat'],r['px0']+r['dx'],r['py0']+r['dy']) for r in json.load(open(g+'inliers.json'))+so]+[(-122.42695,37.76443,2998,1963)]
fx=[(f[2],*ll[f[1]],W0-f[4]*SC,f[3]*SC) for f in json.load(open(g+'fixes.json')) if f[0]=='corner' and f[1] in ll]
U=lambda r2: np.where(r2>0,0.5*r2*np.log(np.maximum(r2,1e-12)),0)
def fit(pts):
    seen=set();P=[]
    for p in pts:
        k=(round(p[0],5),round(p[1],5))
        if k not in seen: seen.add(k);P.append(p)
    P=np.array(P);lon0,lat0=P[:,0].mean(),P[:,1].mean()
    X=np.c_[(P[:,0]-lon0)*88000,(P[:,1]-lat0)*111000];R=P[:,2:4]-aff(P[:,0],P[:,1]);n=len(X)
    K=U(((X[:,None]-X[None])**2).sum(-1))+1e5*np.eye(n);Pm=np.c_[np.ones(n),X]
    w=np.linalg.solve(np.block([[K,Pm],[Pm.T,np.zeros((3,3))]]),np.r_[R,np.zeros((3,2))])
    def f(lon,lat):
        x=np.c_[(np.atleast_1d(lon)-lon0)*88000,(np.atleast_1d(lat)-lat0)*111000]
        return (aff(np.atleast_1d(lon),np.atleast_1d(lat))+U(((x[:,None]-X[None])**2).sum(-1))@w[:n]+np.c_[np.ones(len(x)),x]@w[n:])[0]
    return f
old=fit(base); px_m=1/0.34  # roughly 0.34 m per scan px? measured below
a=aff(np.array([-122.40,-122.40+1/88000]),np.array([37.79,37.79])); mpp=1/np.hypot(*(a[1]-a[0]))
print(f'scale: {mpp:.2f} m per scan px')
print(f"{'corner':<22}{'old fit':>9}{'others':>9}   (miss in m)")
eo,el=[],[]
for i,(nm,lon,lat,x,y) in enumerate(fx):
    o=np.hypot(*(old(lon,lat)-[x,y]))*mpp
    others=[p[1:] for j,p in enumerate(fx) if j!=i]
    l=np.hypot(*(fit(others+base)(lon,lat)-[x,y]))*mpp
    eo.append(o);el.append(l);print(f'{nm:<22}{o:8.1f} {l:8.1f}')
print(f"{'median':<22}{np.median(eo):8.1f} {np.median(el):8.1f}")
