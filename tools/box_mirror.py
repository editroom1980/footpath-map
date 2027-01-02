#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""みんなの箱 → GitHub へ写す（v200）

「みんなの箱」は登録も合言葉もいらない共同の置き場で、誰でも上書きできる。
そこに出されたコースを定期的に library/box-<ID>.json へ写し、写したぶんは箱から外す。
以降アプリは GitHub 側（library/）を読むので、箱が消えてもコースは残る。

・書き込む先は library/box-<ID>.json だけ（ID は英数字とハイフンのみに直す）
・1回に写すのは MAX_PER_RUN 件まで／1件 MAX_BYTES まで（荒らし対策）
・箱の一覧は「書き戻す直前にもう一度読む」＝実行中に出された新しいコースを消さない
・v369：公開した端末だけが持つ鍵の署名を確かめてから写す・消す。署名が合わないもの、ほかの人のマップに触るものは載せない
    新しい番号（YYYYMMDD-k＋鍵の印12字＋4字）は鍵と結び付いていて、署名を外した差し替えも通らない
    鍵の無い前からのマップは、だれからも動かせない。本人の端末の申し出（keys/waiting.json）を
    `--approve <確認番号>` で認めると、その鍵のものになる（`--waiting` で申し出の一覧）
・`--index` を付けると、写す仕事はせず library/index.json（マップのファイルの控え）だけを作り直す（v365）。
  アプリは、GitHub への問い合わせが上限（同じ回線から1時間60回）で断られたときに、これを読む
