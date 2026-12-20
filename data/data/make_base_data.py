import math, json
W=["Banasavadi (27)","Devara Jeevanahalli (47)","Ganga Nagar (20)","Gangenahalli (34)","HBR Layout (24)","Hebbal (21)","Jayachamrajendra Nagar (46)","Jayamahal (63)","Kacharkanahalli (29)","Kadugondanahalli (30)","Kammanahalli (28)","Kaval Bairasandra (32)","Kushal Nagar (31)","Lingarajapura (49)","Manorayanapalya (33)","Maruthi Seva Nagar (59)","Muneshwara Nagar (48)","Nagavara (23)","Pulikeshi Nagar (78)","Ramaswamy Palya (62)","S K Garden (61)","Sagayarapura (60)","Sarvagna Nagar (79)","Thanisandra (6)","Vishwanatha Nagenahalli (22)"]
ROAD=["sub-arterial road","","arterial road","local road"]
rows=[]
for r in open('data/bbmp_area_rows.txt').read().split(';'):
    la,lo,L,Wd,w,rd=r.split(','); rows.append(dict(lat=float(la),lng=float(lo),L=float(L or 0),W=float(Wd or 0),ward=W[int(w)],road=ROAD[int(rd)]))
def d(a,b):
    k=math.pi/180; x=(b['lng']-a['lng'])*k*math.cos((a['lat']+b['lat'])/2*k); y=(b['lat']-a['lat'])*k; return 6371000*math.hypot(x,y)
clusters=[]
for r in rows:
    for c in clusters:
        if d(c['pts'][0],r)<=15: c['pts'].append(r); break
    else: clusters.append({'pts':[r]})
out=[]; sev_count={}
for c in clusters:
    p=c['pts']; lat=sum(q['lat'] for q in p)/len(p); lng=sum(q['lng'] for q in p)/len(p)
    big=max(p,key=lambda q:q['L']*q['W']); L,Wd=big['L'],big['W']; area=L*Wd
    if area<=0: sev='medium'; size='size not recorded'
    else:
        sev='deep' if (area>=4 or min(L,Wd)>=2) else 'medium' if area>=0.75 else 'small'
        size=f"{L:g} m x {Wd:g} m"
    sev_count[sev]=sev_count.get(sev,0)+1
    out.append([round(lat,5),round(lng,5),'smd'.index(sev[0]),len(p),W.index(p[0]['ward']),ROAD.index(p[0]['road']),size])
lats=[o[0] for o in out]; lngs=[o[1] for o in out]
print(len(rows),'reports ->',len(out),'potholes',sev_count, 'confirmed(2+)',sum(o[3]>=2 for o in out))
print('bbox',min(lats),max(lats),min(lngs),max(lngs))
js="// Historical base data: BBMP Fix My Street pothole reports, Bengaluru, May-June 2022.\n// Source: BBMP via OpenCity (data.opencity.in/dataset/bbmp-fix-my-street-data).\n// Densest 3 km area (centre 13.020, 77.615: HBR Layout, Nagavara, Kammanahalli, Banasavadi and nearby wards).\n// Only location, size, ward and road type kept. Repaired and rejected complaints removed; reports within 15 m merged.\n// Row: [lat, lng, severity 0 small/1 medium/2 deep, reports, ward index, road index, size]\n"
js+="const BASE_DATA = "+json.dumps({"name":"BBMP Fix My Street (Bengaluru, May-Jun 2022)","reported":"2022-06-15","centre":{"lat":13.02,"lng":77.615},"wards":W,"roads":ROAD,"rows":out},separators=(',',':'))+";\n"
open('app/base-data.js','w').write(js)
print(len(js),'bytes')
# candidate sim route corridors: print potholes near a line
route=[(13.03440,77.63380),(13.03505,77.63495),(13.03555,77.63650),(13.03562,77.63770)]
