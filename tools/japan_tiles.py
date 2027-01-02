#!/usr/bin/env python3
"""みんなのマップの日本地図（v378）の絵を描き直す道具。ふだんは使わない（描いた物は japan/ に置いてある）。

  python3 tools/japan_tiles.py <作業フォルダ> 5 6 7 8 9 10   … その段の絵のマスを <作業フォルダ>/tiles に描く（全部で1時間ほど）
  python3 tools/japan_tiles.py <作業フォルダ> json           … 絵のマスの一覧と市の名前を <作業フォルダ>/map.json にまとめる
  できた tiles/ の中身と map.json を japan/ へ写し、index.html の JPM.v を1つ上げる（端末に残った前の絵を使わせないため）。

・高さ：国土地理院 標高タイル（基盤地図情報数値標高モデル。dem_png）。「出典を記載すれば申請なく利用できる」区分。画面に「国土地理院の標高タイルを加工して作成」と出す
・県の境：Natural Earth 10m Admin-1（パブリックドメイン）。<作業フォルダ>/data/jp.json に日本の47件を置く（無ければ取りに行く）
・市の名前・場所・人口：Wikidata（CC0）。<作業フォルダ>/data/wd.json に置く（無ければ取りに行く）
要る物：numpy・scipy・Pillow・curl
"""
import sys, json, re
import numpy as np, subprocess, os, math
from PIL import Image
from scipy import ndimage as N
from concurrent.futures import ThreadPoolExecutor as T
G=['#E6D79F','#D5D785','#BDD070','#9CC263','#7FB158','#66A052','#549050','#43804C','#356F47']
# いちばん沖の色は、WebP にすると #60AACC になる（index.html の JPM.sea はそちら）
SEA=['#5FA9CB','#74B8D5','#8DC7DE','#A9D8E6']
h=lambda s:np.array([int(s[i:i+2],16) for i in(1,3,5)],np.float32)
def tile(z,x,y):
    f='data/dem/%d_%d_%d.png'%(z,x,y)
    if z>8 and not os.path.exists(f):
        p=z-8; o=tile(8,x>>p,y>>p)
        if o is None: return None
        w=256>>p; i,j=(x&((1<<p)-1))*w,(y&((1<<p)-1))*w
        if np.isnan(o[max(0,j-1):j+w+1,max(0,i-1):i+w+1]).all(): return None
    if not os.path.exists(f):
        if os.path.exists(f+'.no'): return None
        r=subprocess.run(['curl','-s','-m','20','-w','%{http_code}','-o',f+'.t','https://cyberjapandata.gsi.go.jp/xyz/dem_png/%d/%d/%d.png'%(z,x,y)],capture_output=True,text=True).stdout
        if r=='200': os.rename(f+'.t',f)
        else: open(f+'.no','w'); return None
    a=np.asarray(Image.open(f).convert('RGB')).astype(np.int64); q=a[...,0]*65536+a[...,1]*256+a[...,2]
    e=np.where(q<8388608,q,q-16777216)*.01; e[q==8388608]=np.nan; return e.astype(np.float32)