"""
import base64
import hashlib
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.request
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOX_FILE = os.path.join(ROOT, 'box.json')
LIB_DIR = os.path.join(ROOT, 'library')
MAX_PER_RUN = 30          # 1回に写す件数の上限
MAX_BYTES = 400 * 1024    # コース1件の中身の上限
MAX_PH_PARTS = 40         # v242：写真を分けて置ける数の上限（アプリは約70万字ずつに分けて置く）
MAX_PH_BYTES = 12 * 1024 * 1024   # v242：コース1件の写真の上限（荒らし対策）
TIMEOUT = 20
KEYS_DIR = os.path.join(ROOT, 'keys')         # v369：鍵の申し出（waiting.json）と、取り下げの記録（gone.json）
MAX_OWN = 50              # 申し出をためておく上限（荒らし対策）
INDEX = os.path.join(LIB_DIR, 'index.json')   # v365：マップのファイルの控え
INDEX_SKIP = {'box.json', 'library.json', 'manifest.json', 'package.json', 'package-lock.json', 'sample.json',
              'version.json', 'index.json'}     # アプリの LIB_SKIP と同じ
ID_OK = re.compile(r'^[A-Za-z0-9-]{4,40}\Z')
KID = re.compile(r'^\d{8}-k([a-z2-7]{12})[a-z0-9]{4}\Z')    # v369：鍵と結び付いた番号（アプリの BOX_KID と同じ）

# ---- v369：署名（ECDSA P-256・SHA-256）。確かめるだけなので、標準の部品だけで計算する ----
_P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
_N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551
_B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
_G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
      0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)


def _add(a, b):
    if a is None:
        return b
    if b is None:
        return a
    if a[0] == b[0]:
        if (a[1] + b[1]) % _P == 0:
            return None
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, _P) % _P
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, _P) % _P
    x = (m * m - a[0] - b[0]) % _P
    return x, (m * (a[0] - x) - a[1]) % _P


def _mul(k, pt):
    out = None
    while k:
        if k & 1:
            out = _add(out, pt)
        pt = _add(pt, pt)
        k >>= 1
    return out


def _unb64(t):
    t = str(t)
    return base64.b64decode(t.replace('-', '+').replace('_', '/') + '=' * (-len(t) % 4), validate=True)


def verify(pk, sg, text):
    """公開の鍵 pk（65バイト）で、文字 text の署名 sg（64バイト）が合っているか"""
    try:
        q, s = _unb64(pk), _unb64(sg)
        if len(q) != 65 or q[0] != 4 or len(s) != 64:
            return False
        x, y = int.from_bytes(q[1:33], 'big'), int.from_bytes(q[33:], 'big')
        a, b = int.from_bytes(s[:32], 'big'), int.from_bytes(s[32:], 'big')
        if not (x < _P and y < _P and (y * y - x * x * x + 3 * x - _B) % _P == 0 and 0 < a < _N and 0 < b < _N):
            return False
        e = int.from_bytes(hashlib.sha256(text.encode('utf-8')).digest(), 'big')
        w = pow(b, -1, _N)
        pt = _add(_mul(e * w % _N, _G), _mul(a * w % _N, (x, y)))
        return pt is not None and pt[0] % _N == a
    except Exception:
        return False


def key_mark(pk):
    """鍵の印（12字）。番号と、画面に出す確認番号に使う"""
    return base64.b32encode(hashlib.sha256(_unb64(pk)).digest()).decode('ascii').lower()[:12]


def _signed(j, kind, cid):
    """箱の中身 {pk, sm, sg} の署名が合っていて、kind（pub・del・own）と番号も合っていれば、その文（辞書）を返す。pk も入れる"""
    if not isinstance(j, dict) or not all(isinstance(j.get(k), str) for k in ('pk', 'sm', 'sg')) or len(j['sm']) > 20000:
        return None
    if not verify(j['pk'], j['sg'], j['sm']):
        return None
    try:
        st = json.loads(j['sm'])
    except Exception:
        return None
    if not isinstance(st, dict) or st.get('t') != kind or str(st.get('id')) != cid:
        return None
    st['pk'] = j['pk']
    return st


def _bound(cid, pk):
    m = KID.match(cid)
    return bool(m) and m.group(1) == key_mark(pk)


def _ph_hash(p):
    """写真の入れ物1つの指紋（アプリの _phHash と同じ並べ方）"""
    h = hashlib.sha256()
    for k in sorted(p):
        for src in p[k]:
            h.update((str(k) + '\n' + str(src) + '\n').encode('utf-8'))
    return h.hexdigest()


def _keys(name):
    try:
        with open(os.path.join(KEYS_DIR, name), encoding='utf-8') as f:
            j = json.load(f)
        return j if isinstance(j, dict) else {}
    except Exception:
        return {}


def _keys_save(name, j):
    os.makedirs(KEYS_DIR, exist_ok=True)
    _write(os.path.join(KEYS_DIR, name), json.dumps(j, ensure_ascii=True, indent=1, sort_keys=True) + '\n')


def _gone_key(pk, cid, mid):
    return key_mark(pk) + ':' + (str(cid)[:24] if cid else str(mid))


def _maps():
    """library/ の、箱から写したマップ {番号: 中身}"""
    out = {}
    for name in (sorted(os.listdir(LIB_DIR)) if os.path.isdir(LIB_DIR) else []):
        m = re.match(r'^box-([A-Za-z0-9-]{4,40})\.json$', name)
        if not m or name.endswith('-photos.json'):
            continue
        try:
            with open(os.path.join(LIB_DIR, name), encoding='utf-8') as f:
                j = json.load(f)
        except Exception:
            continue
        if isinstance(j, dict):
            out[m.group(1)] = j
    return out


def _write(path, text):
    """先に字の並びへ直してから書く（書けない字が混ざっていたときに、途中までのファイルを残さない）"""
    b = text.encode('utf-8')
    with open(path, 'wb') as f:
        f.write(b)


def _save_map(cid, j):
    _write(os.path.join(LIB_DIR, 'box-' + cid + '.json'), json.dumps(j, ensure_ascii=False, indent=1))


def _course_from_d(d, kind='d'):
    """配る中身（#d= / #j=）をコースの中身に戻す（v220：中身の指紋を取るため）"""
    try:
        raw = str(d).replace('-', '+').replace('_', '/')
        raw += '=' * (-len(raw) % 4)
        b = base64.b64decode(raw)
        if kind != 'j':
            b = zlib.decompress(b, -15)
        c = json.loads(b.decode('utf-8'))
        return c if isinstance(c, dict) else None
    except Exception:
        return None


NEED_SPOTS, NEED_SPAN_M = 5, 50                 # v377：みんなのマップに載せる条件（アプリの PUB_NEED と対）


