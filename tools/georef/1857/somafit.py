import json, numpy as np, random, collections
d=json.load(open('/home/claude/sf-blocks/data/streets.json')); F=d['seg_fields']; S=d['strings']
fi,ti,hi=F.index('f_node_cnn'),F.index('t_node_cnn'),F.index('analysis_neighborhood')
hood={}
for r in d['segs']:
    h=S[r[hi]] if isinstance(r[hi],int) else r[hi]
    for n in (r[fi],r[ti]): hood.setdefault(n,h)
a,b=np.array([-122.3946,37.7946]),np.array([-122.4194,37.7750])
side=lambda r: (b[0]-a[0])*(r['lat']-a[1])-(b[1]-a[1])*(r['lon']-a[0])
allm=json.load(open('soma.json'))
m=[r for r in allm if r["score"]>=0.2 and side(r)>0]
print("south of Market, 20%+:",len(m))
G=np.array([[r['lon'],r['lat'],1] for r in m]); X=np.array([[r['px0']+r['dx'],r['py0']+r['dy']] for r in m])
random.seed(2); best=None
for _ in range(3000):
    i=random.sample(range(len(m)),3)
    try: s=np.linalg.solve(G[i],X[i])
    except np.linalg.LinAlgError: continue
    inl=np.hypot(*(G@s-X).T)<8
    if best is None or inl.sum()>best.sum(): best=inl
for _ in range(3):
    s,*_=np.linalg.lstsq(G[best],X[best],rcond=None); best=np.hypot(*(G@s-X).T)<8
s,*_=np.linalg.lstsq(G[best],X[best],rcond=None)
inv,*_=np.linalg.lstsq(np.c_[X[best],np.ones(best.sum())],G[best][:,:2],rcond=None)
em=np.hypot(*((np.c_[X[best],np.ones(best.sum())]@inv-G[best][:,:2])*[88000,111000]).T)
print(f'South of Market alone: {best.sum()} agree within 8 px; RMS {np.sqrt((em**2).mean()):.1f} m;', dict(collections.Counter(hood.get(r['cnn']) for r,k in zip(m,best) if k)))
A=np.array(json.load(open('affine_cur.json'))['to_px'])
Ad=np.vstack([A,[0,0,1]]); Ainv=np.linalg.inv(Ad)   # px -> lon/lat for the downtown fit
for name,ll in (('3rd & Folsom',(-122.40001,37.78373)),('1st & Harrison (Rincon Hill)',(-122.3922,37.7859)),('8th & Howard',(-122.4110,37.7768)),('Montgomery & Washington',(-122.40348,37.79617)),('Mission Dolores',(-122.42695,37.76443)),('Potrero Point',(-122.3868,37.7600))):
    p=np.array([ll[0],ll[1],1])@s; back=Ainv@[p[0],p[1],1]
    print(f'  {name}: the two fits differ by {np.hypot((back[0]-ll[0])*88000,(back[1]-ll[1])*111000):.1f} m')
json.dump({'to_px':s.T.tolist()},open('affine_soma.json','w'))
json.dump([dict(r,in_soma_fit=bool(k)) for r,k in zip(m,best)],open('soma_fit.json','w'))