def dem(zd,x0,y0,x1,y1):
    X0,Y0,X1,Y1=int(x0//256),int(y0//256),int(x1//256),int(y1//256); A=[(x,y) for y in range(Y0,Y1+1) for x in range(X0,X1+1)]
    with T(4) as t: R=list(t.map(lambda a:tile(zd,*a),A))
    O=np.full(((Y1-Y0+1)*256,(X1-X0+1)*256),np.nan,np.float32)
    for (x,y),e in zip(A,R):
        if e is not None: O[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=e
    return O,X0*256,Y0*256
def draw(z,x0,y0,W,H,k,lv,zd=8,seed=7,soft=1.5,land=None,noise=2.6):
    s=2**(zd-z); pad=24; D,ox,oy=dem(zd,(x0-pad)*s,(y0-pad)*s,(x0+W+pad)*s,(y0+H+pad)*s)
    sea=np.isnan(D).astype(np.float32); D=np.nan_to_num(D,nan=0.)
    sg=s*soft; D=N.gaussian_filter(D,sg); L=N.gaussian_filter(1-sea,sg*.62); D=D/np.maximum(N.gaussian_filter(1-sea,sg),.3)
    wy=(np.arange((H)*k)+.5)/k+y0; wx=(np.arange((W)*k)+.5)/k+x0
    gy,gx=np.meshgrid(wy*s-oy-.5,wx*s-ox-.5,indexing='ij')
    E=N.map_coordinates(D,[gy,gx],order=3 if s<8 else 1,mode='nearest'); M=N.map_coordinates(L,[gy,gx],order=3 if s<8 else 1,mode='nearest')
    def aa(V,t): g=np.hypot(*np.gradient(V))+1e-6; return np.clip((V-t)/g+.5,0,1)
    C=np.empty((H*k,W*k,3),np.float32); C[:]=h(SEA[0]); ms=aa(M,.5)
    d=N.distance_transform_edt(ms<.5); d=N.gaussian_filter(d,2.4*k)
    def drop(m,dd,a):   # 紙の影
        nonlocal C
        for i in range(1,6): e=dd*i*k/5; C=C*(1-N.shift(m,(e,e*.75),order=1)[...,None]*a*.62)+h('#123024')*(N.shift(m,(e,e*.75),order=1)[...,None]*a*.62)
    def put(m,c): nonlocal C; C=C*(1-m[...,None])+h(c)*m[...,None]
    def rim(m): # 左上の縁に光
        nonlocal C; r=np.clip(m-N.shift(m,(1*k*.8,.7*k*.8),order=1),0,1)[...,None]*.42; C=C*(1-r)+h('#FFFFF0')*r
    for i,(w,c) in enumerate(((21,SEA[1]),(12,SEA[2]),(5,SEA[3]))): m=np.clip((w*k-d)/1.2+.5,0,1); m=np.maximum(m,ms); drop(m,1.5,.05); put(m,c); rim(m*.6)
    drop(ms,3.6,.12); put(ms,G[0]); rim(ms)
    for i,t in enumerate(lv): m=np.minimum(aa(E,t),ms); drop(m,2.7,.10); put(m,G[i+1]); rim(m)
    r=np.random.default_rng(seed)
    if noise: C+=r.normal(0,noise,C.shape[:2])[...,None]
    return Image.fromarray(np.clip(C,0,255).astype(np.uint8)),(C,E,ms)
def px(lat,lng,z): n=256*2**z; return (lng+180)/360*n,(1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n
from PIL import ImageDraw
OUT='tiles'; J=[]
LV={5:[90,230,450,750,1100,1550,2100],6:[90,220,420,700,1000,1450,2000],7:[90,210,390,630,920,1300,1800],8:[100,210,370,590,850,1180,1600],9:[110,230,390,580,800,1070,1400],10:[120,250,410,590,790,1020,1280]}
ZD={5:8,6:8,7:8,8:10,9:10,10:10}; SOFT={5:1.5,6:1.5,7:1.6,8:2.0,9:2.2,10:2.2}; BW={5:1,6:2,7:2,8:3,9:4,10:5}; M=32; Q=int(os.environ.get('Q','78'))
def ken(w,h,z,x0,y0,k,bw):
    o=Image.new('L',(w*2,h*2)); d=ImageDraw.Draw(o)
    for f in J:
        g=f['geometry']
        for p in (g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]):
            for r in p:
                q=[px(a[1],a[0],z) for a in r]; q=[((a-x0)*k*2,(b-y0)*k*2) for a,b in q]
                if max(a for a,_ in q)<0 or min(a for a,_ in q)>w*2 or max(b for _,b in q)<0 or min(b for _,b in q)>h*2: continue
                d.line(q,fill=255,width=bw,joint='curve')
    return np.asarray(o.resize((w,h),Image.LANCZOS),np.float32)/255
def block(z,bx,by,n):
    zd=ZD[z]; f=2.**(zd-z)
    if all(tile(zd,X,Y) is None for Y in range(int((by-.2)*f),int((by+n+.2)*f)+1) for X in range(int((bx-.2)*f),int((bx+n+.2)*f)+1)): return 0,0
    x0,y0=bx*256-M,by*256-M; W=H=n*256+2*M; im,(C,E,ms)=draw(z,x0,y0,W,H,2,LV[z],zd=ZD[z],soft=SOFT[z],noise=0)
    if ms.max()<.5 and np.ptp(C.reshape(-1,3),axis=0).max()<1: return 0,0
    inner=np.clip(N.gaussian_filter((N.distance_transform_edt(ms>.5)>6).astype(np.float32),2),0,1); a=(ken(W*2,H*2,z,x0,y0,2,BW[z])*.6*inner)[...,None]
    A=np.clip(C*(1-a)+np.array([255,249,230])*a,0,255).astype(np.uint8); c=b=0; sea=h(SEA[0]).astype(np.int16)
    for j in range(n):
        for i in range(n):
            t=A[(M+j*256)*2:(M+j*256+256)*2,(M+i*256)*2:(M+i*256+256)*2]
            if np.abs(t.astype(np.int16)-sea).max()<4: continue
            d='%s/%d/%d'%(OUT,z,bx+i); os.makedirs(d,exist_ok=True); f=d+'/%d.webp'%(by+j); Image.fromarray(t).save(f,quality=Q,method=6); c+=1; b+=os.path.getsize(f)
    return c,b


SHI = '''SELECT ?c ?n ?co ?p ?pn WHERE { ?c wdt:P31/wdt:P279* wd:Q494721 . ?c wdt:P17 wd:Q17 . ?c wdt:P625 ?co . ?c rdfs:label ?n . FILTER(LANG(?n)="ja") OPTIONAL{?c wdt:P1082 ?p} OPTIONAL{?c wdt:P131 ?q . ?q wdt:P31 wd:Q50337 . ?q rdfs:label ?pn . FILTER(LANG(?pn)="ja")} FILTER NOT EXISTS{?c wdt:P576 ?x} }'''


def _get(f, url, *a):
    if not os.path.exists(f):
        os.makedirs(os.path.dirname(f), exist_ok=True)
        subprocess.run(['curl', '-sfL', '-m', '180', '-o', f, url, *a], check=True)


def kenkyo():
    if not os.path.exists('data/jp.json'):
        _get('data/ne.json', 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson')
        json.dump([f for f in json.load(open('data/ne.json'))['features'] if f['properties'].get('adm0_a3') == 'JPN'], open('data/jp.json', 'w'))
    J.extend(json.load(open('data/jp.json')))


def dan(z):
    n = 4 if z > 6 else 2
    a, b = px(46.3, 122.2, z), px(23.8, 149.2, z)
    c = s = 0
    for by in range(int(a[1] // 256), int(b[1] // 256) + 1, n):
        for bx in range(int(a[0] // 256), int(b[0] // 256) + 1, n):
            x = block(z, bx, by, n)
            c += x[0]
            s += x[1]
    print('z%d %d枚 %.2fMB' % (z, c, s / 1e6), flush=True)


def matome():
    _get('data/wd.json', 'https://query.wikidata.org/sparql', '-G', '-A', 'map-data-script/1.0', '-H', 'Accept: application/sparql-results+json', '--data-urlencode', 'query=' + SHI)
    D = {}
    for b in json.load(open('data/wd.json'))['results']['bindings']:
        g = re.match(r'Point\(([-\d.]+) ([-\d.]+)\)', b['co']['value'], re.I)
        k, n, q = b['c']['value'], b['n']['value'], b.get('pn', {}).get('value', '')
        p, o = int(float(b.get('p', {}).get('value', 0) or 0)), D.get(k)
        if not o or p > o[3]:
            D[k] = [n, float(g[2]), float(g[1]), p, q or (o[4] if o else '')]
        elif q and not o[4]:
            o[4] = q
    for x in D.values():
        x[4] = x[4] or ('茨城県' if x[0] == 'つくば市' else '北海道')   # 県の書かれていない市は、ほかは北海道だけ（2027-01-03 に数えた）
    T={}
    for z in sorted(os.listdir('tiles'),key=int):
        R={}
        for x in os.listdir('tiles/'+z):
            for f in os.listdir('tiles/%s/%s'%(z,x)):
                if f.endswith('.webp'): R.setdefault(int(f[:-5]),[]).append(int(x))
        o=[]
        for y in sorted(R):
            a=sorted(R[y]); s=p=a[0]
            for v in a[1:]+[None]:
                if v!=p+1 if v is not None else True:
                    o+=[y,s,p]; s=v
                p=v
        T[z]=o
    P=['北海道','青森県','岩手県','宮城県','秋田県','山形県','福島県','茨城県','栃木県','群馬県','埼玉県','千葉県','東京都','神奈川県','新潟県','富山県','石川県','福井県','山梨県','長野県','岐阜県','静岡県','愛知県','三重県','滋賀県','京都府','大阪府','兵庫県','奈良県','和歌山県','鳥取県','島根県','岡山県','広島県','山口県','徳島県','香川県','愛媛県','高知県','福岡県','佐賀県','長崎県','熊本県','大分県','宮崎県','鹿児島県','沖縄県']
    S=sorted(D.values(),key=lambda x:-x[3]); seen=set(); C=[]
    for n,a,b,p,q in S:
        if (n,q) in seen: continue
        seen.add((n,q)); C.append([re.sub('市$','',n),round(a,3),round(b,3),P.index(q),3 if p>=400000 else 2 if p>=100000 else 1])
    json.dump({'tiles':T,'pref':P,'city':C},open('map.json','w'),ensure_ascii=False,separators=(',',':'))
    print({z:len(v)//3 for z,v in T.items()},len(C),os.path.getsize('map.json'))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    os.makedirs(os.path.join(sys.argv[1], 'data', 'dem'), exist_ok=True)
    os.chdir(sys.argv[1])
    kenkyo()
    for a in sys.argv[2:]:
        matome() if a == 'json' else dan(int(a))