def _lack(c):
    """みんなのマップに載せる条件に足りない物（v377・依頼者「でないとコースになってないようなゴミが溢れることになりかねない」）。無ければ ''。
    道につながっているかまでは、アプリの _pubNeed が見る。ここは、アプリを通さずに箱へ入れた物を止めるための、あらい確かめ"""
    wps, vps = [[w for w in x if isinstance(w, dict)] if isinstance(x, list) else [] for x in ((c or {}).get('wps'), (c or {}).get('vps'))]
    role = {w.get('role') or w.get('type') for w in wps}
    if not role & {'start', 'both'}:
        return 'スタートが無い'
    if not role & {'goal', 'both'}:
        return 'ゴールが無い'
    if sum(1 for w in wps if w.get('type') != 'node') < NEED_SPOTS:
        return 'スポットが%dか所より少ない' % NEED_SPOTS
    on = [w for w in wps if w.get('onRoute') is True or (w.get('type') in ('spot', 'course') and w.get('onRoute') is not False)]
    pts = []
    for w in on + vps:
        try:
            pts.append((float(w['lat']) * 111320, float(w['lng']) * 111320 * math.cos(math.radians(float(w['lat'])))))
        except Exception:
            pass
    if len(pts) < 2 or max(math.dist(pts[0], p) for p in pts) < NEED_SPAN_M:
        return '歩く線が無い'
    return ''


def _fingerprint(c):
    """コースの指紋＝スポットの座標（小数4桁）を並べたもののハッシュ。
    同じコースを別の人が出し直しても同じ値になるので、名義だけ変えた再投稿を見つけられる。"""
    pts = []
    for w in ((c or {}).get('wps') or []):
        try:
            pts.append('%.4f,%.4f' % (float(w['lat']), float(w['lng'])))
        except Exception:
            pass
    if len(pts) < 2:
        return ''
    pts.sort()
    return hashlib.sha1('|'.join(pts).encode('utf-8')).hexdigest()[:16]


def _clash(maps, cid, fp, pk):
    """これから写すマップが、すでに載っているほかの人のマップに触るか（v220・v369）。
    同じコース番号（cid）か同じ指紋（fp）のマップがあり、持ち主の鍵が違えば 'no'。
    鍵の無い前からのマップに触るときは、署名があれば 'wait'（本人の端末と認めるまで箱に残す）、無ければ 'no'。
    同じ鍵の前の版がもう載っていれば、本人の更新として通す（写す前に同じ番号を横から出されても、更新が止まらないように）。アプリの _boxVet と同じ決まり"""
    hit = ''
    fps = {i: j.get('fp') or (_fingerprint(_course_from_d(j.get('d'), j.get('k') or 'd')) if j.get('d') else '') for i, j in maps.items()}
    own = [i for i, j in maps.items() if pk and j.get('pk') == pk]
    if cid and any(str(maps[i].get('cid') or '') == cid for i in own):
        cid = ''
    if fp and any(fps[i] == fp for i in own):
        fp = ''
    for i, j in maps.items():
        if not ((cid and str(j.get('cid') or '') == cid) or (fp and fps[i] == fp)):
            continue
        if j.get('pk') == pk and pk:
            continue
        if j.get('pk') or not pk:
            return 'no'
        hit = 'wait'
    return hit


def _http(url, data=None, ctype='text/plain'):
    req = urllib.request.Request(url, data=(data.encode('utf-8') if data is not None else None))
    if data is not None:
        req.add_header('Content-Type', ctype)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.read().decode('utf-8', 'replace')


def _cfg():
    with open(BOX_FILE, encoding='utf-8') as f:
        c = json.load(f)
    if not c or c.get('kind') in (None, 'off'):
        return None
    return c


def _url(cfg, what, cid=None, i=0):
    """箱の場所。写真（ph）は分けて置ける：1つ目は「-ph」、2つ目からは「-ph1」「-ph2」…（アプリの _boxUrl と同じ）。
    v202〜241 はここで写真の場所を作っておらず、中身と同じ場所を読んでいた＝写真を一度も写せていなかった（v242 で修正）"""
    if cfg.get('kind') == 'firebase':
        u = str(cfg.get('url', '')).rstrip('/')
        if what == 'idx':
            return u + '/idx.json'
        if what == 'row':
            return u + '/idx/' + cid + '.json'
        if what == 'ph':
            return u + '/ph/' + cid + ('-%d' % i if i else '') + '.json'
        return u + '/c/' + cid + '.json'
    base = str(cfg.get('base', '')) + str(cfg.get('key', ''))
    if what == 'idx':
        return base
    if what == 'ph':
        return base + '-' + cid + '-ph' + (str(i) if i else '')
    return base + '-' + cid


def _rows(raw):
    """箱の一覧はいくつかの形を取りうる（配列／{courses:[…]}／ID をキーにした辞書）"""
    if isinstance(raw, list):
        return [r for r in raw if isinstance(r, dict)]
    if isinstance(raw, dict) and isinstance(raw.get('courses'), list):
        return [r for r in raw['courses'] if isinstance(r, dict)]
    if isinstance(raw, dict):
        out = []
        for k, v in raw.items():
            if isinstance(v, dict):
                v = dict(v)
                v['id'] = v.get('id') or k
                out.append(v)
        return out
    return []


def _marks(cfg, raw, kind):
    """箱の一覧に付いた印（del＝取り下げ、own＝前からのマップの申し出）の番号"""
    if cfg.get('kind') == 'firebase':
        d = _read_json(str(cfg.get('url', '')).rstrip('/') + '/' + kind + '.json')
        ids = list(d.keys()) if isinstance(d, dict) else []
    else:
        ids = raw.get(kind) if isinstance(raw, dict) else None
    return [str(i) for i in (ids if isinstance(ids, list) else []) if ID_OK.match(str(i))]


def _rewrite(cfg, drop=(), **marks):
    """箱の一覧を、直前に読み直してから書き戻す（実行中に出されたマップと印を消さない）。drop＝外すマップ、marks＝外す印"""
    if cfg.get('kind') == 'firebase':
        for cid in drop:
            _http(_url(cfg, 'row', cid), data='null', ctype='application/json')
        for kind, ids in marks.items():
            for cid in ids:
                _http(str(cfg.get('url', '')).rstrip('/') + '/' + kind + '/' + cid + '.json', data='null', ctype='application/json')
        return
    state, fresh = _read_state(_url(cfg, 'idx'))
    if state == 'err':
        raise IOError('一覧を読み直せません')
    out = {k: v for k, v in fresh.items() if k in ('del', 'own') and isinstance(v, list)} if isinstance(fresh, dict) else {}
    for kind, ids in marks.items():
        out[kind] = [i for i in out.get(kind, []) if str(i) not in ids]
    out = {k: v for k, v in out.items() if v}
    out['courses'] = [x for x in _rows(fresh) if str(x.get('id') or '') not in drop]
    t = json.dumps(out, ensure_ascii=False)
    try:
        t.encode('utf-8')
    except UnicodeEncodeError:                  # 書けない字を混ぜた行があっても、書き戻しは止めない
        t = json.dumps(out)
    _http(_url(cfg, 'idx'), data=t)


def _read_json(url):
    try:
        t = _http(url + ('&' if '?' in url else '?') + 't=' + str(int(time.time()))).strip()
    except Exception as e:
        print('読めません:', url, e)
        return None
    if not t or t == 'null':
        return None
    try:
        return json.loads(t)
    except Exception:
        return None


def _read_state(url):
    """読めたか・空だったか・つながらなかったかを分けて返す（v242：写真を補うときに、つながらなかったものを「無い」と決めつけない）"""
    try:
        t = _http(url + ('&' if '?' in url else '?') + 't=' + str(int(time.time()))).strip()
    except Exception as e:
        if getattr(e, 'code', None) == 404 or '404' in str(e):
            return 'empty', None                # 置かれていない（textdb は 200 で空を返すが、404 の箱もありうる）
        print('読めません:', url, e)
        return 'err', None
    if not t or t in ('null', '""'):
        return 'empty', None
    try:
        return 'ok', json.loads(t)
    except Exception:
        return 'empty', None


def _ph_count(v):
    """一覧の ph＝写真を何個に分けて置いたか（v202〜241 は 1 か True）"""
    if v is True:
        return 1
    try:
        return max(0, min(MAX_PH_PARTS, int(v)))
    except Exception:
        return 0


def _read_photos(cfg, cid, n=0, marks=None):
    """箱から写真を読んでつなぐ。marks（v369）＝署名に入っている写真の指紋。1つでも違えば None。n が分からないとき（v241 までに写したもの）は、空になるまで順に読む。
    つながらなかったときは None（＝今回は写さず次の回にやり直す。写真を落とさない）"""
    parts = []
    for i in range(n if n else MAX_PH_PARTS):
        st, j = _read_state(_url(cfg, 'ph', cid, i))
        if st == 'err':
            return None
        if st != 'ok' or not isinstance(j, dict) or not isinstance(j.get('p'), dict):
            if n:
                return None                     # あるはずの所が空＝まだ揃っていない
            break
        if marks is not None and (any(not isinstance(a, list) for a in j['p'].values()) or _ph_hash(j['p']) != marks[i]):
            print('写真が、公開した人の物と違います:', cid, i)
            return None
        parts.append(j['p'])
    out, size = {}, 0
    for p in parts:
        for k, arr in p.items():
            if not isinstance(arr, list):
                continue
            for src in arr:
                if isinstance(src, str) and src.startswith('data:image/') and size + len(src) <= MAX_PH_BYTES:
                    out.setdefault(str(k), []).append(src)
                    size += len(src)
    return out


def _write_photos(cid, pics):
    path = os.path.join(LIB_DIR, 'box-' + cid + '-photos.json')
    _write(path, json.dumps({'p': pics}, ensure_ascii=False))
    print('写真も写しました:', path, sum(len(v) for v in pics.values()), '枚')
    return 'library/box-' + cid + '-photos.json'


def _backfill_photos(cfg):
    """v202〜241 の写し取りは写真を写せていなかった。library/ にあって写真の無いコースに、
    箱に残っている写真をあとから写す（v242）。一度調べたものには phChecked を付けて、毎回は読みに行かない"""
    if not os.path.isdir(LIB_DIR):
        return 0
    n = 0
    for name in sorted(os.listdir(LIB_DIR)):
        m = re.match(r'^box-([A-Za-z0-9-]{4,40})\.json$', name)
        if not m or name.endswith('-photos.json'):
            continue
        path = os.path.join(LIB_DIR, name)
        try:
            with open(path, encoding='utf-8') as f:
                j = json.load(f)
        except Exception:
            continue
        if not isinstance(j, dict) or j.get('ph') or j.get('phChecked'):
            continue
        cid = m.group(1)
        pics = _read_photos(cfg, cid)
        if pics is None:
            continue                            # つながらなかった＝次の回にもう一度
        if pics:
            j['ph'] = _write_photos(cid, pics)
        j['phChecked'] = 1
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(j, f, ensure_ascii=False, indent=1)
        n += 1
        if n >= MAX_PER_RUN:
            break
    return n


def _sweep_deleted(cfg, raw):
    """出した本人が取り下げたコース（del の印）を、library/ からも消す（v212）。
    v369：印だけでは消さない。箱の中身の所に置いた「取り下げる」という文の署名が、そのマップの鍵と合ったときだけ消す"""
    done, n = [], 0
    for cid in _marks(cfg, raw, 'del')[:MAX_PER_RUN]:
        state, j = _read_state(_url(cfg, 'c', cid))
        if state == 'err':
            continue                            # つながらない＝次の回にもう一度
        st, maps = _signed(j, 'del', cid), _maps()
        mine = maps.get(cid) or {}
        if not st or not (mine.get('pk') == st['pk'] or _bound(cid, st['pk'])):
            print('消しません（公開した人の署名がありません）:', cid)
            done.append(cid)
            continue
        ts, mcid = str(st.get('ts') or '')[:24], str(st.get('cid') or mine.get('cid') or '')[:24]
        for i, m in maps.items():               # 前の版も一緒に消す（残すと、前の版がまた一覧に出る）
            if m.get('pk') == st['pk'] and (i == cid or (mcid and str(m.get('cid') or '') == mcid and str(m.get('ts') or '') <= ts)):
                for name in ('box-' + i + '.json', 'box-' + i + '-photos.json'):
                    path = os.path.join(LIB_DIR, name)
                    if os.path.exists(path):
                        os.remove(path)
                        print('消しました:', path)
        gone = _keys('gone.json')               # 前の署名を使い回して戻されないように、取り下げた時刻を残す
        k = _gone_key(st['pk'], mcid, cid)
        gone[k] = max(ts, str(gone.get(k) or ''))
        _keys_save('gone.json', gone)
        done.append(cid)
        n += 1
    if done:
        try:
            _rewrite(cfg, **{'del': done})      # 済んだ印は箱から外す（印がたまらないように）
        except Exception as e:
            print('印を外せません:', e)
    return n


def _take_claims(cfg, raw):
    """鍵の無い前からのマップについて、「これは自分の端末で公開した」という申し出を keys/waiting.json に控える（v369）。
    控えるだけで、持ち主にはしない。認めるのは管理者（--approve）"""
    done, wait, maps = [], _keys('waiting.json'), _maps()
    for mark in _marks(cfg, raw, 'own')[:MAX_PER_RUN]:
        state, j = _read_state(_url(cfg, 'c', 'own-' + mark))
        if state == 'err':
            continue
        done.append(mark)
        st = _signed(j, 'own', 'own-' + mark)
        if not st or key_mark(st['pk']) != mark or not isinstance(st.get('ids'), list):
            continue
        ids = sorted({str(i) for i in st['ids'][:100] if str(i) in maps and not maps[str(i)].get('pk')})
        if not ids or (mark not in wait and len(wait) >= MAX_OWN) or (wait.get(mark) or {}).get('ids') == ids:
            continue
        wait[mark] = {'pk': st['pk'], 'ids': ids, 'at': str(st.get('ts') or '')[:24]}
        _keys_save('waiting.json', wait)
        print('申し出を控えました:', mark, ids)
    if done:
        try:
            _rewrite(cfg, own=done)
        except Exception as e:
            print('申し出の印を外せません:', e)
    return len(done)


def give_key(pk, ids=(), devs=()):
    """鍵の無い前からのマップを、この鍵のものにする。ids のマップと、同じコース番号・同じ端末の印・同じ名前と地域のマップ（＝前の版）。
    ns の付いた物（v369 より後に署名なしで出た物）は、ids に番号があるときだけ。名前も端末の印もだれでも名乗れるので、ついでに渡すと偽物が本人の物になる"""
    free = {i: m for i, m in _maps().items() if not m.get('pk') and (i in ids or not m.get('ns'))}

    def dev(m):
        return str(m.get('oid') or '').split(':')[0]

    def name(m):
        return str(m.get('name') or '').strip(), str(m.get('area') or '').strip()

    base = [m for i, m in free.items() if i in ids or (dev(m) and dev(m) in devs)]
    cids, devs, names = {str(m['cid']) for m in base if m.get('cid')}, {dev(m) for m in base if dev(m)}, {name(m) for m in base}
    got = []
    for i, m in free.items():
        if i in ids or str(m.get('cid') or '') in cids or dev(m) in devs or name(m) in names:
            m['pk'] = pk
            m.pop('ns', None)
            _save_map(i, m)
            got.append((i, m.get('name'), m.get('by') or '（名前なし）'))
    return got


def approve(mark):
    mark = re.sub(r'[^a-z2-7]', '', str(mark).lower().replace('0', 'o'))   # 0 は使わないので、オーの読み違え
    wait = _keys('waiting.json')
    w = wait.get(mark)
    if not w or key_mark(w['pk']) != mark:
        print('この確認番号の申し出はありません:', mark, '／今ある申し出:', ', '.join(wait) or 'なし')
        return 1
    for row in give_key(w['pk'], w['ids']):
        print('この端末のものにしました:', *row)
    del wait[mark]
    _keys_save('waiting.json', wait)
    return write_index()


def show_waiting():
    maps = _maps()
    for mark, w in _keys('waiting.json').items():
        print('確認番号', '-'.join((mark[:4], mark[4:8], mark[8:])), '申し出', w.get('at'))
        for i in w.get('ids', []):
            m = maps.get(i) or {}
            print('   ', i, m.get('name'), '／', m.get('by') or '（名前なし）', '／', m.get('at'))
    return 0


def _safe(f, *a):
    """1つの段で失敗しても、ほかの段は続ける。ここで落ちると、箱から外し終えた取り下げやマップがコミットされずに消える"""
    try:
        return f(*a) or 0
    except Exception as e:
        print('途中で失敗しました:', f.__name__, type(e).__name__, ascii(str(e)[:200]))
        return 0


def main():
    cfg = _cfg()
    if not cfg:
        print('箱は使わない設定です')
        return 0
    raw = _read_json(_url(cfg, 'idx'))
    os.makedirs(LIB_DIR, exist_ok=True)
    claims, swept = _safe(_take_claims, cfg, raw), _safe(_sweep_deleted, cfg, raw)
    if swept or claims:
        raw = _read_json(_url(cfg, 'idx'))          # 書き戻したので読み直す
    rows = _rows(raw)
    filled = _safe(_backfill_photos, cfg)                  # v242：写真を写しそこねた古いコースに、箱に残っている写真を補う
    if not rows:
        print('箱は空です（消した印の処理:', swept, '件／写真を補った:', filled, '件）')
        return 0
    maps, gone = _maps(), _keys('gone.json')        # v220・v369：すでに載っているマップ（この回に写す物どうしは比べない＝どちらが先かを決められない）
    done, bad = [], []
    for row in rows:
        if len(done) >= MAX_PER_RUN:
            break
        try:                                            # v369：1件が壊れていても、残りを写す仕事は止めない
            cid = str(row.get('id') or '')
            if not ID_OK.match(cid) or not str(row.get('name') or '').strip():
                print('とばす（名前かIDが不正）:', ascii(cid[:40]))
                bad.append(cid)                             # 壊れた行は箱からも外す（開けない行を残さない）
                continue
            if cid in maps:
                done.append(cid)
                continue                                    # すでに写してある
            if cid.lower().endswith('-photos') or any(os.path.lexists(os.path.join(LIB_DIR, 'box-' + cid + x)) for x in ('.json', '-photos.json')):
                print('載せません（すでにあるファイルの名前と重なる番号です）:', cid)   # 番号を「<公開済みの番号>-photos」にすると、そのマップの写真を上書きできてしまう
                bad.append(cid)
                continue
            state, body = _read_state(_url(cfg, 'c', cid))
            d = body.get('d') if isinstance(body, dict) else None
            if not isinstance(d, str) or not d or len(d) > MAX_BYTES:
                print('とばす（中身が無いか大きすぎる）:', cid)
                continue
            # v369：署名のあるマップは、一覧の行ではなく署名した文の名前・作者・日付を使う（行はだれでも書き換えられる）
            st = _signed(body, 'pub', cid)
            if KID.match(cid) or st:
                if not st or not _bound(cid, st['pk']) or st.get('h') != hashlib.sha256(d.encode('utf-8')).hexdigest() or not isinstance(st.get('ph'), list):
                    print('載せません（公開した人の署名と合いません）:', cid)
                    bad.append(cid)
                    continue
                row = dict(st, ph=len(st['ph']))
            pk, kind = (st or {}).get('pk') or '', (row if st else body).get('k') or 'd'
            course = _course_from_d(d, kind)
            fp, oid = _fingerprint(course), str(row.get('oid') or ((course or {}).get('origin') or {}).get('oid') or '')
            why = _lack(course)
            if why:
                print('載せません（' + why + '）:', cid)
                bad.append(cid)
                continue
            name, mcid, ts = str(row.get('name') or ''), str(row.get('cid') or '')[:24], str(row.get('ts') or '')[:24]
            out_at = str(gone.get(_gone_key(pk, mcid, cid)) or '') if pk else ''
            if out_at and ts <= out_at:
                print('載せません（公開した人が取り下げたマップです）:', cid)
                bad.append(cid)
                continue
            hit = _clash(maps, mcid, fp, pk)                # v220・v369：他人が出したコースの書き換えと、名義だけ変えた出し直しを止める
            if hit == 'wait' and key_mark(pk) in _keys('waiting.json'):   # 本人の端末なら、公開の前に申し出が届いている
                print('前からのマップの更新の承認待ち:', cid, name[:20], '確認番号', key_mark(pk))
                continue
            if hit:
                print('載せません（同じコースを別の人が出しています）:', cid, name[:20])
                bad.append(cid)
                continue
            out = {'name': name[:80], 'area': str(row.get('area') or '')[:40],
                   'by': str(row.get('by') or '')[:24], 'at': str(row.get('at') or '')[:10],
                   'allowEdit': row.get('allowEdit') is not False, 'from': 'box',
                   'oid': oid or None, 'fp': fp or None, 'k': (kind if kind == 'j' else None), 'd': d,
                   'pk': pk or None, 'ns': (None if pk else 1)}   # v369：持ち主の鍵／署名の無いマップ（前の版のアプリから出た物）
            out = {k: v for k, v in out.items() if v is not None}
            if mcid:                                            # v204：同じコースの出し直しを見分ける印
                out['cid'] = mcid
                out['ts'] = ts
            json.dumps(out, ensure_ascii=False).encode('utf-8')     # 書けない字が混ざっていれば、写真を書く前にここで外す
            nph = _ph_count(row.get('ph'))
            if nph:                                             # v202：写真も一緒に写す（別ファイル・一覧では読まない）
                pics = _read_photos(cfg, cid, nph, st['ph'] if st else None)   # v242：分けて置いた全部を読んで1つにまとめる
                if pics is None:
                    print('写真がまだ読めないので、次の回に写します:', cid)
                    continue
                if pics:
                    _write_photos(cid, pics)
                    out['ph'] = 'library/box-' + cid + '-photos.json'
                    out['phn'] = nph
            if not out.get('ph'):
                out['phChecked'] = 1                            # v369：写真の無いマップに、あとからほかの人が写真を足せないように（_backfill_photos の対象にしない）
            _save_map(cid, out)
            print('写しました:', 'box-' + cid + '.json')
            done.append(cid)
        except Exception as e:
            cid = str(row.get('id') or '')
            print('とばす（壊れていて写せない）:', ascii(cid[:40]), type(e).__name__)
            bad.append(cid)
    if not done and not bad:
        print('新しく写したものはありません')
        return 0
    try:
        _rewrite(cfg, set(done) | set(bad))                 # 書き戻す直前にもう一度読む＝実行中に出されたコースを消さない
        nphs = {str(x.get('id') or ''): _ph_count(x.get('ph')) for x in rows}
        for cid in done:
            _http(_url(cfg, 'c', cid), data='')             # 中身も空にして箱を軽くする
            for i in range(nphs.get(cid, 0)):               # v202：写真も空にする（v242：分けて置いた全部）
                _http(_url(cfg, 'ph', cid, i), data='')
    except Exception as e:
        print('箱を書き戻せません（次回また写します）:', e)
    print('写した件数:', len(done))
    return 0


def _index_meta(b):
    """一覧と日本地図に要る分だけ（v378）。アプリは、sha が同じファイルなら中身を読まずにこれで並べる。コースでないファイルは None"""
    try:
        j = json.loads(b.decode('utf-8'))
    except Exception:
        return None
    if not isinstance(j, dict) or not j.get('name'):
        return None
    if j.get('d'):
        m, c = {k: v for k, v in j.items() if k != 'd' and v is not None}, _course_from_d(j['d'], j.get('k') or 'd')
    elif isinstance(j.get('wps'), list):
        m, c = {'name': j['name'], 'area': j.get('area') or '', 'by': j.get('by') or '', 'at': str(j.get('savedAt') or '')[:10],
                'allowEdit': j.get('noEdit') is not True, 'raw': 1}, j
    else:
        return None
    ll = _center(c)
    if ll and 'll' not in m:
        m['ll'] = ll
    return m


def _center(c):
    """コースの真ん中 [緯度, 経度]（アプリの _nvLibGeo と同じく、線とスポットを囲む四角の真ん中）"""
    p = []
    for w in [x for k in ('wps', 'vps') for x in (c or {}).get(k) or [] if isinstance(x, dict)]:
        try:
            a, b = float(w['lat']), float(w['lng'])
        except Exception:
            continue
        if 20 < a < 46.5 and 122 < b < 154:
            p.append((a, b))
    if not p:
        return None
    return [round((min(v) + max(v)) / 2, 5) for v in zip(*p)]


def index_files():
    """library/ と一番上にあるマップのファイル [{path, sha}]。sha は GitHub が返すものと同じ計算（中身が変わったかを見分ける）"""
    out = []
    for pre, folder in (('library/', LIB_DIR), ('', ROOT)):
        seen = set()
        for name in sorted(os.listdir(folder), key=lambda n: (unicodedata.normalize('NFC', n), n != unicodedata.normalize('NFC', n))):
            path = os.path.join(folder, name)
            if unicodedata.normalize('NFC', name) in seen:   # v366：濁点の書き方だけが違う同じ名前（Mac では1つ、GitHub では2つに見える）は1つにする
                continue
            seen.add(unicodedata.normalize('NFC', name))
            if (not name.lower().endswith('.json') or name.lower().endswith('-photos.json')
                    or name in INDEX_SKIP or not os.path.isfile(path)):
                continue
            with open(path, 'rb') as f:
                b = f.read()
            out.append({'path': pre + name, 'sha': hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest(), 'm': _index_meta(b)})
    return out


def write_index():
    text = json.dumps({'files': index_files()}, ensure_ascii=False, indent=1) + '\n'
    if os.path.exists(INDEX):
        with open(INDEX, encoding='utf-8') as f:
            if unicodedata.normalize('NFC', f.read()) == unicodedata.normalize('NFC', text):   # 濁点の書き方だけの違いでは書き直さない
                print('控えは今のままで合っています')
                return 0
    with open(INDEX, 'w', encoding='utf-8') as f:
        f.write(text)
    print('控えを作りました:', INDEX)
    return 0


if __name__ == '__main__':
    _a = sys.argv[1:]
    sys.exit(write_index() if '--index' in _a else show_waiting() if '--waiting' in _a
             else approve(_a[_a.index('--approve') + 1]) if '--approve' in _a[:-1] else main())
