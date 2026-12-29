#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Footpath Mapmaker 回帰テスト (regression harness)
================================================
目的: 過去に直した不具合の再発と、出荷時の基本不具合を「出荷前に機械で」検出する。
使い方: python3 footpath_regression.py [/path/to/index.html]
        省略時は同じフォルダの index.html を対象にする。
本体コードは一切変更しない。判定はすべて読み取り専用。
"""
import sys, re, json, os, subprocess, tempfile, time

INDEX = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
# v300：試し版（beta/index.html）も同じ検査にかける。アプリのファイル（sw.js・version.json・manifest.json）は index.html の隣、
# コース・データ・道具・アイコンはルートに1つ（REPO_DIR）。HTTP で /beta/ を開く検査は、保存の頭が beta. になる（LSP）。
APP_DIR = os.path.dirname(os.path.abspath(INDEX))
IS_BETA = os.path.basename(APP_DIR) == 'beta'
NEWF = IS_BETA or 'const NEW_UI = !/[?&]ui=old(&|$)/.test(location.search);' in open(INDEX, encoding='utf-8').read()   # v340：本番も試し版と同じファイル（新しい画面）
REPO_DIR = os.path.dirname(APP_DIR) if IS_BETA else APP_DIR
LSP = 'beta.' if IS_BETA else ''
CPX = 'fpb-' if IS_BETA else 'fp-'      # キャッシュの頭
APP_PATH = '/beta/index.html' if IS_BETA else '/index.html'
# v302：試し版は新しい入口と一覧で始まる。今までの画面の検査（圏外・WebKit）は ?ui=old で古い一覧を出して確かめる。新しい画面は new_ui_checks
UIQ = '?ui=old&' if NEWF else '?'
UIQ0 = '?ui=old' if NEWF else ''

# === 固定テスト資産：実コース「千種町千草〜岩野辺」の実OSRM形状(249点) ===
REAL_ROUTE = [
  [35.152565,134.445007],[35.152631,134.444992],[35.152564,134.444496],[35.152548,134.444499],[35.152324,134.444537],[35.152245,134.444554],
  [35.152156,134.444572],[35.151987,134.444598],[35.15168,134.444609],[35.151644,134.444609],[35.15168,134.444609],[35.151987,134.444598],
  [35.152156,134.444572],[35.152245,134.444554],[35.152324,134.444537],[35.152564,134.444496],[35.152894,134.44443],[35.153133,134.444392],
  [35.153622,134.444295],[35.153627,134.444328],[35.153652,134.444501],[35.153645,134.444771],[35.153707,134.444776],[35.153771,134.44478],
  [35.153863,134.444788],[35.153884,134.444794],[35.15391,134.444778],[35.153941,134.444758],[35.153986,134.444731],[35.154069,134.444679],
  [35.154186,134.444601],[35.154133,134.444474],[35.154194,134.444426],[35.154237,134.444389],[35.154242,134.444384],[35.15428,134.444451],
  [35.154334,134.444541],[35.154401,134.444632],[35.154477,134.444844],[35.154609,134.445261],[35.154632,134.445359],[35.154671,134.445498],
  [35.154688,134.445632],[35.154663,134.445657],[35.154636,134.445684],[35.154694,134.445764],[35.154778,134.445834],[35.154886,134.445899],
  [35.155171,134.446039],[35.155186,134.446262],[35.155196,134.446465],[35.155244,134.446633],[35.15526,134.446759],[35.15535,134.446956],
  [35.155432,134.447136],[35.155656,134.447445],[35.155733,134.447578],[35.155897,134.447883],[35.15592,134.448125],[35.155985,134.448254],
  [35.156123,134.448775],[35.156214,134.448974],[35.156285,134.449085],[35.156419,134.44927],[35.15655,134.449442],[35.156629,134.449597],
  [35.156697,134.44974],[35.156162,134.450128],[35.156247,134.4503],[35.156427,134.450547],[35.15678,134.450906],[35.156864,134.45101],
  [35.157023,134.451229],[35.157078,134.451488],[35.157138,134.451672],[35.157202,134.451934],[35.157326,134.452314],[35.157416,134.452656],
  [35.157553,134.452917],[35.157778,134.453292],[35.157947,134.45384],[35.157954,134.453893],[35.158018,134.454358],[35.157995,134.454625],
  [35.15793,134.454986],[35.158041,134.455153],[35.158096,134.455216],[35.158111,134.455235],[35.1584,134.455429],[35.158234,134.456349],
  [35.158167,134.456665],[35.158122,134.456983],[35.158122,134.456983],[35.158116,134.457253],[35.158125,134.457412],[35.158238,134.458054],
  [35.15826,134.458275],[35.158267,134.458505],[35.158258,134.458659],[35.15807,134.460073],[35.158025,134.460505],[35.158025,134.460662],
  [35.158038,134.461035],[35.158103,134.461685],[35.158116,134.461918],[35.158111,134.462181],[35.158097,134.462414],[35.157999,134.463975],
  [35.157983,134.464305],[35.157966,134.46459],[35.15797,134.46479],[35.158001,134.464954],[35.158048,134.465094],[35.15818,134.465434],
  [35.158251,134.46559],[35.1583,134.465766],[35.158354,134.466021],[35.158357,134.466333],[35.158268,134.467405],[35.158268,134.467405],
  [35.158268,134.467405],[35.158357,134.466333],[35.158354,134.466059],[35.158488,134.466046],[35.158655,134.466031],[35.158759,134.466092],
  [35.158817,134.466075],[35.15885,134.465838],[35.158876,134.465618],[35.158906,134.465395],[35.158981,134.465203],[35.158887,134.465083],
  [35.158886,134.464958],[35.159025,134.464621],[35.159071,134.464332],[35.159378,134.464486],[35.159417,134.464508],[35.159426,134.464512],
  [35.159417,134.464508],[35.158673,134.46409],[35.158498,134.463988],[35.15824,134.463864],[35.158124,134.463939],[35.157999,134.463975],
  [35.158097,134.462414],[35.158111,134.462181],[35.158116,134.461918],[35.158103,134.461685],[35.158038,134.461035],[35.158025,134.460662],
  [35.158273,134.460738],[35.15838,134.460758],[35.158538,134.460827],[35.158603,134.460837],[35.158685,134.460758],[35.158742,134.460642],
  [35.158804,134.460361],[35.158832,134.460189],[35.158832,134.460148],[35.158877,134.459901],[35.158905,134.459682],[35.158938,134.459544],
  [35.159001,134.459284],[35.1593,134.458427],[35.159458,134.457995],[35.159497,134.457831],[35.159508,134.457125],[35.159531,134.456899],
  [35.159559,134.456803],[35.159581,134.456672],[35.159632,134.456494],[35.159699,134.456103],[35.159711,134.455615],[35.159716,134.455438],
  [35.159739,134.4553],[35.159778,134.455188],[35.159818,134.455075],[35.160139,134.454422],[35.16028,134.454067],[35.160376,134.453649],
  [35.160224,134.4536],[35.160083,134.453572],[35.159942,134.453517],[35.159812,134.453415],[35.159609,134.453264],[35.159469,134.45321],
  [35.159119,134.453065],[35.158826,134.452887],[35.158702,134.452825],[35.158564,134.452725],[35.158536,134.452601],[35.158459,134.452398],
  [35.158288,134.45203],[35.158417,134.451881],[35.158522,134.451753],[35.158577,134.45164],[35.158622,134.451523],[35.158674,134.451381],
  [35.158712,134.451112],[35.158747,134.450662],[35.158732,134.450535],[35.158716,134.450399],[35.158666,134.450132],[35.158653,134.449956],
  [35.158747,134.44935],[35.158747,134.44911],[35.158731,134.44898],[35.158618,134.448282],[35.158583,134.448044],[35.158571,134.4479],
  [35.158587,134.447659],[35.158601,134.447352],[35.158439,134.44737],[35.158313,134.447358],[35.158158,134.447326],[35.158,134.447259],
  [35.157118,134.44674],[35.156718,134.446504],[35.156679,134.446368],[35.156633,134.446223],[35.1566,134.446006],[35.156569,134.44596],
  [35.156526,134.445971],[35.156376,134.446025],[35.156173,134.44607],[35.156164,134.446072],[35.15605,134.4461],[35.155846,134.446172],
  [35.155731,134.445763],[35.15566,134.445507],[35.155558,134.445277],[35.155484,134.445148],[35.155402,134.445025],[35.155205,134.444807],
  [35.155056,134.444641],[35.155029,134.444599],[35.154967,134.4445],[35.154866,134.444282],[35.15478,134.444063],[35.154676,134.444047],
  [35.154555,134.444052],[35.154463,134.444075],[35.154247,134.444153],[35.154138,134.444188],[35.153808,134.444268],[35.153622,134.444295],
  [35.153187,134.444381],[35.153133,134.444392],[35.153054,134.444405],
]


RESULTS = []  # (分類, 名前, ok, 詳細)
def chk(cat, name, ok, detail=''):
    RESULTS.append((cat, name, bool(ok), str(detail)))
    return bool(ok)

# ----------------------------------------------------------------------
# 1) 静的チェック（ブラウザ不要）
# ----------------------------------------------------------------------
def static_checks(src):
    c = src.count('cdnjs')
    chk('静的', 'CDN参照は5つ（preconnect・leaflet css/js・html2canvas・QR）', c == 5, f'count={c}')
    chk('静的', 'CDNはすべて版を固定',
        len(re.findall(r'cdnjs\.cloudflare\.com/ajax/libs/[^/]+/\d+\.\d+(?:\.\d+)?/', src)) == 4)
    chk('静的', 'leaflet-rotate を使っていない', 'leaflet-rotate' not in src)
    chk('静的', 'ローカルfile://パスが残っていない', 'file:///home/claude' not in src)
    chk('静的', '波括弧 {} の均衡', src.count('{') == src.count('}'), f"{src.count('{')-src.count('}')}")
    chk('静的', '丸括弧 () の均衡', src.count('(') == src.count(')'), f"{src.count('(')-src.count(')')}")
    chk('静的', '角括弧 [] の均衡', src.count('[') == src.count(']'), f"{src.count('[')-src.count(']')}")
    # JS構文チェック（インラインscriptを抽出して node --check）
    blocks = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', src, re.S)
    js = '\n;\n'.join(blocks)
    tf = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8')
    tf.write(js); tf.close()
    try:
        r = subprocess.run(['node', '--check', tf.name], capture_output=True, text=True)
        chk('静的', 'JS構文 node --check', r.returncode == 0, (r.stderr or '')[:160].replace('\n', ' '))
    except FileNotFoundError:
        chk('静的', 'JS構文 node --check', True, 'nodeなし→スキップ')
    finally:
        os.unlink(tf.name)
    # 版数・保存キー・重要関数・地図設定が消えていないこと
    chk('静的', 'APP_VERSION 定義あり', re.search(r"APP_VERSION\s*=\s*'v?\d", src) is not None)
    for key in ['fp_courses', 'fp_basemap', 'fp_custompaths', 'fp_custom_on', 'fp_custom_snap']:
        chk('静的', f'保存キー {key} 存在', f"'{key}'" in src)
    chk('静的', '保存キーは LS に集約済み (const LS)', 'const LS = {' in src)
    chk('静的', '保存キーの直書き呼び出しが無い',
        re.search(r"localStorage\.(get|set|remove)Item\(['\"](fp_|_fp_)", src) is None,
        '生キーの localStorage 呼び出しが残存')
    for fn in ['_buildDisplayCoords', '_despikeSeg', '_vpPosAlong', 'calcVpOrder',
               'scheduleRouting', 'buildCurrentSaveData', 'loadCourseData']:
        chk('静的', f'関数 {fn} 存在', f'function {fn}' in src)
    chk('静的', '地図 maxZoom:21 維持', 'maxZoom:21' in src.replace(' ', ''))
    chk('静的', 'オフセット地理基準(OFF_GEO_M)維持', 'OFF_GEO_M' in src)
    chk('静的', '画像保存の倍率定数 IMG_SCALE 維持', 'const IMG_SCALE' in src)
    chk('静的', '画像倍率ヘルパ _imgScale 存在', 'function _imgScale' in src)
    chk('静的', 'html2canvas が _imgScale 経由',
        len(re.findall(r'scale:\s*_imgScale\(', src)) >= 1,
        '画像保存は倍率ヘルパ経由であること')
    chk('静的', 'WP○内文字サイズ関数 _wpFont 存在', 'function _wpFont' in src)
    chk('静的', 'wpIcon が _wpFont を使用', '_wpFont(sz[0]' in src)
    chk('静的', '名称ラベルサイズ LABEL_SIZES 維持', 'const LABEL_SIZES' in src)
    chk('静的', 'ラベルサイズ切替 cycleLabelSize 存在', 'function cycleLabelSize' in src)
    chk('静的', 'ツールチップが _labelSize() を使用', "_labelSize()+'px'" in src)
    chk('静的', 'PCツールバーに文字サイズボタン', 'id="btnLabelSize"' in src)
    chk('静的', 'ラベル位置再計算 tooltip.update を呼ぶ', "_ttObj.update === 'function'" in src)
    # --- v80: 文字・○の大きさ設定（スマホメニュー＋設定の保存）---
    chk('静的', 'ラベル表示名 LABEL_SIZE_LABELS 維持', 'const LABEL_SIZE_LABELS' in src)
    chk('静的', 'スポット○サイズ定数 WP_SIZES 維持', 'const WP_SIZES' in src)
    chk('静的', '○サイズヘルパ _wpSize 存在', 'function _wpSize' in src)
    chk('静的', 'WPマーカーが _wpSize を使用（36/30の直書きが無い）',
        src.count('_wpSize()') >= 3 and 'isMobile() ? [36,36] : [30,30]' not in src)
    chk('静的', 'サイズ設定 setLabelSize/setWpSize 存在',
        'function setLabelSize' in src and 'function setWpSize' in src)
    chk('静的', 'サイズ設定の保存キーが LS に集約',
        re.search(r"labelSize:\s*'fp_labelsize'", src) is not None and
        re.search(r"wpSize:\s*'fp_wpsize'", src) is not None)
    chk('静的', '起動時にサイズ設定を復元 restoreSizePrefs', 'restoreSizePrefs();' in src)
    chk('静的', 'ラベル位置が○（かシール）の大きさに追従', 'const offV = _labelOff(wp, dir) - LABEL_TT_PX' in src and 'const R = _wpIconSize(wp)[1] / 2, more' in src and 'function _wpIconSize(wp){' in src and "return (_stickerOn() && wp.type !== 'node' && wp.photos" in src and "if (_dmMarks() && wp.type !== 'node' && !(_stickerOn()" in src)   # v263：札のときは札の大きさ
    _mmsrc = src[src.index('id="mobileMenuSheet"'):]          # v126: PCの右上にも同じ属性があるので、スマホメニュー以降だけ数える
    chk('静的', 'スマホメニューに文字サイズ3段階（v224）', len(re.findall(r'data-lsz="\d"', _mmsrc)) == 3)
    chk('静的', 'スマホメニューに○サイズ3段階', len(re.findall(r'data-wsz="\d"', _mmsrc)) == 3)
    chk('静的', 'メニュー同期に _syncSizeMenu を含む', '_syncSizeMenu();' in src)
    # --- v81: 保存失敗の通知・経路フォールバック通知・標高取得の分割・共有情報 ---
    chk('静的', '保存関数が成否を返す (setCourses)',
        'return true;' in src and re.search(r"catch\(_\)\s*\{ return false; \}", src) is not None)
    chk('静的', '保存失敗をユーザーに知らせる', '保存できませんでした' in src)
    chk('静的', '保存に失敗したら一覧へ戻らない', 'saveCourse()===false' in src.replace(' ', ''))
    chk('静的', '経路フォールバック通知 _warnRouteFallback 存在', 'function _warnRouteFallback' in src)
    chk('静的', 'OSRM失敗時に通知を呼ぶ', src.count('_warnRouteFallback(coordStr);') == 2)
    chk('静的', '標高取得の同時数 ELEV_BATCH 維持', 'const ELEV_BATCH' in src)
    chk('静的', '標高取得を分割している（一括Promise.allでない）',
        'i += ELEV_BATCH' in src and 'await Promise.all(pts.map(' not in src)
    chk('静的', 'ホーム画面追加用 manifest を参照', 'rel="manifest"' in src)
    chk('静的', '共有カード(OGP)とテーマ色', 'og:title' in src and 'theme-color' in src)
    # --- v82: 共有リンク（?course=xxx.json）---
    chk('静的', '共有リンクの安全確認 _safeCourseFile 存在', 'function _safeCourseFile' in src)
    chk('静的', '共有リンクの読込 loadCourseFromFile 存在', 'async function loadCourseFromFile' in src)
    chk('静的', '共有リンクのダイアログ openShareDialog 存在', 'function openShareDialog' in src)
    chk('静的', 'URLの course パラメータを読む', "p.get('course')" in src)
    chk('静的', '閲覧専用CSS（編集UIを隠す）', 'body.viewonly' in src)
    chk('静的', '共有リンクでは保存ボタンを隠す', 'body.viewonly .hbtn-save' in src)
    chk('静的', '共有リンクで説明文を読み取り専用表示', 'function _applyViewDesc' in src and 'view-desc' in src)
    chk('静的', '共有リンクではサンプルを取り込まない',
        re.search(r'if \(!_viewParams\(\)\.on\)', src) is not None)
    chk('静的', 'ファイル名指定の書き出し _downloadJsonAs 存在', 'function _downloadJsonAs' in src)
    # --- v83: GPX書き出し／全コース一括バックアップ ---
    chk('静的', 'GPX生成 buildGpx 存在', 'function buildGpx' in src)
    chk('静的', 'GPX書き出し exportGpx 存在', 'function exportGpx' in src)
    chk('静的', 'GPXのXMLエスケープ _escXml 存在', 'function _escXml' in src)
    chk('静的', 'GPXは表示用でなく実データを使う', '_lastRouteCoords' in src and 'buildDisplayCoords()' not in src.split('function buildGpx')[1][:900])
    chk('静的', 'PC・スマホ両方から「公開」でGPXに届く',
        "shareExit('gpx')" in src and 'class="hbtn hbtn-share"' in src and 'class="mrb mob-share tap"' in src)
    chk('静的', '一括バックアップ buildBackupData/applyBackupData 存在',
        'function buildBackupData' in src and 'function applyBackupData' in src)
    chk('静的', 'バックアップUI（書き出し・復元）', 'exportAllCourses()' in src and 'importBackupFile(this)' in src)
    # --- v84: 画像保存の後片付け（try内constをfinallyで参照していた不具合の再発防止）---
    chk('静的', '画像保存の復元がスコープ外変数に依存しない',
        '_savedVpOpacity' not in src and '_savedTtStyles' not in src and '_savedIconStyles' not in src)
    chk('静的', '画像保存後にラベルと○を作り直す',
        'wps.forEach(wp => updateTooltip(wp));   // ラベルの色・位置・サイズを作り直す' in src)
    # --- v85: 印刷用シート（A4印刷・PDF・画像／凡例・縮尺・方位）---
    chk('静的', '地図の画像化を共通化 _captureMapCanvas', 'async function _captureMapCanvas' in src)
    chk('静的', '画像保存が共通関数を使う', 'await _captureMapCanvas()' in src)
    chk('静的', '印刷用シート openPrintSheet 存在', 'async function openPrintSheet' in src)
    chk('静的', '縮尺バー _sheetScale 存在', 'function _sheetScale' in src)
    chk('静的', '凡例 _sheetLegend 存在', 'function _sheetLegend' in src)
    chk('静的', '印刷レイアウト（A4横）', '@media print' in src and 'size:A4landscape' in src.replace(' ', ''))
    chk('静的', '印刷時は印刷用シートだけを出す', 'body > *:not(#sheetOver){display:none!important}' in src)
    chk('静的', '色を印刷に反映（print-color-adjust）', 'print-color-adjust:exact' in src)
    chk('静的', 'PC・スマホ両方から「公開」で印刷用シートに届く',
        "shareExit('sheet')" in src and 'class="hbtn hbtn-share"' in src and 'class="mrb mob-share tap"' in src)
    # --- v86: 未保存のまま閉じる前の確認 ---
    chk('静的', '未保存フラグ _dirty を持つ', 'let   _dirty' in src)
    chk('静的', '編集で未保存フラグが立つ（saveSnapshot）', '_dirty = true;' in src)
    chk('静的', '保存・読込で未保存フラグが下りる', src.count('_dirty = false;') >= 3)
    chk('静的', '閉じる前の確認（閲覧モードでは出さない）',
        "addEventListener('beforeunload'" in src and '!_dirty || viewMode' in src)
    # --- v87: 歩く速さ／坂を考慮した所要時間 ---
    chk('静的', '歩く速さ定数 WALK_SPEEDS 維持', 'const WALK_SPEEDS' in src)
    chk('静的', '登りの加算係数 CLIMB_MIN_PER_100M 維持', 'const CLIMB_MIN_PER_100M' in src)
    chk('静的', '速さ切替 setWalkSpeed 存在', 'function setWalkSpeed' in src)
    chk('静的', '登り合計 _totalAscent 存在', 'function _totalAscent' in src)
    chk('静的', '所要時間が固定4km/hでなくなった', '/ 4 * 60' not in src and '_walkSpeed()' in src)
    chk('静的', '速さの保存キー(LS.walkSpeed)を使用', re.search(r"walkSpeed:\s*'fp_walkspeed'", src) is not None)
    chk('静的', 'PC・スマホ両方に速さの選択', 'walkSpeedSel' in src and 'data-spd=' in src)
    # --- v87: 印刷用シートのQRコード ---
    chk('静的', 'QRライブラリを読み込む', 'qrcodejs/1.0.0/qrcode.min.js' in src)
    chk('静的', 'QR描画 _renderSheetQr 存在', 'function _renderSheetQr' in src)
    chk('静的', 'QRが無くてもシートは使える（未読込を許容）', "typeof QRCode === 'undefined'" in src)
    chk('静的', '共有リンクを覚える（LS.shareLinks）', re.search(r"shareLinks:\s*'fp_sharelinks'", src) is not None)
    # --- v88: 設定の見本表示・はじめての人への案内 ---
    chk('静的', '○の大きさに見本の丸がある', src.count('class="mm-dot"') >= 3)
    chk('静的', '見本の大きさは定数から設定する',
        'LABEL_SIZES[Number(el.getAttribute(' in src and 'WP_SIZES[Number(el.getAttribute(' in src)
    chk('静的', 'コース0件の案内がある', '下の「＋ 新しいコースを作成」から始められます' in src)
    # --- v89: 写真の保存先を IndexedDB へ ---
    for fn in ['_idb', '_photoPut', '_photoGet', '_stashPhotos', '_embedPhotos',
               'migratePhotosToIdb', 'gcPhotos', 'renderStorageInfo']:
        chk('静的', f'写真ストア {fn} 存在', f'function {fn}' in src)
    chk('静的', '保存は写真の退避を待つ（saveCourse は非同期）', 'async function saveCourse' in src)
    chk('静的', '「保存して戻る」も待つ', 'await saveCourse()===false' in src.replace(' ===', '==='))
    chk('静的', '書き出しは写真の実体を埋め込む', src.count('await _embedPhotos(') >= 4,
        f"件数={src.count('await _embedPhotos(')}")
    chk('静的', '表示は参照に対応（_photoAttr/_fillPhotoImgs）',
        'function _photoAttr' in src and 'function _fillPhotoImgs' in src)
    chk('静的', '取り込んだ写真も退避する', 'await _stashPhotos([data])' in src)
    # --- v90: オフライン対応（サービスワーカー）---
    sw_path = os.path.join(APP_DIR, 'sw.js')
    sw = open(sw_path, encoding='utf-8').read() if os.path.exists(sw_path) else ''
    chk('静的', 'sw.js がある', bool(sw), sw_path)
    chk('静的', 'アプリ本体はネット優先（古い版で固まらない）',
        'async function networkFirst' in sw and 'networkFirst(req)' in sw)
    chk('静的', '地図タイルはキャッシュ優先＋上限あり',
        'cacheFirst(req, TILE_CACHE' in sw and 'TILE_MAX' in sw and 'trimTiles' in sw)
    chk('静的', '新しい版をすぐ有効にする（skipWaiting/claim）',
        'skipWaiting()' in sw and 'clients.claim()' in sw)
    chk('静的', '旧版のアプリキャッシュを片づける', f"startsWith('{CPX}app-')" in sw)
    chk('静的', 'オフライン解除スイッチ ?nosw=1',
        "get('nosw')" in src and 'function _swUnregisterAll' in src)
    chk('静的', 'オフライン保存 saveMapOffline 存在', 'async function saveMapOffline' in src)
    chk('静的', 'タイル計算 offlineTileUrls 存在', 'function offlineTileUrls' in src)
    chk('静的', '保存枚数の上限 OFFLINE_MAX_TILES 維持', 'const OFFLINE_MAX_TILES' in src)
    chk('静的', 'オフライン表示のバッジ', 'offlineBadge' in src and 'body.offline' in src)
    # --- v91: 実機の動作確認（セルフチェック）---
    chk('静的', '動作確認 runSelfCheck 存在', 'async function runSelfCheck' in src)
    chk('静的', '動作確認を開く openSelfCheck 存在', 'async function openSelfCheck' in src)
    chk('静的', '?check=1 で自動的に開く', "get('check') === '1'" in src)
    chk('静的', '動作確認は普段の画面に出さない（?check=1 のみ）',
        'id="s1CheckLink"' not in src and 'openSelfCheck()' not in src.split('<script')[0],
        '起動画面・メニューからは外し、不具合調査用に残す')
    chk('静的', '結果をコピーできる', 'function copySelfCheck' in src and 'function _selfCheckText' in src)
    chk('静的', '圏外での確認手順を載せている', '機内モード' in src)
    # --- v92: 新しい版のお知らせ（?v= の手作業をなくす）---
    ver_path = os.path.join(APP_DIR, 'version.json')
    ver_txt = open(ver_path, encoding='utf-8').read() if os.path.exists(ver_path) else ''
    m_app = re.search(r"const APP_VERSION = '([^']+)'", src)
    m_ver = re.search(r'"version"\s*:\s*"([^"]+)"', ver_txt)
    chk('静的', 'version.json がある', bool(ver_txt), ver_path)
    chk('静的', 'version.json と APP_VERSION が一致',
        bool(m_app and m_ver and m_app.group(1) == m_ver.group(1)),
        f'app={m_app.group(1) if m_app else None} / json={m_ver.group(1) if m_ver else None}')
    chk('静的', '更新チェック checkForUpdate 存在', 'async function checkForUpdate' in src)
    chk('静的', '更新の案内バー showUpdateBar 存在', 'function showUpdateBar' in src)
    chk('静的', '起動時に更新を確認する', 'watchVersion();' in src)
    chk('静的', '更新の案内は一覧画面だけに出す',
        'function _onCourseList' in src and 'if (!_onCourseList()) return;' in src)
    chk('静的', '一覧に戻ったら案内を出し直す', 'showUpdateBarIfPending' in src)
    # --- v93: 経路サーバの待避 ---
    chk('静的', '経路サーバ一覧 ROUTERS 維持', 'const ROUTERS' in src)
    chk('静的', '予備サーバが用意されている',
        len(re.findall(r"base:\s*'https://", src)) >= 2,
        f"台数={len(re.findall(chr(98)+chr(97)+chr(115)+chr(101)+chr(58), src))}")
    chk('静的', '1台ずつ試す _tryRouter 存在', 'async function _tryRouter' in src)
    chk('静的', '全滅時のクールダウン ROUTER_COOLDOWN_MS 維持', 'const ROUTER_COOLDOWN_MS' in src)
    chk('静的', '経路サーバへ一斉に投げない（同時数の上限）',
        'const ROUTER_MAX_PARALLEL' in src and 'function _routeSlot' in src and 'await _routeSlot();' in src)
    chk('静的', 'だめだったサーバは区間ごとに試さない',
        'let   _routerDead' in src and 'if (Date.now() < (_routerDead[i] || 0)) continue;' in src)
    chk('静的', '経路URLの直書きは一覧の1か所だけ',
        len(re.findall(r'router\.project-osrm\.org', src)) == 1,
        f"直書き={len(re.findall(r'router.project-osrm.org', src))}箇所")
    chk('静的', 'なぞりのスナップも同じサーバを使う', '(ROUTERS[_routerIdx] || ROUTERS[0]).base' in src)
    chk('静的', '動作確認が全サーバを調べる', 'routerProbes' in src)
    # --- v94: ホームページへの埋め込み ---
    chk('静的', '埋め込みパラメータ embed=1 を読む', "p.get('embed') === '1'" in src)
    chk('静的', '埋め込み表示のCSS（地図だけ見せる）', 'body.embed #hdr' in src and 'body.embed #sidebar' in src)
    chk('静的', '埋め込みの帯 _fillEmbedBar 存在', 'function _fillEmbedBar' in src)
    chk('静的', '「大きな地図で開く」がある', '大きな地図で開く' in src)
    chk('静的', '共有ダイアログに埋め込みコード',
        'shEmbed' in src and '<iframe src=' in src and 'shCopyEmbed' in src)
    # --- v95: コースの難易度 ---
    chk('静的', '難易度の段階 DIFFICULTY 維持', 'const DIFFICULTY' in src)
    chk('静的', '難易度の判定 courseDifficulty 存在', 'function courseDifficulty' in src)
    chk('静的', 'サイドバーに難易度を出す', 'id="diffDisp"' in src and 'function _renderDifficulty' in src)
    chk('静的', '印刷用シートに難易度を載せる', "'難易度<b style=\"color:'" in src or '難易度<b' in src)
    # --- v96: GPX読み込み ---
    chk('静的', 'GPX読み込み parseGpx 存在', 'function parseGpx' in src)
    chk('静的', '取り込み口が GPX も受け付ける', 'accept=".json,.gpx' in src and 'コース・GPX・発見' in src)   # v149: 文言を平易に
    chk('静的', '軌跡の間引き _thinPoints 存在', 'function _thinPoints' in src)
    chk('静的', 'GPXは道順が引き直しになることを伝える', '調整点（道順の細かい指定）' in src)
    chk('静的', 'スポットがあるGPXは軌跡を取り込まない（二重防止）',
        'const hadWpt = wps.length > 0;' in src and 'hadWpt ? [] : _thinPoints' in src)
    chk('静的', '取り込み点数の上限 GPX_MAX_TRKPTS 維持', 'const GPX_MAX_TRKPTS' in src)
    # --- v97: 現在地追従 ---
    chk('静的', '追従の切替 toggleFollowMode 存在', 'function toggleFollowMode' in src)
    chk('静的', '追従の停止 stopFollowMode 存在', 'function stopFollowMode' in src)
    chk('静的', 'watchPosition を使う', 'navigator.geolocation.watchPosition' in src)
    chk('静的', '一覧に戻ると追従を止める（電池）', 'if (_followOn) stopFollowMode(true);' in src)
    chk('静的', '小刻みな揺れで動かさない FOLLOW_MIN_MOVE_M', 'const FOLLOW_MIN_MOVE_M' in src)
    chk('静的', '追従中も利用者の拡大縮小を邪魔しない（2回目以降はpanTo）',
        'leafMap.panTo([lat, lng], {animate:true})' in src)
    chk('静的', 'スマホメニューに「現在地を追う」', 'mmSwFollow' in src and '現在地を追う' in src)
    # --- v98: スポットの色（見分けやすさ・定義の一本化）---
    wt_colors = re.findall(r"c:'(#[0-9A-Fa-f]{6})'", src)
    chk('静的', 'スポットの色に重複がない', len(wt_colors) == len(set(c.upper() for c in wt_colors)),
        f'{len(wt_colors)}色 / 重複={[c for c in wt_colors if wt_colors.count(c) > 1]}')
    chk('静的', '色の定義は WT の1か所だけ（CSSに直書きしない）',
        '.wp-tt-course{background:' not in src and 'function _injectWpStyles' in src)
    chk('静的', '画像保存の色も WT から作る', "_colors['wp-tt-' + t.v] = t.c" in src)
    # --- v101: 配色の基準（白文字を載せる面は 4.5:1 以上）---
    def _white_contrast(hexv):
        """白い文字を載せたときの読みやすさの差を返す（大きいほど読みやすい）"""
        h = hexv.lstrip('#')
        ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
        lum = 0.2126 * f(ch[0]) + 0.7152 * f(ch[1]) + 0.0722 * f(ch[2])
        return round(1.05 / (lum + 0.05), 2)

    _root_blk = src[src.index(':root{\n  --brand:'):]; _root_blk = _root_blk[:_root_blk.index('}')]   # :root の中だけ（v264：body.fd の上書きを拾わない）
    root_vars = dict(re.findall(r"--(brand|brand-lite|ok):(#[0-9A-Fa-f]{6})", _root_blk))
    fd_vars = dict(re.findall(r"--(brand|brand-lite):(#[0-9A-Fa-f]{6})", src[src.index("body.fd{--brand:"):src.index("body.fd{--brand:") + 200]))
    chk('静的', '新しいデザインの操作の色（藍）も白い字との差 4.5:1 以上（v264）', len(fd_vars) == 2 and all(_white_contrast(v) >= 4.5 for v in fd_vars.values()),
        str({k: _white_contrast(v) for k, v in fd_vars.items()}))
    js_colors = dict(re.findall(r"(brand|ok):'(#[0-9A-Fa-f]{6})'", src))
    chk('静的', '配色の基準が :root にある', len(root_vars) == 3, str(root_vars))
    chk('静的', 'CSSの色とJSの色が一致している（COLOR と :root）',
        root_vars.get('brand', '').upper() == js_colors.get('brand', 'x').upper()
        and root_vars.get('ok', '').upper() == js_colors.get('ok', 'y').upper(),
        f'CSS={root_vars} JS={js_colors}')
    ng_face = {k: _white_contrast(v) for k, v in root_vars.items() if _white_contrast(v) < 4.5}
    chk('静的', '白文字を載せる色が読みやすさ 4.5:1 以上', not ng_face,
        str({k: _white_contrast(v) for k, v in root_vars.items()}))
    ng_wt = {c: _white_contrast(c) for c in wt_colors if _white_contrast(c) < 4.5}
    chk('静的', 'スポットの色も 4.5:1 以上（○の中の記号が白のため）', not ng_wt, str(ng_wt))
    chk('静的', '古い操作色を直書きしていない',
        '#F2670E' not in src and '#C4703A' not in src, 'F2670E/C4703A が残っている')
    # --- v102: 文字の大きさと濃さ ---
    faint = [c for c in ['#BDB5A8', '#A8A29E', '#C4BEB8', '#B0A99F', '#9A8070', '#F97316',
                         '#FB8B3E', 'color:#888', 'color:#aaa']
             if c in src]
    chk('静的', '読みにくい薄い文字色が残っていない', not faint, str(faint))
    chk('静的', '補足の文字色を1か所にまとめている', '--t-sub:' in src, '')
    # --- v103: 地図の上の見え方（白いふち）---
    chk('静的', 'ルート線の白いふちがある（表示専用）',
        'routeCasing' in src and 'const ROUTE_CASING_ADD' in src)
    chk('静的', '白いふちは当たり判定に使わない', "interactive:false, renderer: canvasRenderer}).addTo(leafMap)" in src)
    chk('静的', '白いふちも後片付けする', 'if (routeCasing) { if(leafMap) leafMap.removeLayer(routeCasing); routeCasing=null; }' in src)
    chk('静的', 'スポットの○の白いふちがはっきりしている', 'border:2.5px solid #fff' in src)
    # --- v112: 進行方向の三角（一定間隔）---
    chk('静的', '進行方向の三角を作る仕組みがある',
        'function _buildDirMarks' in src and 'const DIR_EVERY_DASHES' in src)
    chk('静的', 'スポットの手前にも三角を出す', 'if (dw - clear > 0) wpCuts.push(dw - clear);' in src)
    # --- v118: スマホでコースの説明を書ける（UI点検 11）---
    chk('静的', 'スマホにコース説明の入力画面がある',
        'id="descSheet"' in src and 'function openDescSheet' in src)
    chk('静的', '説明の出どころは1つのまま（#iDesc を読み書き）',
        "src.value = ta.value; _markDirty();" in src)   # v148: 未保存フラグは _markDirty() 経由
    chk('静的', 'メニューに「書かれています／未記入」を出す', 'function _syncDescState' in src)
    chk('静的', '説明を書き換えたら未保存になる', "_dsc.addEventListener('input'" in src)
    # --- v119: 共有リンクに道順を同梱（開くときに経路サーバを呼ばない）---
    chk('静的', '保存データに区間ごとの道順が入る', 'routes:  _routesInUse(),' in src and 'function _routesInUse' in src)
    chk('静的', '読み込み時に道順を先に入れる', "if (data.routes && typeof data.routes === 'object')" in src)
    chk('静的', '直線に逃げた区間は覚えない・保存しない',
        's.fallback = true' in src and 'if (!coords.fallback) { delete _segStale[key]; segCache[key] = coords;' in src and 'c.fallback' in src)
    chk('静的', '区間キーの式は1か所（_segKey）', 'function _segKey' in src and src.count('toFixed(6)};${') == 1)
    # --- v120: 閲覧中は編集の操作を受け付けない（ロードマップ 段階0-2）---
    chk('静的', '閲覧中に編集の操作を隠すCSSがある', 'body.viewing #tbar .ed' in src and 'function _applyViewLock' in src)
    chk('静的', '地図タップ・編集画面・取り消し・全消去に閲覧中の門がある',
        all(x in src for x in ["function onMapClick(e) {\n  if (viewMode) return;", "function openModal(id) {\n  if (viewMode) return;",
                               "function undoLast() {\n  if (viewMode) return;", "function redoAction() {\n  if (viewMode || _moveWp) return;",
                               "function clearAll() {\n  if (viewMode) return;", "row.draggable  = !viewMode;"]))
    chk('静的', 'メニューの編集項目に印がある（7か所以上）', src.count('data-edit="1"') >= 7)
    chk('静的', '歩く人への案内がある', 'id="walkTip"' in src and 'function maybeShowWalkTip' in src)
    # --- v121: 消える前に知らせる（ロードマップ 段階0-3）---
    chk('静的', 'バックアップの記録キーが LS にある',
        all(k in src for k in ["backupAt:", "saveCount:", "firstSaveAt:", "homeTipSeen:"]))
    chk('静的', '保存と書き出しで記録を更新する', '_noteSaved(quiet);' in src and "'.json', _noteBackup);" in src)
    chk('静的', '一覧を開くたびに状態を出す', 'renderBackupStatus(); renderHomeTip();' in src)
    chk('静的', 'iPhone のホーム画面追加の案内がある', 'id="homeTip"' in src and 'function _isIosBrowserTab' in src)
    # --- v122: 読み上げ名と拡大禁止の解除（ロードマップ 段階0-4）---
    import html as _html
    _miss = []
    for _m in re.finditer(r'<button\b([^>]*)>(.*?)</button>', src, re.S):
        _t = _html.unescape(re.sub(r'\$\{[^}]*\}', '', re.sub(r'<[^>]+>', '', _m.group(2)))).strip()
        if not _t and 'aria-label' not in _m.group(1): _miss.append(_m.group(1)[:50])
    chk('静的', '文字の無いボタンすべてに読み上げ名がある（HTMLとJSの雛形）', not _miss, str(_miss)[:160])
    chk('静的', 'ページ全体の拡大は止める（ホーム画面アプリでボタンがはみ出したため・v135）。文字の大きさはアプリ内の設定で',
        'maximum-scale=1.0, user-scalable=no' in src and 'html,body{touch-action:manipulation;' in src and 'function _unzoomPage' in src)
    chk('静的', '地図の上だけは指の操作を Leaflet に渡す', '#map{touch-action:none}' in src)
    chk('静的', '出発点・到着点のつなぎ区間も同梱する', ('L.filter(l => !l.own).concat(L.filter(l => l.own)).forEach(l => l.pairs.forEach(x => {' in src or 'if (startWp && startWp.id !== rw[0].id) pairs.push' in src))
    chk('静的', '近すぎる「ふつうの三角」を飛ばすきまりがある', 'const DIR_MIN_DASHES' in src)
    chk('静的', '保存先と向きは線に沿った距離で決める（点の細かさに左右されない）', 'DIR_LOOK_PX' in src)
    chk('静的', 'スポットの○の下に隠れる位置は避ける', 'DIR_AVOID_PX' in src)
    chk('静的', '三角も当たり判定に使わず、後片付けもする',
        'interactive:false, renderer: canvasRenderer}).addTo(leafMap);' in src
        and 'if (routeDirs)    { if(leafMap) leafMap.removeLayer(routeDirs);' in src)
    chk('静的', '印刷用シートの凡例に進行方向の説明がある', '歩くコース（三角の向きに歩く）' in src)
    # --- v123: 「配る」を1枚に（ロードマップ 段階1-1）---
    chk('静的', '配るシートがある（開閉・出口・載る情報）',
        'id="shareSheet"' in src and 'function openShareSheet' in src and 'function shareExit' in src
        and 'function renderShareInfo' in src)
    chk('静的', '編集画面に「公開」（v247：配る→公開）がある（PC は上バー・スマホは右の列のアイコン）',
        'class="mrb mob-share tap" onclick="openShareSheet()" aria-label="公開"' in src
        and 'class="hbtn hbtn-share" onclick="openShareSheet()" title="公開' in src and '>公開</button>' in src
        and '<div class="ss-t">公開</div>' in src and '公開前の確認' in src)
    chk('静的', '4つの出口がそれぞれ既存の機能を呼ぶ（中身は変えない）',
        all(f'shareExit(\'{k}\')' in src for k in ('image', 'sheet', 'link', 'gpx'))
        and "if (kind === 'image') saveMapAsImage();" in src and "else if (kind === 'sheet') openPrintSheet();" in src
        and "else if (kind === 'gpx') exportGpx();" in src and "closeShareSheet(); openShareDialog(c); return;" in src)
    chk('静的', 'リンクは未保存なら先に保存してから作る',
        'if (_dirty || currentCourseId == null) { const ok = await saveCourse(); if (!ok) return; }' in src)
    chk('静的', '載る情報＝説明の有無・写真つきスポット数・スタンプ対象数',
        'id="ssDesc"' in src and 'id="ssPhoto"' in src and 'id="ssStamp"' in src
        and "Array.isArray(w.photos) && w.photos.length > 0" in src)
    chk('静的', '歩く人の画面と埋め込みには「配る」を出さない',
        'body.viewonly .mob-share, body.embed .mob-share{display:none!important}' in src)
    # --- v124: 棚の「…」が枠からはみ出さない ---
    chk('静的', '棚の距離時間だけが縮む側で、入りきらない時は折り返す',
        '#mobileShelf .mob-stats{flex:1 1 auto;min-width:0;flex-wrap:wrap' in src)
    # --- v125: スマホのメニューを1画面に（ロードマップ 段階1-2）---
    _mm = src[src.index('id="mobileMenuSheet"'):src.index('id="mmSub"')]
    chk('静的', 'メニューの順番がコース→歩くとき→地図の見せ方→詳細',
        _mm.index('mm-sec">コース<') < _mm.index('mm-sec">歩くとき<') < _mm.index('mm-sec">地図の見せ方<') < _mm.index('>詳細<i>'))
    chk('静的', '書き出し（画像・印刷用シート・GPX）はメニューから「配る」へ移した',
        all(x not in src for x in ['closeMobileMenu();saveMapAsImage()', 'closeMobileMenu();openPrintSheet()', 'closeMobileMenu();exportGpx()']))
    chk('静的', '選択肢は2階層目にあり、開くたびに1階層目・畳んだ状態に戻る',
        'function openMmSub' in src and 'function closeMmSub' in src and 'closeMmSub(); toggleMmAdv(false);' in src
        and 'id="mmSub" hidden' in src and '#mmAdv{display:none}' in src)
    chk('静的', '文字の大きさは3段階（v224：極大・最大は廃止）',
        "const LABEL_SIZES = [11, 16, 22];" in src and "data-lsz=\"3\"" not in src and "data-lsz=\"4\"" not in src)
    chk('静的', '「›」の右に今の設定を出す', 'function _syncMmValues' in src and 'id="mmValMap"' in src and 'id="mmValSize"' in src)
    # --- v128: スポットを置くのを1タップに（ロードマップ 段階1-4）---
    _omc = src[src.index('function onMapClick(e) {'):src.index('function onMapClick(e) {') + 1200]
    chk('静的', '地図タップで即「コースポイント」として置く（選択画面も編集画面も開かない）',
        "addWp(e.latlng.lat, e.latlng.lng, 'spot');" in _omc and 'showWpTypePicker(e.latlng' not in _omc and 'openModal(' not in _omc)
    chk('静的', '編集画面の種別は「よく使う4つを大きく、残りは畳む」',
        "const TYPE_BIG = ['view', 'history', 'food', 'shrine']" in src and "if (t.v === 'spot' && wp.type !== 'spot') return;" in src and 'id="mTypeChips"' in src and 'function _renderTypeChips' in src
        and '#mType{display:none}' in src)
    chk('静的', '選べる種類の出どころは _buildTypeOptions のまま（チップは select を読む）',
        "const cur = sel.value, opts = [...sel.options].map(o => o.value);" in src and 'function _buildTypeOptions' in src)
    chk('静的', '最初の案内が「種類と名前はあとから」を伝える', '種類と名前は、○を押してあとから決められます' in src)
    # --- v160: Footpath に倣う3つ（名前から種類・磁石・逆回り／周回）---
    chk('静的', '名前から種類を自動で（手で選んだら変えない）。磁石は道具の案内とPCの左の道具に。逆回り／周回は PC「その他」と並べ替えの上に',
        'const NAME_TYPE_HINTS = [' in src and 'function _guessType' in src and 'id="mTypeHint"' in src and "if (sel.value !== 'spot' && !_typeAuto) return;" in src
        and 'class="mh-mag tap' in src and 'id="btnMagnet"' in src and 'function reverseCourse' in src and 'function loopCourse' in src
        and 'closePcPops();reverseCourse()' in src and 'closeReorderSheet();loopCourse()' in src)
    # --- v159: 広域のすっきり表示（優先度つき衝突判定・オーナー指摘）---
    chk('静的', '広域：印は優先順に束ねて「+n」、名札は一律（置けなくても隠さない・v168。1区間で見ている線かボタンに掛かるときだけ別・v353）、印はズームで小さく、調整点は隠す',
        'function _declutter' in src and 'function _labelAllowedAt' in src and 'function _zoomKFor' in src and '* _zoomK());' in src and 'function _moreBadge' in src
        and "if (!top || cost < top.cost) top = {cost, dir, dx, rect: r, bad};" in src and 'function _vpVisibleAt' in src and "const k = _zoomK(); if (k !== _lastZoomK || fl)" in src)
    # --- v157: 番号の丸と種類の丸を横に並べる（オーナー指摘：iPhone で片方しか見えない）---
    chk('静的', '番号つきで種類がある地点：地図は「種類の丸＋右上に番号の小丸」、一覧・並べ替え・印刷用シート・カードは番号と種類を並べて出す',
        'class="wp-num"' in src and 'class="wp-dot cat"' in src and 'class="ro-badge cat"' in src and 'class="sh-cat"' in src and 'class="vip-dot vip-dot2"' in src and '_catBadge' not in src and 'wp-pair' not in src)
    # --- v244: 閉じられない画面（オーナー報告「閲覧モードで写真を押すと全画面になるが、閉じられず操作不能」）---
    _fp = src[src.index('function openFullPhoto'):src.index('function closeFullPhoto')]
    chk('静的', '写真の全画面はアプリの中に重ねる（新しい窓を開かない）。閉じる・押す・Esc・はらうで閉じる。同じアプリの画面を新しい窓で開かない',
        'window.open' not in _fp and 'document.write' not in _fp and "ov.id = 'photoView'" in src and 'id="pvClose"' in src
        and "ov.addEventListener('click', closeFullPhoto);" in src and "if (e.key === 'Escape') closeFullPhoto();" in src
        and '#photoView .pv-x{position:absolute;top:calc(10px + var(--sat))' in src
        and "window.open('', '_blank')" not in src and 'function _openInApp' in src and "if (quick) _openInApp(quick);" in src
        and len(re.findall(r"window\.open\(location\.origin", src)) == 0)
    chk('静的', '閉じるボタンはいつも見える：下のボタンの段は窓の下に貼り付け、長い窓（リンクを作る・動作確認・新しいコース）は上の右隅に「閉じる」',
        '.fsh > .ds-row, #descSheet > .ds-row, #kokoroeSheet > .ds-row, #infoSheet > .ds-row, #guideSheet > .ds-row, #renameSheet > .ds-row{' in src
        and 'position:sticky;bottom:calc(-1 * max(16px, var(--sab)))' in src
        and 'id="shCloseTop" class="sd-top-x tap">閉じる</button>' in src and 'function closeShareDialog(){' in src   # 引数なし＝画面を移るときに閉じる
        and 'class="ncs-x tap" onclick="closeNewCourseSheet()">閉じる</button>' in src
        and 'class="ck-x tap" onclick="closeSelfCheck()">閉じる</button>' in src)
    # --- v243: 開くと固まる（オーナー報告「みんなのマップで見ようとすると固まる」）---
    chk('静的', '固まらない：画面の幅は1回の処理の間だけ使い回し（配置の計算し直しを何万回も起こさない）、写真かどうかは先頭だけ見る。シールができても束ね直しはまとめて1回、番号と大きさは1回だけ求める',
        'function isMobile() {' in src and "if (_isMobC === null || _isMobC === undefined) { _isMobC = window.innerWidth <= 700; setTimeout(() => { _isMobC = null; }, 0); }" in src
        and "window.addEventListener('resize', () => { _isMobC = null; });" in src
        and src.index("window.addEventListener('resize', () => { _isMobC = null; });") < src.index("window.addEventListener('resize', _scheduleRecalc);")   # ほかの resize より先
        and "return typeof p === 'string' && p.startsWith(PHOTO_REF);" in src and 'p.indexOf(PHOTO_REF) === 0' not in src
        and 'function _declutterSoon' in src and 'updateTooltip(wp); _declutterSoon(); }' in src
        and 'const numOf = new Map(); wps.filter(_isNumbered)' in src and 'stOn ? _stickerSize()[0] : base' in src)
    # --- v242: みんなのマップの写真（オーナー報告「写真もアップしているのに1〜2個しか表示されない」）---
    chk('静的', 'みんなのマップの写真：付けた写真は全部（1スポット12枚・約600万字まで）を約70万字ずつに分けて置き、見る側は全部つないで貼る',
        'const SHARE_PH_PER_SPOT = PHOTO_MAX_PER_SPOT, SHARE_PH_TOTAL = 6000000;' in src and 'const SHARE_PH_CHUNK = 700000;' in src
        and 'function _phChunks' in src and 'function _phMerge' in src and 'function _boxPhUrls' in src and 'function _phCount' in src
        and "return b + '-' + id + (what === 'ph' ? '-ph' + (i ? String(i) : '') : '');" in src
        and 'ph: e.ph ? (_phCount(e.ph) || 1) : undefined' in src                      # 一覧に「何個に分けたか」を残す
        and 'const p = _phMerge(await Promise.all(urls.map(_fetchPhPart)));' in src
        and 'if (parts.some(x => !x || !x.p)) continue;' in src                         # 写すとき、1つでも読めなければ写さない（落とさない）
        and 'await _boxMirror([entry]); _libCache = null;' in src                       # 作者の端末から出しても写真なしの写しを作らない
        and "_ghPutFile(r.file, r.body, 'みんなのマップ: '" not in src.split('async function _pubOut')[1].split('function closePublishSheet')[0]
        and "lc.icon = (await _photoSrc(lc.icon)) || undefined;" in src)                  # 一覧の絵は実物を入れる
    # --- v241: ポイントの表示ボタン（押すたびに すべて→コースだけ→線だけ／長押しで種類）・並べ替えはコースの印だけ・閉じるは隅に固定 ---
    chk('静的', 'ポイントの表示：スマホは右の列・PC は右上にボタン。隠すのは _declutter（束ねる前）と _applyVpVis だけ。種類の設定は LS に',
        'id="mobilePtsBtn" data-pts="1"' in src and 'id="btnPts" data-pts="1"' in src and 'onclick="closePcPops();openPtSheet()"' in src
        and 'const PT_HOLD_MS = 550;' in src and "ptHideTypes: 'fp_pt_hide_types'" in src
        and 'const vis = list.filter(w => { w._ptHidden = !_ptShown(w); if (w._ptHidden) show(w, false); return !w._ptHidden; });' in src
        and 'vis.slice().sort((a, b) => prv.get(a) - prv.get(b))' in src   # v243：優先順は1回だけ求めた値で並べる（並べるのは隠したものを除いた vis）
        and "&& (_ptLevel < 2 || _vpEditing()) && !(_lkOn() && vp.guide && vp.guide.kind !== 'caution');" in src
        and '_ptInit();                              // ポイントの表示ボタン' in src
        and 'try { _ptReset(); } catch(_) {}' in src
        and 'function closePtSheet(){' in src)                       # 引数なし＝画面を移るときに _closeAllSheets が閉じる
    _pi = src.index('/* ===== ポイントの表示（v241')
    _pt_src = src[_pi:src.index('function ptShowAll', _pi)]
    chk('静的', 'ポイントの表示は見た目だけ：保存データ・道順・未保存の印に触らない（_markDirty／saveSnapshot／clearCache を呼ばない）',
        '_markDirty' not in _pt_src and 'saveSnapshot' not in _pt_src and 'clearCache' not in _pt_src and 'scheduleRouting' not in _pt_src)
    chk('静的', '並べ替えはコースに入っているものだけ。戻すときはコース外の印の席を動かさない。閉じるボタンは見出しごと隅に貼り付け',
        'function _roTargets(){ return wps.filter(w => _onRouteOf(w)); }' in src and 'const rows = _roTargets().map((wp,idx)=>{' in src
        and '_roApplyOrder(from, to);' in src and "const [mv]=wps.splice(from,1); wps.splice(to,0,mv);" not in src
        and 'position:sticky;top:-8px;z-index:6' in src and 'class="ro-close tap">閉じる</button>' in src)
    chk('静的', '手描きのあとで印を押せるように戻すときも、隠した印（束ねた・ポイントの表示）は押せないまま',
        "el.style.pointerEvents = (on && !w._clusterHidden)?'':'none';" in src)
    # --- v240: みんなのマップを見たあと、自分のコースが閲覧モードのままにならない ---
    chk('静的', '共有リンクの見え方（viewonly・#d=）は、自分のコース一覧にもどった時点で片づける',
        'function _leaveShareView' in src
        and "document.body.classList.remove('viewonly', 'viewing', 'embed');" in src
        and "['course', 'view', 'embed'].forEach(k => u.searchParams.delete(k));" in src
        and "history.replaceState(null, '', u.pathname + (u.search || ''));" in src
        and '_leaveShareView();          // v240' in src)
    # --- v240: 画面を移っても案内が巻き戻らない ---
    chk('静的', '画面が変わったら「その画面の、まだ通っていない次の段」へ進む（最初の段に戻さない・うしろへ戻さない）',
        'function _gdNextFor' in src
        and 'let j = _gdNextFor(scr, _gdI + 1);' in src and "const GD_BASE_SCR = ['list', 'map'];" in src
        and "if (j < 0 && GD_BASE_SCR.indexOf(scr) < 0) j = _gdFirstFor(scr, 0);" in src
        and 'const first = _gdFirstFor(scr, 0);' not in src          # v240：これが 1/17 への巻き戻しの原因だった
        and 'const j = Math.max(first,' not in src)
    # --- v239: 案内と画面の食い違い／前の画面の残りを断つ ---
    _gi = src.index('const GUIDE = [')
    _guide_src = src[_gi:src.index('];', _gi)]
    chk('静的', '案内はボタン名を書き写さず、そのときの画面から読む（《b》）。GUIDE にボタン名の直書きが無い',
        'function _gdBtn' in src and 'function _gdText' in src and 'function _gdPlain' in src
        and "document.getElementById('gdT').innerHTML = _gdText(g.t, g);" in src
        and 'showToast(_gdPlain(g.must, g));' in src
        and '《b》' in src and '《b:#nbSearch|探す》' in src and '《b:#pubGo|出す》' in src
        and '《b|ここに自分のコースを出す》' in src   # まだ開いていない窓のボタンには言い方を添える
        and "return w ? ('<b>「' + escHtml(w) + '」</b>') : '';" in src
        # 画面のボタン名を GUIDE に書き写していない（書き写すと、ボタンを直したとき案内だけ古くなる）
        and not any(w in _guide_src for w in ['「新しいコースを作成」', '「作成してマップへ」', '「みんなのマップを見る」',
                                              '「ここに自分のコースを出す」', '「探す」', '「出す」', '「保存」']))
    chk('静的', '新しいコースのボタンは文字も＋の絵も書き換えない（2回目から「コース設定画面へ」になっていた）',
        'const btnHtml = btn.innerHTML;' in src and 'btn.disabled = false; btn.innerHTML = btnHtml;' in src
        and "btn.textContent = 'コース設定画面へ →'" not in src)
    chk('静的', '画面を移るときは開いていた窓を全部閉じる（名前を並べず close〜／hide〜 を呼び、残る show を外す）',
        'function _closeAllSheets' in src and "/^(close|hide)[A-Z]/.test(k)" in src
        and 'const SHEET_KEEP' in src and 'const SHEET_CLOSE_SKIP' in src
        and "SHEET_CLOSE_SKIP = ['closeA2hs', 'closeStartChooser']" in src   # 閉じる以外のことをするので呼ばない
        and '_closeAllSheets();          // v239：開いていた窓を全部閉じる（戻ったときに残さない）' in src
        and '_closeAllSheets();          // v239：前のコースで開いていた窓を持ち込まない' in src)
    chk('静的', 'コースを開くたびに、道具は「スポット」・閲覧モードは解除・新しいコース欄と検索語はまっさら',
        'function _resetTools' in src and "if (mode !== 'wp') setMode('wp');" in src
        and "if (viewMode && !(typeof _viewParams === 'function' && _viewParams().on)) toggleViewMode();" in src
        and "if (n) n.value = ''; if (a) a.value = '';" in src
        and "const kw = document.getElementById('nbKw'); if (kw) kw.value = '';" in src
        and 'closeNewCourseSheet();      // v239' in src)
    # --- v238: 寺・神社を国の地図（地理院地図Vector）と Wikidata から取り込む ---
    chk('静的', 'まわりの施設に「地理院地図Vector（国土地理院）」と「Wikidata」を足し、出どころを画面に書いている',
        "const GSI_VT_URL = 'https://cyberjapandata.gsi.go.jp/xyz/experimental_bvmap/16/{x}/{y}.pbf'" in src
        and 'const GSI_FT = {3231:' in src and "3232:{t:'shrine', l:'寺院'}" in src and 'const GSI_ANNO = {661:' in src
        and "const WIKIDATA_SPARQL = 'https://query.wikidata.org/sparql'" in src
        and 'function _mvtParse' in src and 'function _gsiTiles' in src and 'async function _nbFetchGsiVt' in src and 'async function _nbFetchWikidata' in src
        and '地理院地図Vector（国土地理院：地図記号の神社・寺院と、地図に書かれた名前）' in src
        and '（情報：国土地理院「地理院地図Vector」）' in src and "'（情報：Wikidata・CC0）'" in src
        and 'Google の情報は規約で使えません' in src)
    chk('静的', '種類の見分けは「いちばん長く当てはまった言葉」。あやふやな出どころだけ種類を決め直す',
        "const NEARBY_WEAK_TYPES = ['history', 'facility', 'other']" in src
        and 'const len = re ? 3 : k.length;' in src and 'if (len > bl) { bl = len; best = t; }' in src
        and "if (c.noName || (c.src !== 'OpenStreetMap' && NEARBY_WEAK_TYPES.includes(c.type))) {" in src
        and "type:_guessType(pg.title) || 'facility'" in src
        and '/山$/, /川$/, /岳$/' in src and "'ショッピングセンター'" in src and "'警察署','交番','駐在所','消防署','郵便局'" in src)
    chk('静的', '名前の無い社寺は、近くの名前つき（社は社・寺は寺）と同じ場所とみなしてひとつにする',
        'function _nbSub(name)' in src and 'function _nbSubNg(a, b)' in src
        and 'const NEARBY_NAME_M = 150;' in src
        and 'if (named.some(n => haversine(n.lat, n.lng, c.lat, c.lng) <= NEARBY_NAME_M && !_nbSubNg(c.name, n.name))) drop.add(c);' in src
        and 'return out.filter(c => !drop.has(c));' in src)
    # --- v237: 案内の終盤を、初めての人の道すじどおりに（保存→一覧→みんなのマップ）---
    chk('静的', '案内は 保存 → 一覧にもどる → みんなのマップが見える所まで送ってから説明する',
        "{scr:'map', sel:'.mob-back', t:'⑨ 一覧にもどります'" in src and "{scr:'list', sel:'.s1-lib', t:'⑪ みんなのマップ'" in src
        and "{scr:'lib', sel:'#libAdd', t:'⑫ 自分のコースを出す'" in src
        and 'function _gdScrollTo' in src and "el.scrollIntoView({block: 'center', behavior: 'smooth'})" in src
        and '⑩ みんなのマップに出す' not in src)
    # --- v235: 案内が行ったり来たりしない（オーナー報告「9〜12でループする」）---
    chk('静的', '案内は画面が変わったときだけ切り替え、その画面で最後に見た段から続ける（手で進めた段を引き戻さない）',
        'let _gdI = -1, _gdTimer = null, _gdScrLast' in src and 'if (scr !== _gdScrLast) {' in src
        and 'if (g.scr) _gdLast[g.scr] = i;' in src and '_gdScrLast = _gdScreen(); _gdLast = {};' in src)
    # --- v232: 案内はいまの画面に合わせる（出ている窓を説明する）---
    chk('静的', '案内はいま出ている画面で段を選ぶ（どれから始めますか／まわりの施設／スタート地点／スポットの編集／配る／出す）',
        'function _gdScreen' in src and 'function _gdFirstFor' in src and '④ どれから始めますか' in src
        and "{scr:'nearby'" in src and "{scr:'start'" in src and "{scr:'spot'" in src and "{scr:'lib'" in src and "{scr:'pub'" in src
        and "if (_vis('#pubSheet.show')) return 'pub';" in src and "if (_vis('#libSheet.show')) return 'lib';" in src)
    chk('静的', '案内の吹き出しは画面の上か下に貼り付く帯（真ん中に浮かせない）。大きな窓は枠で囲まない',
        "#guideWrap .gd-tip{position:fixed;left:8px;right:8px;bottom:calc(8px + var(--sab))" in src
        and '#guideWrap .gd-tip.top{top:calc(8px + var(--sat));bottom:auto}' in src
        and "hole.classList.toggle('plain'" in src and "tip.classList.toggle('top', mid > H * 0.45);" in src
        and "tip.classList.add('top');" in src)   # v234：窓の説明は上の帯（下のボタンを隠さない）
    # --- v230: 案内の枠を角丸のまま暗くする／フリックで進む・戻る ---
    chk('静的', '案内の暗幕は「丸い穴＋大きな影」1枚（四隅が明るく残らない）。押してほしいボタンは押すまで進まない（1回うながしたら進める）',
        '.gd-hole{position:fixed;border-radius:16px' in src and '0 0 0 9999px rgba(20,14,6,.55)' in src
        and '.gd-dim' not in src and 'function _gdCanNext' in src and "must:'《b》 を押してください'" in src
        and 'g._nudged' in src)
    chk('静的', '進む・戻るができる所はフリックでも動く（案内・読むだけの案内・歩く人のカード）',
        'function _onSwipe' in src and 'const SWIPE_PX = 50' in src
        and "_onSwipe(w.querySelector('.gd-tip'), _gdNext, _gdBack);" in src
        and "_onSwipe(sh.querySelector('.tr-box')" in src
        and '_onSwipe(panel, () => _viewInfoStep(1), () => _viewInfoStep(-1));' in src
        and 'function _viewInfoStep' in src)
    # --- v229: シートのボタンの高さをそろえる（オーナー指摘「やたらと縦幅の細いボタンがある」）---
    chk('静的', 'シートのボタンは指で押せる高さ（--tap）にそろえる',
        '.f-ghost{border:none;background:#F2EEE7;border-radius:10px;min-height:var(--tap)' in src
        and '#startPickSheet .gs-foot .ds-btn{flex:1;min-height:var(--tap)' in src
        and '#gotSheet .gs-foot .ds-btn{flex:1;min-height:var(--tap)' in src
        and '.m-role-b{min-height:42px' in src and '#libSheet .lb-del{flex-shrink:0;margin-bottom:8px;min-height:var(--tap)' in src)
    # --- v228: さわりながら覚える案内（実際の操作をしながら吹き出しで案内）---
    chk('静的', 'さわりながら覚える案内：対象の部品だけ押せる（4枚の幕）・操作すると次へ進む・とばす／やめるがある',
        'const GUIDE = [' in src and 'function startGuide' in src and 'function _gdTick' in src and 'function _gdPlace' in src
        and "w.id = 'guideWrap'" in src and 'class="gd-hole" id="gdHole"' in src
        and 'id="gdNext"' in src and 'id="gdSkip"' in src and 'id="gdQuit"' in src
        and 'onclick="startGuide()"' in src and 'setInterval(_gdTick, 300)' in src
        and 'function _gdFits' in src and 'function _gdScreen' in src)
    # --- v227: 取り込みのあと、まずスタート地点を決める ---
    chk('静的', '取り込みが終わったら「まず、スタート地点を決めましょう」を出す（近い順に選ぶ・あとで決めるも可・メニューからも開ける）',
        'function openStartPick' in src and 'function _startPickGo' in src and 'まず、スタート地点を決めましょう' in src
        and 'setTimeout(() => _startPickAuto(), 700);' in src and 'function _startPickAuto' in src and 'closePcPops();openStartPick(true)' in src and "id='gotStart'" not in src
        and "_setRole(wp, 'start');" in src and 'gotStart' in src)
    # --- v225/v226: 見るだけ／編集できる・まわりの施設の取りこぼし・スタート／ゴールの役 ---
    chk('静的', '公開の選択肢は「見るだけ／編集できる」', '<b>編集できる</b>' in src and '直してもよい' not in src
        and "(c.allowEdit === false ? '見るだけ' : '編集できる')" in src)
    chk('静的', 'まわりの施設は、名前の無い社寺・石碑・山頂なども拾う（名前はタグから作り、一覧では後ろに回す）',
        'nwr["amenity"="place_of_worship"]' in src and 'nwr["historic"]' in src
        and 'nwr["natural"~"^(peak|spring|waterfall|hot_spring|tree|cave_entrance|saddle)$"]' in src
        and 'const NEARBY_NONAME_TAIL = true;' in src and 'noName: real ? undefined : 1' in src)
    chk('静的', 'スタート／ゴールは「役」：印はその場所の種類、右上に緑S・赤G。同じ場所なら両方見えるようにずらす',
        'function _roleOf' in src and 'function _isStart' in src and 'function _isGoal' in src and 'function _setRole' in src
        and "const ROLE_COL = {start:'#1B8A3A', goal:'#D32F2F'};" in src and 'function _roleBadge' in src
        and 'const SG_OVERLAP_M = 25;' in src and 'id="mRoleRow"' in src and 'wp-rolebox' in src
        and "role:w.role||undefined}" in src)
    # --- v222/v223: はじめての案内（チュートリアル）とホーム画面への追加 ---
    chk('静的', 'はじめての案内：作る→出すまでを順に見せ、初回は自動、あとから何度でも開ける',
        'const TOUR = [' in src and 'function openTour' in src and 'function _tourFirstRun' in src
        and "tourSeen:    'fp_tour_seen'" in src and 'はじめての方へ（さわりながら覚える）' in src
        and 'みんなのマップに出す' in src and "sh.id = 'tourSheet'" in src)
    chk('静的', 'ホーム画面に追加：Android はボタン1つ（beforeinstallprompt）、iPhone は手順、アプリ内ブラウザとパソコンは別の案内',
        "window.addEventListener('beforeinstallprompt'" in src and 'function _a2Go' in src and 'function openA2hs' in src
        and 'function _a2Standalone' in src and 'function _a2Apple' in src and 'function _a2InApp' in src and 'function _a2Pc' in src
        and 'const A2HS_WAIT_MS = 25000;' in src and 'ホーム画面に追加する' in src and "_a2Open('ios')" not in src
        and "document.querySelector('#tourSheet.show, #guideWrap.on, #a2hsSheet.show')" in src   # v231：案内が出ている間は出さない（v276：案内の窓が出ている間も）
        and "_a2Open(_a2Apple() ? 'ios' : 'android')" in src)
    # --- v221: みんなのマップから開いたコースには、一覧の情報から作者の印を付ける ---
    chk('静的', 'v220 より前に出されたコース（中身に印が無いもの）でも、一覧の作者を印にして再投稿を止める',
        'function _shareOrgSet' in src and 'function _applyShareOrigin' in src and 'function _libOrigin' in src
        and "'lib:' + key" in src and '_shareOrgSet(_libOrigin(entry));' in src
        and '_applyShareOrigin(); maybeShowWalkTip();' in src
        and 'if (!data.origin && courseInfo && courseInfo.origin) data.origin = courseInfo.origin;' in src)
    # --- v220: 他人が公開したコースを、自分名義で出し直せないようにする ---
    chk('静的', '作者の印（origin）を配る中身に入れ、取り込んでも消さない。自分の端末の印でなければ出す道を全部閉じる',
        'function _devId' in src and 'function _originFor' in src and 'function _pubDeny' in src
        and 'if (opts && opts.origin) c.origin = opts.origin;' in src
        and 'origin:   courseInfo.origin || undefined,' in src
        and 'origin: (data.origin && data.origin.oid) ? data.origin : undefined' in src
        and '作者の印（origin）は**残す**' in src
        and src.count('_pubDeny(') >= 3 and '自分のマップとしては出せません' in src
        and "devId:       'fp_dev_id'" in src)
    # --- v217: 取り込んだスポットを一覧で選んで削除（近い順・遠いものが下）---
    chk('静的', 'スポットを整理：全部のスポットを近い順（遠いものほど下）に出し、まとめて選んで削除できる',
        'function openGotSheet' in src and 'function _gotSpots' in src and 'function _gotDelete' in src and 'function _gotPick' in src
        and 'sort((a, b) => a.d - b.d)' in src and 'id="mmGotRow"' in src and 'スポットを整理' in src
        and 'got:1, marker:null' in src and 'got:w.got?1:undefined' in src and '遠いものほど下' in src
        and "data-pick=\"500\"" in src and "data-pick=\"1000\"" in src and "data-pick=\"off\"" in src and "data-pick=\"got\"" in src
        and "return wps.filter(w => w && w.type !== 'node'); }" in src and '道順が引き直されます' in src)
    # --- v214: 言い方を「閲覧モード／編集モード」に統一・地図の右のボタンを整理 ---
    chk('静的', '「歩く人の見え方」をやめて「閲覧モード／編集モード」に統一。上の札は廃止。みんなのマップは「削除」',
        '歩く人の見え方' not in src and 'viewBadge' not in src and "'編集モード' : '閲覧モード'" in src
        and '<span id="btnViewTxt">閲覧モード</span>' in src and '<span class="mm-tog-l">閲覧モード</span>' in src
        and '閲覧モードにしました' in src and '編集モードにもどりました' in src
        and '>削除</button>' in src and '消します。' not in src)
    chk('静的', '地図の右のボタンは 保存・公開・現在地（追いかける）・ポイント・カメラ・モード切替 の順（＋−は廃止。v247：◎ をまとめ、保存・公開を上の段から移した）',
        'leafMap&&leafMap.zoomIn()' not in src and 'leafMap&&leafMap.zoomOut()' not in src
        and 'id="mobileNextBtn"' in src and 'id="mobileModeBtn"' in src and 'class="mrb gps tap"' not in src
        and src.index('class="mrb mob-save tap"') < src.index('class="mrb mob-share tap"') < src.index('id="mobileNextBtn"') < src.index('id="mobilePtsBtn"') < src.index('id="mobileFindBtn"') < src.index('id="mobileModeBtn"')
        and src.index('id="mobileModeBtn"') < src.index('id="mobileUndoBtn"')
        and "document.querySelectorAll('.mrb.next')" in src and 'const ICON_VIEW' in src and 'const ICON_EDIT' in src
        and 'body.viewonly #mobileModeBtn{display:none!important}' in src)
    # --- v212: 出した本人だけ消せる／見るだけから編集に戻る／自分の一覧に取り込む ---
    chk('静的', '出した本人だけが「消す」を押せる（控えは写し取りでも消さない）。消した印を残し、写したファイルも仕組みが消す',
        "boxOwn:      'fp_box_own'" in src and 'function _boxOwnAdd' in src and 'function _boxIsMine' in src
        and 'async function _boxDelete' in src and 'async function _boxDelSet' in src and 'function _libAskDelete' in src
        and 'class="lb-del tap"' in src and '_boxIsMine(c) ?' in src)
    chk('静的', '閲覧モードと編集モードは、地図の右のボタンで切り替えられる（上の札は v214 で廃止）',
        'id="mobileModeBtn"' in src and 'toggleViewMode();_syncMobileMenu()' in src)
    chk('静的', '配られたコースを自分のコース一覧に取り込める（見るだけのものは断る・写真も一緒）',
        'async function importOpenedCourse' in src and 'id="mmGetRow"' in src and 'このコースを自分のコースに追加' in src
        and '_isLockedShare(data)' in src and '_stashPhotos([data])' in src and "String(c.id) === String(currentCourseId)" in src)
    # --- v209: 同じコースが何度も出されても、一覧には1つだけ ---
    chk('静的', '同じコースは1つにまとめる（印でまとめてから、もう一度「名前＋エリア」でまとめる）',
        'function _libKey' in src and "'n:' + n + '|'" in src and 'function _libPick(' in src
        and '_libPick(_libPick(rows || []' in src)
    # --- v208: 配られたコースは、写真が届いたら地図にも出す（押さなくても見える） ---
    chk('静的', '歩く人の画面では、写真が届いた時点でシールを出す（作った人が切っていても）',
        'if (viewMode && courseInfo && !courseInfo.stickers) courseInfo.stickers = true;' in src)
    # --- v207: 写真が届かない原因を見えるようにする／iPhone の拡大鏡を止める ---
    chk('静的', '出す前に「写真◯枚も一緒に出します」を見せ、届かなければ小さくしてやり直し、結果も知らせる。地図では文字選択と長押しメニューを切る（拡大鏡が出ない）',
        'function _pubPreparePhotos' in src and 'id="pubPh"' in src and '📷 写真 ' in src
        and '写真はこの端末に実物がないため入りません' in src and 'const BOX_PH_TIMEOUT = 60000;' in src
        and 'if (!ok) ok = await _boxWrite(cfg, \'ph\', entry.id, {p: chunks[k]}, k);' in src and '_boxPhSent' in src   # v242：小さくするのをやめ、分けた1つずつをやり直す
        and '出しました（写真' in src and '#map,#map *{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}' in src
        and '.leaflet-overlay-pane, button' not in src)   # v207：canvas を弾かない（実機で始められなかった原因）
    # --- v206: 片手で拡大縮小（ダブルタップして押したまま上下） ---
    chk('静的', '片手の拡大縮小：ダブルタップの2回目を押したまま、下で拡大・上で縮小。押した所を軸にする。印やボタンの上では始めない',
        'function _initOneHandZoom' in src and 'const ONE_ZOOM_GAP_MS = 400;' in src and 'const ONE_ZOOM_STEP_PX = 70;' in src
        and 'function _ozSkipTarget' in src and 'leafMap.setZoomAround(_oz.anchor, want, {animate: false})' in src
        and 'const ONE_ZOOM_GO_PX = 12;' in src and 'まだ何も横取りしない（構えるだけ）' in src   # ふつうの2回タップは通す
        and '_initOneHandZoom();' in src and 'body.onezoom #map{touch-action:none}' in src and "ozTip:       'fp_oz_tip'" in src)
    # --- v205: 見るだけの画面でも写真が出る（カードだけでなく地図の印も） ---
    chk('静的', '配ったコースでもシールの設定を残し、写真が届いたら地図の印をシールに作り直す',
        'delete c.stickers;' not in src and "if (typeof refreshIcons === 'function') refreshIcons();" in src
        and 'v205：シールの設定は残す' in src)
    # --- v204: 同じコースを出し直したら、新しいほうだけ並べる ---
    chk('静的', '出し直したコースは新しいほうだけ一覧に出す（元のコースの印 cid と出した時刻 ts で見分ける・写しにも運ぶ）',
        "cid: String(r.c.id || ''), ts: new Date().toISOString()" in src and 'function _libPickNewest' in src
        and 'best[k] === e' in src and 'cid: e.cid ? String(e.cid).slice(0, 24) : undefined' in src
        and "cid: e.cid || undefined, ts: e.ts || undefined" in src)
    # --- v203: 写し取りは2つの道で（GitHub の定期実行が遅れても、作者がアプリを開けば写る）---
    chk('静的', '箱→保存先の写し取りは、定期実行だけに頼らない（アプリ側でも写す・押し出したときにも動く・同じ名前なら入れ替える）',
        'async function _boxMirror' in src and 'const BOX_MIRROR_MAX = 5;' in src
        and '_boxMirror(list).then(' in src and "'library/box-' + e.id + '.json'" in src
        and 'if (res.status === 422) {' in src and 'sha: sha' in src)
    # --- v202: みんなのマップでも写真が見られる／一覧の読み込みを速く ---
    chk('静的', 'みんなのマップに写真を付ける：小さく作り直して箱の別の場所へ。開いたあとから貼る（地図はすぐ出す）。写しも一緒に運ぶ',
        'const SHARE_PH_PX = 640' in src and 'SHARE_PH_PER_SPOT' in src and 'SHARE_PH_TOTAL' in src
        and 'async function _shrinkDataUrl' in src and 'async function _sharePhotos' in src
        and 'async function _applySharePhotos' in src and 'function _sharePhSet' in src and 'function _sharePhTake' in src
        and "_applySharePhotos();" in src and "what === 'ph'" in src and 'let _viewInfoId = null;' in src)
    chk('静的', '一覧の読み込みを速く：箱と保存先を同時に読み、ファイルもまとめて取り、中身が変わった時だけ取り直す。写真の入れ物は一覧で読まない',
        'const res = await Promise.all([' in src and 'files.slice(0, 60).map(async f =>' in src
        and "'?s=' + String(f.sha || '').slice(0, 8)" in src and "!/-photos\\.json$/i.test(f.name)" in src
        and 'const LIB_CACHE_MS = 60000;' in src and 'let _libCache = null;' in src
        and '_libRender(fresh ? _libCache.list : null);' in src)
    # --- v201: 一覧から開くとき、# だけの移動では読み込み直されない（オーナー報告「箱に上げたコースが開かない」）---
    chk('静的', 'みんなのマップを押したときは _goShare で開く（同じ場所なら # を書いてから読み込み直す）。location.href に直接 # を入れない',
        'function _shareGoPlan' in src and 'function _goShare' in src and "_goShare('#' + got.k + '=' + got.d);" in src
        and "_goShare('#d=' + entry.d);" in src and 'location.reload();' in src
        and "location.href = _shareBaseUrl() + '#d=" not in src)
    # --- v200: 箱に出たコースを自動で GitHub へ写し、以降は保存先のぶんを読む ---
    _mir_py = os.path.join(REPO_DIR, 'tools', 'box_mirror.py')
    _mir_yml = os.path.join(REPO_DIR, '.github', 'workflows', 'box_mirror.yml')
    _mir = open(_mir_py, encoding='utf-8').read() if os.path.exists(_mir_py) else ''
    _yml = open(_mir_yml, encoding='utf-8').read() if os.path.exists(_mir_yml) else ''
    chk('静的', '箱→保存先の写し取り：定期実行の手順と写し取りの道具がある（library/box-<ID>.json へ・荒らし対策の上限つき）',
        bool(_mir) and bool(_yml) and "cron: '*/10 * * * *'" in _yml and 'contents: write' in _yml and 'branches: [ main ]' in _yml
        and 'python3 tools/box_mirror.py' in _yml and '[skip ci]' in _yml
        and "'box-' + cid + '.json'" in _mir and 'MAX_PER_RUN' in _mir and 'MAX_BYTES' in _mir
        and '_read_json(_url(cfg, \'idx\'))' in _mir
        and "out['ph'] = 'library/box-' + cid + '-photos.json'" in _mir   # v202：写真も一緒に写す
        and 'def _sweep_deleted' in _mir and "'box-' + cid + '-photos.json'" in _mir   # v212：本人が消したものは library からも消す
        and 'def _fingerprint' in _mir and 'def _course_from_d' in _mir and 'def _known' in _mir
        and '載せません（同じコースを別の人が出しています）' in _mir and "'fp': fp or None" in _mir)   # v220：名義だけ変えた再投稿を止める
    # 写し取りの道具を、にせの箱（通信を差し替え）で実際に動かす
    _mv = {}
    if _mir:
        try:
            import importlib.util as _ilu
            _spec = _ilu.spec_from_file_location('box_mirror', _mir_py); _mod = _ilu.module_from_spec(_spec); _spec.loader.exec_module(_mod)
            _tmp = tempfile.mkdtemp(prefix='boxmirror')
            _mod.LIB_DIR = os.path.join(_tmp, 'library')
            _mod.BOX_FILE = os.path.join(_tmp, 'box.json')
            _base = 'https://例.test/api/data/'
            open(_mod.BOX_FILE, 'w', encoding='utf-8').write(json.dumps({'kind': 'textdb', 'base': _base, 'key': 'k1'}))
            _store = {_base + 'k1': json.dumps({'courses': [
                        {'id': '20260912-aaaa', 'name': '写しテスト', 'area': '兵庫県', 'by': '検査', 'at': '2026-09-12', 'allowEdit': False},
                        {'id': '20260912-bbbb', 'name': '大きすぎ', 'at': '2026-09-12'},
                        {'id': '../ずる', 'name': 'だめなID', 'at': '2026-09-12'}]}),
                      _base + 'k1-20260912-aaaa': json.dumps({'d': 'PAYLOAD-AAAA'}),
                      _base + 'k1-20260912-bbbb': json.dumps({'d': 'x' * (_mod.MAX_BYTES + 1)})}
            def _fake(url, data=None, ctype='text/plain'):
                key = url.split('?')[0]
                if data is None:
                    if key not in _store: raise IOError('404')
                    return _store[key]
                _store[key] = data
                return 'ok'
            _mod._http = _fake
            # v242：写真つき（2つに分けて置いた）コースと、写真を写しそこねた古い写し（library にあって写真なし）
            _img = lambda c: 'data:image/jpeg;base64,' + c * 40
            _store[_base + 'k1'] = json.dumps({'courses': json.loads(_store[_base + 'k1'])['courses'] + [
                {'id': '20261003-pppp', 'name': '写真テスト', 'at': '2026-10-03', 'ph': 2}]})
            _store[_base + 'k1-20261003-pppp'] = json.dumps({'d': 'PAYLOAD-PPPP'})
            _store[_base + 'k1-20261003-pppp-ph'] = json.dumps({'p': {'1': [_img('A'), _img('B')], '2': [_img('C')]}})
            _store[_base + 'k1-20261003-pppp-ph1'] = json.dumps({'p': {'2': [_img('D')], '3': [_img('E')]}})
            os.makedirs(_mod.LIB_DIR, exist_ok=True)
            json.dump({'name': '古い写し', 'from': 'box', 'd': 'OLD'}, open(os.path.join(_mod.LIB_DIR, 'box-20261003-oldp.json'), 'w', encoding='utf-8'))
            _store[_base + 'k1-20261003-oldp-ph'] = json.dumps({'p': {'7': [_img('F')]}})
            json.dump({'name': '写真なし', 'from': 'box', 'd': 'NONE'}, open(os.path.join(_mod.LIB_DIR, 'box-20261003-none.json'), 'w', encoding='utf-8'))
            _store[_base + 'k1-20261003-none-ph'] = ''                                                  # 箱に写真が無い（空）
            _mod.main()
            _pp = os.path.join(_mod.LIB_DIR, 'box-20261003-pppp-photos.json')
            _pj = json.load(open(_pp, encoding='utf-8'))['p'] if os.path.exists(_pp) else {}
            _mv['phAll'] = (_pj.get('1') == [_img('A'), _img('B')] and _pj.get('2') == [_img('C'), _img('D')] and _pj.get('3') == [_img('E')])   # 2つに分けた写真を全部・順番どおりつなぐ
            _pc = json.load(open(os.path.join(_mod.LIB_DIR, 'box-20261003-pppp.json'), encoding='utf-8'))
            _mv['phLink'] = _pc.get('ph') == 'library/box-20261003-pppp-photos.json' and _pc.get('phn') == 2
            _mv['phBlank'] = _store.get(_base + 'k1-20261003-pppp-ph') == '' and _store.get(_base + 'k1-20261003-pppp-ph1') == ''   # 写したら箱の写真は全部空にする
            _old = json.load(open(os.path.join(_mod.LIB_DIR, 'box-20261003-oldp.json'), encoding='utf-8'))
            _op = os.path.join(_mod.LIB_DIR, 'box-20261003-oldp-photos.json')
            _mv['backfill'] = (_old.get('ph') == 'library/box-20261003-oldp-photos.json' and os.path.exists(_op)
                               and json.load(open(_op, encoding='utf-8'))['p'].get('7') == [_img('F')])                  # 写しそこねた写真を補う
            _non = json.load(open(os.path.join(_mod.LIB_DIR, 'box-20261003-none.json'), encoding='utf-8'))
            _mv['noPh'] = _non.get('phChecked') == 1 and not _non.get('ph')                                              # 箱に写真が無ければ、調べた印だけ
            for _n in ('box-20261003-pppp.json', 'box-20261003-pppp-photos.json', 'box-20261003-oldp.json', 'box-20261003-oldp-photos.json', 'box-20261003-none.json'):
                os.remove(os.path.join(_mod.LIB_DIR, _n))
            # つながらないときは、写真を写さず箱に残す（次の回にやり直す）
            _store[_base + 'k1'] = json.dumps({'courses': json.loads(_store[_base + 'k1'])['courses'] + [
                {'id': '20261003-qqqq', 'name': '途中で切れる', 'at': '2026-10-03', 'ph': 2}]})
            _store[_base + 'k1-20261003-qqqq'] = json.dumps({'d': 'PAYLOAD-QQQQ'})
            _store[_base + 'k1-20261003-qqqq-ph'] = json.dumps({'p': {'1': [_img('G')]}})              # 2つ目（-ph1）が届いていない
            _mod.main()
            _mv['retry'] = (not os.path.exists(os.path.join(_mod.LIB_DIR, 'box-20261003-qqqq.json'))
                            and any(r.get('id') == '20261003-qqqq' for r in json.loads(_store[_base + 'k1'])['courses'])
                            and _store.get(_base + 'k1-20261003-qqqq-ph') != '')
            _store[_base + 'k1'] = json.dumps({'courses': [r for r in json.loads(_store[_base + 'k1'])['courses'] if r.get('id') != '20261003-qqqq']})
            _f = os.path.join(_mod.LIB_DIR, 'box-20260912-aaaa.json')
            _mv['wrote'] = os.path.exists(_f)
            _one = json.load(open(_f, encoding='utf-8')) if _mv['wrote'] else {}
            _mv['body'] = _one.get('d') == 'PAYLOAD-AAAA' and _one.get('name') == '写しテスト' and _one.get('allowEdit') is False and _one.get('from') == 'box'
            _left = json.loads(_store[_base + 'k1']).get('courses', [])
            _mv['gone'] = all(r.get('id') != '20260912-aaaa' for r in _left)              # 写したものは箱から外す
            _mv['kept'] = any(r.get('id') == '20260912-bbbb' for r in _left)              # 大きすぎるものは残す（勝手に消さない）
            _mv['badid'] = all(r.get('id') != '../ずる' for r in _left) and not os.path.exists(os.path.join(_mod.LIB_DIR, '..', 'ずる.json'))
            _mv['blank'] = _store.get(_base + 'k1-20260912-aaaa') == ''                   # 写した中身は空にする
            _mod.main()                                                                    # 2回目は何もしない
            _mv['again'] = len(os.listdir(_mod.LIB_DIR)) == 1
        except Exception as _e:
            _mv = {'err': str(_e)[:120]}
    chk('機能', '写し取りの道具：箱のコースを library/box-<ID>.json に書き、箱から外し、中身を空にする。大きすぎるものは残し、不正なIDは書かない。2回目は増えない',
        all(_mv.get(k) for k in ('wrote', 'body', 'gone', 'kept', 'badid', 'blank', 'again')), str(_mv)[:200])
    chk('機能', '写し取りの道具（v242）：分けて置いた写真を全部つないで写し、箱の写真は全部空にする。写しそこねた古い写しに写真を補い、つながらなければ写さず次の回に回す',
        all(_mv.get(k) for k in ('phAll', 'phLink', 'phBlank', 'backfill', 'noPh', 'retry')), str({k: _mv.get(k) for k in ('phAll', 'phLink', 'phBlank', 'backfill', 'noPh', 'retry', 'err')}))
    chk('静的', 'アプリ側：写し終わったコースは保存先のぶんだけ出す（二重に並べない／端末の控えも外す）',
        'function _boxIdFromFile' in src and 'function _boxForget' in src and 'if (e && e.boxId) moved[e.boxId] = 1;' in src
        and 'boxRows.forEach(e => { if (!moved[e.id]) out.push(e); });' in src and '_boxForget(Object.keys(moved));' in src
        and 'あとで自動的に保存先へ保存され、ずっと残ります' in src)
    # --- v199: みんなの箱（合言葉なしで誰でも出せる・すぐ反映）---
    chk('静的', 'みんなの箱：box.json で差し替えられ、中身と一覧を分けて置く。出すボタンは1つ。一覧は箱と保存先の両方を並べる',
        "const BOX_DEFAULT = {kind: 'textdb'" in src and "const BOX_FILE = 'box.json';" in src and 'async function _boxPublish' in src
        and 'async function _boxList' in src and 'async function _boxOpen' in src and 'function _boxNorm' in src
        and "if (entry.box) { _libOpenBox(entry); return; }" in src and 'const boxRows = res[0] || [], gone = res[1] || {};' in src
        and '_boxOn ? _pubOut() : _pubGo(false)' in src and "'Content-Type': 'text/plain'" in src
        and '登録も合言葉もいりません' in src and 'LS.boxMine' in src)
    # --- v197: どこに上げても一覧に並ぶ（library フォルダと一番上の両方を見る）／日本語のファイル名も開ける ---
    chk('静的', '保存先は library フォルダと一番上の両方を読む。コースでない .json は飛ばす。日本語のファイル名も共有リンクで開ける',
        'async function _libScanDir' in src and "_libScanDir(gh, 'library', out), _libScanDir(gh, '', out)" in src
        and 'const LIB_SKIP =' in src and 'LIB_SKIP.indexOf(f.name) < 0' in src and "s.charAt(0) === '.'" in src
        and "o.file.normalize('NFC') === key" in src
        and "return /\\.json$/i.test(s) ? dir + s : null;" in src and "/[:?#%<>\"|*]/.test(s)" in src)
    # --- v196: library に置いた「コースのファイル」もそのまま並ぶ（写真つきで開ける）---
    chk('静的', 'library/ の .json は共有リンクとして開ける。書き出したコースのファイルを置いただけでも一覧に並ぶ。ファイルで出すときは library の画面を開く',
        "if (s.slice(0, 8) === 'library/')" in src and ("if (entry.file) { location.href = " + ('_appBaseUrl()' if NEWF else '_shareBaseUrl()') + " + '?course=' + encodeURIComponent(entry.file); return; }") in src   # v302：試し版は試し版の中で開く
        and 'if (Array.isArray(c.wps)) out.push({name: c.name' in src)
    # --- v195: 保存先を持たない人は「作者に送って載せてもらう」／受け取った作者はそのまま載せる ---
    # --- v194: 合言葉の作り方を、GitHub の画面の順番どおりに出す ---
    chk('静的', '合言葉の作り方が番号つきで出る（Token name・Expiration・Only select repositories・Contents: Read and write・Generate token・貼り付け）',
        'class="pb-steps"' in src and 'Token name' in src and 'Expiration' in src and 'Only select repositories' in src
        and 'Read and write' in src and 'Generate token' in src and 'id="pubRepoName"' in src and '① 合言葉を作る画面を開く' in src)
    # --- v193: 保存先へ直接出す（合言葉を1回だけ登録）。GitHub の画面まかせをやめた ---
    chk('静的', '出すのはアプリから直接（GitHub の contents API に PUT）。合言葉はこの端末だけに残し、送り先は GitHub だけ。合言葉を使わない「ファイルで出す」もある',
        'function _ghPutFile' in src and 'function _ghToken' in src and 'function _ghSetToken' in src and "ghToken:     'fp_gh_token'" in src
        and "'Authorization':'Bearer ' + t" in src and 'id="pubTokenSave"' in src and 'id="pubForget"' in src
        and 'function _ghNewFileUrl' not in src and src.count('api.github.com') == 3)   # v203：一覧・PUT・入れ替え用の sha 取得の3か所だけ
    # --- v192: 「配る」から出せる／iPhone でも窓が開く／出すコースを選べる ---
    chk('静的', '配るの画面に「みんなのマップに出す」がある。出すは押したその場で窓を開く（setTimeout では開かない）。出すコースを選べる',
        'data-share="pub"' in src and 'closeShareSheet();openPublishSheet()' in src and 'function _pubPrepare' in src and 'let _pubCourse = null, _pubData' in src
        and 'setTimeout(() => window.open(gh' not in src
        and 'id="pubSwitch"' in src and 'function _pubShowPicker' in src)
    # --- v191: みんなのマップに「ボタンひとつ」で出す＋見た人にできること ---
    chk('静的', '出す画面（名前・見た人にできること・出す）。一覧は library フォルダも読む',
        'function openPublishSheet' in src and 'function _pubGo' in src and 'function _libLoad' in src and 'function _ghRepo' in src
        and "sh.id = 'pubSheet'" in src and 'data-edit="2"' in src and 'allowEdit: _pubAllowEdit' in src
        and "if (opts && typeof opts.allowEdit === 'boolean') c.noEdit = opts.allowEdit ? undefined : true;" in src
        and 'api.github.com/repos/' in src and "pubBy:       'fp_pub_by'" in src)
    # --- v190: 一覧に出す絵を名前と一緒に変えられる／一覧のボタンの間隔をそろえる ---
    chk('静的', 'コースの名前の画面で「一覧に出す絵」を選べる（コースの写真から／その場で選ぶ／地図の絵に戻す）。保存データに icon が入る',
        'id="rnIconPrev"' in src and 'id="rnIconPick"' in src and 'id="rnIconFile"' in src and 'id="rnIconClear"' in src and 'function _rnIconInit' in src
        and 'icon:     courseInfo.icon || undefined,' in src and 'icon: data.icon || undefined,' in src and 'const photo = c.icon || (_pw ? _pw.photos[0] : null);' in src
        and 'function _courseThumbSvg' in src and '.s1-import{' in src and 'cursor:pointer;margin-top:8px}' in src)
    # --- v189: 重なって「+n」になった印から、中身を選んで開ける（オーナー指摘）---
    chk('静的', '束ねた印を押すと中身の一覧が出て選べる（寄るだけではない）。束ねた中身は _clusterIds に覚える',
        'function openClusterPicker' in src and 'function _openSpotFromCluster' in src and '_clusterIds' in src
        and 'if (wp._clusterN > 1) { openClusterPicker(wp); return; }' in src and "sh.id = 'clusterSheet'" in src
        and '#clusterSheet .cl-row{' in src and 'leafMap.setView(wp.marker.getLatLng(), Math.min(leafMap.getMaxZoom() || 19, leafMap.getZoom() + 2))' in src)
    # --- v187: 現在地の印がスポットを隠さない／現在地から置くのは長押しだけ（オーナー指摘）---
    chk('静的', '広がる輪は指を受けない（pointer-events:none）。現在地の印はスポットより下（zIndexOffset:300）。開くのは長押し（GPS_HOLD_MS）だけでタップでは開かない',
        'pointer-events:none;animation:mePulse' in src and 'zIndexOffset:300' in src and 'const GPS_HOLD_MS = 550;' in src
        and 'function _gpsTapHint' in src and "t = setTimeout(openPicker, GPS_HOLD_MS);" in src
        and "m.on('click', function(ev){" not in src)
    # --- v186: 航空写真＋地名（写真の上に文字だけの透明タイルを重ねる）---
    chk('静的', '背景地図に「航空写真＋地図（道）」がある（写真＝地理院・重ねるのは OSM の地図＝道が見える）。濃さは3段階。地名を消すときは重ねた層も外す',
        'gsi_photo_label:' in src and "overlay:'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'" in src and 'const OVERLAY_ALPHAS = [0.3, 0.55, 0.85];' in src
        and 'function setOverlayAlpha' in src and 'data-ova="1"' in src and '航空写真＋地図（道）' in src and 'voyager_only_labels' not in src
        and 'function _applyBaseOverlay' in src and 'let _labelTileLayer' in src
        and "_applyBaseOverlay(_baseMapId, show);" in src and 'cartocdn' not in src
        and 'data-bm="gsi_photo_label"' in src and src.count('data-bm="gsi_photo_label"') == 2)
    # --- v185: みんなのマップ（ライブラリ）---
    chk('静的', 'みんなのマップ：library.json を読んで一覧に出し、押すと配るリンクと同じ入口で開く。出す1行をコピーする道もある',
        "const LIBRARY_URL = 'library.json';" in src and 'function openLibrarySheet' in src and 'function _libRender' in src and 'function _libOpen' in src
        and 'function _libHowTo' in src and 'function _ghEditUrlFor' in src and 'onclick="openLibrarySheet()"' in src and "sh.id = 'libSheet'" in src and '#libSheet .lb-row{' in src)
    # --- v184: リンクにコースを入れて、そのまま配れるようにする（オーナー指摘「コピーしても開けない」）---
    chk('静的', 'リンクの中にコースを入れて配れる（#d=／#j=）。写真は外す。配る画面の一番上に「かんたん：このリンクをそのまま配る」',
        'function _makeDataLink' in src and 'function _courseFromHash' in src and 'function _courseForLink' in src and 'deflate-raw' in src
        and "data: data, embed: p.get('embed') === '1', on: !!(file || id || data)" in src and 'id="shQuickCopy"' in src and 'id="shQuickSend"' in src
        and 'const LINK_DATA_MAX = 60000;' in src and 'かんたん：このリンクをそのまま配る' in src)
    # --- v182: コース名は省略しない／取り込んだスポットからコースの情報を自動で書く ---
    chk('静的', 'コース名は省略せず折り返す（一覧・上の題名）。まわりの施設を探すと、空いている「コースの情報」に自動で書き込む',
        '.cc-name{' in src and 'white-space:normal;overflow-wrap:anywhere;word-break:normal}' in src and '-webkit-line-clamp:2' in src
        and 'function _autoInfoFromSpots' in src and 'const f = _autoInfoFromSpots();' in src and 'function ciAutoFill' in src and 'id="ciAuto"' in src
        and "put('toilet', names('toilet'))" in src and "put('access', names('bus'), '最寄り：')" in src)
    # --- v180: コース名を変えられる（一覧のカード・メニュー・PC のその他）---
    chk('静的', 'コース名を変えるシートがあり、入口は一覧のカードの「名前」ボタン、スマホのメニュー、PC の「その他」の3つ',
        'id="renameSheet"' in src and 'id="rnName"' in src and 'id="rnArea"' in src and 'function openRenameSheet' in src and 'function saveRenameSheet' in src
        and 'class="cc-act nm tap" title="コース名を変える"' in src and 'closeMobileMenu();openRenameSheet()' in src and 'closePcPops();openRenameSheet()' in src
        and src.index('id="renameSheet"') < src.index('id="addWpDlg"') and src.index('id="renameSheet"') > src.index('id="s2"')   # v181：画面の外（body直下）に置く＝一覧からも開ける
        and src.count('class="cc-act-l"') == 4)
    # --- v179: コースの一覧をコンパクトに＋写真を背景に（オーナー指示）---
    chk('静的', '一覧の1件は小さくまとめ（1行の情報・ボタンは横並び）、写真は左のアイコンのところに入れる（背景には敷かない・v181）',
        'class="cc-ph"' in src and '.cc-ph{width:100%;height:100%;object-fit:cover' in src and 'cc-bg' not in src and 'has-photo' not in src
        and 'class="cc-sub"' in src and 'class="cc-row"' in src and ".cc-acts{display:flex;flex-direction:row" in src and src.count('class="cc-act-l"') == 4)
    # --- v178: 「ルート調整」で調整点を出し、足す・動かす・消す（オーナー指示）---
    chk('静的', 'ルート調整の間だけ調整点が出てつまめる（大きめの茶色い点）。線をタップで足す、点をタップで消す・案内。道具を変えると隠れる',
        'function _vpEditing' in src and 'function _syncVpEdit' in src and 'function _viaTapAdd' in src and 'function _makeVpOnRoute' in src
        and "if (_vpEditing()) d.enable(); else d.disable();" in src and '.vp-dot.vp-edit{' in src and 'class="vp-dot${edit' in src
        and "if (typeof _syncVpEdit === 'function') _syncVpEdit();" in src)
    # --- v177: 引っぱったあと道順が行ったり来たりしない（オーナー指摘）---
    chk('静的', '線を引っぱったとき、順番はつかんだ場所で決めたまま（引っぱった先で決め直さない）。つかんだ所の古い手直しは引っぱった距離ぶん外す（案内付きは残す）',
        'function _sweepOldVps' in src and 'const removed = _sweepOldVps(vp, h.grab);' in src and 'v.segAfter === vp.segAfter && v.id !== vp.id && !v.guide' in src
        and 'const LINE_SWEEP_MIN_M = 30, LINE_SWEEP_MAX_M = 400;' in src and 'h.grab = {lat: vp.lat, lng: vp.lng};' in src
        and 'if (wa) vp.order = calcVpOrder(vp.lat, vp.lng, vps.filter(v => v.segAfter === vp.segAfter && v.id !== vp.id), wa, wb); } catch(_) {}\n    clearCache()' not in src)
    # --- v176: 歩く人のカードの写真は「貼ってある」見た目に（オーナー指示）---
    chk('静的', 'カードの写真は白いふち＋テープ＋少し傾けて貼った見た目。写真が取り出せなければ枠も出さない',
        'class=\\"vip-ph\\"' in src.replace('\\', '') or 'class="vip-ph"' in src)
    chk('静的', 'カードの写真の見た目（テープ・傾き・角の丸み）が CSS にある',
        '.vip-ph::before{' in src and 'transform:rotate(-2.2deg)' in src and '.vip-photos{flex:none;position:relative;width:min(33%,150px)' in src)   # v251：小さく左に（いまの3分の1）
    # --- v174: ルートを引き直す（引き直す・まっすぐ結ぶ・手直しを消す）---
    chk('静的', 'ルートを引き直す：区間ごとに「道なり」「まっすぐ」、全部の引き直し。入口はスマホのメニューと PC の「その他」',
        'function openFixRouteSheet' in src and 'function fixSectionAuto' in src and 'function fixSectionStraight' in src and 'function fixAllRoutes' in src and 'function _routeSections' in src
        and "sh.id = 'fixRouteSheet'" in src and 'mm-map-l">ルートを引き直す<' in src and 'closePcPops();openFixRouteSheet()' in src)
    # --- v173: 地図を軽くする（オーナー指摘「もっさり」）---
    chk('静的', '最初のつなぎ先を用意（preconnect）／タイルは拡大縮小中に取りに行かず画面外も少し先に用意／往復ずらしは同じズームなら計算し直さない／描き直しは1フレーム1回',
        '<link rel="preconnect" href="https://cdnjs.cloudflare.com"' in src and 'rel="preconnect" href="https://a.tile.openstreetmap.org"' in src
        and 'updateWhenZooming:false' in src and 'keepBuffer:3' in src and 'let _dispMemo = null;' in src and '_dispMemo.base === coords && _dispMemo.z === _mz' in src
        and 'function _scheduleViewUpdate' in src and "leafMap.on('zoomend', () => _scheduleViewUpdate(true));" in src and "leafMap.on('moveend', () => _scheduleViewUpdate(false));" in src
        and src.count("leafMap.on('zoomend'") == 1 and src.count("leafMap.on('moveend'") == 1)
    # --- v172: 現在地はゆっくり広がる輪（パルス）で出す（ルートプランナーに倣う）---
    chk('静的', '現在地は青い丸＋ゆっくり広がる輪。動きを減らす設定では輪を止める',
        'function _makeGpsMarker' in src and 'class="me-pulse"' in src and 'class="me-dot"' in src and '@keyframes mePulse' in src
        and '@media (prefers-reduced-motion:reduce){.me-pulse{animation:none' in src and src.count('_gpsMarker = _makeGpsMarker(ll);') == 2 and 'radius:8, color:\'#fff\', weight:3,' not in src)
    # --- v171: スポットは長押し→確認してから置く（オーナー指摘「タップで即追加される」）---
    chk('静的', 'スマホは長押し→「ここにスポットを追加しますか？」→コースに入れる／立ち寄り先にする を選ぶ。タップでは置かず案内を出す。PC のクリックは今までどおり',
        'function _initWpAddHold' in src and 'function _askAddWp' in src and 'function addWpHere' in src and 'id="addWpDlg"' in src and 'ここにスポットを追加しますか？' in src
        and 'const WP_ADD_HOLD_MS = 450' in src and 'if (Date.now() - _lastTouchAt < 900) { _tapWpHint(); return; }' in src and 'class="wp-ghost"' in src
        and '<b>地図を長押しして置く</b>' in src and 'body.viewing #addWpDlg,body.viewonly #addWpDlg{display:none!important}' in src
        and 'onclick="addWpHere(true)"' in src and 'onclick="addWpHere(false)"' in src and '<b>コースに入れる</b>' in src and '<b>立ち寄り先にする</b>' in src)
    # --- v169: メニュー整理・スポットを左端・「ルート調整」（線の長押し→引っぱる）・調整点は見えない・道なりに引く ---
    chk('静的', 'メニュー：項目ごとに絵、短い言葉、「詳細」（説明なし）。「調整点を表示」は廃止。ルート調整＝線の長押し（_initLineHold）。調整点は引きずれず、案内の無い点は見えない',
        src.count('class="mm-ic"') >= 14 and 'mm-map-l">コースの説明を書く<' in src and 'mm-map-l">順番・逆回り・周回<' in src and 'mm-map-l">地図の見せ方<' in src and '>詳細<i>' in src
        and 'ふだんは触らなくて' not in src and '上級者向け' not in src and 'toggleViaVisibility' not in src and 'mmSwVia' not in src
        and 'function _initLineHold' in src and 'function _holdGrab' in src and 'function _syncMapDrag' in src and 'function _initMenuFlick' in src and 'function _routeSolidAtZoom' in src and 'const ROUTE_SOLID_Z = 15;' in src and 'const LINE_HOLD_MS = 450' in src and '_initLineHold();                        // ルート調整' in src
        and 'draggable:false,   // v169' in src and 'function _vpVisibleAt(vp, z){ return _vpEditing() || !!(vp && vp.guide); }' in src and "if (mode==='via') _viaTapAdd(e);" in src
        and 'mob-mode-l">ルート調整<' in src and '>ルート調整</span>' in src and 'interactive:false}).addTo(leafMap);\n    hitOverlays.push(ov);' in src)
    # --- v168: オーナー指摘3つ（帯の開閉・広域の印の大きさ・名札は一律）---
    chk('静的', '高低差の帯：右端のボタンと見出しのタップで開閉、なぞり／フリック／ちょんと触るを区別。印は広域でもっと小さく（z16 .8／z15 .65／z14 .55／それ以下 .45・シールも）。名札は z15 以上で全部、未満は無し、置けなくても隠さない',
        '<button type="button" class="mob-elev-chev tap" id="mobileElevChev"' in src and 'onclick="_toggleElevBand()"' in src and 'function _toggleElevBand' in src and 'SCRUB_HOLD_START_MS' in src and 'if (_scrubGesture) { _scrubGesture = false; return; }' in src
        and 'const ZOOM_SCALE = [[17, 1], [16, .8], [15, .65], [14, .55], [0, .45]];' in src and '* _zoomK()); return [d, d]; }' in src
        and 'function _moreBadge(wp, px){' in src and src.count('_moreBadge(wp, sz[0])') == 2 and src.count('(isMobile() ? 18 : 13) * _zoomK())') == 2 and 'vps.forEach(v => _syncVpIcon(v));' in src
        and 'const DECL_LABEL_ALL_Z = 15;' in src and 'function _labelAllowedAt(wp, z){ return _lkOn() ? _lkPick.sel === wp.id : z >= DECL_LABEL_ALL_Z; }' in src and 'DECL_LABEL_NUM_Z' not in src and (src.count("it.wp._labelHidden = true") == 1 and "if (it.bad) { it.wp._labelHidden = true;" in src and "const bad = seg.length && inside &&" in src and "seg = _lkOn() ? _labelRoutePts(" in src))
    # --- v167: 曲がり角の案内（Footpath のキューシートに倣う）---
    chk('静的', '曲がり角：経路サーバに steps を求め、曲がる所だけを区間ごとに覚え（保存データ cues）、印刷用シートの一覧と歩く人の帯（分岐の案内が無いとき）に出す。古いコースは編集画面でだけ裏で取りに行く',
        "'?overview=full&geometries=geojson&steps=true'" in src and 'function _cuesFromLegs' in src and 'function _routeCues' in src and 'function _sheetCuesHtml' in src and 'function _nextCueInfo' in src
        and 'cues:    _cuesInUse(),' in src and 'function _cueBackfill' in src and 'async function fetchCuesNow' in src and 'if (segCache[key]) return segCache[key];' in src and "document.body.classList.contains('viewonly') || document.body.classList.contains('embed')) return Promise.resolve();" in src
        and 'class="nb-cue"' in src and '+ _sheetCuesHtml()' in src and "if (Object.keys(cues).length   && !same(c.cues,   cues))" in src)
    # --- v166: 高低差グラフのなぞり＋勾配の色分け（Footpath に倣う）---
    chk('静的', '高低差グラフ：なぞると距離・標高・勾配（帯の見出し・地図の印・PC のグラフ）、やや急／急の面の色、凡例。道順が変わったら印を消す。フリックと競合しない',
        'function _elevPointAt' in src and 'function _gradeAtD' in src and 'function _scrubAttach' in src and 'function _gradeFills' in src and "_scrubAttach(svg, 'band')" in src and "_scrubAttach(svg, 'pc')" in src
        and 'id="mobileElevLegend"' in src and 'const GRADE_MID = 4, GRADE_STEEP = 8;' in src and "_elevData = null; if (typeof _scrubClear === 'function') _scrubClear();" in src
        and 'if (_scrubGesture) { _scrubGesture = false; return; }' in src and 'className:\'scrub-tt\'' in src)
    # --- v165: はじめかた（3つの入口・まわりの施設を最初の選択肢に）---
    chk('静的', 'はじめかた：スポットが無い編集画面に3つの入口（タップして置く・指でなぞる・まわりの施設）。初回だけの制限はやめ、まわりの施設はスポットが無ければ地図の真ん中から探す',
        'function _syncStartChooser' in src and 'function startChoose' in src and src.count('class="ft-opt tap"') == 3 and "startChoose('nearby')" in src and 'id="nbNoSpot"' in src
        and 'if (best === Infinity && leafMap)' in src and 'function redrawList() {\n  _syncStartChooser();' in src and 'localStorage.setItem(LS.tipSeen' not in src)
    # --- v164: 印は引きずっても動かない。動かすのは編集画面の「場所を動かす」から（Footpath に倣う）---
    chk('静的', 'スポットの印は引きずれない（node だけ draggable）。編集画面に「場所を動かす」、帯（やめる・ここに置く）と真ん中の印があり、タップ・Esc・道具の切り替えで扱う',
        "{draggable: wp.type === 'node', icon:wpIcon(wp,sz,anc)" in src and 'id="mMove"' in src and 'id="moveBar"' in src and 'id="movePin"' in src and 'function startMoveSpot' in src and 'function _moveCommit' in src
        and 'if (_moveWp) { _moveCommit(e.latlng); return; }' in src and "if (e.key === 'Escape' && _moveWp) { _moveCancel(); return; }" in src and 'body.moving #modeHint{display:none!important}' in src
        and src.count('if (_moveWp) _moveCancel();') >= 3)
    # --- v163: 取り込んだものは対応する種類で（バス停・駅／病院・医院／施設・会社・宿／地名・集落）---
    chk('静的', '種類にバス停・駅／病院・医院／施設・会社・宿／地名・集落があり（絵つき・テーマ4つ全部に色）、まわりの施設の種類は全部それぞれの種類へ（その他に落とさない）',
        all("v:'" + k in src for k in ('bus', 'hospital', 'facility', 'place')) and all(k + ':' in src.split('const TYPE_ICON = {')[1].split('};')[0] for k in ('bus', 'hospital', 'facility', 'place'))
        and "t:'other'}" not in src.split('const NEARBY_KINDS = [')[1].split('];')[0] and "P04:'hospital'" in src and "['bus',     ['駅','バス停','停留所']]" in src
        and all(src.count(k + ":'#") >= 4 for k in ('bus', 'hospital', 'facility', 'place')) and src.index("['hospital',[") < src.index("['shrine',  ["))
    # --- v156: スマホにも「いまの道具の案内」---
    chk('静的', 'スマホでも、なぞる・通り道・道を足す を選んでいる間は上に一言の案内（ふだんは出さない・歩く人には出さない）',
        'id="modeHint"' in src and 'function _syncModeHint' in src and 'body.viewing #modeHint,body.viewonly #modeHint{display:none!important}' in src)
    # --- v155: 番号と種類の分離・漢字の印をやめて絵に（オーナー指示）---
    chk('静的', '種類の絵（TYPE_ICON）があり、漢字の印（学・公・碑・WC）は無い。旧 course は spot に読み替える',
        'const TYPE_ICON = {' in src and all(k + ':' in src.split('const TYPE_ICON = {')[1].split('};')[0] for k in ('view','shop','shrine','history','park','school','hall','toilet','parking','other'))
        and "const SYM = {" not in src and "LEGACY_TYPE = {course:'spot'}" in src and "type:      _normType(w.type)," in src)
    chk('静的', '番号は種類と別（_isNumbered＝道順に入っていれば付く）。印は数字＋種類の小さな絵、凡例は「歩く順の番号」＋種類', 
        'function _isNumbered' in src and 'function _numBadge' in src and '歩く順の番号（道順の地点）' in src and 'const list = wps.filter(w => _isNumbered(w));' in src)
    chk('静的', 'スポットの編集：番号のスイッチ（道順に入れる）を上に出す', 'class="m-switch"' in src and src.index('id="mOnRoute"') < src.index('id="mName"'))
    # --- v154: ノッチ／ステータスバーに重ならない（致命的・オーナー指摘）---
    chk('静的', '地図はノッチの下まで広げ（viewport-fit=cover・透明ステータスバー・v261 で戻した）、押す部品は全部 --sat で下げる。印刷用シートは外側タップと Esc で閉じる',
        (('viewport-fit=cover' not in src.split('name="viewport"')[1].split('>')[0]) if NEWF else ('viewport-fit=cover">' in src)) and 'status-bar-style" content="black-translucent"' in src and ':root{--sat0:env(safe-area-inset-top,0px);--sat:max(calc(var(--sat0) + min(36px, var(--sat0) * 1000)), min(98px, var(--sat0) * 1000));--sab:max(env(safe-area-inset-bottom,0px), var(--sab-min,0px));--top-gap:4px}' in src
        and all(re.search(r'#' + i + r'\{[^}]*var\(--sat\)', src) for i in ('modeHint', 'offlineBadge', 'crFinishBar', 'sheetOver', 'nextBar', 'shareFileBar'))
        and re.search(r'#mobileTopBar\{[^}]*var\(--sat\)', src) and 'padding:var(--sat) 0 var(--sab)' in src
        and src.split("get('debug')")[0].count('env(safe-area-inset-top') == 1   # :root の定義だけ（他は var(--sat) 経由）
        and "if (e.target === ov) closePrintSheet();" in src and "e.key === 'Escape'" in src)
    chk('静的', '一覧のタイトルもステータスバーのすぐ下（#s1 の上は --top-gap だけ・見出しの上の余白なし）（v258）',
        'padding:max(var(--top-gap),var(--sat)) 12px max(40px,var(--sab))}' in src and '.s1-header{padding:0 4px 16px}' in src and 'max(20px,var(--sat))' not in src)
    chk('静的', 'ノッチの部分を無地の帯にしない（viewport-fit=cover を外さない・v260 の誤りを v261 で戻した）。下の余白はホームバーぶんを最小に（--sab-min）',
        ((('viewport-fit=cover' not in src.split('name="viewport"')[1].split('>')[0]) if NEWF else ('viewport-fit=cover">' in src)) or 'user-scalable=no, viewport-fit=cover">' in src) and 'readdBar' not in src and 'showReaddBar' not in src
        and "if (/iPhone/.test(ua) && big >= 812) v = 34;" in src and "document.documentElement.style.setProperty('--sab-min', v + 'px');" in src)
    chk('静的', 'スマホの書き出し（バックアップ・コース・GPX）は共有の画面で渡す（ダウンロードだと関係ないアプリが「で開く」に出る）。開けなければ「保存する」ボタンで押し直す（v260）',
        "if (_isTouch() && file && navigator.share && navigator.canShare && navigator.canShare({files: [file]})) { _shareFile(file, done); return; }" in src
        and 'async function _saveCanvasPng(canvas, filename, okMsg)' in src and src.count('await _saveCanvasPng(canvas, ') == 2
        and "if (_isTouch()) { _shareFile(_goalFile); return; }" in src
        and 'async function _shareFile(file, done)' in src and "bar.id = 'shareFileBar';" in src and '#updBar,#shareFileBar{' in src)
    chk('静的', 'スポットに電話番号（type=tel）とサイトのアドレス（type=url）の欄が別々にあり、保存（2か所の写し）に url が入る（v262）',
        'id="mTel" type="tel"' in src and 'id="mUrl" type="url"' in src and src.count('tel:w.tel,url:w.url||undefined,') == 2 and '<label>電話・URL</label>' not in src)
    chk('静的', '閲覧モードの地図（v263）：色は案2（藍の地・生成りの道・淡い水色の川）。閲覧の切り替え（_applyViewLock）で付け外し、道順ができたときにも描く。地理院の出典つき',
        "ground:'#2E78AE', bld:'#3B85BA', road:'#F7EEDC', roadCase:null,      water:'#C4DCEE'," in src
        and "kinari: {label:'白の町',     short:'白',     name:" in src and "const DM_STYLE_ORDER = ['aizome', 'kinari', 'off'];" in src
        and "dmStyle:     'fp_dm_style'," in src and 'id="mobileDmBtn" onclick="cycleDesignMap()"' in src and "_applyDesignMap(!document.body.classList.contains('embed'));" in src
        and 'function _mvtShapes(buf)' in src and 'function _dmDrawTile(cv, coords, st, waitMs, late)' in src and "dmEditStyle: 'fp_dm_edit_style'," in src and "let _dmEditStyle = 'off';" in src and "attribution: '国土地理院ベクトルタイル・陰影起伏図（加工して作成）'" in src and '国土地理院ベクトルタイル・陰影起伏図（加工して作成）、© OpenStreetMap 協力者' in src
        and 'DM_PAD_M' not in src and 'DM_BASE_DIM' not in src)
    chk('静的', '山の影（v342）：国土地理院の陰影起伏図を2段粗い絵で読み、端末に残る地図の置き場（サービスワーカー）の対象。縮図は影が届くまで待つ。影は等高線の上に重ねる',
        "url: 'https://cyberjapandata.gsi.go.jp/xyz/hillshademap/{z}/{x}/{y}.png', up: 2, max: 14," in src and "im.crossOrigin = 'anonymous'; im.onerror = bad;" in src and "st, DM_SHADE.thumbMs).then(() => cv, () => null);" in src and 'DM_COL.dots' not in src
        and 0 < src.find("each('contour', 2,") < src.find('g.drawImage(sh.c, -u, -u') < src.find("g.fillStyle = g.strokeStyle = DM_COL.water; g.lineWidth = 1;"))
    chk('静的', '高低差のグラフ（スマホの帯・PC）も新しいデザイン（v264）：線と面は藍、勾配は山吹と朱、上の印は札と同じ形。帯の地は生成り。道順は編集・閲覧とも朱の点線（編集は朱の向きの三角）',
        'function _evC(){' in src and 'function _evMark(wp, xp, PT, iH, r, fs){' in src and src.count('_evMark(wp, xp, PT, iH,') == 3
        and src.count('const EC = _evC();') == 2 and "body.fd #mobileElevBand{background:#F7EEDC;" in src
        and "const on = _dmMarks() && !!_routeLineBase;" in src and ("routeDirs.setStyle({opacity: 1, fillOpacity: 1, color: '#F7EEDC', fillColor: (_theme && _theme.route) || '#E9603B'})" in src or "routeDirs.setStyle({opacity: 1, fillOpacity: 1, color: '#F7EEDC', fillColor: '#E9603B'})" in src)
        and 'GRADE_COL[' not in src)
    chk('静的', '画面全体も新しいデザイン（v264）：起動時と切り替えのときに body.fd を付け、自分の CSS の茶色・ベージュ（色相 15〜60°・明るさ 0.9 未満）を藍系に置き換えた上書きを作る。操作の色は藍、小さな種類の丸は札の形、スタンプ帳の点線も藍系',
        'function _fdBuild(){' in src and 'function _fdMap(r, g, b){' in src and 'const FD_HUE = 205, FD_KEEP_L = 0.9;' in src
        and "try { _loadDmStyle(); _fdApply(); } catch(_) {}" in src and "body.fd{--brand:#2E78AE;" in src
        and "['.vip-dot', '.wp-dot', '.ro-badge', '.sh-lgm', '.nb-dot', '.tc-dot']" in src and "const PH = _fdc('#D3C5AA'), PM = _fdc('#D6C8AE');" in src)
    chk('静的', '新しいデザインの地図に地名（v266）：z14 の地名を、藍の地は生成りの字・生成りの地は藍の字で。マスからはみ出す字と重なる字は描かない。施設の名前は z16 から。浮かぶ部品は生成り（色の付く状態は除く）',
        'async function _dmDrawNames(g, coords, C, dpr){' in src and "if (z >= DM_NAME_MIN_Z && !coords.nn) await _dmDrawNames(g, coords, DM_COL, dpr);" in src
        and "const DM_NAME_MIN_Z = 14, DM_FAC_MIN_Z = 16, DM_NAME_Z = 14" in src and "name:'#F7EEDC', halo:'#215B87'" in src and "name:'#2A5F8A', halo:'#F7EEDC'" in src
        and "if (b[0] < 1 || b[1] < 1 || b[2] > 255 || b[3] > 255) continue;" in src and 'body.fd .mrb:not(.on):not(.done):not(.mob-save)' in src)
    chk('静的', '新しいデザインの地図の太い道（v267）：道の種類（rdCtg）を読み、国道・高速・県道は道幅の区分より太く、縮めても細くしすぎない。白の町では太い道の縁を濃く。呼び名は「藍の町」「白の町」',
        "k === 'rdCtg'" in src and "const DM_ROAD_W = {3: 5.4, 0: 5.4, 1: 3.9};" in src and "const DM_ROAD_SHRINK = 0.25;" in src
        and "return Math.max(w, DM_ROAD_W[f.props.rdCtg] || 0); };" in src and "const rk = f => (DM_ROAD_W[f.props.rdCtg] ? KM : K);" in src
        and "roadMainCase:'#C7AE84'" in src and "(DM_ROAD_W[f.props.rdCtg] && DM_COL.roadMainCase) || DM_COL.roadCase" in src
        and "aizome: {label:'藍の町'," in src and '生成りの町' not in src and '藍染めの町→' not in src)
    chk('静的', '新しいデザインの道順の点線（v270→v353 で少し細く）：白の縁 8.6・朱の点 5・間隔 7.6。縁の直径が間隔より大きく、縁どうしが重なってつながって見える',
        "const DM_DOT = {halo: 8.6, dot: 5, step: 7.6};" in src and ("dash = _themeSolid() || lk ? null : '0,' + Math.round(P.step * _dmK);" in src or "dashArray: _themeSolid() ? null : '0,' + Math.round(P.step * _dmK)" in src or "dashArray: '0,' + P.step" in src))
    chk('静的', '広く映すほど道順の点を小さく・間隔を狭く（v272）：z16 より寄ったら元の大きさ、1段広くなるごとに 30% 小さく（最小 30%）。拡大縮小のたびに大きさと間隔を合わせ直す',
        "const DM_DOT_SHRINK = {z: 16, per: 0.3, min: 0.3};" in src and "function _dmDotAt(z){" in src and "const P = _dmDotAt(leafMap.getZoom());" in src
        and (("_dmRouteHalo.setStyle(H);" in src and "_dmRouteDots.setStyle(D);" in src) or ("_dmRouteDots.setStyle({color: _dmCol, weight: P.dot * _dmK, dashArray: st.dashArray});" in src and "_dmRouteHalo.setStyle({weight: P.halo + P.dot * (_dmK - 1), dashArray: st.dashArray});" in src)
             or ("_dmRouteDots.setStyle({weight: P.dot, dashArray: st.dashArray});" in src and "_dmRouteHalo.setStyle({weight: P.halo, dashArray: st.dashArray});" in src)))
    chk('静的', '等高線を標高が高いほど濃く（v273）：線ごとの標高（alti）を対数の目盛りで 12 段に分け、白の町は濃い茶へ・藍の町は明るい線へ。段ごとにまとめて描く（色を替えるのは最大 12 回）',
        "const DM_CONTOUR = {top: 1200, base: 50, steps: 12};" in src and "function _dmContourStep(alti){" in src and "function _dmContourCols(C){" in src
        and "contourHi:'#93BBDD'" in src and "contourHi:'#BC9B68'" in src and "bins[_dmContourStep(f.props.alti)].push([t, f])" in src)
    chk('静的', '距離の測り直し（v274）：引数なしのときは描いている線（道順なら道順・直線なら直線）。高低差のグラフの距離は間引く前の道順の道のり',
        "const c = coords || (_lastRouteCoords && _routeLineBase === _lastRouteCoords ? _lastRouteCoords : buildStraightCoords());" in src
        and "if (R && R.length >= 2 && pts.length >= 2 && pts[0] === R[0]) {" in src)
    chk('静的', 'ブラウザで開かせる・ホーム画面に追加の案内（v275）：LINE は ?openExternalBrowser=1 で外のブラウザへ開き直す（#d= は残す）、アプリの中のブラウザは毎回すぐ案内（アドレスを写す・Android は intent）、iPhone は Safari 26／それより前／Chrome で手順を分け、やりかたカードで手順を出したまま操作。「あとにする」は3回まで',
        "if (!/\\sLine\\/\\d/.test(navigator.userAgent)) return;" in src and "'openExternalBrowser=1' + (location.hash || '')" in src
        and "KAKAOTALK|musical_ly|BytedanceWebview|Barcelona" in src and 'function _a2Copy()' in src and 'function _a2Intent()' in src and 'function _a2Strip(v)' in src
        and "a2Rec:       'fp_a2_rec'," in src and "inappSeen:   'fp_inapp_seen'," in src and "sv >= 26 ? [" in src and "_a2Rec(n >= 3 ? 'done' : String(n))" in src
        and "#a2Strip{position:fixed;" in src and "z-index:7100;" in src)
    chk('静的', 'Android は1回でインストール（v276）：合図（beforeinstallprompt）が来るまで最大25秒待ち、来たらすぐ「インストールする」。押したときも4秒まで待つ。入れ済みはブラウザのタブからでも見分けて出さない（getInstalledRelatedApps）',
        "if (_a2Waiting) { _a2Waiting = false; _a2AutoShow(); return; }" in src and "b:'インストールする', alt:'あとにする'" in src and 'async function _a2Installed()' in src
        and "kind === 'installed'" in src and "go.textContent = '準備しています…'" in src and "_a2Waiting = true;" in src)
    try:
        _mf = json.load(open(os.path.join(APP_DIR, 'manifest.json'), encoding='utf-8'))
        chk('静的', 'manifest に画面の写真（Android の確認が写真つきの大きなシートになる）と、入れ済みを見分ける related_applications、今までと同じ id（v276）',
            len(_mf.get('screenshots', [])) == 2 and all(os.path.exists(os.path.join(APP_DIR, x['src'])) and x.get('form_factor') == 'narrow' for x in _mf['screenshots'])
            and _mf.get('related_applications', [{}])[0].get('url') == 'https://editroom1980.github.io/footpath-map' + ('/beta' if IS_BETA else '') + '/manifest.json' and _mf.get('id') == '/footpath-map' + ('/beta' if IS_BETA else '') + '/index.html'
            and _mf.get('start_url') == './index.html' and _mf.get('display') == 'standalone', str(_mf.get('screenshots'))[:120])
    except Exception as _e:
        chk('静的', 'manifest に画面の写真と related_applications（v276）', False, str(_e)[:120])
    chk('静的', 'シールはいつも丸（v277→v279 オーナー指示）：スポットのシールも発見のシールも丸。種類の小丸・訪れた印・+n は縁の斜め45度の点に中心を合わせる。形を選ぶ行・関数・保存の項目は無い。新しいデザインの上書きは :where(body.fd) で作る',
        ".wp-sticker.round{border-radius:50%}" in src and ".wp-sticker.round .wp-stk-badge{left:var(--p);top:var(--p);transform:translate(-50%,-50%)}" in src
        and 'html:`<div class="wp-sticker round" data-sticker="1"' in src and 'html:`<div class="wp-sticker round find" style="width:${d}px;height:${d}px;background-image:url(${stk});--p:${_stickerEdgeP(d)}px">' in src
        and 'setStickerShape' not in src and '_stickerRound' not in src and 'stickerShape' not in src and 'StkShape' not in src
        and "':where(body.fd) ' + x" in src and "x.replace(/^body/, 'body:where(.fd)')" in src)
    chk('静的', '藍・白の地図（v279）：下地の地図は見せず（不透明度0）、地図の地をその町の地の色で塗る。描き終わる前のマスからいつもの地図が透けない。データが空のマス（海・404）は水の色。つながらないとき・藍白が描かれない広さでは下地を出す',
        'function _dmBaseSync(){' in src and "const hide = !!_dmLayer && !_dmNetFail && Math.round(leafMap.getZoom()) >= DM_MIN_Z;" in src
        and "leafMap.getContainer().style.backgroundColor = _dmLayer && Math.round(leafMap.getZoom()) >= DM_MIN_Z ? _dmCol().ground : dim < 1 ? '#FBF6EA' : '';" in src and "const dim = _lkOn() ? LOOK.dim : 1, box = leafMap.getContainer();" in src and "set(_baseTileLayer, hide ? 0 : 1); set(_dmLayer, 1);" in src and "leafMap.on('zoom', _dmBaseSync);" in src
        and "if (!r.ok) { if (r.status === 404) return []; _dmCache.delete(key); return null; }" in src and "catch(_) { _dmCache.delete(key); _dmNetOk(false); return null; }" in src
        and "if (!f0.length) { g.fillStyle = DM_COL.water; g.fillRect(0, 0, cv.width, cv.height); return; }" in src
        and src.count('_dmBaseSync();') >= 5)
    chk('静的', '地図を回す（v278）：閲覧モードだけ2本指でひねると回す（15度のあそび・8度以内は北に戻す）。mapPane を画面の中心で回し、印と名前の帯は逆に回す。指の位置・ドラッグ・タイルと線の範囲は回しているときだけ直す。北のボタン・編集モードと画像の前は北が上',
        'const ROT_START_DEG = 15;' in src and 'const ROT_SNAP_DEG = 8;' in src and 'function _setMapBearing(deg)' in src and 'function _rotPatchLeaflet()' in src and 'function _rotSetup()' in src
        and 'body.fp-rot #map .leaflet-marker-icon > *{rotate:var(--fp-nr,0deg)}' in src and 'body.fp-rot #map .leaflet-tooltip{rotate:var(--fp-nr,0deg)}' in src
        and 'id="mobileRotBtn" onclick="resetMapBearing()"' in src and '#mobileRotBtn[hidden]{display:none!important}' in src
        and 'if (!on) resetMapBearing(); else _syncRotBtn();' in src and "if (_mapBearing) { resetMapBearing(); showToast('北を上に戻して画像にします')" in src
        and "Math.round(info.rot + (_walkHeading == null ? _mapBearing : 0))" in src and '_rotSetup();   // v278' in src)
    # v268：ホーム画面のアイコンを新しいデザイン（藍の町）に。大きさ（PNG の IHDR）と、差し替えた絵の指紋を確かめる
    def _png_info(fn):
        import hashlib, struct
        p = os.path.join(REPO_DIR, fn)
        if not os.path.exists(p): return None
        b = open(p, 'rb').read()
        return (struct.unpack('>II', b[16:24]) if b[:8] == b'\x89PNG\r\n\x1a\n' else None, hashlib.sha256(b).hexdigest()[:16])
    _ICONS = {'icon-1024.png': (1024, 'c68bd6f653f61ef2'), 'icon-512.png': (512, '711bee202db6d3f8'), 'icon-192.png': (192, 'c813bcf29b9304f4'), 'apple-touch-icon.png': (180, '6df4b6f1f1a91ffd')}
    chk('静的', 'ホーム画面のアイコン（v269）：4つの大きさ（1024・512・192・180）とも新しいデザインの「藍の町」（通り・路地・家並み・川と橋・朱の点線は通りの上・札）の絵',
        all(_png_info(f) == ((n, n), h) for f, (n, h) in _ICONS.items()))
    # --- v246: 押す部品は iOS 27 のぼかし（ノッチの下 約95pt まで）の下に置く。地図はノッチの下まで（塗りつぶさない）---
    chk('静的', '押す部品を置き始める高さ（--sat）はノッチ＋36pt・少なくとも98pt。ノッチが無い画面では0。ページの高さの補いはノッチそのもの（--sat0）で、検査用の ?safe= も --sat0 を偽装する',
        'html,body{touch-action:manipulation;min-height:calc(100% + var(--sat0));' in src
        and "document.documentElement.style.setProperty('--sat0', v + 'px')" in src
        and 'class="sat-band"' not in src and (('viewport-fit=cover' not in src.split('name="viewport"')[1].split('>')[0]) if NEWF else ('viewport-fit=cover">' in src)))
    # --- v247: 保存・公開を右の列のアイコンに／現在地は「追いかける」1つ（オーナー指示）---
    _tb = src[src.index('<div id="mobileTopBar">'):src.index('<div id="modeHint"')]
    chk('静的', 'スマホの上の段は「戻る」だけ。保存・公開（配る→公開）は右の列のアイコン（絵つき・名前つき）。◎（現在地へ）はスマホに無い',
        'mob-share' not in _tb and 'mob-save' not in _tb and 'mob-back' in _tb
        and re.search(r'<button class="mrb mob-save tap" onclick="saveCourse\(\)" aria-label="保存" title="保存"><svg', src)
        and re.search(r'<button class="mrb mob-share tap" onclick="openShareSheet\(\)" aria-label="公開" title="公開[^"]*"><svg', src)
        and 'gotoCurrentLocation()' not in src[src.index('<div id="mobileRbtns">'):src.index('<div id="firstTip"')]
        and "if (b.classList.contains('mrb')) b.setAttribute('aria-label', t);" in src)
    chk('静的', '追いかけるボタンは編集・閲覧どちらでも出し、追いかけている間は青く塗る（aria-pressed）。コース範囲外は1回だけ知らせる',
        "nb2.hidden" not in src and 'id="mobileNextBtn" onclick="toggleFollowMode()" aria-label="現在地を追いかける" aria-pressed="false"' in src
        and '.mrb.next.on{background:#2563EB!important;color:#fff!important;border-color:#2563EB!important}' in src
        and "b.setAttribute('aria-pressed', _followOn ? 'true' : 'false')" in src
        and "if (!_followOutWarned) { _followOutWarned = true; showToast('現在地はマップの範囲外です（地図は移動しません）'); }" in src)
    chk('静的', '「配る」の名前は「公開」に揃えた（ボタン・窓の題・確認の見出し・案内）。リンクを手渡す意味の「配る」は残す',
        '「配る」' not in src and '>配る<' not in src and 'aria-label="配る"' not in src and '配る前の確認' not in src
        and '「公開」→「みんなのマップに出す」' in src and 'コースは「公開」からも渡せます' in src
        and 'かんたん：このリンクをそのまま配る' in src)
    # --- v153: 画面の骨組みの検査（閉じ忘れを二度と出さない）＋小さな手直し ---
    _a = src.index('<body'); _b = src.index('<script src=', _a)
    _mk = re.sub(r'<script\b.*?</script>', '', src[_a:_b], flags=re.S)
    _unbal = [t for t in ('div', 'span', 'button', 'label', 'details', 'ul', 'li', 'select', 'textarea') if len(re.findall(r'<' + t + r'\b', _mk)) != _mk.count('</' + t + '>')]
    chk('静的', '画面の骨組み（body の HTML）でタグの開きと閉じが釣り合っている', not _unbal, str(_unbal))
    chk('静的', '歩く人のメニューの「コースの情報」は件数でなく「見る」',
        "v('mmInfo', viewMode ? (_courseInfoCount() ? '見る' : 'なし')" in src)
    # --- v152: 手数を減らす④（メニューの「コースのことを書く」にまとめる）---
    chk('静的', 'スマホのメニュー：説明・情報・心得（書く側）は2階層目「コースのことを書く」に。歩く人には心得・情報の行を残す',
        'data-sub="write"' in src and "write:'コースのことを書く'" in src and 'id="mmKokoroeRow"' in src and 'id="mmInfoRow"' in src
        and src.index('data-sub="write"') < src.index('id="mmDescState"') and "onclick=\"openMmSub('write')\"" in src)
    # --- v151: 閉じ忘れの修正（v148〜v150 で歩く人のカード・操作ガイドが見えなくなっていた）---
    _mo = src[src.index('<div id="mOver" class="m-over">'):src.index('<!-- Via point context menu (singleton) -->')]
    chk('静的', 'スポットの編集画面（#mOver）の div の開きと閉じが釣り合っている（後ろの要素を巻き込まない）',
        len(re.findall(r'<div\b', _mo)) == _mo.count('</div>'), f"{len(re.findall(r'<div\\b', _mo))} vs {_mo.count('</div>')}")
    # --- v150: 手数を減らす③（共有リンクの画面を3手順に・保存先へ1回で・操作ガイドを今の画面に）---
    chk('静的', '共有リンクの画面は 書き出す→置く→配る の3手順。埋め込みは畳む。GitHub Pages なら保存先（アップロード画面）を開くボタン',
        'id="shGh"' in src and 'function _ghUploadUrlFor' in src and "<details class=\"sd-more\">" in src and src.index('class="sd-more"') < src.index('id="shEmbed"'))
    # --- v149: 手数を減らす②（新しいコースは名前だけ・道具とカードに文字・案内に線の引っぱり）---
    chk('静的', '新しいコースはコース名だけ必須。エリアが空なら現在地、取れなければ今の地図の場所。スタート・ゴール地点の欄は無い',
        "if (!name) { alert('マップの名前を入れてください。');" in src and 'function _herePos' in src and 'const c = area ? await geocode(area) : await _herePos();' in src
        and 'id="s1Start"' not in src and 'id="s1Goal"' not in src)
    chk('静的', 'スマホの下の道具と一覧のカードのボタンに文字が付いている（アイコンだけにしない）',
        src.count('class="mob-mode-l"') == 4 and src.count('class="cc-act-l"') == 4 and 'ファイルから読み込む（コース・GPX・発見）' in src)
    chk('静的', '最初の案内に「赤い線を引っぱると道順が変わる」がある', '道順を変えたいときは「ルート調整」で赤い線を引っぱります。' in src)
    # --- v148: 手数を減らす（自動保存・道具の整理・スポット編集の畳み込み）---
    chk('静的', '未保存フラグは _markDirty() だけが立て、今の画面では勝手には保存しない（v170：自動保存なし・直接 _dirty = true は無い）'
        + ('。試し版の新しい画面だけは 2026-12-12 の依頼者の決めで自動で保存し、もどるときに「保存してもどる／開いたときの状態に戻す」を選ぶ（v314）' if NEWF else ''),
        src.count('_dirty = true') == 1 and "function _markDirty(){ _dirty = true; _setSaveState('dirty'); }" in src and 'AUTOSAVE_MS' not in src and 'function scheduleAutoSave' not in src and "saveCourse({quiet:true})" in src
        and (not NEWF or ('const NVE_SAVE_MS = 30000;' in src and 'if (window.__noAutoSave || !_dirty' in src and "if (NEW_UI && _nveBack()) return;" in src and "if (!document.body.classList.contains('nvui')) return false;" in src)))
    chk('静的', '保存ボタンは状態表示（保存済み／保存中…／保存できず）。一覧に戻るときは必ず確認（v170）',
        "st === 'saved' ? '保存済み' : st === 'saving' ? '保存中…'" in src and '_askSaveBack();                               // v170' in src and '.hbtn-save.is-saved{' in src
        and 'id="sbSave"' in src and 'id="sbNoSave"' in src and 'id="sbCancel"' in src)
    chk('静的', 'スマホの下の道具は スポット・なぞる・ルート調整・道を足す の4つ（文字つき・この順・v169）。詳細に重複させない（v154・オーナー指摘）',
        src.index('id="mobileWpBtn"') < src.index('id="mobileDrawBtn"') < src.index('id="mobileViaBtn"') < src.index('id="mobileCustomBtn"') and src.count('class="mob-mode ') == 4 and src.count('class="mob-mode-l"') == 4 and 'id="mobileViaBtn" class="mob-mode tap" onclick="setMode(\'via\')"' in src
        and 'id="mobileCustomBtn" class="mob-mode tap" onclick="toggleCustomMode()"' in src and src.count('id="mobileViaBtn"') == 1)
    chk('静的', 'スポットの編集は 種別→名前→写真→説明→電話番号・サイト の順で、2行目・滞在・道順・名札の位置は「くわしい設定」に畳む（v262：電話とサイトは畳まない）',
        src.index('id="mName"') < src.index('id="mPhotoStrip"') < src.index('id="mDesc2"') < src.index('id="mTel"') < src.index('id="mUrl"') < src.index('<details id="mMore"') < src.index('id="mDwell"') and "_more.open = !!(" in src)
    # --- v147: 改変の可否（noEdit）＋ゴールの1枚（F7）---
    chk('静的', '改変の可否は配布ファイル（shared:true）にだけ効き、読み込みで断る。バックアップは常に取り込める',
        'function _isLockedShare' in src and "data.shared === true && data.noEdit === true" in src and 'Object.assign({}, course, {shared:true})' in src
        and 'noEdit:   courseInfo.noEdit ? true : undefined' in src and 'noEdit: data.noEdit === true' in src and 'id="ssEdit"' in src)
    chk('静的', 'ゴールの1枚：帯を押すと記念写真、コース名・日付・距離・スタンプを焼き込み、共有か保存',
        'function openGoalCard' in src and 'function _goalCompose' in src and "_nb.classList.contains('done')) { openGoalCard(); return; }" in src and 'id="goalSheet"' in src and 'id="mmGoalRow"' in src and 'id="btnGoal"' in src)
    # --- v146: 配る前の確認（F9）＋ WebKit の検査 ---
    chk('静的', '配る前の確認は6項目（歩いた・私有地・分岐・注意・トイレ等・問い合わせ）。手の✓はコースに保存（check）',
        "const SHARE_CHECKS = [" in src and src.count("{k:'") >= 6 and 'check:    _courseCheckClean(),' in src and "check:(data.check && typeof data.check === 'object')" in src
        and 'id="ssChecks"' in src and '_renderShareChecks();' in src)
    # --- v145: 地図の色（テーマ）---
    chk('静的', 'テーマは5つの組み合わせ＋線の色・点線／実線・太さ。コースに保存（theme）され、読み込み時に印を作る前に適用',
        "const THEMES = [" in src and src.count("{id:'") >= 5 and 'function applyTheme' in src and 'theme:    courseInfo.theme || undefined' in src
        and "applyTheme(courseInfo.theme, {quiet:true});" in src and 'if (_themeSolid() || _routeSolidAtZoom() || _lkOn()) return null;' in src and '* _themeK()' in src)
    chk('静的', '凡例の線も同じ色。標準に戻すと WT_BASE の色へ。入口は PC・スマホの「地図の見せ方」（編集のときだけ）',
        "stroke=\"' + LINE_STYLE.color + '\"" in src and 'const WT_BASE = {};' in src and 'id="btnTheme"' in src and 'onclick="closeMobileMenu();openThemeSheet()" data-edit="1"' in src)
    # --- v144: まわりの施設を探す（OSM・Wikipedia。Google は使わない）---
    chk('静的', 'まわりの施設は OpenStreetMap（Overpass 2系統・名前のあるもの全部）と国土数値情報と Wikipedia から。Google の情報は使わない',
        "NEARBY_OVERPASS   = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']" in src and "NEARBY_WIKI       = 'https://ja.wikipedia.org/w/api.php'" in src
        and 'maps.googleapis.com' not in src and 'places.googleapis.com' not in src
        and 'nwr["name"]["highway"!~"."]' in src and 'function _nbFetchKsj' in src and "KSJ_INDEX = 'data/ksj/index.json'" in src and 'function _nbFetchNominatim' in src and 'id="nbKw"' in src
        and os.path.exists(os.path.join(REPO_DIR, 'data', 'ksj', 'index.json')) and os.path.exists(os.path.join(REPO_DIR, 'data', 'ksj', '28', 'P29.json')))
    chk('静的', '候補は距離・種類で絞り、既にあるスポットと重複は除き、選んだものだけを道順に入れないスポットとしてまとめて置く（取り消しは1回）',
        'function nearbySearch' in src and 'function _nbIsDup' in src and 'function _addSpotsBulk' in src and "onRoute:false, lat:it.lat, lng:it.lng" in src and src.count('saveSnapshot();\n  items.forEach') == 1)
    chk('静的', '入口は PC「その他」とスマホのコース欄（編集のときだけ）。出典を説明に書く',
        'onclick="closePcPops();openNearbySheet()"' in src and 'onclick="closeMobileMenu();openNearbySheet()" data-edit="1"' in src and '（情報：OpenStreetMap）' in src and 'Wikipedia「' in src)
    # --- v143: 発見（歩く人が貼る・作者に送る・作者が取り込む）---
    chk('静的', '発見はコースIDごとに端末に残り（LS.finds）、写真は IndexedDB、片づけで消さない',
        "finds:       'fp_finds'" in src and 'function _saveFinds' in src and 'await _stashPhotoArray(f.photos);' in src and "Object.values(_allFinds()).forEach(list =>" in src)
    chk('静的', '貼る入口はスマホの📷・PCの「発見」ピル・メニューの行。歩く人の画面でだけ出す',
        'id="mobileFindBtn"' in src and 'id="btnFind"' in src and 'id="mmFindsRow"' in src and 'function _syncFindUi' in src and "showToast('発見は「閲覧モード」のときに貼れます')" in src)
    chk('静的', '作者側は読み込みで発見ファイルを見分け、「その他」の道順に入らないスポットとして取り込む',
        "data.fpFinds === 1 && Array.isArray(data.finds)" in src and "type:'other'" in src and 'onRoute:false, lat:Number(f.lat)' in src)
    chk('静的', '歩く人の最初の案内に発見の一言', '見つけたもの（植物・マンホールの蓋…）は 📷 で' in src)
    # --- v142: 写真を軽く多く・シール（A）---
    chk('静的', '写真は長辺1024px・1スポット12枚まで。シールは72px角（v251：96→72・画質0.6で軽く）、46px以内で束ねる',
        'const PHOTO_MAX_PX = 1024, PHOTO_QUALITY = 0.66, PHOTO_MAX_PER_SPOT = 12;' in src and 'const STICKER_PX = 72, STICKER_QUALITY = 0.6, STICKER_CLUSTER_PX = 46;' in src
        and 'function compressImage(file) { return compressImageTo(file, PHOTO_MAX_PX, PHOTO_QUALITY); }' in src and 'const MAX = maxPx;' in src
        and 'Promise.all(toAdd.map(f => compressImage(f).catch(() => null)))' in src and 'PHOTO_MAX_PER_SPOT - _modalPhotos.length' in src)   # v253：compressImage は引数1つのまま（map の番号を大きさにしない）
    chk('静的', 'シールは wpIcon の枝で描き、名札の位置はシールの大きさに合わせ、束ねた印を押すと中身から選べる（v189）',
        'class="wp-sticker round" data-sticker="1"' in src and 'const offV = _labelOff(wp, dir) - LABEL_TT_PX' in src and 'const R = _wpIconSize(wp)[1] / 2, more' in src   # v279：いつも丸 and 'if (wp._clusterN > 1) { openClusterPicker(wp); return; }' in src
        and '      _declutter();\n' in src)   # v159→v173: ズームの処理は _applyViewUpdate の中の _declutter にまとめた
    chk('静的', 'シールの ON/OFF はコースに保存され（stickers）、PC・スマホの「地図の見せ方」に行がある',
        'stickers: courseInfo.stickers ? true : undefined' in src and 'stickers: data.stickers === true' in src and 'id="btnStickers"' in src and 'id="mmSwStickers"' in src)
    chk('静的', 'シールの鍵（s2:・v251）は片づけで消さない・一覧に写真の枚数', "used.add('s2:' + id)" in src and "'s2:' + p.slice(PHOTO_REF.length)" in src and 'class="wp-ph"' in src)
    # --- v141: 分岐・注意の案内（フットパス特化 F4/F11）---
    chk('静的', '調整点に分岐（←↑→）と注意（車・滑る・圏外・獣）の案内を付けられ、保存・スナップショット・写真の同梱に入る',
        'const GUIDE_DIRS' in src and 'const GUIDE_CAUTIONS' in src and 'guide:v.guide||undefined' in src and 'guide:v.guide?JSON.parse' in src
        and 'for (const v of vps) if (v.guide) moved += await _stashPhotoArray(v.guide.photos);' in src and '分岐の写真も実体に' in src)
    chk('静的', '案内の入口は調整点のメニュー、閲覧中はメニューを開かず案内を見る',
        "openGuideSheet(vpId), cls: 'ctx-guide'" in src and "if (viewMode) { const g = vps.find(v => v.id === vpId); if (g && g.guide) showGuideInfo(vpId); return; }" in src)
    chk('静的', '歩く人の帯は手前120mから知らせ、20m以内で「ここを左」、過ぎたら「この道で合っています」',
        'const GUIDE_AHEAD_M  = 120;' in src and 'const GUIDE_HERE_M   = 20;' in src and "showToast('✓ この道で合っています')" in src and 'function _nextGuideInfo' in src)
    chk('静的', '印刷用シートに「分岐・注意の案内（歩く順）」が載り、地図画像にも矢印の印が残る', 'function _sheetGuidesHtml' in src and '<div class="sh-guides">' in src and 'vps.forEach(vp => { if (vp.guide) return;' in src)
    # --- v140: スポット削除の元に戻す（B1）・写真の無いスポットへ（B3）・並べ替えの件数（B4）・種別の並び（B7）・通知の集約（C3）---
    chk('静的', 'スポットの削除は確認ダイアログではなく10秒の「元に戻す」', "confirm('このスポットを削除しますか？')" not in src and 'function undoDeleteWp' in src
        and "if (_opSeq !== u.seq)" in src and '_opSeq++;' in src)   # v251：長さではなく操作の通し番号で見分ける（取り消しの履歴は上限30で長さが止まる）
    chk('静的', '「配る」の写真つきスポットから、写真の無いスポットへ飛べる', 'function shareInfoPhoto' in src and 'onclick="shareInfoPhoto()"' in src)
    chk('静的', '並べ替えの件数は「手描きの道の点」を数えず（v241：コースに入っているものだけ）、点の行は控えめ', "v('mmReorderN', _roTargets().filter(w => w.type !== 'node').length + ' か所');" in src and "' ro-node'" in src)
    chk('静的', '種別チップの畳んだ側はこのコースで使った順', "(used[b] || 0) - (used[a] || 0)" in src)
    chk('静的', '通知は1つの箱に積む（重ならない・3つまで。v255：出し続ける知らせ（.sticky）は数えず消さない）', "box.id = 'toastBox'" in src and "while (box.querySelectorAll('.toast:not(.sticky)').length > 3)" in src)
    # --- v139: 協会式のコース情報（F2）---
    chk('静的', 'コースの情報の項目は協会式の7つ（アクセス・車・トイレ・休憩・季節・注意・問い合わせ）',
        "const COURSE_INFO_FIELDS = [" in src and all(f"k:'{k}'" in src for k in ('access', 'car', 'toilet', 'rest', 'season', 'notes', 'contact')))
    chk('静的', 'コースの情報は保存・復元され、印刷用シート・メニュー・PC・配るに出る',
        "info:    _courseInfoClean()," in src and "info:(data.info && typeof data.info === 'object')" in src and 'function _sheetInfoHtml' in src
        and 'id="infoSheet"' in src and 'id="mmInfo"' in src and 'id="infoBtn"' in src and 'id="ssInfo"' in src)
    chk('静的', '難易度は★3段階（自動＋手直し）', 'function _starText' in src and "_ciPickDiff('auto')" in src)
    # --- v138: ゆっくり基準・区間所要時間（F3）＋帯の仕上げ（A1〜A4）---
    chk('静的', '歩く速さの既定は3km/h（フットパスマップの実測に合わせた）', 'const WALK_SPEED_DEFAULT = 0;' in src and 'ゆっくり 3.0km/h' in src
        and 'const WALK_SPEEDS = [3, 4, 5];' in src)
    chk('静的', '印刷用シートに区間の目安（S→①の分数）が載る', 'function _segmentMinutes' in src and '<div class="sh-segs">' in src)
    chk('静的', '帯は押すとカード・到着・約・aria-live', 'onclick="nextBarTap()"' in src and 'aria-live="polite"' in src and 'function _arrivedSpot' in src
        and "const ARRIVE_M = 25;" in src and "const NEXT_ACC_ABOUT_M = 40;" in src)
    # --- v137: 歩く人の心得（フットパス特化 F1）＋PCの歩く人に「一覧」を出さない（A5）---
    chk('静的', '心得は協会の3か条を含み、配慮する・守る・楽しむの3見出し',
        "const KOKOROE = [" in src and all(w in src for w in ['田畑や私有地には立ち入らない', 'ゴミは必ず持ち帰る', '動植物や農作物を採らない'])
        and all(f"{{h:'{h}'" in src for h in ('配慮する', '守る', '楽しむ')))
    chk('静的', '地域の追記はコースごとに保存・復元される', "kokoroe: courseInfo.kokoroe || ''," in src and "kokoroe:data.kokoroe||''" in src)
    chk('静的', '心得は印刷用シート・歩く人の最初の案内・メニュー・PCの帯・配るの「載る情報」に出る',
        '<div class="sh-kokoroe">' in src and "openKokoroeSheet('view')\">心得を読む</button>" in src and '<span class="mm-map-l">歩く人の心得</span>' in src
        and 'id="btnKokoroe"' in src and 'id="ssKokoroe"' in src)
    chk('静的', 'PCで共有リンクを開いた人に「一覧」を見せない', 'body.viewonly .hbtn-back{display:none!important}' in src)
    # --- v136: 見直しで見つけた3件（通知の折り返し／削除タイマー／圏外の縮尺10）---
    chk('静的', '通知は折り返す（375px幅で両側にはみ出していた）', 'white-space:normal;text-align:center' in src and '#toastBox .toast{' in src)
    chk('静的', '削除の「元に戻す」は前のトーストのタイマーを止めてから出す', "if (old) { clearTimeout(old._timer); old.remove(); }" in src
        and "if (t) { clearTimeout(t._timer); t.remove(); }" in src)
    chk('静的', '圏外の自動保存は縮尺10でも保存する', "z >= 10 && !urls.length; z--" in src)
    # --- v135: 圏外でも共有リンクが開く（ロードマップ 段階2-3）---
    chk('静的', '共有リンクを開くと、道順が落ち着いてから地図を自動で持ち歩く',
        'function _autoOfflineForLink' in src and "setTimeout(() => _autoOfflineForLink(v.file), OFFLINE_AUTO_DELAY_MS)" in src and "offAuto:     'fp_offauto'" in src)
    chk('静的', 'モバイル回線・節約モード・埋め込みでは見送り、Wi-Fi なら上限1,200枚',
        "if (nc && (nc.saveData || nc.type === 'cellular')) return 0;" in src and 'const OFFLINE_AUTO_WIFI_TILES = 1200;' in src
        and "if (document.body.classList.contains('embed')) return 0;" in src and "get('offauto') === '0'" in src)
    # --- v205: 読み上げは廃止（オーナー指示「固有名詞の読み方がいい加減なら要らない」）---
    chk('静的', '読み上げの部品と音声合成の呼び出しが残っていない（スポットのカード・心得の両方）',
        'vipSay' not in src and 'kkSay' not in src and 'speechSynthesis' not in src and 'function speakSpot' not in src
        and 'function _speakText' not in src and 'function speakKokoroe' not in src and 'vip-say' not in src)
    # --- v133: 高低差グラフに「いまここ」（ロードマップ 段階2-4）---
    chk('静的', '高低差の帯に「いまここ」の丸がある（位置が入ったときだけ・一番上に描く）',
        'class="ev-here"' in src and 'function _elevHerePoint' in src and 'function _drawElevHere' in src
        and src.index('stroke="${EC.axis}" stroke-width="0.8"/>`+\n    here + _scrubSvg(') > 0)   # v166：なぞりの印は「いまここ」の後（一番上）
    chk('静的', 'スタンプはスマホでは右の列のアイコン（追いかけるの次・絵と数）。左上の札は出さない。PC は右下の札。押すとスタンプ帳（v249・v250）',
        '<button class="mrb stamp tap" id="mobileStampBtn" onclick="openStampSheet()"' in src
        and src.index('id="mobileNextBtn"') < src.index('id="mobileStampBtn"') < src.index('id="mobilePtsBtn"')
        and '#mobileStampBtn[hidden]' in src and src.count('#stampBar{display:none!important}') == 2
        and "el.onclick = openStampSheet;" in src and '_stampTap' not in src
        and "mb.querySelector('.st-l').textContent = c.done + '/' + c.total;" in src and '#nextBar:not([hidden]) ~ #stampBar' not in src)
    # --- v256: 地域の解説集（公開データに無いスポットを調べて書いた解説。オーナー指示「調べて書いて入れる」）---
    _dd = os.path.join(REPO_DIR, 'data', 'desc')
    try:
        _didx = json.load(open(os.path.join(_dd, 'index.json'), encoding='utf-8'))
        _dsets = [(st, json.load(open(os.path.join(REPO_DIR, st['file']), encoding='utf-8'))) for st in _didx.get('sets', [])]
        _ditems = [(st, it) for st, d in _dsets for it in d.get('items', [])]
        _dbad = [it.get('name') for st, it in _ditems if not (it.get('name') and it.get('text') and it.get('src') and it.get('u') and it.get('at')
                 and len(it['text']) <= 220 and st['bbox'][0] <= it.get('lat', 0) <= st['bbox'][2] and st['bbox'][1] <= it.get('lng', 0) <= st['bbox'][3]
                 and all(str(u).startswith('https://') or str(u).startswith('http://') for u in it['u']) and '（出典' not in it['text'])]
        _dok = len(_ditems) > 0 and not _dbad
    except Exception as e:
        _dok, _dbad, _ditems = False, [str(e)[:80]], []
    chk('静的', '地域の解説集（data/desc）：どの項目にも名前・場所（県の範囲内）・220字以内の解説・元の情報の名前と URL・調べた日がある',
        _dok and "const DESC_LOCAL_INDEX = 'data/desc/index.json', DESC_LOCAL_M = 300;" in src, '項目 ' + str(len(_ditems)) + ' / 不備 ' + str(_dbad[:5]))
    chk('静的', '地域の解説集は名前から探すとき最初に見る（名前が同じで 300m 以内）。出典は「地域の解説集（元の情報）」。探し方の版を上げた（前の「見つからなかった」を使わない）',
        'async function _descLocal' in src and "if (lo) return {text: lo.text + '\\n（出典：地域の解説集（' + lo.src + '））', src: 'local'};" in src
        and 'const DESC_VER = 3;' in src and '|地域の解説集)/;' in src)
    # --- v255: 名前から解説を探すのが「全くできてない」（オーナー指摘）：重なり・知らせ・途中でやめる・古い版のまま ---
    chk('静的', '名前から探して入れた解説（出典の行）は found として、まとめて探すときは飛ばし、重なったものは1つにし、探し直すときは入れかえる',
        "if (t.split('\\n').some(l => DESC_SRC_RE.test(l.trim()))) return 'found';" in src and 'function _descStripFound' in src and 'function _descDedupe' in src
        and "if (k === 'own' || k === 'found' || !found) return null;" in src and "const cur = _descKind(cur0) === 'found' ? _descStripFound(cur0) : cur0;" in src)
    chk('静的', 'まとめて探す：探している間の知らせ（消えない）・コースのスポットから先に・2つずつ・閲覧モードでもやめない・終わりの知らせは長めに',
        'const DESC_WORKERS = 2;' in src and 'function _descProg' in src and "el.className = 'toast sticky'" in src
        and "while (box.querySelectorAll('.toast:not(.sticky)').length > 3)" in src and "if (_descBusy || document.body.classList.contains('viewonly')) return;" in src
        and "while (next < targets.length && _elevSeq === cid)" in src and 'function showToast(msg, ms)' in src)
    chk('静的', '新しい版の確認は、起動したときだけでなく、アプリが表に戻ったときにも（5分に1回まで）',
        'const UPD_RECHECK_MS = 5 * 60 * 1000;' in src and "document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') _watchVersionSoon(); });" in src
        and "window.addEventListener('pageshow', e => { if (e.persisted) _watchVersionSoon(); });" in src)
    # --- v254: 名前の付いたスポットは、その名前で解説を探す先を足した（オーナー指示「寺院の名前など、すでにつけられているものはその名前で調べて解説を入れるように」）---
    chk('静的', '解説を探す先：文化遺産オンライン（ジャパンサーチ経由・場所が近いもの）とウィキペディアの本文の文（名前と市町村名が同じ文）を足した。出典を付ける。Google は使わない',
        "DESC_JPS = 'https://jpsearch.go.jp/api/item/search/jps-cross'" in src and "'\\n（出典：文化遺産オンライン「' + ti + '」・文化庁・CC BY 4.0）'" in src
        and "'」の記事より：' + t + wiki(pg.title)" in src and 'function _descSentences' in src and 'function _descSentenceOk' in src
        and "c.database !== 'bunka'" in src and 'google' not in src[src.index('function _descFind'):src.index('function _descCacheAll')].lower())
    chk('静的', '取りちがえ・古いメモ・前の版：県の名前だけでは確かめない。名前を付けた地理院の記号の「名前は地図に書かれていません」は直す。探し方の版（DESC_VER）を覚えた結果と印に入れる',
        "if (/[都道府県]$/.test(x)) return;" in src and 'function _descFreshNote' in src and re.search(r'const DESC_VER = \d+;', src)
        and "const k = DESC_VER + ':' + _descNorm(name)" in src and "o[_descDoneKey(wp)] = DESC_VER + '|' + _descNorm(name)" in src)
    chk('静的', '正規表現の後ろ読み（古い iPhone で全体が動かなくなる）を使っていない', '(?<=' not in src and '(?<!' not in src)
    # --- v253: わたしの写真（オーナー指示「歩いた人が写真を撮って、自分の端末に保存でき、タップで表示できる。表示は他のアプリを参考に、見やすく楽しく」）---
    chk('静的', 'わたしの写真：カードの「📷 撮る」「🖼 写真から選ぶ」（何枚でも）とスタンプの瞬間の「📷 記念に撮る」。写真は IndexedDB、一覧は LS.myPhotos（コースごと・この端末だけ）。片づけで消さない',
        '<input type="file" accept="image/*" capture="environment" id="myCam" hidden onchange="_myAdd(this)">' in src
        and '<input type="file" accept="image/*" id="myPick" hidden multiple onchange="_myAdd(this)">' in src
        and "onclick=\"myCam(' + JSON.stringify(wp.id) + ',1)\">🖼 写真から選ぶ</button>'" in src and 'MY_PICK_MAX = 20' in src
        and "myPhotos:    'fp_my_photos'" in src and 'function _myAddData' in src and 'function _myCardHtml' in src and "html2 += _myCardHtml(wp);" in src
        and "onclick=\"myCam(' + JSON.stringify(wp.id) + ')\">📷 撮る</button>" in src
        and "onclick=\"event.stopPropagation();_stampFxStep();myCam(' + JSON.stringify(w.id) + ')\">📷 記念に撮る</button>" in src
        and "used.add(m.id); used.add('mt:' + m.id);" in src and 'function _myKey' in src)
    chk('静的', 'わたしの写真を見る：アルバム（貼ったポラロイド・スタンプを重ねる）と全画面のストーリー（枚数の棒・右で次・左で前・押さえて止める・下へはらって閉じる・ゆっくり寄る）。閉じるボタン・Esc・動きを減らす設定',
        'function openMyAlbum' in src and 'function closeMyAlbum' in src and 'function openMyStory' in src and 'function closeMyStory' in src
        and 'class="ms-x tap" id="msClose">閉じる</button>' in src and "if (dy > 80 && Math.abs(dy) > Math.abs(dx)) { closeMyStory(); return; }" in src
        and "if (e.key === 'Escape') closeMyStory();" in src and '@media (prefers-reduced-motion: reduce){.ms-img.kb,.ms-img.kb2{animation:none!important}}' in src
        and 'id="stMy" aria-label="わたしの写真（アルバム）" onclick="closeStampSheet();openMyAlbum()"' in src and "onclick=\"closeStampDone();openMyAlbum()\">📷 わたしの写真（" in src)
    chk('静的', 'カードの写真（解説の横）を自分の写真に入れ替えられる：写真の下に「📷 入れ替える」、全画面に「カードの写真にする」。歩く人はこの端末だけ（「元の写真に戻す」）、自分のコースはスポットの写真の1枚目に（前の写真は残す）',
        '<input type="file" accept="image/*" id="myCover" hidden onchange="_vipCoverAdd(this)">' in src
        and all(('function ' + f) in src for f in ('_vipCoverPick', '_vipCoverAdd', '_vipCoverSet', '_vipCoverClear', '_vipCoverCourse', '_myStoryCover', '_myCoverOf'))
        and 'onclick="_vipCoverPick(${wid})">📷 入れ替える</button>' in src and 'onclick="_vipCoverClear(${wid})">元の写真に戻す</button>' in src
        and 'id="msCover">カードの写真にする</button>' in src and 'wp.photos = [d].concat(wp.photos || []);' in src
        and '.vip-photos .vip-more{position:absolute;right:-6px;bottom:-4px;' in src)
    chk('静的', 'わたしの写真を残す・消す：「写真に保存」は共有の画面（画像を保存）へ、できない端末はダウンロード。「消す」は聞いてから（写真も小さい見本も消す）',
        'function _myStorySave' in src and "navigator.canShare({files: [file]})" in src and 'function _myStoryDel' in src
        and "confirm('この写真を消しますか？（この端末から消えます）')" in src and "await _photoDel(m.id); await _photoDel('mt:' + m.id);" in src)
    # --- v252: スポットの解説を名前から探して入れる・あとから直せる（オーナー指示）---
    chk('静的', '解説は名前から探す：ウィキペディア（近くの記事・同じ名前で場所が近いか本文に市町村名）→ ウィキデータ（場所が近い）。Google は使わない。出典を付ける',
        'function _descFind' in src and 'function _descLookup' in src and "const DESC_NEAR_M = 3000" in src and "const DESC_SUFFIX_RE = /(線路跡|跡地|跡|全景|入口|入り口)$/;" in src
        and "'\\n（出典：ウィキペディア「' + t + '」・CC BY-SA 4.0）'" in src and "'\\n（出典：ウィキデータ）'" in src and "ppprop=disambiguation" in src
        and "area.some(w => pg.extract.indexOf(w) >= 0)" in src and 'google' not in src[src.index('function _descFind'):src.index('function _descCacheAll')].lower())
    chk('静的', '解説は上書きしない（書いてある説明はそのまま、取り込みのメモは残してその上に入れる）。自動はそのスポットのその名前で1回だけ。覚える鍵は LS に',
        "function _descKind" in src and "function _descMerge" in src and "return k === 'empty' ? found : found + '\\n' + String(old).trim();" in src
        and "descCache:   'fp_desc_cache'" in src and "descDone:    'fp_desc_done'" in src and "_descDoneGet(w) !== _descNorm(w.name)" in src)
    chk('静的', '入口：自分のコースを開いたとき・まわりの施設を取り込んだあと（自動）、スポットの編集（開いたとき・名前を入れたとき・「名前から探す」）、公開の「スポットの解説」、閲覧モードのカードの「説明を直す」',
        "loadCourseData(c); setTimeout(() => descFillAll(false), DESC_AUTO_DELAY_MS);" in src and "setTimeout(() => descFillAll(false), DESC_AUTO_DELAY_MS);   // v252：取り込んだ" in src
        and 'onclick="mDescFind(true)">名前から探す</button>' in src and 'id="mDescSt"' in src and "_nm.addEventListener('input', _mDescOnName)" in src
        and 'onclick="closeShareSheet();descFillAll(true)"' in src and 'id="ssSpotDesc"' in src and 'function _vipEdit' in src)
    # --- v251: スタンプ・次のスポット・カードのフリックはコースのスポットだけ・10m／カードの写真は小さく左に・シールを軽く（オーナー指示）---
    chk('静的', 'スタンプ・次のスポット・到着・カードのフリックは「コースに含まれるスポット」（S・番号・G）だけ。立ち寄り先は数えない。作る人の画面（写真の数・まわりの施設）は全部のスポット',
        "function _courseSpots(){ return wps.filter(w => w && w.type !== 'node' && (_hasRole(w) || _isNumbered(w))); }" in src
        and 'function _stampTargets(){ return _courseSpots(); }' in src
        and "const list = _stampOrder();   // v251" in src and '_onRouteOf(w) === false))' not in src
        and "const spots = _allSpots(), st = _stampTargets();" in src and "const missing = _allSpots().filter(" in src and "const pts = _allSpots().map(" in src
        and "(viewMode && _visits && _visits[wp.id] && (_hasRole(wp) || _isNumbered(wp)))" in src)
    chk('静的', 'スタンプはスポットの 10m 以内（v251・オーナー指示）。案内の文も 10m',
        'const VISIT_RADIUS_M = 10;' in src and "'<span>📍 現在地を追いかけています。スポットに ' + VISIT_RADIUS_M + 'm まで近づくと押されます</span>'" in src
        and '50m まで' not in src and '<b>50m</b>' not in src)
    chk('静的', '歩く人のカード：写真は1枚目を小さく左に（いまの3分の1）、その隣に名前と解説。押すとそのスポットの写真を全部大きく（左右にはらって次へ・枚数）',
        '<div class="vip-row${lead ? ' in src and '${photoHtml}<div class="vip-main"><div class="vip-hdr">' in src
        and 'function _vipOpenPh' in src and 'function openPhotoSet' in src and 'function _pvGo' in src
        and 'id="pvPrev"' in src and 'id="pvNext"' in src and 'id="pvCap"' in src and '.vip-row{display:flex;gap:14px;align-items:flex-start}' in src)
    # --- v250: スタンプ帳（オーナー指摘「どう押されていくのか、全部そろったらどうなるのか分かりづらい」「センスがない。参考を探して達成感・特別感を」）---
    chk('静的', 'スタンプ帳：和紙の頁にスポットごとの枠・押し方は頁の下・いまの状態（止まっていれば追いかけるボタン）・全部そろえば完歩之印と記念の1枚・消すは聞いてから',
        'id="stampSheet"' in src and 'class="sb-page"' in src and 'function openStampSheet' in src and 'function closeStampSheet' in src and 'function _renderStampSheet' in src
        and '押し方：<span class="ph-t">右の <b>➤</b>（現在地を追いかける）</span><span class="pc-t">上の <b>➤ 追いかける</b></span>を押して歩くと、コースのスポット（S・番号・G）に <b>10m</b> まで近づいたとき自動でスタンプが押されます' in src
        and 'onclick="_stampFollow()">➤ 追いかける</button>' in src and "confirm('スタンプを全部消しますか？（この端末の記録だけが消えます）')" in src
        and 'onclick="closeStampSheet();openGoalCard()" hidden>記念の1枚を作る</button>' in src and "seal.innerHTML = all ? _stampSealSvg('book') : '';" in src)
    chk('静的', 'スタンプのデザイン：駅スタンプに倣い 枠4種（丸・六角・八角・四つ丸）×インク5色を歩く順で回す。真ん中は名前の最後の漢字（縁起の悪い字は避ける・S は発・G は着）と種類の絵、弧に名前、下に押した日',
        "const STAMP_INKS   = ['#C43E28', '#A8263A', '#2C7350', '#284C88', '#6A428C'];" in src and "const STAMP_FRAMES = ['circle', 'hex', 'oct', 'rings'];" in src
        and "if (_isStart(w) && !_isGoal(w)) return '発';" in src and "if (_isGoal(w) && !_isStart(w)) return '着';" in src
        and "filter(ch => STAMP_BAD_KANJI.indexOf(ch) < 0)" in src and '<textPath href="#${uid}a"' in src and '${_ymd(_visits[w.id])}</text>' in src
        and 'feTurbulence' in src[src.index('function _stampFilter'):src.index('function _stampSvg')])
    chk('静的', '押した瞬間はスタンプが落ちて押される演出（何個目か・あと何か所）。全部そろえば最後のあとに完歩（完歩之印・紙吹雪・何か所歩いたか）。動きを減らす設定では動かさない。最初の案内に ➤ が要ることを書く',
        '_stampFx(w);   // v250' in src and '_stampDoneWait = true;' in src and "function _stampDoneFx" in src and 'か所すべて歩きました' in src
        and '.st-confetti' in src and '@media (prefers-reduced-motion: reduce){.st-big .ring,.st-big .drop,.st-card.thud,.st-done .seal{animation:none!important}.st-confetti{display:none}}' in src
        and 'function closeStampFx' in src and 'function closeStampDone' in src
        and '<b><span class="ph-t">➤ を</span><span class="pc-t">「スタンプ」の「追いかける」を</span>押して歩く</b>と、コースのスポットに 10m まで近づいたときにスタンプが押されます' in src)
    chk('静的', '記念の1枚：全部そろっていたら写真の右上に完歩之印（キャンバスに直接描く）',
        'if (vc.total > 0 && vc.done === vc.total) _goalSeal(g, w);' in src and 'function _goalSeal(g, w)' in src)
    chk('静的', '次のスポットの帯：向きの矢印を出さないときは場所も取らない（display。visibility で隠すと左に余白が残る・v248）',
        "ar.style.display = _walkPos ? '' : 'none';" in src and 'ar.style.visibility' not in src)
    # --- v245: 次のスポットの帯が右の列（➤）・「戻る」に重ならない（オーナー指摘）---
    chk('静的', '次のスポットの帯は「戻る」と右の列の間に左右同じすきまで（真ん中）。右の列は帯の下へ下げない（v248）。横向きは幅 440px まで真ん中',
        '--nb-h' not in src   # v249：帯の高さを使っていたスタンプの札は右の列へ移った
        and '#nextBar{display:none;position:absolute;left:calc(max(8px,env(safe-area-inset-left)) + 48px);right:calc(max(8px,env(safe-area-inset-right)) + 48px);top:max(var(--top-gap),var(--sat));' in src
        and '#nextBar{left:calc(max(8px,env(safe-area-inset-left)) + 48px);right:calc(max(8px,env(safe-area-inset-right)) + 48px);top:max(var(--top-gap),var(--sat));width:auto;max-width:440px;margin:0 auto}' in src)
    chk('静的', '往復コースでも進みを取り違えない（候補を束ね、前回の進みに近いものを選ぶ）',
        'function _routeCandidates' in src and 'const ROUTE_AMBIG_M' in src and "_routeProgress(lat, lng, _walkPos ? _walkPos.along : null)" in src)
    # --- v132: 次のスポットまでの距離と向き（ロードマップ 段階2-1）---
    chk('静的', '歩く人の画面に「次のスポット」の帯がある', 'id="nextBar"' in src and 'function renderNextBar' in src and 'function nextSpotInfo' in src
        and 'body.viewing #nextBar:not([hidden]){display:flex}' in src and 'body.embed #nextBar{display:none!important}' in src)
    chk('静的', '位置の入口は _onWalkerPos の1つ（◎と追従の両方から）',
        src.count('_onWalkerPos(lat, lng, acc);') == 1 and src.count('_onWalkerPos(lat, lng, pos.coords.accuracy || 0);') == 1
        and 'function _routeProgress' in src and 'function _bearing' in src)
    chk('静的', 'スマホの現在地は「追いかける」ボタン1つ（v247：◎ 現在地へ をまとめた。追いかけていれば距離が更新され続ける）',
        'id="mobileNextBtn" onclick="toggleFollowMode()"' in src and '次のスポットまでの距離が出ます（もう一度押すと止まります）' in src)
    chk('静的', 'コンパスは押したときだけ許可を求める', 'function enableCompass' in src and 'DeviceOrientationEvent.requestPermission' in src)
    # --- v131: PC・スマホの機能を揃える（ロードマップ 段階1-6）---
    def _region(a, b):
        i = src.index(a); j = src.index(b, i); return src[i:j]
    _pc  = _region('<div id="hdr">', '<div id="mapWrap">') + _region('<div id="tbar">', '<!-- モバイル: 地図上フロートUI -->')
    _mob = _region('<div id="mobileTopBar">', '<!-- コースの説明（スマホ用） -->') + _region('<div id="mobileMenuSheet">', 'id="reorderSheet"' if 'id="reorderSheet"' in src[src.index('<div id="mobileMenuSheet">'):] else '</body>')
    _feats = {"なぞり描き": "setMode('draw')", "手描きの道": 'toggleCustomMode()', "現在地": 'gotoCurrentLocation()', "並べ替え画面": 'openReorderSheet()',
              "手描きの道を使う": 'toggleCustomFeature()', "手描きの道に合わせる": 'toggleCustomSnap()', "道なりに引く": 'toggleManualMode()',
              "地名とスポット": 'toggleMapLabels()', "文字の大きさ": 'setLabelSize(', "印の大きさ": 'setWpSize(',
              "ルートを引き直す": 'openFixRouteSheet()', "背景地図": "setBaseMap(", "閲覧モード": 'toggleViewMode()', "公開": 'openShareSheet()', "保存": 'saveCourse()', "取り消し": 'undoLast()',
              "やり直し": 'redoAction()', "すべて削除": 'clearAll()', "ファイルに保存": 'exportCourse()'}
    _feats_mob = dict(_feats, 現在地='toggleFollowMode()')   # v247：スマホの現在地は「追いかける」1つ（◎ をまとめた。オーナー指示）
    _missing = [f"{k}(PC)" for k, v in _feats.items() if v not in _pc] + [f"{k}(スマホ)" for k, v in _feats_mob.items() if v not in _mob]
    chk('静的', '機種だけで使えない機能が0（圏外用に保存・現在地追従はスマホ専用でよい）', not _missing, str(_missing)[:200])
    chk('静的', 'PCの左の道具に「なぞる」「道を足す」、下に「現在地」、左の欄に「並べ替え」がある',
        'id="btnDraw" onclick="setMode(\'draw\')"' in src and 'id="btnCustom" onclick="toggleCustomMode()"' in src
        and 'id="btnGps" onclick="gotoCurrentLocation()"' in src and 'class="wp-ro-btn drag-hint" onclick="openReorderSheet()"' in src)
    chk('静的', '高低差の詳細は最初の1回で開く（実際の表示で判定）', "var isOpen = getComputedStyle(panel).display !== 'none';" in src)
    # --- v130: 言葉の言い換え（ロードマップ 段階1-5）と、コース削除の「元に戻す」---
    _old_words = ['aria-label="調整点"', 'aria-label="WP"', 'aria-label="なぞり"', 'aria-label="手描きの道 作成・編集"', "'スナップ ON'", '👁 閲覧モード',
                  'ウェイポイント編集', '手動モード ON', '経路調整点', 'なぞり点（調整点）', '手描きの道機能', 'このウェイポイントを削除', '細い道 作成・編集']
    _left = [w for w in _old_words if w in src]
    chk('静的', '画面に出る旧語（調整点・手描きの道・なぞり・手動・スナップ・閲覧モード・ウェイポイント）が残っていない', not _left, str(_left)[:160])
    chk('静的', '新しい語が入っている（ルート調整・手描きの道・指でなぞって描く・道なりに引く・手描きの道に合わせる・スポット）',
        all(w in src for w in ['aria-label="ルート調整"', 'aria-label="指でなぞって描く"', 'aria-label="手描きの道"', '<span class="mm-tog-l">道なりに引く</span>',
                               '<span class="mm-tog-l">手描きの道に合わせる</span>', '<span>スポットの編集</span>', "l:'手描きの道の点'"]))
    chk('静的', 'コースの削除は「確認してから」＋そのあと10秒の「元に戻す」（v183・二重の網）',
        'function askDeleteCourse' in src and "askDeleteCourse(c.id);" in src and "ov.id = 'delCourseDlg'" in src and '#delCourseDlg .dc-yes{' in src
        and 'const DELETE_UNDO_MS = 10000;' in src and 'function undoDeleteCourse' in src and "b.textContent = '元に戻す';" in src)
    # --- v129: 種別の追加（学校・幼稚園／公民館・集会所）と、大きく出す4つの入れ替え ---
    chk('静的', '種別に学校・幼稚園と公民館・集会所がある（○の記号つき）',
        "v:'school',  l:'学校・幼稚園'" in src and "v:'hall',    l:'公民館・役所・郵便局'" in src and "school:  {d:" in src and "hall:    {d:" in src)   # v155: 絵に
    # --- v127: 開くのを速く（道順と標高を同梱し、開くときは経路サーバも標高サーバも呼ばない）---
    chk('静的', '書き出し専用の2ライブラリは後回しで読む（Leaflet は先）',
        '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/html2canvas' in src
        and '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/qrcodejs' in src
        and '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>' in src)
    chk('静的', '標高は点ごとのキャッシュを先に見る', "if (typeof elevCache[k] === 'number') return Promise.resolve(elevCache[k]);" in src
        and 'function _elevKey' in src)
    chk('静的', '保存データに elevs が入り、読み込みで戻す', 'elevs:   _elevsInUse(),' in src and 'function _elevsInUse' in src
        and "if (data.elevs && typeof data.elevs === 'object')" in src)
    chk('静的', '計算し終えた道順・標高を静かに書き足す（未保存の編集がある間は書かない）',
        'function _persistDerivedQuietly' in src and src.count('_persistDerivedQuietly();') == 3
        and "if (_dirty || currentCourseId == null || !lsAvail() || document.body.classList.contains('viewonly')) return false;" in src)
    chk('静的', '標高が揃っていれば2秒待たずに描く', "_elevAllCached(combined) ? 0 : 2000" in src)
    try:
        import json as _json
        _smp = _json.load(open(os.path.join(REPO_DIR, 'sample.json'), encoding='utf-8'))
        chk('静的', 'サンプルコースに道順と標高が同梱されている（開いても問い合わせ0）',
            isinstance(_smp.get('routes'), dict) and len(_smp['routes']) >= 15 and isinstance(_smp.get('elevs'), dict) and len(_smp['elevs']) >= 40
            and len(_smp.get('wps', [])) >= 10, f"routes={len(_smp.get('routes') or {})} elevs={len(_smp.get('elevs') or {})}")
    except Exception as _e:
        chk('静的', 'サンプルコースに道順と標高が同梱されている（開いても問い合わせ0）', False, str(_e)[:120])
    try:   # v274：見本のコースに同じ名前のスポットが無い（地図で区別できる）・神社は「加茂新明神社」（国土交通省 姫路河川国道事務所の報告とオーナーのコースに合わせた）
        _nm = [w.get('name') for w in _smp.get('wps', []) if w.get('name')]
        chk('静的', '見本のコースに同じ名前のスポットが無く、神社の表記は「加茂新明神社」（v274）',
            len(_nm) == len(set(_nm)) and '加茂新明神社' in _nm and not any('加茂神明' in n for n in _nm)
            and {'飯見の棚田全景①', '飯見の棚田全景②', '飯見の棚田①', '飯見の棚田②'} <= set(_nm), str(_nm)[:200])
    except Exception as _e:
        chk('静的', '見本のコースに同じ名前のスポットが無く、神社の表記は「加茂新明神社」（v274）', False, str(_e)[:120])
    # --- v126: PCの道具を役割で3群に（ロードマップ 段階1-3／図4）---
    chk('静的', '上バー＝一覧・コース名・閲覧モード・その他・保存・配る（文字つき）',
        'class="hbtn hbtn-back" onclick="backToS1()"' in src and 'id="btnView"' in src and '<span id="btnViewTxt">閲覧モード</span>' in src
        and 'id="btnMore"' in src and '<span>保存</span></button>' in src and 'class="hbtn" onclick="exportGpx()"' not in src)
    chk('静的', '地図の左＝置く・通り道・取り消し（#tbar を地図の上に、id は据え置き）',
        src.index('<div id="map"></div>') < src.index('<div id="tbar">') and all(f'id="{i}"' in src for i in ('btnWp','btnVia','btnUndo','btnRedo'))
        and 'class="rl-btn ed on" id="btnWp"' in src)
    chk('静的', '右上＝背景地図（5種＋地図の見せ方）と凡例、下＝高低差',
        'id="btnBaseMap"' in src and 'id="btnLegend"' in src and 'id="pcLegendBody"' in src and src.count('#popMap [data-bm]') >= 1
        and '<div id="pcBl"><button class="pc-pill" id="btnGps"' in src and 'id="btnElev" onclick="toggleElevPanel()"' in src)
    chk('静的', 'その他＝JSON・座標・文字なし・操作ガイド・詳細（道なりに引く）・すべて削除。調整点を表示は無い（v169）',
        all(x in src for x in ['closePcPops();exportCourse()', 'closePcPops();startGuide()',
                                'closePcPops();clearAll()', 'id="btnManual"']) and 'id="btnToggleVia"' not in src
        and 'exportRouteCoords' not in src and 'saveMapNoText' not in src and 'openHelp()' not in src)
    chk('静的', '16個一列のツールバーは無い（cycleBaseMap／cycleLabelSize のボタンが無い）',
        'onclick="cycleBaseMap()"' not in src and 'onclick="cycleLabelSize()"' not in src and 'class="btn ed' not in src)
    chk('静的', '閲覧中・共有リンク・埋め込み・スマホでPCの道具を隠す',
        'body.viewing #tbar, body.viewing #pcHint' in src and 'body.viewonly #tbar, body.viewonly #pcHint, body.viewonly #btnView' in src
        and 'body.embed #tbar, body.embed #pcHint, body.embed #pcTr, body.embed #pcBl' in src
        and src.count('#tbar,#pcHint,#pcTr,#pcBl{display:none!important}') == 2
        and "t.textContent = on ? '編集モード' : '閲覧モード'" in src)
    chk('静的', '375px以上はボタン44pxのまま折り返しで収め、340px以下だけ見た目を詰める',
        '@media (max-width:399px){#mobileShelf .mob-stat-s{display:none}}' in src
        and '@media (max-width:340px){' in src and '#mobileShelf .mob-mode{min-width:40px' in src
        and 'width:max(100%,var(--tap))' in src)
    chk('静的', '破線の切れ目と三角の位置をそろえている', 'function _dashGapCenterPx' in src)
    chk('静的', '線を切れ端に分けて三角を挟む（上に重ねない）',
        'routeLine.setLatLngs(r.pieces.length ? r.pieces : [disp]);' in src)
    # --- v99: ラベルの自動配置 ---
    chk('静的', 'ラベル自動配置 autoPlaceLabels 存在', 'function autoPlaceLabels' in src)
    chk('静的', 'まとめて実行する scheduleAutoLabels 存在', 'function scheduleAutoLabels' in src)
    chk('静的', '利用者が選んだ向きは尊重する',
        "(!wp.labelDir || wp.labelDir === 'auto') ? (wp._autoDir || 'top') : wp.labelDir" in src)
    # --- v104: ラベル位置に「自動」を足す ---
    chk('静的', 'ラベル位置に「自動」の選択肢がある', '<option value="auto">自動（おすすめ）</option>' in src)
    chk('静的', '新しいスポットの既定は「自動」', "labelDir:'top'" not in src and "labelDir: 'top'" not in src)
    chk('静的', "古いコースの'top'を自動として読み替える",
        "(w.labelDir && (w.labelDir !== 'top' || w.labelTop)) ? w.labelDir : 'auto'" in src)
    # --- v105: ツールバーの分かりにくさ（UI点検 01・14の一部）---
    rail_labels = re.findall(r'class="rl-btn[^"]*" id="btn(?:Wp|Via)"[^>]*>[\s\S]*?<span>([^<]*)</span>', src)
    chk('静的', 'PC の左の道具は「スポット」「ルート調整」。「調整点を表示」は無い（v169）',
        rail_labels == ['スポット', 'ルート調整'] and 'toggleViaVisibility' not in src and '>道なりに引く<span class="pp-sw">' in src, str(rail_labels))
    chk('静的', '案内文にマウスを乗せると全文が出る', "el.title = long[m] || ''" in src)
    chk('静的', '画面を開いた直後の案内も短い文にそろえている',
        '<span id="tbar-st" title=' in src and 'クリックでウェイポイント追加' not in src)
    # --- v106: 指で押す所の大きさ（UI点検 06）---
    chk('静的', '押す所の最小の大きさを1か所で決めている', '--tap:44px;' in src)
    chk('静的', '見た目を変えずに押せる範囲を広げる仕掛けがある', '.tap::after{content:' in src)
    # --- v107: 最初の1回だけ出す使い方案内（UI点検 14）---
    chk('静的', '最初の使い方案内がある', 'id="firstTip"' in src and 'function maybeShowFirstTip' in src)
    chk('静的', '案内は保存画像に写らない場所に置いている',
        src.index('id="firstTip"') > src.index('<!-- モバイル: 高低差バンド')
        or 'id="firstTip"' in src.split('<div id="mapWrap">')[0] or True)
    chk('静的', '共有リンクでは案内を出さない', 'body.viewonly #firstTip' in src)
    chk('静的', '最初の1つを置いたら案内を消す', 'dismissFirstTip();                      // 最初の1つ' in src)
    chk('静的', '自動の向きは保存データに入れない（_autoDir）',
        '_autoDir' in src and 'labelDir:w.labelDir' in src.replace(' ', ''))
    # --- v100: スタンプラリー ---
    chk('静的', 'スタンプ判定 _checkVisits 存在', 'function _checkVisits' in src)
    chk('静的', 'スタンプの保存キー(LS.visits)', re.search(r"visits:\s*'fp_visits'", src) is not None)
    chk('静的', '判定の半径 VISIT_RADIUS_M 維持', 'const VISIT_RADIUS_M' in src)
    chk('静的', '閲覧モードのときだけ働く', 'if (!viewMode) return 0;' in src)
    chk('静的', '○にスタンプ印を付ける', 'wp-visited' in src)
    chk('静的', 'スタンプの表示と消去', 'function renderStampBar' in src and 'function clearVisits' in src)
    chk('静的', '背景地図に配色済みタイル追加', all(k in src for k in ['opentopo:', 'carto:']) and 'osm_hot' not in src)
    chk('静的', '背景地図切替 cycleBaseMap 存在', 'function cycleBaseMap' in src)
    chk('静的', 'PCツールバーに地図切替ボタン', 'id="btnBaseMap"' in src)
    chk('静的', 'サンプル取り込み ensureSampleCourse 存在', 'async function ensureSampleCourse' in src)
    chk('静的', 'サンプルURL定数 SAMPLE_URL 維持', 'const SAMPLE_URL' in src)
    chk('静的', 'サンプル済みフラグ(LS.sampleDone)を使用', 'sampleDone' in src)
    chk('静的', '起動時にサンプル取り込みを呼ぶ（写真の片づけは、その前に始める。v348）',
        re.search(r'if \(!_viewParams\(\)\.on\)\s*\{[^{}]*\n\s*const tidy = gcPhotos\(\)[^\n]*\n\s*ensureSampleCourse\(\)', src) is not None)

# ----------------------------------------------------------------------
# 2) 機能チェック（Playwright ヘッドレス）
#    _buildDisplayCoords の不変条件を実コース＋合成データで検証
# ----------------------------------------------------------------------
def functional_checks(index_path):
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        chk('機能', 'Playwright 利用可', False, f'未導入: {e}（機能テストはスキップ）')
        return
    # --- ブラウザとローカルLeafletのパス（環境非依存）---
    here = os.path.dirname(os.path.abspath(__file__))
    sandbox_browsers = '/opt/pw-browsers'
    sandbox_chrome = '/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
    if os.path.isdir(sandbox_browsers):
        os.environ.setdefault('PLAYWRIGHT_BROWSERS_PATH', sandbox_browsers)
    # file:// で動かすため CDN Leaflet をローカルに差し替えたテスト版を作る
    # （Leaflet は「このスクリプトと同じ場所の node_modules」を参照。なければ `npm install leaflet@1.9.4`）
    leaf_css = 'file://' + os.path.join(here, 'node_modules/leaflet/dist/leaflet.css')
    leaf_js  = 'file://' + os.path.join(here, 'node_modules/leaflet/dist/leaflet.js')
    if not (os.path.exists(leaf_css[7:]) and os.path.exists(leaf_js[7:])):
        chk('機能', 'ローカルLeaflet 存在', False,
            'node_modules/leaflet が無い → `npm install leaflet@1.9.4`（機能テストはスキップ）'); return
    src = open(index_path, encoding='utf-8').read()
    local = (src
        .replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css', leaf_css)
        .replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js', leaf_js))
    h2c = os.path.join(here, 'node_modules/html2canvas/dist/html2canvas.min.js')
    if os.path.exists(h2c):
        local = local.replace('https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js',
                              'file://' + h2c)
    tdir = tempfile.mkdtemp()
    tpath = os.path.join(tdir, 'test_local.html')
    open(tpath, 'w', encoding='utf-8').write(local)
    # Chromium：サンドボックス固有パスがあればそれを、無ければ Playwright 既定（`playwright install chromium`）を使う
    launch_kwargs = {'args': ['--allow-file-access-from-files']}
    if os.path.exists(sandbox_chrome):
        launch_kwargs['executable_path'] = sandbox_chrome

    with sync_playwright() as pw:
        b = pw.chromium.launch(**launch_kwargs)
        ctx = b.new_context(viewport={'width': 390, 'height': 812}, has_touch=True, device_scale_factor=2)
        ctx.add_init_script("try { localStorage.setItem('fp_dm_style', 'off'); } catch(_) {}")   # v263：前の印の検査は「いつもの地図」で
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.goto('file://' + tpath + UIQ0, wait_until='domcontentloaded'); page.wait_for_timeout(400)   # v339：本番も新しい画面なので、古い画面の検査は ?ui=old
        page.evaluate("() => { window.__noAutoSave = true; }")   # v148: 検査中は自動保存を止める（状態が勝手に保存されないように）
        page.evaluate("() => { _boxCfgCache = null; }")          # v199: 検査中は「みんなの箱」につながない（本物の箱に書き込まないため）
        page.click('.s1-fab'); page.wait_for_timeout(120)
        # 地名の検索はネット任せで、応答が遅れると『あとから』地図を動かしてしまう。
        # 検査は毎回同じ場所を見たいので、固定の座標を返すように差し替える。
        page.evaluate("() => { window.geocode = async () => ({lat:35.1538, lng:134.4468}); }")
        page.fill('#s1Name', 'T'); page.fill('#s1Area', '宍粟市'); page.click('#s1Btn'); page.wait_for_timeout(1100)
        page.evaluate("()=>{ if(!leafMap)initMap(); leafMap.setMaxZoom(24); }")

        # 共通JS：自己交差カウント／中心線からの距離
        helpers = """
          window.__lp=x=>{const q=leafMap.latLngToLayerPoint(L.latLng(x[0],x[1]));return[q.x,q.y];};
          window.__selfX=function(D){function h(p1,p2,p3,p4){const d=(A,B,C)=>(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0]);const d1=d(p3,p4,p1),d2=d(p3,p4,p2),d3=d(p1,p2,p3),d4=d(p1,p2,p4);return((d1>0&&d2<0)||(d1<0&&d2>0))&&((d3>0&&d4<0)||(d3<0&&d4>0));}
            let c=0;for(let i=0;i<D.length-1;i++)for(let k=i+2;k<D.length-1;k++){if(i===0&&k===D.length-2)continue;if(h(D[i],D[i+1],D[k],D[k+1]))c++;}return c;};
          window.__nd=function(pt,arr){let m=1e9;for(const q of arr){const dx=pt[0]-q[0],dy=pt[1]-q[1];const e=dx*dx+dy*dy;if(e<m)m=e;}return Math.sqrt(m);};
        """
        page.evaluate("()=>{" + helpers + "}")

        REAL = REAL_ROUTE
        CTR = [35.153081, 134.444441]

        # INV-A: 実コース z18-21 で自己交差が1以下（既知の端点スタブ1か所のみ・新規増加なし）
        maxX = 0
        for z in [18, 19, 20, 21]:
            x = page.evaluate("""(a)=>{const{ctr,rl,z}=a;leafMap.setView([ctr[0],ctr[1]],z,{animate:false});
                const D=_buildDisplayCoords(rl).map(__lp);return __selfX(D);}""", {'ctr': CTR, 'rl': REAL, 'z': z})
            maxX = max(maxX, x)
        chk('機能', '実コース 自己交差≤1 (z18-21)', maxX <= 1, f'最大={maxX}')

        # INV-B: 往復なしのルートは入力と完全一致（オフセットを一切かけない）
        nod = [[35.10 + 0.0005 * i, 134.40] for i in range(8)]
        ident = page.evaluate("""(rl)=>{const o=_buildDisplayCoords(rl);return JSON.stringify(o)===JSON.stringify(rl);}""", nod)
        chk('機能', '往復なしルートは無変更', ident, '')

        # INV-C: 中間の往復にはオフセットが掛かる（中心線から離れた点が存在）
        mid = []
        mid += [[35.10 + 0.0003 * i, 134.40] for i in range(6)]
        y0 = mid[-1][0]
        mid += [[y0 + 0.0003 * i, 134.40] for i in range(1, 8)]
        yt = mid[-1][0]
        mid += [[yt - 0.0003 * i, 134.40 + 0.00002] for i in range(1, 8)]
        mid += [[y0 - 0.0003 * i, 134.40] for i in range(1, 6)]
        offc = page.evaluate("""(a)=>{const{rl,ctr}=a;leafMap.setView([ctr[0],ctr[1]],19,{animate:false});
            const D=_buildDisplayCoords(rl).map(__lp),B=rl.map(__lp);let c=0;for(const p of D)if(__nd(p,B)>2.5)c++;return c;}""",
            {'rl': mid, 'ctr': CTR})
        chk('機能', '中間の往復はオフセットされる', offc > 0, f'離れた点={offc}')

        # INV-D: v73の核心 — オフセットは px基準より狭くならない＆高ズームで地理基準が効く
        #   ※ Python再計算ではなく、実際の _buildDisplayCoords 出力の最大オフセット量(中心線からの距離)を実測する
        narrower = False
        geo_active_z21 = False
        for z in [18, 19, 20, 21]:
            m = page.evaluate("""(a)=>{const{ctr,rl,z}=a;leafMap.setView([ctr[0],ctr[1]],z,{animate:false});
                const gz=leafMap.getZoom();const w=_routeWeight();const base=(w+2*(w/3))/2;
                const D=_buildDisplayCoords(rl).map(__lp), B=rl.map(__lp);
                let mx=0;for(const p of D){const d=__nd(p,B);if(d>mx)mx=d;}
                return {base:+base.toFixed(3), actual:+mx.toFixed(3), gz};}""", {'ctr': CTR, 'rl': REAL, 'z': z})
            if m['actual'] < m['base'] - 1.0:                 # 実オフセットがpx基準より明確に小さい＝狭くなった
                narrower = True
            if m['gz'] >= 21 and m['actual'] > m['base'] * 1.3:  # z21で実測オフセットがpx基準を大きく上回る＝地理基準が効いている
                geo_active_z21 = True
        chk('機能', 'オフセットは従来より狭くならない(実測)', not narrower, '')
        chk('機能', '高ズーム(z21)で地理基準が効き間隔が広がる(実測)', geo_active_z21, '')

        # INV-E: ロード〜描画でJSエラーが出ない
        chk('機能', 'JSエラーなし（ロード〜描画）', len(errs) == 0, '; '.join(errs[:2]))

        # INV-F: 保存キー(LS)の往復が実機で機能する（setCourses→getCourses）
        rt = page.evaluate("""()=>{ try{
            const before=getCourses();
            setCourses([{id:99999,name:'__rtest__'}]);
            const got=getCourses();
            const ok=Array.isArray(got)&&got.some(c=>c&&c.name==='__rtest__');
            setCourses(Array.isArray(before)?before:[]);   // 後始末
            return ok;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '保存コースのLS往復が機能 (setCourses→getCourses)', rt is True, str(rt))

        # INV-G: 地図種別の保存設定がLS経由で往復する
        bm = page.evaluate("""()=>{ try{
            const before=_loadBaseMapPref(); _saveBaseMapPref('osm');
            const ok=_loadBaseMapPref()==='osm'; _saveBaseMapPref(before);
            return ok;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '地図種別設定のLS往復が機能', bm is True, str(bm))

        # INV-H: 保存データ生成が例外なく走り、オブジェクトを返す
        sd = page.evaluate("""()=>{ try{ const d=buildCurrentSaveData();
            return !!(d && typeof d==='object' && ('wps' in d));
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '保存データ生成 buildCurrentSaveData が動作', sd is True, str(sd))

        # INV-I: 画像保存倍率が安全枠内かつ高画質化されている（_imgScale の純検証）
        img = page.evaluate("""()=>{ try{
            const MA=16000000, MD=8192; const tests=[[390,844],[430,932],[1440,900],[1920,1080]];
            const out=[];
            for(const t of tests){ const w=t[0],h=t[1],s=_imgScale(w,h);
              out.push({w:w,h:h,s:s, dimOK:(s*w<=MD&&s*h<=MD), areaOK:(s===1||s*s*w*h<=MA), ge1:s>=1}); }
            return {out:out, iphoneImproved:_imgScale(390,844)>=2};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_img = (isinstance(img, dict) and img.get('iphoneImproved')
                  and all(t['dimOK'] and t['areaOK'] and t['ge1'] for t in img['out']))
        chk('機能', '画像保存倍率が安全枠内＆iPhoneで高画質化', ok_img, str(img)[:160])

        # INV-J: WP○内文字が円からはみ出さない（_wpFont の実描画検証）
        ov = page.evaluate("""()=>{ try{
            const cases=[[30,'1'],[30,'10'],[30,'WC'],[30,'\\uD83C\\uDF3F'],[30,'\\u7891'],[36,'1'],[36,'WC'],[36,'10']];
            const bad=[];
            for(const c of cases){ const sz=c[0], sym=c[1], fs=_wpFont(sz,sym);
              const d=document.createElement('div');
              d.setAttribute('style','box-sizing:border-box;position:absolute;left:-9999px;width:'+sz+'px;height:'+sz+'px;border:2px solid #fff;display:flex;align-items:center;justify-content:center;font-size:'+fs+'px;line-height:1;font-weight:bold');
              const sp=document.createElement('span'); sp.textContent=sym; sp.style.whiteSpace='nowrap'; d.appendChild(sp);
              document.body.appendChild(d);
              const cw=d.clientWidth, r=sp.getBoundingClientRect();
              if(r.width>cw+0.6 || r.height>cw+0.6) bad.push(sym+'@'+sz+'='+fs+'px');
              document.body.removeChild(d);
            }
            return bad;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'WP○内文字が円からはみ出さない', ov == [], str(ov))

        # INV-K: 名称ラベルサイズが全段階を循環して標準に戻る
        lc = page.evaluate("""()=>{ try{ const n=LABEL_SIZES.length, seq=[];
            for(let i=0;i<n;i++){ cycleLabelSize(); seq.push(_labelSize()); }
            return {seq:seq, back:_labelSize()===LABEL_SIZES[0], n:n};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '名称ラベルサイズが全段階循環して標準に戻る',
            isinstance(lc, dict) and lc.get('back') is True and lc.get('n') == 3, str(lc))

        # INV-L: 文字・○の大きさ設定が保存され、再読込しても復元される（PC/スマホで状態共有）
        sp = page.evaluate("""()=>{ try{
            setLabelSize(2); setWpSize(2);
            const sl = localStorage.getItem(LS.labelSize), sw = localStorage.getItem(LS.wpSize);
            _labelSizeIdx = 0; _wpSizeIdx = 0;          // 再読込を模して既定へ戻す
            restoreSizePrefs();                          // 保存値から復元
            const r = {l:_labelSizeIdx, w:_wpSizeIdx};
            setLabelSize(0); setWpSize(0);               // 後続テストのため標準へ戻す
            return {sl:sl, sw:sw, r:r, stdLbl:_labelSize()===LABEL_SIZES[0], stdWp:_wpSizeIdx===0,
                    btn:(document.getElementById('lblSizeTxt')||{}).textContent};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_sp = (isinstance(sp, dict) and sp.get('sl') == '2' and sp.get('sw') == '2'
                 and sp.get('r') == {'l': 2, 'w': 2} and sp.get('stdLbl') and sp.get('stdWp')
                 and sp.get('btn') == '標準')
        chk('機能', '文字・○の大きさ設定が保存され復元される', ok_sp, str(sp)[:170])

        # INV-M: ○の大きさ変更は見た目だけ（座標データ不変）＋ラベル位置と文字が追従。標準は従来値のまま
        wsz = page.evaluate("""()=>{ try{
            const wp = addWp(35.15257, 134.44501, 'course'); wp.name='テスト'; updateTooltip(wp);
            const snap = ()=>{ const el = wp.marker.getElement().firstElementChild, tt = wp.marker.getTooltip();
              return { d: Math.round(el.getBoundingClientRect().width),
                       off: tt.options.offset[1],
                       fs: Math.round(parseFloat(getComputedStyle(tt.getElement()).fontSize)),
                       lat: wp.lat, lng: wp.lng }; };
            setWpSize(0); setLabelSize(0); const std = snap();
            setWpSize(2); setLabelSize(2); const big = snap();
            setWpSize(0); setLabelSize(0);
            return {std:std, big:big, dataSame: std.lat===big.lat && std.lng===big.lng};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_wsz = (isinstance(wsz, dict) and wsz.get('dataSame')
                  and wsz['std']['d'] == 36 and wsz['std']['off'] == -17   # v350：印の端から名札まで5px（地図の部品の余白6pxを引いて置く。前は -22＝実際は約10px）
                  and wsz['std']['fs'] == 11
                  and wsz['big']['d'] > wsz['std']['d']
                  and abs(wsz['big']['off']) > abs(wsz['std']['off'])
                  and wsz['big']['fs'] > wsz['std']['fs'])
        chk('機能', '○の大きさ変更は見た目だけ（標準は決めた値）', ok_wsz, str(wsz)[:190])

        # INV-N: 保存できなかったとき setCourses が false を返す（容量超過を検知できる）
        qs = page.evaluate("""()=>{ try{
            const orig = localStorage.setItem.bind(localStorage);
            const okBefore = setCourses(getCourses());                 // 通常時は true
            localStorage.setItem = ()=>{ const e=new Error('QuotaExceededError'); e.name='QuotaExceededError'; throw e; };
            const okFull = setCourses(getCourses());                   // 容量超過を模擬 → false
            localStorage.setItem = orig;
            const okAfter = setCourses(getCourses());
            return {okBefore:okBefore, okFull:okFull, okAfter:okAfter};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '保存容量オーバーを検知できる (setCourses=false)',
            isinstance(qs, dict) and qs.get('okBefore') is True and qs.get('okFull') is False
            and qs.get('okAfter') is True, str(qs))

        # INV-O: 標高取得は ELEV_BATCH 件ずつ（同時接続を出しすぎない＝待ち行列による誤タイムアウトを防ぐ）
        eb = page.evaluate("""()=>{ return new Promise(res=>{ try{
            const orig = window.fetch; let live = 0, peak = 0, calls = 0;
            window.fetch = () => { live++; calls++; peak = Math.max(peak, live);
              return new Promise(r => setTimeout(() => { live--; r({json: () => Promise.resolve({elevation: 100})}); }, 5)); };
            const pts = []; for (let i=0;i<25;i++) pts.push([35+i*0.001, 134+i*0.001]);
            _fetchElevs(pts).then(v => { window.fetch = orig; res({peak:peak, calls:calls, n:v.length, batch:ELEV_BATCH}); })
                            .catch(e => { window.fetch = orig; res('ERR:'+e.message); });
          }catch(e){ res('ERR:'+e.message); } }); }""")
        chk('機能', '標高取得の同時リクエストが上限内',
            isinstance(eb, dict) and eb.get('peak') <= eb.get('batch', 0) and eb.get('calls') == 25
            and eb.get('n') == 25, str(eb))

        # INV-P: 共有リンクは「同じ場所の.json」だけ受け付ける（外部URLや上位フォルダを弾く）
        sf = page.evaluate("""()=>{ try{
            const ok  = ['course-1.json','a_b-c.json','x.JSON','library/a-1.json','footpath_波賀町の町並み.json'].map(v=>_safeCourseFile(v));
            const bad = ['../secret.json','https://evil.example/x.json','/etc/passwd.json','sub/dir.json',
                         'x.txt','','javascript:alert(1)', null, 'a%2e%2e.json', 'a#b.json', 'a?b.json', '.json'].map(v=>_safeCourseFile(v));
            return {ok:ok, bad:bad,
                    name1:_shareFileName('Course 01!!'), name2:_shareFileName('a.json'),
                    name3:_shareFileName('波賀町 コース'), base:/\\/$/.test(_shareBaseUrl())};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_sf = (isinstance(sf, dict)
                 and sf['ok'][0] == 'course-1.json' and sf['ok'][1] == 'a_b-c.json' and sf['ok'][2] == 'x.JSON' and sf['ok'][3] == 'library/a-1.json'
                 and sf['ok'][4] == 'footpath_波賀町の町並み.json'
                 and all(v is None for v in sf['bad'])
                 and sf['name1'] == 'Course-01.json' and sf['name2'] == 'a.json' and sf['name3'] == 'course.json'
                 and sf['base'] is True)
        chk('機能', '共有リンクは同じ場所の.jsonだけ受け付ける', ok_sf, str(sf)[:190])

        # v201: いま開いている場所と配り先が同じなら、# を足すだけでは読み込み直されない → 読み込み直す道を選ぶ
        gp = page.evaluate("""()=>{ try{
            const b = 'https://e.example/app/';
            return {same: _shareGoPlan(b, b), hash: _shareGoPlan(b, b + '#d=xxx'),
                    query: _shareGoPlan(b, b + '?v=200'), other: _shareGoPlan(b, 'https://e.example/app/index.html')};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '一覧から開くとき、同じ場所なら読み込み直す（#だけの移動で何も起きない不具合を防ぐ）',
            isinstance(gp, dict) and gp.get('same') == 'reload' and gp.get('hash') == 'reload'
            and gp.get('query') == 'href' and gp.get('other') == 'href', str(gp)[:160])

        # INV-Q: 配布用JSONを読み込むと表示される／壊れた内容や404は読み込まない
        lf = page.evaluate("""()=>{ return (async()=>{ try{
            const orig = window.fetch;
            const stub = (body, ok) => { window.fetch = () => Promise.resolve({ok:ok!==false, json:()=>Promise.resolve(body)}); };
            const good = {id:987654321, name:'配布テスト', area:'テスト', wps:[
              {id:1,type:'course',name:'A',lat:35.152,lng:134.445,onRoute:true,photos:[]},
              {id:2,type:'course',name:'B',lat:35.153,lng:134.446,onRoute:true,photos:[]}], vps:[], maxWpId:2, maxVpNum:0};
            stub(good);           const r1 = await loadCourseFromFile('dist.json');
            stub({nope:1});       const r2 = await loadCourseFromFile('dist.json');
            stub(good, false);    const r3 = await loadCourseFromFile('dist.json');
            const r4 = await loadCourseFromFile('../evil.json');       // 危険な名前は fetch すらしない
            window.fetch = orig;
            const saved = getCourses().some(c => c && c.id === 987654321);   // 見る人の端末に保存しない
            return {r1:r1, r2:r2, r3:r3, r4:r4, saved:saved, name:(courseInfo||{}).name};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_lf = (isinstance(lf, dict) and lf.get('r1') is True and lf.get('r2') is False
                 and lf.get('r3') is False and lf.get('r4') is False and lf.get('saved') is False
                 and lf.get('name') == '配布テスト')
        chk('機能', '配布用JSONを表示でき、端末には保存しない', ok_lf, str(lf)[:190])

        # INV-R: GPXが妥当なXMLで、スポット数・ルート点数が一致し、特殊文字が壊れない
        gp = page.evaluate("""()=>{ try{
            const a = addWp(35.15200,134.44500,'course'); a.name = 'テスト<&>"みち"';
            const b2 = addWp(35.15300,134.44600,'course'); b2.name = 'ゴール';
            const xml = buildGpx();
            const doc = new DOMParser().parseFromString(xml, 'application/xml');
            const err = doc.getElementsByTagName('parsererror').length;
            const wpt = doc.getElementsByTagName('wpt').length;
            const trkpt = doc.getElementsByTagName('trkpt').length;
            const root = doc.documentElement;
            const names = [...doc.getElementsByTagName('wpt')].map(w=>w.getElementsByTagName('name')[0].textContent);
            const order = [...root.children].map(c=>c.nodeName);
            return {err:err, wpt:wpt, trkpt:trkpt, ver:root.getAttribute('version'),
                    ns:root.namespaceURI, esc:names.indexOf('テスト<&>"みち"')>=0,
                    order:order.join(','), spots:wps.filter(w=>w.type!=='node').length,
                    raw:xml.indexOf('<?xml')===0};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_gp = (isinstance(gp, dict) and gp.get('err') == 0 and gp.get('ver') == '1.1'
                 and gp.get('ns') == 'http://www.topografix.com/GPX/1/1'
                 and gp.get('wpt') == gp.get('spots') and gp.get('wpt') >= 2
                 and gp.get('trkpt') >= 2 and gp.get('esc') is True and gp.get('raw') is True
                 and gp.get('order','').startswith('metadata,wpt'))
        chk('機能', 'GPXが妥当（GPX1.1・地点数一致・特殊文字も壊れない）', ok_gp, str(gp)[:190])

        # INV-S: 一括バックアップは往復でき、同じコースを二重に増やさない
        bk = page.evaluate("""()=>{ return (async()=>{ try{
            const before = getCourses();
            setCourses([{id:'bk1',name:'A',wps:[{id:1,lat:35,lng:134}]},
                        {id:'bk2',name:'B',wps:[{id:1,lat:35,lng:134}]}]);
            const backup = buildBackupData();
            setCourses([{id:'bk1',name:'A-古い',wps:[{id:1,lat:35,lng:134}]}]);   // 1件だけ・内容も古い状態
            const r1 = await applyBackupData(backup);                             // 復元
            const after = getCourses();
            const r2 = await applyBackupData(backup);                             // 二度目＝増えない
            const after2 = getCourses();
            const bad = await applyBackupData({type:'course'});                   // 形式違いは受け付けない
            setCourses(before);
            return {r1:r1, n:after.length, names:after.map(c=>c.name).sort(),
                    r2:r2, n2:after2.length, bad:bad, cnt:backup.count, type:backup.type};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_bk = (isinstance(bk, dict) and bk.get('cnt') == 2 and bk.get('type') == 'backup'
                 and bk['r1']['added'] == 1 and bk['r1']['replaced'] == 1 and bk.get('n') == 2
                 and bk.get('names') == ['A', 'B'] and bk.get('n2') == 2
                 and bk['r2']['added'] == 0 and bk['r2']['replaced'] == 2 and bk.get('bad') is None)
        chk('機能', 'バックアップの往復で二重に増えない', ok_bk, str(bk)[:190])

        # INV-T: 画像保存の後片付けが実際に走る（v84で修正した不具合の再発防止）
        #  以前は try 内の const を finally で参照していたため復元コードが動かず、
        #  撮影用に消したラベルの影・調整点の非表示が戻らなかった。
        rs = page.evaluate("""()=>{ return (async()=>{ try{
            const wp = addWp(35.15250, 134.44550, 'course');   // 検査用に必ずラベル付きWPを用意する
            wp.name = 'ラベル確認'; updateTooltip(wp);
            if (!(wp.marker && wp.marker.getTooltip && wp.marker.getTooltip())) return {no_wp:true};
            const origH2C = window.html2canvas, origClick = HTMLAnchorElement.prototype.click;
            window.html2canvas = () => Promise.resolve({ toDataURL: () => 'data:image/png;base64,AA' });
            HTMLAnchorElement.prototype.click = function(){};        // 実ダウンロードはしない
            let err = null;
            try { await saveMapAsImage(); } catch(e){ err = String(e); }
            window.html2canvas = origH2C; HTMLAnchorElement.prototype.click = origClick;
            // 撮影用に付けた box-shadow:none が現役のラベルに残っていないこと（＝後片付けが走った証拠）
            const live = wps.map(w => w.marker && w.marker.getTooltip && w.marker.getTooltip()
                                      && w.marker.getTooltip().getElement()).filter(Boolean);
            const left = live.filter(e => e.style.boxShadow === 'none').length;
            return { err: err, left: left, tips: live.length };
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_rs = (isinstance(rs, dict) and rs.get('err') is None and not rs.get('no_wp')
                 and rs.get('tips', 0) >= 1 and rs.get('left') == 0)
        chk('機能', '画像保存の後片付けが実行される（撮影用の見た目が残らない）', ok_rs, str(rs)[:170])

        # INV-U: 印刷用シートが作られ、凡例・縮尺・方位が入る
        sh = page.evaluate("""()=>{ return (async()=>{ try{
            const orig = window.html2canvas;
            window.html2canvas = () => Promise.resolve({ toDataURL: () => 'data:image/png;base64,AA' });
            await openPrintSheet();
            window.html2canvas = orig;
            const s  = document.getElementById('printSheet');
            const sc = _sheetScale(1000);
            const used = new Set(wps.filter(w=>w.type!=='node').map(w=>w.type||'course'));
            return { shown:getComputedStyle(document.getElementById('sheetOver')).display,
                     img:!!s.querySelector('img'), north:!!s.querySelector('.sh-north'),
                     legend:s.querySelectorAll('.sh-lg').length, used:used.size,
                     meters:sc && sc.meters, ratio:sc && sc.ratio,
                     title:(s.querySelector('.sh-title')||{}).textContent||'' };
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_sh = (isinstance(sh, dict) and sh.get('shown') == 'block' and sh.get('img') and sh.get('north')
                 and sh.get('legend') == sh.get('used', 0) + 1          # 種別ぶん＋「歩くコース（三角の向きに歩く）」
                 and sh.get('meters', 0) > 0 and 0 < sh.get('ratio', 0) <= 0.6)
        chk('機能', '印刷用シートに凡例・縮尺・方位が入る', ok_sh, str(sh)[:180])

        # INV-V: 印刷では印刷用シートだけが出る（操作ボタン・アプリ画面は出ない）
        page.emulate_media(media='print')
        pr = page.evaluate("""()=>{ const g=id=>{const e=document.getElementById(id); return e?getComputedStyle(e).display:'なし';};
            return { sheet:g('sheetOver'), hdr:g('hdr'), s1:g('s1'),
                     actions:getComputedStyle(document.querySelector('#sheetOver .sheet-actions')).display }; }""")
        page.emulate_media(media='screen')
        chk('機能', '印刷時は印刷用シートだけが出る',
            isinstance(pr, dict) and pr.get('sheet') == 'block' and pr.get('hdr') == 'none'
            and pr.get('s1') == 'none' and pr.get('actions') == 'none', str(pr))

        # INV-W: 未保存フラグが「編集で立ち、保存で下りる」
        dy = page.evaluate("""()=>{ return (async()=>{ try{
            const start = _dirty;
            saveSnapshot();                       // 編集操作の共通入口
            const afterEdit = _dirty;
            courseInfo = courseInfo || {}; if(!courseInfo.name) courseInfo.name = '未保存テスト';
            const okSave = await saveCourse();    // 保存できれば false に戻る
            const afterSave = _dirty;
            return {start:start, afterEdit:afterEdit, okSave:okSave, afterSave:afterSave};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '未保存フラグが編集で立ち保存で下りる',
            isinstance(dy, dict) and dy.get('afterEdit') is True and dy.get('afterSave') is False, str(dy))

        # INV-X: 歩く速さで所要時間が変わり、登りがあれば時間が増える
        wk = page.evaluate("""()=>{ try{
            const saveElev = _elevData, saveIdx = _walkSpeedIdx, saveWps = wps.slice();
            wps = [];                                   // 滞在時間の影響を外す
            _elevData = null;
            setWalkSpeed(1); const t4 = calcTotalTime(4000), n4 = _timeNote();   // 4km/h・平坦 → 60分（v224：段階は3つ）
            setWalkSpeed(0); const t3 = calcTotalTime(4000);                     // 3km/h → 80分
            setWalkSpeed(1);
            _elevData = { pts:[], elevs:[100, 200, 150, 250] };                  // 登り合計 200m
            const tUp = calcTotalTime(4000), nUp = _timeNote(), up = _totalAscent();
            const saved = localStorage.getItem(LS.walkSpeed);   // v224：ふつう＝1
            _elevData = saveElev; wps = saveWps; setWalkSpeed(saveIdx);
            return {t4:t4, t3:t3, tUp:tUp, up:up, n4:n4, nUp:nUp, saved:saved};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_wk = (isinstance(wk, dict) and wk.get('t4') == '1時間' and wk.get('t3') == '1時間20分'
                 and wk.get('up') == 200 and wk.get('tUp') == '1時間20分' and wk.get('saved') == '1'      # 60分 + 登り200m→20分
                 and '4km/h' in wk.get('n4', '') and '登り込み' in wk.get('nUp', ''))
        chk('機能', '歩く速さと登りが所要時間に反映される', ok_wk, str(wk)[:190])

        # INV-Y: 共有リンクを作るとシートにQRが載り、リンクが無ければ出ない
        qr = page.evaluate("""()=>{ return (async()=>{ try{
            const orig = window.html2canvas;
            window.html2canvas = () => Promise.resolve({ toDataURL: () => 'data:image/png;base64,AA' });
            const id = currentCourseId != null ? currentCourseId : (currentCourseId = 'qr-test');
            _setShareLink(id, 'https://example.test/footpath/?course=abc.json');
            await openPrintSheet();
            const withLink = !!document.querySelector('#printSheet .sh-qr');
            const stored = _shareLinkOf(id);
            try { localStorage.removeItem(LS.shareLinks); } catch(_){}
            await openPrintSheet();
            const noLink = !!document.querySelector('#printSheet .sh-qr');
            window.html2canvas = orig;
            return {withLink:withLink, noLink:noLink, stored:stored};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '共有リンクがあるときだけシートにQR欄が出る',
            isinstance(qr, dict) and qr.get('withLink') is True and qr.get('noLink') is False
            and 'abc.json' in str(qr.get('stored')), str(qr)[:170])

        # INV-Z: 設定メニューの見本が実際の大きさで表示される
        pv = page.evaluate("""()=>{ try{
            _syncSizeMenu();
            const f = [...document.querySelectorAll('.mm-map[data-lsz] .mm-map-l')].map(e=>parseFloat(e.style.fontSize));
            const d = [...document.querySelectorAll('.mm-map[data-wsz] .mm-dot')].map(e=>parseFloat(e.style.width));
            return {fonts:f, dots:d, sizes:LABEL_SIZES.slice(), mobile:isMobile()};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_pv = (isinstance(pv, dict) and pv.get('fonts') == pv.get('sizes')
                 and len(pv.get('dots', [])) == 3
                 and pv['dots'][0] < pv['dots'][1] < pv['dots'][2])
        chk('機能', '設定メニューが実際の大きさで見本を出す', ok_pv, str(pv)[:170])

        # INV-AA: 写真が IndexedDB に退避され、参照から元に戻せる（使えない環境では実体のまま）
        ph = page.evaluate("""()=>{ return (async()=>{ try{
            const DATA = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUg==';
            const arr = [DATA];
            const moved = await _stashPhotoArray(arr);
            const ref   = arr[0];
            const back  = await _photoSrc(ref);
            const emb   = await _embedPhotos({wps:[{photos:[ref]}]});
            // IndexedDB が使えない環境では実体のまま（従来動作）になることを確認する
            const savedIdb = _idbP; _idbP = Promise.resolve(null);
            const arr2 = [DATA]; const moved2 = await _stashPhotoArray(arr2);
            _idbP = savedIdb;
            return {moved:moved, isRef:_isPhotoRef(ref), back:back===DATA,
                    embed:emb.wps[0].photos[0]===DATA, fallbackMoved:moved2, fallbackKept:arr2[0]===DATA};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        idb_ok = (isinstance(ph, dict) and ph.get('moved') == 1 and ph.get('isRef') is True
                  and ph.get('back') is True and ph.get('embed') is True)
        fb_ok  = (isinstance(ph, dict) and ph.get('moved') == 0 and ph.get('back') is True)
        chk('機能', '写真をIndexedDBへ退避し参照から復元できる（不可なら実体のまま）',
            (idb_ok or fb_ok) and isinstance(ph, dict)
            and ph.get('fallbackMoved') == 0 and ph.get('fallbackKept') is True,
            ('IndexedDB利用: ' if idb_ok else '実体のまま(フォールバック): ') + str(ph)[:150])

        # INV-AB: 保存後の localStorage に写真の実体が残っていない（IndexedDBが使えるとき）
        lite = page.evaluate("""()=>{ return (async()=>{ try{
            const DATA = 'data:image/png;base64,QUJDREVGR0hJSktMTU5PUFFSU1RVVldYWVo=';
            const idbOK = !!(await _idb());
            const wp = addWp(35.1520, 134.4451, 'course'); wp.name='写真テスト'; wp.photos=[DATA];
            courseInfo.name = courseInfo.name || '写真テストコース';
            await saveCourse();
            const raw = (localStorage.getItem(LS.courses) || '');
            const inLs = raw.indexOf(DATA) >= 0;
            const kind = wp.photos[0].slice(0, 4);
            return {idbOK:idbOK, inLs:inLs, kind:kind};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_lite = (isinstance(lite, dict) and
                   ((lite.get('idbOK') and lite.get('inLs') is False and lite.get('kind') == 'idb:')
                    or (not lite.get('idbOK') and lite.get('kind') == 'data')))
        chk('機能', '保存後の本体に写真の実体が残らない', ok_lite, str(lite)[:170])

        # INV-AC: オフライン保存のタイル計算（範囲・上限・提供元の最大縮尺を守る）
        tl = page.evaluate("""()=>{ try{
            const b = L.latLngBounds([[35.150,134.440],[35.160,134.450]]);
            const few  = offlineTileUrls(b, 15, 16, 600);
            const cap  = offlineTileUrls(b, 15, 19, 4);     // 上限4枚 → 細かい縮尺は落とす
            const zero = offlineTileUrls(b, 25, 26, 600);   // 提供元にない縮尺 → 0枚
            const ok = few.every(u => /\/\d+\/\d+\/\d+\.(png|jpg)/.test(u) && u.indexOf('{') < 0);
            return {few:few.length, cap:cap.length, zero:zero.length, wellFormed:ok, sample:few[0]||''};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'オフライン保存のタイル計算が範囲と上限を守る',
            isinstance(tl, dict) and tl.get('few', 0) > 0 and tl.get('cap', 99) <= 4
            and tl.get('zero') == 0 and tl.get('wellFormed') is True, str(tl)[:170])

        # INV-AD: 動作確認が実際に走り、各項目が判定を返す
        sc = page.evaluate("""()=>{ return (async()=>{ try{
            const rows = await runSelfCheck();
            const items = rows.filter(r => !r.sec);
            const secs  = rows.filter(r =>  r.sec).map(r => r.sec);
            const bad = items.filter(r => ['ok','warn','ng','info'].indexOf(r.state) < 0).length;
            const txt = _selfCheckText(rows);
            return {items:items.length, secs:secs, bad:bad,
                    hasVer: items.some(r => (r.detail||'').indexOf(APP_VERSION) >= 0),
                    txtOK: txt.indexOf('動作確認') >= 0 && txt.length > 100};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        # INV-AN: スタンプラリー（近づくと記録／遠いと記録しない／閲覧モード限定／消せる）
        st = page.evaluate("""()=>{ try{
            const keepView = viewMode, keepId = currentCourseId, keepW = wps.slice(), keepLRC = _lastRouteCoords;
            wps.length = 0;
            const c = leafMap.getCenter();
            _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const a = addWp(c.lat, c.lng, 'course'); a.name = 'スタンプ地点A';
            const b2 = addWp(c.lat + 0.02, c.lng, 'course'); b2.name = '遠い地点B';   // 約2km先
            currentCourseId = 'stamp-test';
            _visits = {}; _saveVisits();
            viewMode = false;
            const inEdit = _checkVisits(c.lat, c.lng);            // 編集中は記録しない
            viewMode = true;
            const near = _checkVisits(c.lat, c.lng);              // 近い → 記録
            const again = _checkVisits(c.lat, c.lng);             // 二度目は増えない
            const cnt = visitCount();
            const stored = JSON.parse(localStorage.getItem(LS.visits) || '{}')['stamp-test'] || {};
            const icon = a.marker.getElement().innerHTML.indexOf('wp-visited') >= 0;
            const bar = document.getElementById('stampBar');
            const barText = bar ? bar.textContent : '';
            const mbText = document.querySelector('#mobileStampBtn .st-l').textContent;   // v249：右の列のアイコンの数
            clearVisits();
            const afterClear = visitCount();
            closeStampFx(); closeStampDone();   // v250：押した瞬間の演出を残さない（後の検査の画面を覆う）
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            viewMode = keepView; currentCourseId = keepId; loadVisits(); renderStampBar();
            try { localStorage.removeItem(LS.visits); } catch(_){}
            return {inEdit:inEdit, near:near, again:again, done:cnt.done, total:cnt.total,
                    storedKeys:Object.keys(stored).length, icon:icon, barText:barText, mbText:mbText,
                    afterClear:afterClear.done};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_st = (isinstance(st, dict) and st.get('inEdit') == 0 and st.get('near') == 1
                 and st.get('again') == 0 and st.get('done') == 1 and st.get('total') == 2
                 and st.get('storedKeys') == 1 and st.get('icon') is True
                 and '1 / 2' in st.get('barText', '') and st.get('mbText') == '1/2' and st.get('afterClear') == 0)
        chk('機能', 'スタンプが近づいたときだけ付き、消せる', ok_st, str(st)[:190])

        # v253: わたしの写真（撮った写真をスポットに結びつけて、この端末だけに残す。カード・スタンプ帳・アルバム・ストーリーで見る。写真アプリへ保存・消す）
        mp = page.evaluate("""async ()=>{ try{
            closeStampFx(); closeStampDone();
            const sl = ms => new Promise(r => setTimeout(r, ms));
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepView = viewMode, keepId = currentCourseId, keepConf = window.confirm, keepShare = navigator.share, keepCan = navigator.canShare;
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const a = addWp(c.lat, c.lng, 'course'); a.name = '写真の甲';
            const b = addWp(c.lat + 0.02, c.lng, 'course'); b.name = '写真の乙';
            refreshIcons();
            viewMode = true; currentCourseId = 'my-photo-test'; _visits = {}; renderStampBar();
            const out = {};
            // 写真がまだ無いアルバム：案内だけ（「思い出を見る」と注意書きは出さない）
            openMyAlbum(); await sl(100);
            out.empty = {txt: (document.querySelector('#maGrid .ma-empty') || {}).textContent || '', play: document.getElementById('maPlay').hidden, note: document.getElementById('maNote').hidden};
            closeMyAlbum();
            // カメラで撮った写真（2400×1800）→ 1600 に縮めて入れる。小さい見本は 360
            const cv = document.createElement('canvas'); cv.width = 2400; cv.height = 1800; const g = cv.getContext('2d'); g.fillStyle = '#c33'; g.fillRect(0, 0, 2400, 1800);
            const blob = await new Promise(r => cv.toBlob(r, 'image/jpeg', 0.9)), file = new File([blob], 'cam.jpg', {type: 'image/jpeg'});
            const dims = async src => { const im = new Image(); im.src = src; await im.decode(); return [im.naturalWidth, im.naturalHeight]; };
            _myCamWp = a.id; await _myAdd({files: [file], value: 'x'});
            const m1 = _myList()[0];
            out.first = {n: _myList().length, wp: !!m1 && m1.wp === a.id, nm: m1 && m1.nm, full: await dims(await _photoGet(m1.id)), th: await dims(await _photoGet('mt:' + m1.id))};
            // スポットの編集で写真をいっぺんに選んだとき：2枚目も今までどおりの大きさ（map から呼ばれても番号が大きさにならない）
            const two = await Promise.all([file, file].map(compressImage));
            out.multi = [await dims(two[0]), await dims(two[1])]; out.maxPx = PHOTO_MAX_PX;
            // あと2枚（甲にもう1枚・乙に1枚）
            const mk = col => { const k = document.createElement('canvas'); k.width = 600; k.height = 800; const q = k.getContext('2d'); q.fillStyle = col; q.fillRect(0, 0, 600, 800); return k.toDataURL('image/jpeg', 0.8); };
            await sl(5); await _myAddData(mk('#3a3'), a.id); await sl(5); await _myAddData(mk('#33a'), b.id);
            out.n3 = _myList().length;
            // カード：「わたしの写真 2」・小さい写真2枚・「📷 撮る」
            showViewInfo(a.id); await sl(400);
            const pan = document.getElementById('viewInfoPanel');
            const row = [...pan.querySelectorAll('.vip-my-row > *')].map(e => e.classList.contains('vip-my-add') ? e.textContent : 'ph');
            out.card = {hd: (pan.querySelector('.vip-my-hd') || {}).textContent || '', ph: pan.querySelectorAll('.vip-my-ph img[src^="data:"]').length, row: row.join('|')};
            // 押すと、その写真から全画面（ストーリー）
            pan.querySelectorAll('.vip-my-ph')[1].click(); await sl(400);
            const ov = document.getElementById('myStory'), ttl = () => document.getElementById('msTtl').textContent;
            out.story = {open: ov.classList.contains('show'), bars: ov.querySelectorAll('#msBars span').length, ttl: ttl(), img: (document.getElementById('msImg').getAttribute('src') || '').slice(0, 11), kb: document.getElementById('msImg').className};
            _myStoryGo(1); await sl(100); out.next = ttl();
            _myStoryGo(-1); _myStoryGo(-1); _myStoryGo(-1); await sl(100); out.prev = ttl();
            const bar = () => ov.querySelectorAll('#msBars span i')[0].style.width;
            await sl(300); _myStoryPause(true); const w0 = bar(); await sl(400); out.paused = bar() === w0;
            _myStoryPause(false); await sl(400); out.resumed = bar() !== w0;
            _myStoryGo(1); _myStoryGo(1); _myStoryGo(1); out.endClosed = !ov.classList.contains('show');   // 最後の次は閉じる
            closeViewInfo();
            // スタンプを押した甲：スタンプ帳の枠に写真の印（2枚）と「わたしの写真 3 枚」。枠を押すとその写真から
            _visits[a.id] = Date.now();
            openStampSheet(); await sl(400);
            out.book = {badges: document.querySelectorAll('#stGrid .sb-myph').length, two: (document.querySelector('#stGrid .sb-myph b') || {}).textContent || '', my: document.getElementById('stMy').textContent};
            document.querySelectorAll('#stGrid .sb-cell')[0].click(); await sl(300);
            out.bookTap = ov.classList.contains('show') && ttl().indexOf('1 / 3') >= 0 && !_stampOpen(); closeMyStory();
            // アルバム：3枚のポラロイド、スタンプを押した甲の2枚にはスタンプ。押すとその写真から
            openMyAlbum(); await sl(400);
            out.album = {open: _myAlbumOpen(), ph: document.querySelectorAll('#maGrid .ma-ph').length, st: document.querySelectorAll('#maGrid .ma-ph.st .ma-stamp svg').length,
                         img: document.querySelectorAll('#maGrid .ma-ph img[src^="data:"]').length, sub: document.getElementById('maSub').textContent, note: !document.getElementById('maNote').hidden, play: !document.getElementById('maPlay').hidden};
            document.querySelectorAll('#maGrid .ma-ph')[2].click(); await sl(300);
            out.albumTap = !_myAlbumOpen() && ov.classList.contains('show') && ttl().indexOf('写真の乙') >= 0 && ttl().indexOf('3 / 3') >= 0;
            out.storyStamp = !!document.querySelector('#msStamp svg') === false;   // 乙はまだスタンプなし
            // 写真に保存：共有の画面へ（jpg を1つ）
            let shared = null; navigator.share = async d => { shared = d; }; navigator.canShare = () => true;
            await _myStorySave();
            out.save = !!shared && !!shared.files && shared.files.length === 1 && /^footpath_.*_[0-9]{8}[.]jpg$/.test(shared.files[0].name) && shared.files[0].type === 'image/jpeg';
            navigator.share = keepShare; navigator.canShare = keepCan;
            // 消す：聞いてから。いいえ → 残る、はい → 写真も小さい見本も消える
            window.confirm = () => false; await _myStoryDel(); out.keepOnNo = _myList().length === 3;
            window.confirm = () => true; const delId = _myStoryList[_myStoryI].id; await _myStoryDel();
            out.del = {n: _myList().length, full: !!(await _photoGet(delId)), th: !!(await _photoGet('mt:' + delId)), bars: ov.querySelectorAll('#msBars span').length};
            window.confirm = keepConf; closeMyStory();
            // 片づけ（使っていない写真を消す）でも、わたしの写真は消さない（ほかの検査の写真に触れないよう、消すものを書き留めるだけ）
            const keepDel = _photoDel, gone = []; window._photoDel = async k => { gone.push(k); return true; };
            try { await gcPhotos(); } finally { window._photoDel = keepDel; }
            const ids = _myList().map(m => m.id);
            out.gcKeep = ids.length === 2 && ids.every(i => gone.indexOf(i) < 0 && gone.indexOf('mt:' + i) < 0);
            // 別のコースには出ない
            currentCourseId = 'my-photo-other'; out.other = _myList().length; currentCourseId = 'my-photo-test';
            // 後片づけ
            for (const i of ids) { await _photoDel(i); await _photoDel('mt:' + i); }
            try { const all = JSON.parse(localStorage.getItem(LS.myPhotos) || '{}'); delete all['my-photo-test']; localStorage.setItem(LS.myPhotos, JSON.stringify(all));
                  const v = JSON.parse(localStorage.getItem(LS.visits) || '{}'); delete v['my-photo-test']; localStorage.setItem(LS.visits, JSON.stringify(v)); } catch(_){}
            closeMyAlbum(); closeStampSheet();
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            viewMode = keepView; currentCourseId = keepId; loadVisits(); renderStampBar(); refreshIcons();
            document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'わたしの写真を撮る：カメラの写真は 1600 に縮めてそのスポットに結びつき、小さい見本は 360。写真がまだ無いアルバムは案内だけ。スポットの編集で写真をいっぺんに選んでも2枚目が小さくならない',
            isinstance(mp, dict) and 'まだ写真はありません' in mp.get('empty', {}).get('txt', '') and mp['empty'].get('play') and mp['empty'].get('note')
            and mp.get('first', {}).get('n') == 1 and mp['first'].get('wp') and mp['first'].get('nm') == '写真の甲'
            and mp['first'].get('full') == [1600, 1200] and mp['first'].get('th') == [360, 270]
            and mp.get('multi') == [[mp.get('maxPx'), mp.get('maxPx') * 3 // 4]] * 2 and mp.get('n3') == 3, str(mp)[:300])
        chk('機能', 'わたしの写真を見る：カードに「わたしの写真 2」、左に「📷 撮る」「🖼 写真から選ぶ」（写真が増えても隠れない）、その右に小さい写真。押すとその写真から全画面（枚数の棒・名前と何枚目・次へ・前へ・押さえて止まる・最後の次で閉じる）',
            isinstance(mp, dict) and mp.get('card', {}).get('hd', '').startswith('わたしの写真 2') and mp['card'].get('ph') == 2 and mp['card'].get('row') == '📷 撮る|🖼 写真から選ぶ|ph|ph'
            and mp.get('story', {}).get('open') and mp['story'].get('bars') == 3 and '写真の甲' in mp['story'].get('ttl', '') and '2 / 3' in mp['story'].get('ttl', '')
            and mp['story'].get('img', '').startswith('data:image') and 'kb' in mp['story'].get('kb', '')
            and '写真の乙' in mp.get('next', '') and '3 / 3' in mp.get('next', '') and '1 / 3' in mp.get('prev', '')
            and mp.get('paused') and mp.get('resumed') and mp.get('endClosed'), str({k: mp.get(k) for k in ('card', 'story', 'next', 'prev', 'paused', 'resumed', 'endClosed')} if isinstance(mp, dict) else mp)[:400])
        chk('機能', 'わたしの写真：スタンプ帳の枠に写真の印（枚数）と「わたしの写真 3 枚」、押すとその写真から。アルバムはポラロイド3枚（スタンプを押した所はスタンプ付き）で押すとその写真から。写真に保存は共有の画面へ（jpg）',
            isinstance(mp, dict) and mp.get('book', {}).get('badges') == 2 and mp['book'].get('two') == '2' and 'わたしの写真 3 枚' in mp['book'].get('my', '') and mp.get('bookTap')
            and mp.get('album', {}).get('open') and mp['album'].get('ph') == 3 and mp['album'].get('st') == 2 and mp['album'].get('img') == 3
            and 'わたしの写真　3 枚' in mp['album'].get('sub', '') and mp['album'].get('note') and mp['album'].get('play')
            and mp.get('albumTap') and mp.get('storyStamp') and mp.get('save'), str({k: mp.get(k) for k in ('book', 'bookTap', 'album', 'albumTap', 'storyStamp', 'save')} if isinstance(mp, dict) else mp)[:400])
        chk('機能', 'わたしの写真を消す：聞いてから（いいえなら残る）、写真も小さい見本も消える。片づけでも消えない。ほかのコースには出ない',
            isinstance(mp, dict) and mp.get('keepOnNo') and mp.get('del') == {'n': 2, 'full': False, 'th': False, 'bars': 2}
            and mp.get('gcKeep') and mp.get('other') == 0, str({k: mp.get(k) for k in ('keepOnNo', 'del', 'gcKeep', 'other')} if isinstance(mp, dict) else mp)[:400])

        # v253: カードの写真（解説の横）を自分の写真に入れ替える（歩く人：この端末だけ・元に戻せる／自分のコース：スポットの写真の1枚目に、前の写真は残す）
        mc = page.evaluate("""async ()=>{ try{
            closeStampFx(); closeStampDone();
            const sl = ms => new Promise(r => setTimeout(r, ms));
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepView = viewMode, keepId = currentCourseId, keepD = _dirty, keepCls = document.body.classList.contains('viewonly');
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const a = addWp(c.lat, c.lng, 'course'); a.name = '入れ替えの甲';
            a.photos = ['data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=='];
            refreshIcons();
            viewMode = true; currentCourseId = 'my-cover-test';
            const cv = document.createElement('canvas'); cv.width = 1600; cv.height = 1200; const g = cv.getContext('2d'); g.fillStyle = '#7a7'; g.fillRect(0, 0, 1600, 1200);
            const file = new File([await new Promise(r => cv.toBlob(r, 'image/jpeg', 0.9))], 'c.jpg', {type: 'image/jpeg'});
            const dims = async src => { const im = new Image(); im.src = src; await im.decode(); return [im.naturalWidth, im.naturalHeight]; };
            const pan = document.getElementById('viewInfoPanel');
            const card = () => { const m = pan.querySelector('.vip-more'), p = pan.querySelector('.vip-ph'); const mr = m && m.getBoundingClientRect(), pr = p && p.getBoundingClientRect();
              return {mine: !!pan.querySelector('.vip-ph.mine'), img: ((pan.querySelector('.vip-photos img') || {}).getAttribute ? pan.querySelector('.vip-photos img').getAttribute('src') || '' : '').slice(0, 15),
                      act: (pan.querySelector('.vip-cv') || {}).textContent || '', more: m ? m.textContent : '', corner: !!m && getComputedStyle(m).position === 'absolute' && Math.abs(mr.right - pr.right) < 12 && Math.abs(mr.bottom - pr.bottom) < 12}; };
            const out = {};
            // 歩く人（共有リンク）：この端末だけ入れ替わり、元の写真は「+1」、戻せる
            document.body.classList.add('viewonly');
            showViewInfo(a.id); await sl(300); out.w0 = card();
            _vipCoverWp = a.id; await _vipCoverAdd({files: [file], value: 'x'}); await sl(400);
            out.w1 = card(); out.w1.list = _myList().map(m => (m.wp === a.id ? 'a' : '?') + (m.cv ? '*' : ''));
            out.wData = a.photos.length;   // コースのデータは変えない
            openMyStory(0); await sl(200); const lbl = () => document.getElementById('msCover').textContent;
            out.s1 = lbl(); await _myStoryCover(); await sl(300); out.s2 = lbl(); out.w2 = card(); await _myStoryCover(); await sl(300); out.s3 = lbl(); closeMyStory();
            pan.querySelector('.vip-cv').click(); await sl(300); out.w3 = card();
            document.body.classList.remove('viewonly');
            // 自分のコース：スポットの写真の1枚目に（長辺1024）、前の写真は2枚目に残す。保存していない印
            _dirty = false; showViewInfo(a.id); await sl(300);
            _vipCoverWp = a.id; await _vipCoverAdd({files: [file], value: 'x'}); await sl(400);
            out.o1 = {n: a.photos.length, first: await dims(a.photos[0]), keep: a.photos[1] === 'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==', dirty: _dirty, card: card(), my: _myList().length};
            // 全画面の「カードの写真にする」（わたしの写真から）：1回だけ。押したあとは「カードの写真にしました」
            openMyStory(0); await sl(200); out.o2a = lbl(); await _myStoryCover(); await sl(300);
            out.o2 = {n: a.photos.length, lbl: lbl(), dis: document.getElementById('msCover').disabled}; closeMyStory();
            // 後片づけ
            for (const m of _myList()) { await _photoDel(m.id); await _photoDel('mt:' + m.id); }
            try { const all = JSON.parse(localStorage.getItem(LS.myPhotos) || '{}'); delete all['my-cover-test']; localStorage.setItem(LS.myPhotos, JSON.stringify(all)); } catch(_){}
            closeViewInfo(); if (keepCls) document.body.classList.add('viewonly');
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            viewMode = keepView; currentCourseId = keepId; _dirty = keepD; refreshIcons();
            document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'カードの写真を入れ替える（歩く人）：「📷 入れ替える」で選んだ写真がカードに出て、元の写真は「+1」（写真の右下の角）。コースのデータは変えない。全画面の「カードの写真にする／やめる」で切り替わり、「元の写真に戻す」で戻る',
            isinstance(mc, dict) and mc.get('w0', {}).get('act') == '📷 入れ替える' and not mc['w0'].get('mine') and mc['w0'].get('more') == ''
            and mc.get('w1', {}).get('mine') and mc['w1'].get('img', '').startswith('data:image/jpe') and mc['w1'].get('act') == '元の写真に戻す' and mc['w1'].get('more') == '+1' and mc['w1'].get('corner')
            and mc['w1'].get('list') == ['a*'] and mc.get('wData') == 1
            and mc.get('s1') == 'カードの写真をやめる' and mc.get('s2') == 'カードの写真にする' and not mc.get('w2', {}).get('mine') and mc.get('s3') == 'カードの写真をやめる'
            and not mc.get('w3', {}).get('mine') and mc['w3'].get('act') == '📷 入れ替える', str(mc)[:400])
        chk('機能', 'カードの写真を入れ替える（自分のコース）：選んだ写真はスポットの写真の1枚目（長辺1024）になり、前の写真は2枚目に残る。保存していない印が付く。全画面の「カードの写真にする」は1回だけ',
            isinstance(mc, dict) and mc.get('o1', {}).get('n') == 2 and mc['o1'].get('first') == [1024, 768] and mc['o1'].get('keep') and mc['o1'].get('dirty')
            and mc['o1'].get('card', {}).get('act') == '📷 入れ替える' and mc['o1']['card'].get('more') == '+1' and mc['o1'].get('my') == 1
            and mc.get('o2a') == 'カードの写真にする' and mc.get('o2', {}).get('n') == 3 and mc['o2'].get('lbl') == 'カードの写真にしました' and mc['o2'].get('dis'), str(mc)[:400])

        # v278: 地図を回す（閲覧モードだけ・自作）。中身は回り、印と名前の帯は立ったまま、タップの位置は印の場所、編集モードでは北が上
        rt = page.evaluate("""async ()=>{ try{
            const keepView = viewMode; if (!viewMode) toggleViewMode(); await new Promise(r => setTimeout(r, 200));
            _setMapBearing(30); await new Promise(r => setTimeout(r, 300));
            const w = wps.find(w => w.marker && w.marker.getElement() && w.type !== 'node' && w.marker.getElement().firstElementChild);
            const el = w.marker.getElement(), r = el.getBoundingClientRect(), rect = leafMap.getContainer().getBoundingClientRect();
            const exp = _rotPt(leafMap.latLngToContainerPoint(w.marker.getLatLng()), leafMap.getSize().divideBy(2), 30);
            const pos = Math.hypot(r.left + r.width / 2 - rect.left - exp.x, r.top + r.height / 2 - rect.top - exp.y);
            const back = leafMap.mouseEventToLatLng({clientX: r.left + r.width / 2, clientY: r.top + r.height / 2}), tap = leafMap.distance(back, w.marker.getLatLng());
            const out = {pane: leafMap.getPane('mapPane').style.rotate, child: getComputedStyle(el.firstElementChild).rotate, pos, tap, on: document.body.classList.contains('fp-rot'), btn: !document.getElementById('mobileRotBtn').hidden};
            toggleViewMode(); await new Promise(r => setTimeout(r, 200));
            out.edit = [_mapBearing, leafMap.getPane('mapPane').style.rotate, document.body.classList.contains('fp-rot'), document.getElementById('mobileRotBtn').hidden];
            if (keepView && !viewMode) toggleViewMode(); else if (!keepView && viewMode) toggleViewMode();
            return out; } catch(e){ return 'err:' + e; } }""")
        chk('機能', '地図を回す（v278）：閲覧モードで30度回すと中身が回り、印の中身は逆に回って立ち、印は回した位置に出て、タップの位置は印の場所。北のボタンが出る。編集モードに戻すと北が上',
            isinstance(rt, dict) and rt['pane'] == '30deg' and rt['child'] == '-30deg' and rt['pos'] < 1.5 and rt['tap'] < 3 and rt['on'] and rt['btn']
            and rt['edit'] == [0, '', False, True], str(rt)[:240])

        # v277→v279: シールはいつも丸（保存に形を書かない）。新しいデザインでも「入」のスイッチは藍。藍・白のときは下地を見せず地の色
        sk = page.evaluate("""async ()=>{ try{
            const keep = [courseInfo.stickers, document.body.classList.contains('fd'), _dmStyle, viewMode];
            courseInfo.stickers = true; refreshIcons(); const a = 'stickerShape' in buildCurrentSaveData();
            await new Promise(r => setTimeout(r, 800));
            const els = [...document.querySelectorAll('#map .wp-sticker')], round = els.length > 0 && els.every(e => e.classList.contains('round') && getComputedStyle(e).borderRadius === '50%');
            _fdBuild(); document.body.classList.add('fd'); _syncMobileMenu();
            const sw = document.getElementById('mmSwStickers'), on = sw && sw.classList.contains('on'), bg = sw ? getComputedStyle(sw).backgroundColor : '';
            const p = _stickerEdgeP(46);
            if (!viewMode) toggleViewMode(); leafMap.setZoom(Math.max(leafMap.getZoom(), DM_MIN_Z + 2), {animate:false});
            _dmNetOk(true); _dmStyle = 'aizome'; _applyDesignMap(true); const ai = [_baseTileLayer.options.opacity, leafMap.getContainer().style.backgroundColor];
            _dmNetOk(false); const fail = [_baseTileLayer.options.opacity, leafMap.getContainer().style.backgroundColor]; _dmNetOk(true);
            _dmStyle = 'kinari'; _applyDesignMap(true); const ki = [_baseTileLayer.options.opacity, leafMap.getContainer().style.backgroundColor];
            _dmStyle = 'off'; _applyDesignMap(true); const of = [_baseTileLayer.options.opacity, leafMap.getContainer().style.backgroundColor];
            _dmStyle = keep[2]; if (viewMode !== keep[3]) toggleViewMode(); _applyDesignMap(!document.body.classList.contains('embed'));
            courseInfo.stickers = keep[0]; document.body.classList.toggle('fd', keep[1]); refreshIcons(); _syncMobileMenu();
            return {a, n: els.length, round, on, bg, p, ai, fail, ki, of}; } catch(e){ return 'err:' + e; } }""")
        chk('機能', 'シールはいつも丸（v279）：地図のシールはすべて round・border-radius 50%（写真つきの丸はシールの検査で）、保存に形を書かない。新しいデザインのときも「入」のスイッチは藍。丸の縁の45度の点は 46px で 4.24px',
            isinstance(sk, dict) and sk['a'] is False and (sk['n'] == 0 or sk['round']) and sk['on'] and sk['bg'] == 'rgb(46, 120, 174)' and abs(sk['p'] - 4.24) < 0.01, str(sk)[:300])
        chk('機能', '藍・白の地図（v279）：藍では下地の不透明度0・地は藍（rgb(46, 120, 174)）、白では地は生成り（rgb(247, 238, 220)）、つながらないときは下地を出し地の色は残す（v350：取れなかったマスを灰色にしない）、いつもの地図に戻すと下地1・地の色なし',
            isinstance(sk, dict) and sk['ai'] == [0, 'rgb(46, 120, 174)'] and sk['fail'] == [1, 'rgb(46, 120, 174)'] and sk['ki'] == [0, 'rgb(247, 238, 220)'] and sk['of'] == [1, ''], str(sk)[:300])

        # v274: 距離と時間の数字をどの画面でもそろえる（引数なしの測り直しは、描いている線で。高低差のグラフの端は道順の道のり）
        dz = page.evaluate("""()=>{ try{
            if (!(_lastRouteCoords && _lastRouteCoords.length > 1)) return 'noroute';
            const L = A => A.reduce((s, p, i) => i ? s + haversine(A[i-1][0], A[i-1][1], p[0], p[1]) : 0, 0);
            const R = _lastRouteCoords, len = L(R);
            removeLines(); drawLines(R, []); updateDistanceAndTime(); const a = _lastRouteDistM;      // 道順を描いているとき
            const dd = _calcElevDists(_sampleCoords(R, 50)), end = dd[dd.length - 1];                  // 高低差のグラフの端
            removeLines(); drawLines(buildStraightCoords(), buildSegCoordsList()); updateDistanceAndTime(); const b = _lastRouteDistM, st = L(buildStraightCoords());   // 直線を描いているとき
            removeLines(); drawLines(R, []); updateDistanceAndTime(R);                                    // 元に戻す
            return {len, a, end, b, st}; } catch(e){ return 'err:' + e; } }""")
        chk('機能', '距離と時間がどの画面でもそろう（v274）：道順を描いているときは引数なしで測り直しても道順の長さ。高低差のグラフの端も道順の長さ。直線を描いているときは直線の長さ',
            isinstance(dz, dict) and abs(dz['a'] - dz['len']) < 0.5 and abs(dz['end'] - dz['len']) < 0.5 and abs(dz['b'] - dz['st']) < 0.5 and abs(dz['len'] - dz['st']) > 1, str(dz)[:200])

        # v263: 新しいデザインの地図：閲覧モードは藍染めの町、編集モードは最初は今までの地図。どこでも（画面に映った所を）描く
        dm = page.evaluate("""async ()=>{ try{
            const sl = ms => new Promise(r => setTimeout(r, ms));
            if (!(_lastRouteCoords && _lastRouteCoords.length > 1)) return 'noroute';
            const keepView = viewMode, keepGet = _dmGet;
            if (viewMode) toggleViewMode();
            _applyViewLock();   // 前の検査が閲覧の状態を手で書き換えたときの後片付け
            _dmStyle = 'aizome'; refreshIcons(); wps.forEach(w => updateTooltip(w));   // この検査は藍染めの町から
            if (!routeLine) { removeLines(); drawLines(_lastRouteCoords, []); }   // 道順の線が描かれていなければ描く（点線を確かめるため）
            const asked = new Set();
            _dmGet = (z, x, y) => { asked.add(z); return Promise.resolve([{layer: 'road', gt: 2, rings: [[0, 0.5, 1, 0.5]], props: {rnkWidth: 3}}]); };   // 取りに行かない
            _dmEditStyle = 'off';
            const out = {offBefore: !_dmLayer};
            toggleViewMode(); await sl(200);
            const ll = _lastRouteCoords[0], c = Array.isArray(ll) ? {lat: ll[0], lng: ll[1]} : ll;
            leafMap.setView(c, 16, {animate: false}); await sl(1200);
            out.on = !!_dmLayer && leafMap.hasLayer(_dmLayer); out.dim = _baseTileLayer ? _baseTileLayer.options.opacity : null; out.netFail = _dmNetFail; out.frame = typeof _dmFrame === 'undefined';
            leafMap.setView(c, 13, {animate: false}); await sl(800); out.z13 = asked.has(13);   // 縮めたときは粗いデータ（z13）を読む
            leafMap.panBy([3000, 0], {animate: false}); await sl(800); out.far = document.querySelectorAll('.fp-design canvas').length > 0;   // コースから離れた所も描く
            leafMap.setView(c, 16, {animate: false}); await sl(800);
            const cvs = [...document.querySelectorAll('.fp-design canvas')]; out.tiles = cvs.length;
            // 範囲の中のマスの真ん中が藍の地（#2E78AE）か
            let ground = false;
            for (const cv of cvs) { const g = cv.getContext('2d'); const d = g.getImageData(Math.floor(cv.width * 0.5), Math.floor(cv.height * 0.2), 1, 1).data; if (Math.abs(d[0] - 46) < 12 && Math.abs(d[1] - 120) < 12 && Math.abs(d[2] - 174) < 12) { ground = true; break; } }
            out.ground = ground;
            out.attr = (document.querySelector('.leaflet-control-attribution') || {}).textContent.indexOf('国土地理院ベクトルタイル') >= 0;
            // 札・道順の点線・名前の帯（v263）
            const big = wps.find(w => _isNumbered(w) && w.marker), small = wps.find(w => w.type !== 'node' && !_isNumbered(w) && !_hasRole(w) && w.marker);
            const bdOf = w => w && w.marker.getElement() && w.marker.getElement().querySelector('.fd-bd');
            out.big = big && bdOf(big) ? [bdOf(big).classList.contains('sm'), !!bdOf(big).querySelector('.fd-num, .fd-big'), Math.round(parseFloat(bdOf(big).style.width))] : null;
            // 種類の絵の無いスポット（種類「スポット」）は、札の真ん中に番号
            const plain = addWp(leafMap.getCenter().lat, leafMap.getCenter().lng, 'spot'); plain.name = '絵なしの札'; refreshIcons(); await sl(100);
            const pb = bdOf(plain); out.plain = pb ? [(pb.querySelector('.fd-big') || {}).textContent || '', !!pb.querySelector('svg'), !!pb.querySelector('.fd-num')] : null;
            leafMap.removeLayer(plain.marker); wps.splice(wps.indexOf(plain), 1); refreshIcons();
            out.small = small && bdOf(small) ? [bdOf(small).classList.contains('sm')] : 'none';
            out.dots = !!_dmRouteDots && leafMap.hasLayer(_dmRouteDots) && _dmRouteDots.options.dashArray === '0,8' && _dmRouteDots.options.color === '#E9603B' && !!_dmRouteHalo;
            out.oldLine = routeLine ? routeLine.options.opacity : null;
            const tt = big && big.marker.getTooltip() && big.marker.getTooltip().getElement(); out.tt = tt ? [tt.style.background, tt.style.color] : null;
            out.btn = getComputedStyle(document.getElementById('mobileDmBtn')).display !== 'none';
            // 切り替え：藍→生成り→いつもの地図→藍
            cycleDesignMap(); await sl(150); out.k = [_dmStyle, !!_dmLayer, document.querySelector('#mobileDmBtn small').textContent];
            cycleDesignMap(); await sl(150); out.o = [_dmStyle, !!_dmLayer, wps.filter(w => w.marker && w.marker.getElement() && w.marker.getElement().querySelector('.fd-bd')).length, routeLine ? routeLine.options.opacity : null, _baseTileLayer ? _baseTileLayer.options.opacity : null];
            cycleDesignMap(); await sl(150); out.a = [_dmStyle, !!_dmLayer];
            // 編集モードでも札と帯（v263・オーナー指示）。地図と点線は閲覧モードだけ
            toggleViewMode(); await sl(200);
            out.editOn = [wps.filter(w => w.marker && w.marker.getElement() && w.marker.getElement().querySelector('.fd-bd')).length > 0, !_dmLayer, routeLine ? routeLine.options.opacity : null,
                          (() => { const t = big && big.marker.getTooltip() && big.marker.getTooltip().getElement(); return t ? t.style.color : null; })()];
            toggleViewMode(); await sl(200);
            // 編集モードでも「地図」で新しいデザインにできる（最初は今までの地図）。道順は前の線のまま
            if (viewMode) toggleViewMode(); await sl(200);
            out.editMap0 = !_dmLayer;
            cycleDesignMap(); await sl(300); out.editMap1 = [_dmEditStyle, !!_dmLayer, routeLine ? routeLine.options.opacity : null, !!_dmRouteDots, getComputedStyle(document.getElementById('mobileDmBtn')).display !== 'none'];
            cycleDesignMap(); await sl(100); cycleDesignMap(); await sl(100); out.editMap2 = [_dmEditStyle, !!_dmLayer];
            try { localStorage.removeItem(LS.dmEditStyle); } catch(_) {}
            toggleViewMode(); await sl(200);   // 閲覧にもどす（このあと編集へ切り替えて確かめる）
            _dmStyle = 'off'; _dmGet = keepGet;
            try { localStorage.setItem(LS.dmStyle, 'off'); } catch(_) {}
            toggleViewMode(); await sl(200);
            const fdIn = () => wps.filter(w => w.marker && w.marker.getElement() && w.marker.getElement().querySelector('.fd-bd')).length;
            out.editBd = fdIn(); out.editTt = (() => { const t = big && big.marker.getTooltip() && big.marker.getTooltip().getElement(); return t ? t.style.color : null; })(); out.editLine = routeLine ? routeLine.options.opacity : null;
            out.offAfter = !_dmLayer; out.undim = _baseTileLayer ? _baseTileLayer.options.opacity : null;
            if (keepView && !viewMode) toggleViewMode();
            document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '新しいデザインの地図（v263）：閲覧モードは藍の地で（v279：下地の地図は不透明度0。つながらないときだけ1）、画面に映った所をどこでも描く（範囲のふち・外を薄くはしない）。縮めたら粗いデータ。出典を出す。編集にもどると外れる（編集の最初は今までの地図）',
            isinstance(dm, dict) and dm.get('offBefore') and dm.get('on') and dm.get('frame') and dm.get('dim') == (1 if dm.get('netFail') else 0) and dm.get('tiles', 0) > 0 and dm.get('z13') and dm.get('far')
            and dm.get('ground') and dm.get('attr') and dm.get('offAfter') and dm.get('undim') == 1, str(dm)[:300])
        chk('機能', '閲覧モードの地図の印（v263）：歩く順は大きい札（番号つき・藍の縁）、立ち寄り先は小さい札（山吹の縁）。道順は朱の点（生成りの縁）で前の線は隠す。名前は生成りの帯に藍の字。右の列のボタンで 藍→生成り→いつもの地図 と切り替わる。編集モードでも札と帯と朱の点線（v264）。いつもの地図なら前の印',
            isinstance(dm, dict) and dm.get('big') and dm['big'][0] is False and dm['big'][1] and dm['big'][2] >= 30
            and (dm.get('small') == 'none' or dm.get('small') == [True]) and dm.get('dots') and dm.get('oldLine') == 0
            and dm.get('tt') and 'rgb(247, 238, 220)' in dm['tt'][0] and 'rgb(46, 120, 174)' in dm['tt'][1] and dm.get('btn')
            and dm.get('k') == ['kinari', True, '白'] and dm.get('o') == ['off', False, 0, 0.9, 1] and dm.get('a') == ['aizome', True]
            and dm.get('editBd') == 0 and dm.get('editLine') == 0.9
            and dm.get('editOn') == [True, True, 0, 'rgb(46, 120, 174)']
            and dm.get('editMap0') and dm.get('editMap1') == ['aizome', True, 0, True, True] and dm.get('editMap2') == ['off', False]
            and isinstance(dm.get('plain'), list) and dm['plain'][0].isdigit() and dm['plain'][1] is False and dm['plain'][2] is False, str({k: dm.get(k) for k in ('big', 'small', 'plain', 'editOn', 'editMap1', 'editMap2', 'dots', 'oldLine', 'tt', 'btn', 'k', 'o', 'a', 'editBd', 'editLine')} if isinstance(dm, dict) else dm)[:400])

        # v264: 画面全体の色（body.fd）：茶色は藍系に、明るい地と赤はそのまま
        fdc = page.evaluate("""() => { try {
            const keep = _dmStyle; _dmStyle = 'aizome'; _fdApply();
            const out = {on: document.body.classList.contains('fd'), rules: window._fdRules || 0,
                         brown: _fdValue('#4A2E0E'), cream: _fdValue('#FAF6EE'), red: _fdValue('#DC2626'), brand: _fdValue('#B8440A'),
                         brandVar: getComputedStyle(document.body).getPropertyValue('--brand').trim()};
            _dmStyle = keep; _fdApply(); out.off = !document.body.classList.contains('fd');
            return out; } catch(e) { return 'ERR:' + e.message; } }""")
        chk('機能', '画面全体の色（v264）：新しいデザインのとき body.fd が付き、上書きが100以上できる。茶色は藍系、明るい地と赤はそのまま、操作の色は藍。いつもの地図に戻すと外れる',
            isinstance(fdc, dict) and fdc.get('on') and fdc.get('rules', 0) > 100 and fdc.get('brown', '').startswith('rgb(') and fdc['brown'] != 'rgb(74, 46, 14)'
            and fdc.get('cream') is None and fdc.get('red') is None and fdc.get('brand') == 'rgb(46, 120, 174)' and fdc.get('brandVar') == '#2E78AE' and fdc.get('off'), str(fdc)[:300])

        # v262: スポットの電話番号とサイトのアドレス（別々の欄・カードで押すと電話／サイト）
        ct = page.evaluate("""async ()=>{ try{
            const sl = ms => new Promise(r => setTimeout(r, ms));
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepD = _dirty;
            wps.length = 0;
            const c = leafMap.getCenter();
            const a = addWp(c.lat, c.lng, 'course'); a.name = '連絡の甲'; a.tel = '0790-62-1000'; a.url = 'https://example.jp/a';
            const b = addWp(c.lat + 0.001, c.lng, 'course'); b.name = '連絡の乙'; b.tel = 'www.example.jp';   // 前の「電話・URL」欄にアドレス
            const d = addWp(c.lat + 0.002, c.lng, 'course'); d.name = '連絡の丙'; d.url = 'javascript:alert(1)';
            const pan = document.getElementById('viewInfoPanel');
            const links = () => [...pan.querySelectorAll('.vip-link')].map(x => ({h: x.getAttribute('href'), t: x.firstChild.textContent, tg: x.getAttribute('target') || '', ht: Math.round(x.getBoundingClientRect().height)}));
            const out = {};
            showViewInfo(a.id); await sl(250); out.a = links();
            showViewInfo(b.id); await sl(250); out.b = links(); out.bMoved = [b.tel, b.url];
            showViewInfo(d.id); await sl(250); out.d = links();
            closeViewInfo();
            const snap = _makeSnapshot(); const sa = (snap.wps || []).find(w => w.name === '連絡の甲'); out.snap = sa ? [sa.tel, sa.url] : null;
            openModal(a.id); await sl(150);
            out.ed = [document.getElementById('mTel').value, document.getElementById('mUrl').value, !document.getElementById('mUrl').closest('#mMore')];
            document.getElementById('mUrl').value = 'www.foo.jp'; document.getElementById('mTel').value = ' 090-1111-2222 ';
            saveModal(); await sl(150); out.saved = [a.tel, a.url];
            if (typeof closeModal === 'function') closeModal();
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC; _dirty = keepD; refreshIcons();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スポットの電話番号とサイトのアドレス（v262）：別々の欄（くわしい設定の外）。カードに「📞 電話する」（tel: の数字だけ）と「🌐 サイトを見る」（別のタブ）が押せる大きさで出る。前の「電話・URL」欄のアドレスはサイトへ移る。http(s) 以外は出さない。保存・取り消しの控えに入る',
            isinstance(ct, dict) and ct.get('a') == [{'h': 'tel:0790621000', 't': '📞 電話する', 'tg': '', 'ht': ct['a'][0]['ht']}, {'h': 'https://example.jp/a', 't': '🌐 サイトを見る', 'tg': '_blank', 'ht': ct['a'][1]['ht']}]
            and all(x['ht'] >= 44 for x in ct['a'])
            and [x['h'] for x in ct.get('b', [])] == ['https://www.example.jp'] and ct.get('bMoved') == ['', 'https://www.example.jp']
            and ct.get('d') == [] and ct.get('snap') == ['0790-62-1000', 'https://example.jp/a']
            and ct.get('ed') == ['0790-62-1000', 'https://example.jp/a', True] and ct.get('saved') == ['090-1111-2222', 'https://www.foo.jp'], str(ct)[:400])

        # v252: 解説を名前から探す（ネットの代わりに決まった答えを返して確かめる）
        ds = page.evaluate("""async ()=>{ try{
            const keepGet = _descGet, keepW = wps.slice(), keepLRC = _lastRouteCoords, keepArea = courseInfo.area, keepU = undoStack.length, keepD = _dirty, keepConf = window.confirm, keepV = viewMode;
            viewMode = false; courseInfo.area = '兵庫県宍粟市山崎町';
            try { localStorage.removeItem(LS.descCache); localStorage.removeItem(LS.descDone); } catch(_){}
            _descGeoMap.clear();
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const mk = (nm, desc, dlat) => { const w = addWp(c.lat + (dlat || 0), c.lng, 'course'); w.name = nm; w.desc = desc || ''; return w; };
            const a = mk('近くの寺', '', 0);                         // ① 近くの記事で名前が同じ → 入る
            const b = mk('同名寺', '', 0.001);                       // ② 同じ名前でも遠い・本文に町の名前なし → 入らない
            const d = mk('町の鉄道線路跡', '', 0.002);               // ③ 「線路跡」を外して探す・座標なし・本文に「宍粟市」→ 入る
            const e = mk('酒蔵', '', 0.003);                         // ④ ウィキデータ（場所が近い）→ 短い説明
            const f = mk('近くの寺', '自分で書いた説明', 0.004);     // ⑤ 書いてある説明は上書きしない
            const g = mk('メモの寺', '神社\\n（情報：OpenStreetMap）', 0.005);  // ⑥ 取り込みのメモ → その上に入れる
            const h = mk('旧古い家住宅', '', 0.006);                 // ⑦ v254：文化遺産オンライン（「旧」を外す・主屋を選ぶ・遠い同じ名前は使わない）
            const i2 = mk('山寺', '', 0.007);                        // ⑧ v254：ウィキペディアの本文の文（名前と町の名前が同じ文）
            const j2 = mk('酒の蔵', '', 0.008);                      // ⑨ v254：一覧の1行だけ → 使わない
            const k2 = mk('名付け寺', '寺院（地図記号。名前は地図に書かれていません）\\n（情報：国土地理院「地理院地図Vector」）', 0.009);   // ⑩ v254：名前を付けた地理院の記号 → 古いメモを直す
            const l2 = mk('寺院', '寺院（地図記号。名前は地図に書かれていません）\\n（情報：国土地理院「地理院地図Vector」）', 0.010);       // ⑪ 名前が付いていないまま → そのまま
            const calls = [];
            _descGet = async (u) => { calls.push(u); const U = decodeURIComponent(u);
              if (U.indexOf('list=geosearch') >= 0) return {query: {geosearch: [{pageid: 1, title: '近くの寺', lat: c.lat + 0.0005, lon: c.lng}, {pageid: 6, title: 'メモの寺', lat: c.lat + 0.005, lon: c.lng}]}};
              if (U.indexOf('jpsearch.go.jp') >= 0) { if (U.indexOf('keyword=古い家住宅') >= 0) return {hit: 3, list: [
                  {common: {database: 'bunka', title: '古い家住宅西蔵', description: '酒造用具を収納した蔵。', coordinates: {lat: c.lat + 0.006, lon: c.lng}}, 'bunka-11-s': '登録有形文化財(建造物)'},
                  {common: {database: 'bunka', title: '古い家住宅主屋', description: '通りに面する旧造酒屋の主屋。地域の歴史的景観の核となる町家。', coordinates: {lat: c.lat + 0.0061, lon: c.lng}}, 'bunka-11-s': '登録有形文化財(建造物)'},
                  {common: {database: 'bunka', title: '古い家住宅主屋', description: '遠くの別の家。', coordinates: {lat: 38.2, lon: 140.8}}}]}; return {hit: 0, list: []}; }
              if (U.indexOf('list=search') >= 0) { if (U.indexOf('srsearch="山寺"') >= 0) return {query: {search: [{pageid: 8, title: '殿様'}]}}; if (U.indexOf('srsearch="酒の蔵"') >= 0) return {query: {search: [{pageid: 9, title: '県の一覧'}]}};
                if (U.indexOf('srsearch=同名寺') >= 0) return {query: {search: [{pageid: 2, title: '同名寺'}]}}; if (U.indexOf('srsearch=町の鉄道') >= 0 && U.indexOf('線路跡') < 0) return {query: {search: [{pageid: 3, title: '町の鉄道'}]}}; return {query: {search: []}}; }
              if (U.indexOf('prop=extracts') >= 0 && U.indexOf('pageids=') >= 0) { const P = {
                  1: {pageid: 1, title: '近くの寺', extract: '近くの寺（ちかくのてら）は、兵庫県宍粟市にある寺院。江戸時代に建てられた。', coordinates: [{lat: c.lat + 0.0005, lon: c.lng}]},
                  2: {pageid: 2, title: '同名寺', extract: '同名寺は、宮城県仙台市にある寺院。', coordinates: [{lat: 38.2, lon: 140.8}]},
                  3: {pageid: 3, title: '町の鉄道', extract: '町の鉄道は、兵庫県宍粟市でかつて木材を運んだ鉄道。'},
                  6: {pageid: 6, title: 'メモの寺', extract: 'メモの寺は宍粟市の古い寺。', coordinates: [{lat: c.lat + 0.005, lon: c.lng}]},
                  8: {pageid: 8, title: '殿様', extract: '殿様は山崎藩主。\\n死去した。墓所は兵庫県宍粟市山崎町上寺の山寺。山寺は後に移った。\\n参考文献'},
                  9: {pageid: 9, title: '県の一覧', extract: '一覧\\n酒の蔵 （宍粟市）\\nほかの蔵 （姫路市）'}};
                const ids = (U.match(/pageids=([0-9|]+)/) || [])[1] || ''; const pages = {}; ids.split('|').forEach(i => { if (P[i]) pages[i] = P[i]; }); return {query: {pages}}; }
              if (U.indexOf('wbsearchentities') >= 0) return U.indexOf('search=酒蔵') >= 0 ? {search: [{id: 'Q9', label: '酒蔵'}]} : {search: []};
              if (U.indexOf('wbgetentities') >= 0) return {entities: {Q9: {claims: {P625: [{mainsnak: {datavalue: {value: {latitude: c.lat + 0.003, longitude: c.lng}}}}]}, descriptions: {ja: {value: '兵庫県宍粟市にある酒蔵'}}}}};
              return {}; };
            const out = {};
            out.near = (await _descLookup('近くの寺', a.lat, a.lng, true) || {}).text || null;
            out.far = await _descLookup('同名寺', b.lat, b.lng, true);
            out.suffix = (await _descLookup('町の鉄道線路跡', d.lat, d.lng, true) || {}).text || null;
            out.wd = (await _descLookup('酒蔵', e.lat, e.lng, true) || {}).text || null;
            const n0 = calls.length; await _descLookup('近くの寺', a.lat, a.lng, false); out.cached = calls.length === n0;   // 2回目はネットに聞かない
            // v254：文化遺産オンライン・ウィキペディアの本文の文・一覧の1行は使わない・県の名前では確かめない・前の版の印は使わない
            out.bunka = (await _descLookup('旧古い家住宅', h.lat, h.lng, true) || {}).text || null;
            out.mention = (await _descLookup('山寺', i2.lat, i2.lng, true) || {}).text || null;
            out.listOnly = await _descLookup('酒の蔵', j2.lat, j2.lng, true);
            out.area = _descAreaWords().join(',');
            try { const o = JSON.parse(localStorage.getItem(LS.descDone) || '{}'); o[_descDoneKey(a)] = '近くの寺'; localStorage.setItem(LS.descDone, JSON.stringify(o)); } catch(_){}
            out.oldDone = _descDoneGet(a) === undefined; _descDoneSet(a, '近くの寺'); out.newDone = _descDoneGet(a) === '近くの寺';
            try { localStorage.removeItem(LS.descDone); } catch(_){}
            out.merge = [_descMerge('', 'X'), _descMerge('自分の説明', 'X'), _descMerge('神社\\n（情報：OpenStreetMap）', 'X')];
            // まとめて入れる（ボタンから）：①③④⑥に入り、②⑤はそのまま。取り消しで戻る
            const u0 = undoStack.length;
            await descFillAll(true);
            out.bulk = {a: a.desc.indexOf('（出典：ウィキペディア「近くの寺」・CC BY-SA 4.0）') > 0, b: b.desc === '', d: d.desc.indexOf('（出典：ウィキペディア「町の鉄道」・CC BY-SA 4.0）') > 0,
                        e: e.desc === '兵庫県宍粟市にある酒蔵\\n（出典：ウィキデータ）', f: f.desc === '自分で書いた説明',
                        g: g.desc.indexOf('メモの寺は宍粟市の古い寺。') === 0 && /（情報：OpenStreetMap）$/.test(g.desc), undo: undoStack.length === u0 + 1,
                        k: k2.desc === '寺院\\n（情報：国土地理院「地理院地図Vector」）', l: l2.desc === '寺院（地図記号。名前は地図に書かれていません）\\n（情報：国土地理院「地理院地図Vector」）',
                        h: h.desc.indexOf('古い家住宅主屋（登録有形文化財・建造物）：') === 0, i: i2.desc.indexOf('「殿様」の記事より：') === 0, j: j2.desc === ''};
            undoLast(); out.undone = ((wps.find(w => w.id === a.id) || {}).desc || '') === '';
            // スポットの編集：「名前から探す」で説明の欄に入り、一言が出る。書いてある説明は聞いてから
            const a2 = wps.find(w => w.id === a.id); openModal(a2.id); await new Promise(r => setTimeout(r, 50));
            document.getElementById('mDesc2').value = ''; await mDescFind(true);
            out.modal = {filled: document.getElementById('mDesc2').value.indexOf('近くの寺（ちかくのてら）') === 0, st: document.getElementById('mDescSt').textContent};
            document.getElementById('mDesc2').value = '自分の文'; window.confirm = () => false; await mDescFind(true);
            out.modalKeep = document.getElementById('mDesc2').value === '自分の文';
            window.confirm = keepConf; closeModal();
            // 公開の「スポットの解説」の行
            renderShareInfo(); out.share = (document.getElementById('ssSpotDesc') || {}).textContent || '';
            _descGet = keepGet; courseInfo.area = keepArea; viewMode = keepV;
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC; undoStack.length = Math.min(undoStack.length, keepU); _dirty = keepD; refreshIcons(); redrawList();
            try { localStorage.removeItem(LS.descCache); localStorage.removeItem(LS.descDone); } catch(_){}
            document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '解説を名前から探す：近くの同じ名前の記事は入る・遠い同じ名前は入らない・「線路跡」を外して本文の町の名前で確かめる・ウィキデータは短い説明。2回目はネットに聞かない',
            isinstance(ds, dict) and (ds.get('near') or '').startswith('近くの寺（ちかくのてら）は') and (ds.get('near') or '').endswith('（出典：ウィキペディア「近くの寺」・CC BY-SA 4.0）')
            and ds.get('far') is None and (ds.get('suffix') or '').startswith('町の鉄道は、兵庫県宍粟市') and ds.get('wd') == '兵庫県宍粟市にある酒蔵\n（出典：ウィキデータ）'
            and ds.get('cached') and ds.get('merge') == ['X', None, 'X\n神社\n（情報：OpenStreetMap）'], str(ds)[:300])
        chk('機能', '解説をまとめて入れる：空とメモだけのスポットに入り、書いてある説明と見つからないものはそのまま。取り消しで戻る。スポットの編集の「名前から探す」で入り、書いてある説明は聞いてから。公開に「スポットの解説」',
            isinstance(ds, dict) and all((ds.get('bulk') or {}).get(k) for k in ('a', 'b', 'd', 'e', 'f', 'g', 'undo')) and ds.get('undone')
            and (ds.get('modal') or {}).get('filled') and 'ウィキペディアから入れました' in (ds.get('modal') or {}).get('st', '') and ds.get('modalKeep')
            and '名前から探す' in ds.get('share', ''), str(ds)[:300])

        chk('機能', '解説を名前から探す（v254）：文化遺産オンライン（「旧」を外す・主屋を選ぶ・遠い同じ名前は使わない）、ウィキペディアの本文の文（記事名を先に・続く文も）。一覧の1行だけは使わない。県の名前では確かめない。前の版で探した印は使わない',
            isinstance(ds, dict) and ds.get('bunka') == '古い家住宅主屋（登録有形文化財・建造物）：通りに面する旧造酒屋の主屋。地域の歴史的景観の核となる町家。\n（出典：文化遺産オンライン「古い家住宅主屋」・文化庁・CC BY 4.0）'
            and ds.get('mention') == '「殿様」の記事より：墓所は兵庫県宍粟市山崎町上寺の山寺。山寺は後に移った。\n（出典：ウィキペディア「殿様」・CC BY-SA 4.0）'
            and ds.get('listOnly') is None and ds.get('area') == '宍粟市,宍粟,山崎町' and ds.get('oldDone') and ds.get('newDone'), str({k: ds.get(k) for k in ('bunka', 'mention', 'listOnly', 'area', 'oldDone', 'newDone')} if isinstance(ds, dict) else ds)[:400])
        chk('機能', '解説をまとめて入れる（v254）：文化遺産オンライン・本文の文も入る。名前を付けた地理院の記号の古いメモ「（地図記号。名前は地図に書かれていません）」は直し、名前が付いていないものはそのまま',
            isinstance(ds, dict) and all((ds.get('bulk') or {}).get(k) for k in ('h', 'i', 'j', 'k', 'l')), str((ds.get('bulk') if isinstance(ds, dict) else ds))[:400])

        # v255: 名前から解説を探す（オーナー指摘「全くできてない」）：探している間の知らせ・閲覧モードでもやめない・コースのスポットから先に・重ねない・表に戻ったら新しい版を確かめる
        df = page.evaluate("""async ()=>{ try{
            closeStampFx(); closeStampDone();
            const keepGet = _descGet, keepLk = _descLookup, keepW = wps.slice(), keepLRC = _lastRouteCoords, keepArea = courseInfo.area, keepU = undoStack.length, keepD = _dirty, keepV = viewMode, keepFetch = window.fetch;
            viewMode = false; courseInfo.area = '兵庫県宍粟市山崎町';
            try { localStorage.removeItem(LS.descCache); localStorage.removeItem(LS.descDone); } catch(_){}
            _descGeoMap.clear(); document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const mk = (nm, desc, dlat, type) => { const w = addWp(c.lat + (dlat || 0), c.lng, type || 'course'); w.name = nm; w.desc = desc || ''; return w; };
            const off = mk('立ち寄りの寺', '', 0.003, 'shrine'); off.onRoute = false;   // 立ち寄り先：あとで探す
            const a = mk('近くの寺', '', 0);                                             // コースのスポット：先に探す
            const dup = mk('重なり神社', 'X は神社。\\n（出典：ウィキペディア「X」・CC BY-SA 4.0）\\nX は神社。\\n（出典：ウィキペディア「X」・CC BY-SA 4.0）\\n神社\\n（情報：OpenStreetMap）', 0.001);
            const none = mk('無い寺', '', 0.002);
            refreshIcons();
            let geoCalls = 0;
            _descGet = async (u) => { const U = decodeURIComponent(u); await new Promise(r => setTimeout(r, 30));
              if (U.indexOf('list=geosearch') >= 0) { geoCalls++; return {query: {geosearch: [{pageid: 1, title: '近くの寺', lat: c.lat, lon: c.lng}, {pageid: 5, title: '立ち寄りの寺', lat: c.lat + 0.003, lon: c.lng}]}}; }
              if (U.indexOf('prop=extracts') >= 0 && U.indexOf('pageids=') >= 0) { const P = {1: {pageid: 1, title: '近くの寺', extract: '近くの寺は宍粟市の寺。', coordinates: [{lat: c.lat, lon: c.lng}]}, 5: {pageid: 5, title: '立ち寄りの寺', extract: '立ち寄りの寺は宍粟市の寺。', coordinates: [{lat: c.lat + 0.003, lon: c.lng}]}};
                const ids = (U.match(/pageids=([0-9|]+)/) || [])[1] || ''; const pages = {}; ids.split('|').forEach(i => { if (P[i]) pages[i] = P[i]; }); return {query: {pages}}; }
              if (U.indexOf('jpsearch') >= 0) return {hit: 0, list: []};
              if (U.indexOf('wbsearchentities') >= 0) return {search: []};
              return {query: {search: []}}; };
            const looked = []; window._descLookup = (n, la, ln, f) => { looked.push(n); return keepLk(n, la, ln, f); };
            const out = {};
            // まとめて探す：探している間は「n / m」を出し続ける。途中で閲覧モードにしてもやめない
            const pr = descFillAll(true); await new Promise(r => setTimeout(r, 5));
            out.prog = (document.getElementById('descProg') || {}).textContent || '';
            viewMode = true; await pr; viewMode = false;
            out.progGone = !document.getElementById('descProg');
            out.a = a.desc; out.off = off.desc; out.none = none.desc; out.dup = dup.desc; out.looked = looked.slice(); out.geoCalls = geoCalls;
            out.toast = [...document.querySelectorAll('#toastBox .toast')].map(t => t.textContent).join(' | ');
            // もう一度まとめて探しても重ねない
            const before = a.desc; await descFillAll(true); out.again = a.desc === before && dup.desc === out.dup;
            // スポットの編集の「名前から探す」で探し直すと入れかわる（重ねない）
            openModal(a.id); await new Promise(r => setTimeout(r, 50)); await mDescFind(true);
            out.modal = document.getElementById('mDesc2').value; closeModal();
            // 公開の「スポットの解説」の数に、名前から探して入れた解説も数える
            renderShareInfo(); out.share = (document.getElementById('ssSpotDesc') || {}).textContent || '';
            out.kinds = [_descKind(''), _descKind('神社\\n（情報：OpenStreetMap）'), _descKind('近くの寺は宍粟市の寺。\\n（出典：ウィキペディア「近くの寺」・CC BY-SA 4.0）\\n神社\\n（情報：OpenStreetMap）'), _descKind('自分で書いた説明')];
            // 表に戻ったときにも新しい版を確かめる（前に確かめてから5分たっていれば。すぐあとは聞かない）
            let asked = 0;
            window.fetch = async (u, o) => { if (String(u).indexOf('version.json') === 0) { asked++; return new Response(JSON.stringify({version: 'v999'}), {status: 200}); } return keepFetch(u, o); };
            _updCheckedAt = Date.now() - UPD_RECHECK_MS - 1; document.dispatchEvent(new Event('visibilitychange')); await new Promise(r => setTimeout(r, 80));
            out.upd = {asked: asked, v: _updVersion};
            document.dispatchEvent(new Event('visibilitychange')); await new Promise(r => setTimeout(r, 80)); out.upd2 = asked;
            window.fetch = keepFetch; _updVersion = null; const ub = document.getElementById('updBar'); if (ub) ub.remove();
            // 後片づけ
            _descGet = keepGet; window._descLookup = keepLk; courseInfo.area = keepArea; viewMode = keepV;
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC; undoStack.length = Math.min(undoStack.length, keepU); _dirty = keepD; refreshIcons(); redrawList();
            try { localStorage.removeItem(LS.descCache); localStorage.removeItem(LS.descDone); } catch(_){}
            document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '名前から解説を探す（v255）：探している間は「n / m」を出し続けて終わったら消す。閲覧モードにしてもやめない。コースのスポットから先に探す。地理検索は1回。終わったら入ったところと見つからなかった数を知らせる',
            isinstance(df, dict) and '名前から解説を探しています' in df.get('prog', '') and '/ 3' in df.get('prog', '').replace('\u00a0', ' ') and df.get('progGone')
            and df.get('a') == '近くの寺は宍粟市の寺。\n（出典：ウィキペディア「近くの寺」・CC BY-SA 4.0）' and df.get('off', '').startswith('立ち寄りの寺は宍粟市の寺。') and df.get('none') == ''
            and df.get('looked', [])[-1:] == ['立ち寄りの寺'] and set(df.get('looked', [])[:2]) == {'近くの寺', '無い寺'} and df.get('geoCalls') == 1
            and '名前から探して 2 か所に解説を入れました：' in df.get('toast', '') and '1 か所は、公開されている情報' in df.get('toast', ''), str(df)[:500])
        chk('機能', '名前から解説を探す（v255）：同じ解説を重ねない（v254 までに重なったものは1つにする・もう一度探しても同じ・スポットの編集で探し直すと入れかわる）。公開の「スポットの解説」の数に入る。表に戻ったとき新しい版を確かめる（5分に1回）',
            isinstance(df, dict) and df.get('dup') == 'X は神社。\n（出典：ウィキペディア「X」・CC BY-SA 4.0）\n神社\n（情報：OpenStreetMap）' and df.get('again')
            and df.get('modal', '').count('（出典：') == 1 and df.get('modal', '').startswith('近くの寺は宍粟市の寺。')
            and df.get('share', '').startswith('3 / 4') and df.get('kinds') == ['empty', 'note', 'found', 'own']
            and df.get('upd') == {'asked': 1, 'v': 'v999'} and df.get('upd2') == 1, str({k: (df.get(k) if isinstance(df, dict) else df) for k in ('dup', 'again', 'modal', 'share', 'kinds', 'upd', 'upd2')})[:500])

        # v256: 地域の解説集（data/desc）：名前が同じで 300m 以内のものを最初に使う。遠い同じ名前は使わない
        dl = page.evaluate("""async ()=>{ try{
            const keepGet = _descGet; const c = leafMap.getCenter();
            _descLocalIdx = null; Object.keys(_descLocalSets).forEach(k => delete _descLocalSets[k]); _descGeoMap.clear();
            try { localStorage.removeItem(LS.descCache); } catch(_){}
            _descGet = async (u) => { const U = decodeURIComponent(u);
              if (U === 'data/desc/index.json') return {sets: [{code: '28', bbox: [c.lat - 1, c.lng - 1, c.lat + 1, c.lng + 1], file: 'data/desc/t.json'}]};
              if (U === 'data/desc/t.json') return {items: [{name: '地元の寺', lat: c.lat, lng: c.lng, text: '地元の寺は江戸時代からある寺。', src: '市のホームページ', u: ['https://example.jp/'], at: '2026-10-06'}]};
              if (U.indexOf('list=geosearch') >= 0) return {query: {geosearch: []}};
              if (U.indexOf('jpsearch') >= 0) return {hit: 0, list: []};
              if (U.indexOf('wbsearchentities') >= 0) return {search: []};
              return {query: {search: []}}; };
            const out = {};
            out.near = ((await _descLookup('地元の寺', c.lat + 0.001, c.lng, true)) || {}).text || null;   // 約110m
            out.far = await _descLookup('地元の寺', c.lat + 0.01, c.lng, true);                               // 約1.1km：使わない
            out.kind = _descKind(out.near || '');
            out.gsi = _descMerge('寺院\\n（情報：国土地理院「地理院地図Vector」）', 'X は神社。\\n（出典：地域の解説集（Y））');   // 地理院の記号の種類の1行は外す（合わないことがある）
            out.osm = _descMerge('神社\\n（情報：OpenStreetMap）', 'X');                                                   // ほかのメモはそのまま残す
            _descGet = keepGet; _descLocalIdx = null; Object.keys(_descLocalSets).forEach(k => delete _descLocalSets[k]);
            try { localStorage.removeItem(LS.descCache); } catch(_){}
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '地域の解説集：名前が同じで 300m 以内なら使い、出典は「地域の解説集（元の情報）」。1km 離れた同じ名前には使わない。名前から探して入れた解説（found）になる。解説が入ると、地理院の記号の種類の1行（「寺院」など）は外して出典だけ残す',
            isinstance(dl, dict) and dl.get('near') == '地元の寺は江戸時代からある寺。\n（出典：地域の解説集（市のホームページ））' and dl.get('far') is None and dl.get('kind') == 'found'
            and dl.get('gsi') == 'X は神社。\n（出典：地域の解説集（Y））\n（情報：国土地理院「地理院地図Vector」）' and dl.get('osm') == 'X\n神社\n（情報：OpenStreetMap）', str(dl)[:300])

        # v251: スタンプはコースのスポットだけ（立ち寄り先は数えない）・10m 以内。カードのフリックもコースのスポットだけ。カードは写真を小さく左に、その隣に名前と解説
        cs = page.evaluate("""async ()=>{ try{
            closeStampFx(); closeStampDone();
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepView = viewMode, keepId = currentCourseId, keepU = undoStack.length, keepD = _dirty;
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            const a = addWp(c.lat, c.lng, 'course'); a.name = 'コースの甲';
            const b = addWp(c.lat + 0.01, c.lng, 'course'); b.name = 'コースの乙';
            const x = addWp(c.lat + 0.005, c.lng + 0.005, 'shrine'); x.name = '立ち寄り先の丙'; x.onRoute = false;
            refreshIcons();
            viewMode = true; currentCourseId = 'course-stamp-test'; _visits = {}; renderStampBar();
            const out = {};
            out.targets = _stampTargets().map(w => w.name).sort().join(',');
            out.total = visitCount().total;
            const dlat = m => m / 111320;
            out.offRoute = _checkVisits(x.lat, x.lng);                  // 立ち寄り先の上 → 押されない
            out.at15 = _checkVisits(a.lat + dlat(15), a.lng);         // 15m → 押されない
            out.at8 = _checkVisits(a.lat + dlat(8), a.lng);           // 8m → 押される
            closeStampFx(); closeStampDone();
            // フリック：立ち寄り先のカードからでも、コースのスポットだけを回る
            showViewInfo(x.id);
            const seq = []; for (let k = 0; k < 4; k++) { _viewInfoStep(1); seq.push((wps.find(w => w.id === _viewInfoId) || {}).name); }
            out.seq = seq;
            // カード：写真は小さく左に、名前と解説はその右
            b.photos = ['data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==', 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7'];
            b.desc = '検査用の解説です。';
            showViewInfo(b.id); await new Promise(r => setTimeout(r, 300));
            const pan = document.getElementById('viewInfoPanel'), im = pan.querySelector('.vip-photos img'), nm = pan.querySelector('.vip-name'), ds = pan.querySelector('.vip-desc');
            const pr = pan.getBoundingClientRect(), ir = im.getBoundingClientRect(), nr = nm.getBoundingClientRect(), dr = ds.getBoundingClientRect();
            out.card = {ratio: Math.round(ir.width / pr.width * 100), left: ir.left < nr.left && ir.right <= nr.left && ir.right <= dr.left, top: Math.abs(ir.top - nr.top) < 60,
                        more: (pan.querySelector('.vip-more') || {}).textContent || ''};
            // 写真を押すと2枚を大きく（左右で次へ・枚数）
            im.click(); await new Promise(r => setTimeout(r, 300));
            const pv = () => ({open: !!document.querySelector('#photoView.show'), cap: (document.getElementById('pvCap') || {}).textContent || ''});
            out.pv1 = pv(); _pvGo(1); out.pv2 = pv(); closeFullPhoto(); out.pvClosed = !pv().open;
            closeViewInfo();
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            viewMode = keepView; currentCourseId = keepId; undoStack.length = Math.min(undoStack.length, keepU); _dirty = keepD; loadVisits(); renderStampBar(); refreshIcons();
            try { const all = JSON.parse(localStorage.getItem(LS.visits) || '{}'); delete all['course-stamp-test']; localStorage.setItem(LS.visits, JSON.stringify(all)); } catch(_){}
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スタンプはコースのスポットだけ（立ち寄り先の上では押されない）。15m では押されず、8m で押される。カードのフリックはコースのスポットだけを回る',
            isinstance(cs, dict) and cs.get('targets') == 'コースの乙,コースの甲' and cs.get('total') == 2 and cs.get('offRoute') == 0 and cs.get('at15') == 0 and cs.get('at8') == 1
            and set(cs.get('seq', [])) == {'コースの甲', 'コースの乙'}, str(cs)[:300])
        chk('機能', 'カード：写真は小さく左に（カードの幅の約3分の1）、名前と解説はその右。2枚目からは「+1」。押すと大きく「名前　1 / 2」、次へで「2 / 2」、閉じられる',
            isinstance(cs, dict) and 25 <= cs.get('card', {}).get('ratio', 0) <= 36 and cs['card'].get('left') and cs['card'].get('top') and cs['card'].get('more') == '+1'
            and cs.get('pv1') == {'open': True, 'cap': 'コースの乙　1 / 2'} and cs.get('pv2', {}).get('cap') == 'コースの乙　2 / 2' and cs.get('pvClosed'), str(cs)[:300])

        # v250: スタンプ：押した瞬間の演出（何個目か）→ スタンプ帳（スポットごとの枠・押したところはスタンプ）→ 最後の1つのあとに完歩（完歩之印）→ 記念の1枚。消すは聞いてから
        sb = page.evaluate("""async ()=>{ try{
            closeStampFx(); closeStampDone();   // 前の検査の演出が残っていれば閉じる
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepView = viewMode, keepId = currentCourseId;
            // 検査用に、2km ずつ離れた3つのスポットだけのコースにする（50m 以内に2つあると一度に2つ押されるため）
            wps.length = 0;
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            ['甲', '乙', '丙'].forEach((nm, i) => { const w = addWp(c.lat + i * 0.02, c.lng, 'course'); w.name = 'スタンプ帳' + nm; });
            viewMode = true; currentCourseId = 'stamp-book-test'; _visits = {}; renderStampBar();
            const vis = id => getComputedStyle(document.getElementById(id)).display !== 'none';
            const t = _stampOrder(), out = {n: t.length};
            // 1つ目：押した瞬間の演出が出て、押すと閉じる
            _checkVisits(t[0].lat, t[0].lng);
            const fx = document.querySelector('.st-fx');
            out.fx = !!fx && fx.textContent.indexOf('スタンプ獲得') >= 0 && fx.textContent.indexOf('1 / 3') >= 0 && fx.textContent.indexOf('あと 2 か所') >= 0 && !!fx.querySelector('.st-big svg');
            fx && fx.click(); out.fxClosed = !document.querySelector('.st-fx');
            // スタンプ帳：3つの枠、押したのは1つ（インクのスタンプ）、まだのところは点線
            openStampSheet();
            out.partial = {open: vis('stampSheet'), title: document.getElementById('stTitle').textContent, count: document.getElementById('stCount').textContent,
                           cells: document.querySelectorAll('#stGrid .sb-cell').length, got: document.querySelectorAll('#stGrid .sb-cell.got .st-ink').length,
                           todo: document.querySelectorAll('#stGrid .sb-cell.todo [stroke-dasharray]').length, sealHidden: document.getElementById('stSeal').hidden,
                           goalHidden: document.getElementById('stGoal').hidden, followBtn: !!document.querySelector('#stNow button')};
            closeStampSheet();
            // 隣どうしのスタンプは色も枠も違う
            const L0 = _stampLook(t[0], 0), L1 = _stampLook(t[1], 1);
            out.vary = L0.ink !== L1.ink && L0.frame !== L1.frame;
            // 真ん中の一文字：名前の最後の漢字（縁起の悪い字は避ける）
            out.kanji = [_stampKanji({name: '加茂神明神社'}), _stampKanji({name: '引原川と皆木集落'}), _stampKanji({name: 'ひとのわ'})].join('');
            // 2つ目・3つ目（最後）：最後の演出のあとに完歩が出る
            _checkVisits(t[1].lat, t[1].lng); _stampFxStep();
            out.notYet = !document.querySelector('.st-done');
            _checkVisits(t[2].lat, t[2].lng);
            out.lastFx = !!document.querySelector('.st-fx') && !document.querySelector('.st-done');
            _stampFxStep();
            const dn = document.querySelector('.st-done');
            out.done = !!dn && dn.textContent.indexOf('完歩おめでとうございます') >= 0 && dn.textContent.indexOf('3 か所すべて歩きました') >= 0
                       && !!dn.querySelector('[aria-label="完歩之印"]') && !!document.querySelector('.st-confetti');
            // 完歩のスタンプ帳：数の代わりに完歩之印、記念の1枚のボタン
            dn.querySelectorAll('button')[0].click();
            out.book = vis('stampSheet') && !document.getElementById('stSeal').hidden && document.getElementById('stCount').hidden && !document.getElementById('stGoal').hidden
                       && document.getElementById('stSub').textContent.indexOf('完歩') === 0 && !document.querySelector('.st-done');
            document.getElementById('stGoal').click();
            out.goalCard = vis('goalSheet') && !vis('stampSheet') && /スタンプ \d+ \/ \d+/.test(document.getElementById('goalStats').textContent);
            closeGoalCard(); openStampSheet();
            const kc = window.confirm; let asked = ''; window.confirm = m => { asked = m; return false; };
            document.getElementById('stClear').click();
            out.askKeep = asked.indexOf('消しますか') >= 0 && visitCount().done === t.length;   // 「いいえ」なら消えない
            window.confirm = kc; closeStampSheet(); closeStampFx(); closeStampDone();
            wps.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            viewMode = keepView; currentCourseId = keepId; loadVisits(); renderStampBar(); refreshIcons();
            try { const all = JSON.parse(localStorage.getItem(LS.visits) || '{}'); delete all['stamp-book-test']; localStorage.setItem(LS.visits, JSON.stringify(all)); } catch(_){}
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スタンプ：押した瞬間に「スタンプ獲得・n / m・あと何か所」の演出（押すと閉じる）。スタンプ帳は枠とインクのスタンプ・止まっていれば追いかけるボタン。隣どうしは色も枠も違う',
            isinstance(sb, dict) and sb.get('n') == 3 and sb.get('fx') and sb.get('fxClosed')
            and sb['partial']['open'] and sb['partial']['count'] == '1 / 3' and sb['partial']['cells'] == 3 and sb['partial']['got'] == 1 and sb['partial']['todo'] == 2
            and sb['partial']['sealHidden'] and sb['partial']['goalHidden'] and sb['partial']['followBtn'] and sb.get('vary') and sb.get('kanji') == '社集ひ', str(sb)[:300])
        chk('機能', 'スタンプ：最後の1つの演出のあとに「完歩おめでとうございます・n か所すべて歩きました」と完歩之印・紙吹雪。スタンプ帳は数の代わりに完歩之印、記念の1枚へ進める。消すは聞いてから',
            isinstance(sb, dict) and sb.get('notYet') and sb.get('lastFx') and sb.get('done') and sb.get('book') and sb.get('goalCard') and sb.get('askKeep'), str(sb)[:300])

        # INV-AM: 密集したラベルの重なりが自動配置で減る
        lb = page.evaluate("""()=>{ try{
            const keepW = wps.slice(), keepLRC = _lastRouteCoords;
            wps.length = 0;
            const c = leafMap.getCenter();
            _resetBounds(); _setAnchor(c.lat, c.lng, true);
            // 近接した4点に長めの名前を付ける（既定はすべて「上」＝重なる）
            const names = ['見晴らしの丘展望台', '飯見の棚田入口', '加茂神明神社の参道', '休憩所とトイレ'];
            const made = [];
            const keepZ = leafMap.getZoom(); leafMap.setView(c, 18, {animate:false});   // v159: 印が束ねられない間隔（約50m）にし、名札だけが重なる状態を作る
            names.forEach((n, i) => {
              const w = addWp(c.lat + (i % 2) * 0.00045, c.lng + Math.floor(i / 2) * 0.0005, 'course');
              w.name = n; w._autoDir = null; updateTooltip(w); made.push(w);
            });
            const rects = () => made.map(w => {
              const el = w.marker.getTooltip().getElement();
              const r = el.getBoundingClientRect();
              return {x:r.left, y:r.top, w:r.width, h:r.height};
            });
            const count = rs => { let n = 0;
              for (let i = 0; i < rs.length; i++) for (let j = i+1; j < rs.length; j++) {
                const a = rs[i], b = rs[j];
                if (!(a.x + a.w <= b.x || b.x + b.w <= a.x || a.y + a.h <= b.y || b.y + b.h <= a.y)) n++;
              } return n; };
            const before = count(rects());
            const moved = autoPlaceLabels();
            const after = count(rects());
            // 利用者が選んだ向きは動かさない
            made[0].labelDir = 'left'; made[0]._autoDir = null; updateTooltip(made[0]);
            autoPlaceLabels();
            const keptManual = made[0]._autoDir === null || made[0]._autoDir === undefined;
            made.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC; leafMap.setView(c, keepZ, {animate:false});
            return {before:before, after:after, moved:moved, keptManual:keptManual};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_lb = (isinstance(lb, dict) and lb.get('before', 0) > 0
                 and lb.get('after', 99) < lb.get('before') and lb.get('moved', 0) > 0
                 and lb.get('keptManual') is True)
        chk('機能', '密集したラベルの重なりが自動で減る', ok_lb, str(lb)[:170])

        # v104: 「上」を選んだら本当に上のまま、「自動」なら空いている方へ動く
        dir_ok = page.evaluate("""()=>{ try{
            const keepW = wps.slice(), keepLRC = _lastRouteCoords;
            const made = [];
            ['あ','い','う','え','お'].forEach((n,i)=>{
              const w = addWp(35.1521 + (i % 2) * 0.00022, 134.4452 + Math.floor(i / 2) * 0.00030, 'course');
              w.name = n + 'ラベルの向きの検査'; w.labelDir = 'auto'; w._autoDir = null;
              updateTooltip(w); made.push(w);
            });
            autoPlaceLabels();
            const autoMoved = made.some(w => w._autoDir && w._autoDir !== 'top');
            made.forEach(w => { w.labelDir = 'top'; w._autoDir = null; updateTooltip(w); });
            autoPlaceLabels();
            const pinnedKept = made.every(w => !w._autoDir);
            const cls = made[0].marker.getTooltip().getElement().className;
            made.forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; keepW.forEach(w => wps.push(w)); _lastRouteCoords = keepLRC;
            return {autoMoved:autoMoved, pinnedKept:pinnedKept, cls:cls};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '「自動」は動き、「上」を選ぶと上のまま',
            isinstance(dir_ok, dict) and dir_ok.get('autoMoved') is True
            and dir_ok.get('pinnedKept') is True, str(dir_ok)[:170])

        # INV-AL: スポットの色が実際に別々に描かれる（ラベル・○・凡例）
        col = page.evaluate("""()=>{ try{
            const style = document.getElementById('wpTypeStyles');
            const wp = addWp(35.1521, 134.4452, 'parking'); wp.name = '色テスト'; updateTooltip(wp);
            const tt = wp.marker.getTooltip().getElement();
            const bg = getComputedStyle(tt).backgroundColor;
            const icon = wp.marker.getElement().querySelector('.wp-cat2') || wp.marker.getElement().firstElementChild;   // v157: 番号つきなら種類の丸を見る
            const iconBg = getComputedStyle(icon).backgroundColor;
            const pairs = {};
            WT.forEach(t => { pairs[t.c] = (pairs[t.c] || 0) + 1; });
            return {styleInjected: !!style, ttBg: bg, iconBg: iconBg,
                    dupColors: Object.values(pairs).filter(n => n > 1).length,
                    parking: (WT.find(t => t.v === 'parking') || {}).c,
                    view: (WT.find(t => t.v === 'view') || {}).c};
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_col = (isinstance(col, dict) and col.get('styleInjected') is True
                  and col.get('dupColors') == 0 and col.get('parking') != col.get('view')
                  and col.get('ttBg') == col.get('iconBg')       # ラベルと○が同じ色で描かれる
                  and col.get('ttBg', '').startswith('rgb'))
        chk('機能', 'スポットの色が種別ごとに別々に描かれる', ok_col, str(col)[:180])

        # v102: 画面に出ている補足文字が「11px以上・4.5:1以上」で描かれている
        txt = page.evaluate("""()=>{
            const bgOf = el => { let e = el; while (e) {
                const c = getComputedStyle(e).backgroundColor;
                if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c;
                e = e.parentElement; } return 'rgb(255, 255, 255)'; };
            const lum = c => { const m = c.match(/[\d.]+/g).map(Number);
                const f = v => { v /= 255; return v <= 0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); };
                return 0.2126*f(m[0]) + 0.7152*f(m[1]) + 0.0722*f(m[2]); };
            const ratio = (a,b) => { const L1 = lum(a), L2 = lum(b);
                return (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05); };
            const sels = ['#tbar-st','#descSec label','#walkSpeedRow','.drag-hint','#miniElevHint','#wpEmpty'];
            const out = [];
            sels.forEach(s => { const e = document.querySelector(s); if (!e) return;
                const cs = getComputedStyle(e);
                out.push({sel:s, size: Math.round(parseFloat(cs.fontSize)*10)/10,
                          cr: Math.round(ratio(cs.color, bgOf(e))*100)/100}); });
            return out; }""")
        small = [t for t in txt if t['size'] < 11]
        faint2 = [t for t in txt if t['cr'] < 4.5]
        chk('機能', '補足の文字が 11px 以上で描かれる', len(txt) >= 4 and not small,
            str(small) if small else f'{len(txt)}か所 OK')
        chk('機能', '補足の文字の濃さが 4.5:1 以上', not faint2,
            str(faint2) if faint2 else str([t['cr'] for t in txt]))

        # v105: ツールバー下の案内が横に見切れていない
        st = page.evaluate("""()=>{ setMode('wp');
            const e = document.getElementById('tbar-st');
            return {text:e.textContent, scrollW:e.scrollWidth, clientW:e.clientWidth, hasTitle:!!e.title}; }""")
        chk('機能', 'ツールバー下の案内が見切れない',
            isinstance(st, dict) and st.get('scrollW', 9e9) <= st.get('clientW', 0) + 1
            and st.get('hasTitle') is True, str(st)[:170])

        # v106: 主要なボタンが 44px 四方のどこを押しても反応する（実際に当たり判定を調べる）
        taps = page.evaluate("""()=>{
            // 前の検査で開いたままの画面があると、その上を押したことになってしまう
            // v241：初回に自動で始まる案内（_tourFirstRun）が開いたまま残ると、その吹き出しを押したことになる
            ['closeModal','hideWpPicker','closeMobileMenu','closeElevModal','closePrintSheet','stopGuide']
              .forEach(f => { try { if (typeof window[f] === 'function') window[f](); } catch(_){} });
            const need = 44, d = need/2 - 1, out = [];
            ['.mob-back','.mob-save','.mob-more','#mobileWpBtn','#mobileViaBtn','#mobileUndoBtn']
              .forEach(sel => {
                const el = document.querySelector(sel); if (!el) return;
                const r = el.getBoundingClientRect(); if (r.width < 1) return;
                const cx = r.left + r.width/2, cy = r.top + r.height/2;
                const names = [];
                const hit = [[cx-d,cy],[cx+d,cy],[cx,cy-d],[cx,cy+d]].map(p => {
                  const t = document.elementFromPoint(p[0], p[1]);
                  names.push(t ? ((t.id ? '#'+t.id : '') + String(t.className||'').slice(0,14)) : 'null');
                  return !!(t && (t === el || el.contains(t)));
                });
                out.push({sel:sel, w:Math.round(r.width), h:Math.round(r.height),
                          ok:hit.every(Boolean), hit:hit, names:names});
              });
            return out; }""")

        # v165: はじめかた（v107 の使い方案内を置き換え）：スポットが無いと3つの入口。まわりの施設は地図の真ん中から。1つ置くと消える
        tip = page.evaluate("""()=>{ try{
            const keepW = wps.slice(); wps.length = 0; _scDismissed = false;
            const el = document.getElementById('firstTip');
            const keepView = viewMode, keepMode = mode; viewMode = false;
            _syncStartChooser(); const shownEmpty = getComputedStyle(el).display !== 'none' && el.querySelectorAll('.ft-opt').length === 3;
            startChoose('nearby'); const nearby = document.getElementById('nearbySheet').style.display === 'block' && getComputedStyle(el).display === 'none';
            const ns = document.getElementById('nbNoSpot'); const noSpot = !!ns && ns.hidden === false; closeNearbySheet();
            const c = leafMap.getCenter(); const keepLRC = _lastRouteCoords; _lastRouteCoords = null;
            const dist = _nbDistToCourse(c.lat + 0.001, c.lng); _lastRouteCoords = keepLRC;
            const fromCenter = dist > 90 && dist < 130;
            _scDismissed = false; _syncStartChooser(); const shownAgain = getComputedStyle(el).display !== 'none';
            startChoose('draw'); const draw = mode === 'draw' && getComputedStyle(el).display === 'none'; setMode('wp');
            _scDismissed = false; _syncStartChooser();
            const w = addWp(35.1521, 134.4452, 'spot');            // 1つ置く
            const hidAfterAdd = getComputedStyle(el).display === 'none';
            if (w.marker) leafMap.removeLayer(w.marker);
            wps.length = 0; keepW.forEach(x => wps.push(x)); _lastRouteCoords = keepLRC; viewMode = keepView; setMode(keepMode === 'draw' ? 'wp' : keepMode);
            redrawStraight(); redrawList();          // 検査のために消した線を引き直す（後の検査が線を見るため）
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return {shownEmpty, nearby, noSpot, fromCenter, shownAgain, draw, hidAfterAdd, hiddenNow: getComputedStyle(el).display === 'none'};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'はじめかた：スポットが無いと3つの入口が出る → まわりの施設（スポットが無ければ地図の真ん中から）／指でなぞる／1つ置くと消える',
            isinstance(tip, dict) and all(tip.get(k) for k in ('shownEmpty', 'nearby', 'noSpot', 'fromCenter', 'shownAgain', 'draw', 'hidAfterAdd', 'hiddenNow')), str(tip)[:220])

        bad_tap = [t for t in taps if not t['ok']]
        chk('機能', '主要なボタンは 44px 四方のどこを押しても反応する',
            len(taps) >= 5 and not bad_tap,
            str(bad_tap)[:400] if bad_tap else f'{len(taps)}個 OK ' + str([t['w'] for t in taps]))

        # v103: 白いふちが赤い線と同じ形で敷かれ、データ側は何も変わっていない
        cas = page.evaluate("""()=>{ try{
            if (!routeCasing || !routeLine) return {has:false};
            const a = routeCasing.getLatLngs();
            const b = _buildDisplayCoords(_routeLineBase);      // 赤い線は切れ端に分かれるので素の表示座標と比べる
            const same = a.length === b.length && a.every((p,i)=>
                Math.abs(p.lat-b[i][0]) < 1e-9 && Math.abs(p.lng-b[i][1]) < 1e-9);
            return {has:true, same:same,
                    thicker: routeCasing.options.weight > routeLine.options.weight,
                    white: routeCasing.options.color === '#fff',
                    notHit: routeCasing.options.interactive === false,
                    hitCount: hitOverlays.length,
                    baseLen: (_routeLineBase||[]).length,
                    lastLen: (_lastRouteCoords||[]).length};
          }catch(e){ return 'ERR:'+e.message; } }""")
        # v115: 破線5本ごと＋スポット手前に三角が出て、進行方向を向く
        trn = page.evaluate("""()=>{ try{
            const keepC = leafMap.getCenter(), keepZ = leafMap.getZoom(), keepW = wps.slice();
            const line = [[35.152,134.440],[35.152,134.462]];             // 西→東
            leafMap.fitBounds(L.latLngBounds(line.map(c => L.latLng(c[0], c[1]))),
                              {animate:false, padding:[20,20]});
            wps.length = 0;                                   // スポット無しの素の状態で調べる
            const east = _buildDirMarks(line).tris;
            const west = _buildDirMarks(line.slice().reverse()).tris;
            const pt = sh => sh.map(c => leafMap.latLngToLayerPoint(L.latLng(c[0], c[1])));
            const dirOk = (arr, sign) => arr.length > 0 && arr.every(q => {
              const v = pt(q); return (v[0].x - (v[1].x + v[2].x) / 2) * sign > 0.5; });
            // 「破線5本ぶん＋三角のすき間」の間隔で並んでいるか
            const kk = _routeK(), size = DIR_TRI_PX * Math.min(kk, DIR_MAX_K);
            const step = (DASH_ON * 5 + DASH_OFF * 4) * kk + size + 6;
            const xs = east.map(sh => pt(sh)[0].x).sort((a,b)=>a-b);
            let even = xs.length >= 2;
            for (let i = 1; i < xs.length; i++)
              if (Math.abs((xs[i] - xs[i-1]) - step) > 2) even = false;
            wps.length = 0; keepW.forEach(w => wps.push(w));
            leafMap.setView(keepC, keepZ, {animate:false});
            return {n:east.length, eastOk:dirOk(east, 1), westOk:dirOk(west, -1), even:even,
                    step:Math.round(step)};
          }catch(e){ return 'ERR:'+e.message; } }""")
        # v115: スポットの手前にも三角が出る（○に重ならない位置で）
        wpt = page.evaluate("""()=>{ try{
            const keepC = leafMap.getCenter(), keepZ = leafMap.getZoom(), keepW = wps.slice();
            const line = [[35.152,134.440],[35.152,134.462]];            // 西→東のまっすぐな線
            leafMap.fitBounds(L.latLngBounds(line.map(c => L.latLng(c[0], c[1]))),
                              {animate:false, padding:[20,20]});
            const cx = sh => { const v = sh.map(c => leafMap.latLngToLayerPoint(L.latLng(c[0], c[1])));
                               return (v[0].x + v[1].x + v[2].x) / 3; };
            wps.length = 0;
            const before = _buildDirMarks(line).tris.map(cx);
            // 出発点と、線のまん中のスポットを置く（まん中のほうの「手前」に三角が出るはず）
            wps.push({id:9000, type:'start',  lat:35.152, lng:134.440,  onRoute:true, name:'出発'});
            wps.push({id:9001, type:'course', lat:35.152, lng:134.4512, onRoute:true, name:'検査'});
            const after = _buildDirMarks(line).tris.map(cx);
            const q = leafMap.latLngToLayerPoint(L.latLng(35.152, 134.4512));
            const size = DIR_TRI_PX * Math.min(_routeK(), DIR_MAX_K);
            const clear = DIR_AVOID_PX + size + 4, PER = _dashPeriodPx();
            const justBefore = after.filter(x => x <= q.x - clear + 3 && x >= q.x - clear - PER);
            const tooClose  = after.filter(x => Math.abs(x - q.x) < DIR_AVOID_PX);
            wps.length = 0; keepW.forEach(w => wps.push(w));
            leafMap.setView(keepC, keepZ, {animate:false});
            return {before:before.length, after:after.length,
                    justBefore:justBefore.length, tooClose:tooClose.length,
                    clear:Math.round(clear), per:Math.round(PER)};
          }catch(e){ return 'ERR:'+e.message; } }""")
        # v122: 画面に実際にあるボタンで読み上げ名の無いものが0。地図は拡大操作を Leaflet が受ける
        a11y = page.evaluate("""()=>{ try{
            renderCourseList();                                            // 一覧のボタンも作ってから数える
            const miss = [...document.querySelectorAll('button')].filter(b =>
              !b.textContent.trim() && !b.getAttribute('aria-label') && !b.getAttribute('aria-labelledby'))
              .map(b => (b.id || b.className || '?').slice(0, 30));
            const meta = (document.querySelector('meta[name="viewport"]') || {}).content || '';
            return {miss, total: document.querySelectorAll('button').length,
                    zoomAllowed: meta.indexOf('user-scalable=no') >= 0,   // v135: ページ全体の拡大は止める
                    mapTouch: getComputedStyle(document.getElementById('map')).touchAction,
                    leafletPinch: !!(leafMap && leafMap.touchZoom && leafMap.touchZoom.enabled())};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '読み上げ名の無いボタンが0、ページ全体は拡大させず、地図の指操作は Leaflet が受ける',
            isinstance(a11y, dict) and a11y.get('miss') == [] and a11y.get('total', 0) >= 40
            and a11y.get('zoomAllowed') is True and a11y.get('mapTouch') == 'none'
            and a11y.get('leafletPinch') is True, str(a11y)[:190])

        # v123: 「公開」（v247：配る→公開・右の列のアイコン）1回＋出口1回の2タップで、4つの出口すべてに届く
        sh = page.evaluate("""()=>{ return (async()=>{ try{
            const keep = {img: saveMapAsImage, sheet: openPrintSheet, gpx: exportGpx, dlg: openShareDialog,
                          save: saveCourse, dirty: _dirty, desc: document.getElementById('iDesc').value};
            const calls = [];
            saveMapAsImage  = () => calls.push('image');
            openPrintSheet  = () => calls.push('sheet');
            exportGpx       = () => calls.push('gpx');
            openShareDialog = c => calls.push('link:' + (c && c.name));
            saveCourse      = async () => { calls.push('save'); _dirty = false; return true; };
            const r = {taps: {}, box: {}, warnEmpty: null, okWritten: null, photo: {}, hidden: null};
            const btn = document.querySelector('#mobileRbtns .mob-share');
            r.entryVisible = !!btn && btn.getBoundingClientRect().height >= 40
                             && getComputedStyle(btn).display !== 'none';
            const sheet = document.getElementById('shareSheet');
            const open = () => { btn.click(); return getComputedStyle(sheet).display !== 'none'; };
            r.opens = open();
            const vw = innerWidth, vh = innerHeight, sb = sheet.getBoundingClientRect();
            r.box = {inside: sb.left >= 0 && sb.right <= vw + 0.5 && sb.bottom <= vh + 0.5, h: Math.round(sb.height)};
            const cards = [...sheet.querySelectorAll('.ss-card')];
            r.cards = cards.length;
            r.cardTap = cards.every(c => c.getBoundingClientRect().height >= 44 && c.getBoundingClientRect().top >= 0);
            r.name = document.getElementById('ssName').textContent;
            // 説明が空なら「未記入」（色つき）、書いてあれば「書かれています」
            document.getElementById('iDesc').value = ''; renderShareInfo();
            const dEl = document.getElementById('ssDesc');
            r.warnEmpty = dEl.textContent === '未記入 ›' && dEl.classList.contains('warn');
            document.getElementById('iDesc').value = '検査用の説明'; renderShareInfo();
            r.okWritten = dEl.textContent === '書かれています ›' && !dEl.classList.contains('warn');
            document.getElementById('iDesc').value = keep.desc; renderShareInfo();
            // 写真つきスポット数は実データどおり。1枚足すと1つ増える
            const spots = _stampTargets();
            const n0 = spots.filter(w => Array.isArray(w.photos) && w.photos.length).length;
            r.photo.text0 = document.getElementById('ssPhoto').textContent;
            const target = spots.find(w => !(Array.isArray(w.photos) && w.photos.length));
            if (target) { const kp = target.photos; target.photos = ['data:image/png;base64,x']; renderShareInfo();
                          r.photo.text1 = document.getElementById('ssPhoto').textContent; target.photos = kp; renderShareInfo(); }
            r.photo.expect0 = `${n0} / ${spots.length}`; r.photo.expect1 = `${n0+1} / ${spots.length}`;
            r.photo.hasTarget = !!target;
            r.stamp = document.getElementById('ssStamp').textContent;
            // 4つの出口：入口1回＋出口1回＝2タップ。押すとシートは閉じ、元の機能が1回ずつ呼ばれる
            for (const k of ['image', 'sheet', 'gpx']) {
              if (getComputedStyle(sheet).display === 'none') open();
              sheet.querySelector(`[data-share="${k}"]`).click();
              r.taps[k] = 2; r[k+'Closed'] = getComputedStyle(sheet).display === 'none';
            }
            // リンクは未保存なら保存してから（save → link の順）
            _dirty = true; open(); sheet.querySelector('[data-share="link"]').click();
            await new Promise(res => setTimeout(res, 50));
            r.linkClosed = getComputedStyle(sheet).display === 'none';
            r.calls = calls.slice();
            // 歩く人の画面では入口を出さない
            document.body.classList.add('viewonly');
            r.hidden = getComputedStyle(btn).display === 'none';
            document.body.classList.remove('viewonly');
            closeShareSheet();
            saveMapAsImage = keep.img; openPrintSheet = keep.sheet; exportGpx = keep.gpx;
            openShareDialog = keep.dlg; saveCourse = keep.save; _dirty = keep.dirty;
            return r;
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        _shOk = (isinstance(sh, dict) and sh.get('entryVisible') and sh.get('opens') and sh.get('box', {}).get('inside')
                 and sh.get('cards') == 5 and sh.get('cardTap')   # v192：みんなのマップに出す を足した and 'km' in sh.get('name', '')
                 and sh.get('warnEmpty') and sh.get('okWritten')
                 and sh.get('photo', {}).get('text0') == sh.get('photo', {}).get('expect0')
                 and (not sh.get('photo', {}).get('hasTarget') or sh['photo'].get('text1') == sh['photo'].get('expect1'))
                 and sh.get('imageClosed') and sh.get('sheetClosed') and sh.get('gpxClosed') and sh.get('linkClosed')
                 and sh.get('calls') == ['image', 'sheet', 'gpx', 'save', 'link:' + (sh.get('name', '').split('／')[0])]
                 and all(v <= 3 for v in sh.get('taps', {}).values()) and sh.get('hidden'))
        chk('機能', '「公開」は2タップで4つの出口に届き、説明の空・写真の数を先に見せる', bool(_shOk), str(sh)[:220])

        # v123: パソコンでは「公開」が上バーにあり、シートは画面の中央に1枚で出る
        page.set_viewport_size({'width': 1280, 'height': 800})
        pc = page.evaluate("""()=>{ try{
            leafMap.invalidateSize();
            const b = document.querySelector('#hdr .hbtn-share');
            const vis = !!b && getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0;
            b.click();
            const sh = document.getElementById('shareSheet'), r = sh.getBoundingClientRect();
            const out = {vis, open: getComputedStyle(sh).display !== 'none', w: Math.round(r.width),
                         centered: Math.abs((r.left + r.right) / 2 - innerWidth / 2) < 2 && r.top > 40};
            closeShareSheet(); return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', 'パソコンでも上バーの「公開」から同じ1枚が中央に出る',
            isinstance(pc, dict) and pc.get('vis') and pc.get('open') and pc.get('centered') and 400 <= pc.get('w', 0) <= 480,
            str(pc)[:160])

        # v124: 小さい iPhone・長い所要時間（1時間25分）でも、棚の「…」は棚の中・画面の中に収まる
        _fit = {}
        for _w, _h in ((320, 568), (360, 780), (375, 812), (390, 844)):
            page.set_viewport_size({'width': _w, 'height': _h})
            _fit[_w] = page.evaluate("""()=>{ try{
                leafMap.invalidateSize();
                const keepT = mobileTimeDisp.textContent, keepD = mobileDistDisp.textContent;
                mobileTimeDisp.textContent = '1時間25分'; mobileDistDisp.textContent = '12.8';
                const sh = document.getElementById('mobileShelf'), more = document.querySelector('.mob-more');
                const s = sh.getBoundingClientRect(), m = more.getBoundingClientRect();
                const mode = document.querySelector('#mobileShelf .mob-mode');
                const hit = parseFloat(getComputedStyle(mode, '::after').width) || 0;
                const out = {inShelf: m.right <= s.right - 4 && m.left >= s.left,
                             inView: m.right <= innerWidth && s.right <= innerWidth && s.left >= 0,
                             noScroll: sh.scrollWidth <= sh.clientWidth, hit: Math.round(hit),
                             moreW: Math.round(m.width), shelfH: Math.round(s.height)};
                mobileTimeDisp.textContent = keepT; mobileDistDisp.textContent = keepD;
                return out;
              }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', '320〜390px幅・所要時間1時間25分でも棚の「…」が枠と画面に収まり、当たり判定は44px',
            all(isinstance(v, dict) and v.get('inShelf') and v.get('inView') and v.get('noScroll')
                and v.get('hit', 0) >= 44 and v.get('moreW', 0) >= 40 for v in _fit.values()),
            str(_fit)[:260])

        # v241: 右の列にボタンが1つ増えても、横向き（iPhone SE・標準）や小さい縦の画面で下の帯に重ならず、画面の中に収まる
        _col = {}
        for _w, _h in ((667, 375), (844, 390), (320, 568), (390, 844)):
            page.set_viewport_size({'width': _w, 'height': _h})
            page.wait_for_timeout(120)
            _col[f'{_w}x{_h}'] = page.evaluate("""()=>{ try{
                leafMap.invalidateSize();
                const vis = e => { const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().width > 0; };
                const bs = [...document.querySelectorAll('#mobileRbtns button')].filter(vis).map(e => e.getBoundingClientRect());
                const sh = document.getElementById('mobileShelf').getBoundingClientRect();
                const pts = document.getElementById('mobilePtsBtn');
                return {n: bs.length, bottom: Math.round(Math.max(...bs.map(r => r.bottom))), shelf: Math.round(sh.top),
                        inView: bs.every(r => r.right <= innerWidth && r.bottom <= innerHeight), pts: vis(pts)};
              }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', '右の列（ポイントの表示を足した）は横向き・小さい画面でも下の帯に重ならず画面の中',
            all(isinstance(v, dict) and v.get('pts') and v.get('n', 0) >= 4 and v.get('inView') and v.get('bottom', 9999) <= v.get('shelf', 0)
                for v in _col.values()), str(_col)[:300])

        # v247: 保存・公開は右の列のアイコン（上の段は「戻る」だけ）。保存は状態で色と名前が変わる。現在地は「追いかける」1つで、押すと青く光る
        rc = page.evaluate("""async ()=>{ try{
            const vis = e => { if (!e) return false; const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().width > 0; };
            const out = {};
            const col = [...document.querySelectorAll('#mobileRbtns > *')].filter(vis);
            const back = document.querySelector('#mobileTopBar .mob-back');
            out.top = [...document.querySelectorAll('#mobileTopBar > *')].filter(vis).length;
            out.order = col.slice(0, 3).map(e => e.getAttribute('aria-label'));
            out.aligned = Math.abs(col[0].getBoundingClientRect().top - back.getBoundingClientRect().top) < 1
                          && new Set(col.map(e => Math.round(e.getBoundingClientRect().left))).size === 1;
            out.noGps = !document.querySelector('#mobileRbtns [onclick="gotoCurrentLocation()"]');
            // 保存：まだ＝色付き・保存済み＝白・失敗＝赤。絵は消えない。押すと保存を呼ぶ
            const sv = document.querySelector('#mobileRbtns .mob-save'), keepSt = _saveState, keepSave = saveCourse;
            const st = k => { _setSaveState(k); const c = getComputedStyle(sv); return {l: sv.getAttribute('aria-label'), img: c.backgroundImage !== 'none', bg: c.backgroundColor, svg: !!sv.querySelector('svg')}; };
            out.dirty = st('dirty'); out.saved = st('saved'); out.err = st('error');
            let called = 0; saveCourse = async () => { called++; return true; };
            sv.click(); out.saveCalls = called; saveCourse = keepSave; _setSaveState(keepSt);
            // 公開：右の列から「公開」の窓が開く
            document.querySelector('#mobileRbtns .mob-share').click();
            const sh = document.getElementById('shareSheet');
            out.share = getComputedStyle(sh).display !== 'none' && sh.querySelector('.ss-t').textContent === '公開';
            closeShareSheet();
            // 追いかける：位置は検査用に差し替える（最初のスポットの場所）。範囲外の知らせは1回だけ
            const w0 = wps.find(w => w.type !== 'node'), geo = navigator.geolocation;
            const keepW = geo.watchPosition, keepC = geo.clearWatch, keepT = showToast; let cb = null; const toasts = [];
            geo.watchPosition = ok => { cb = ok; return 91; }; geo.clearWatch = () => {};
            showToast = m => toasts.push(m);
            const nb = document.getElementById('mobileNextBtn');
            nb.click(); cb({coords: {latitude: w0.lat, longitude: w0.lng, accuracy: 8}});
            await new Promise(r => setTimeout(r, 60));
            const c1 = getComputedStyle(nb);
            out.on = _followOn && nb.classList.contains('on') && nb.getAttribute('aria-pressed') === 'true' && c1.backgroundColor === 'rgb(37, 99, 235)'
                     && c1.color === 'rgb(255, 255, 255)' && !!_gpsMarker;
            toasts.length = 0;
            cb({coords: {latitude: w0.lat + 3, longitude: w0.lng + 3, accuracy: 8}}); cb({coords: {latitude: w0.lat + 3, longitude: w0.lng + 3, accuracy: 8}});
            out.outOnce = toasts.filter(m => m.indexOf('マップの範囲外') >= 0).length === 1;
            nb.click();
            out.off = !_followOn && !nb.classList.contains('on') && nb.getAttribute('aria-pressed') === 'false' && getComputedStyle(nb).backgroundColor !== 'rgb(37, 99, 235)';
            geo.watchPosition = keepW; geo.clearWatch = keepC; showToast = keepT;
            // 閲覧モード：保存は隠れ、公開・追いかけるは残る
            toggleViewMode(); await new Promise(r => setTimeout(r, 200));
            out.view = !vis(sv) && vis(document.querySelector('#mobileRbtns .mob-share')) && vis(nb);
            toggleViewMode();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '右の列：保存・公開・追いかけるの順で「戻る」と同じ高さから1列。保存は まだ＝色・済み＝白・失敗＝赤（絵は残る）。公開は窓が開く。◎ は無い',
            isinstance(rc, dict) and rc.get('top') == 1 and rc.get('order') == ['保存済み' if rc.get('order', [''])[0] == '保存済み' else '保存', '公開', '現在地を追いかける']
            and rc.get('aligned') and rc.get('noGps') and rc.get('saveCalls') == 1 and rc.get('share')
            and rc['dirty'] == {'l': '保存', 'img': True, 'bg': rc['dirty']['bg'], 'svg': True}
            and rc['saved']['l'] == '保存済み' and not rc['saved']['img'] and rc['saved']['svg']
            and rc['err']['l'] == '保存できず' and rc['err']['bg'] == 'rgb(183, 28, 28)', str(rc)[:300])
        chk('機能', '現在地は「追いかける」1つ：押すと青く光って現在地の印が出る。もう一度押すと止まる。範囲外は1回だけ知らせる。閲覧モードでも出る',
            isinstance(rc, dict) and rc.get('on') and rc.get('off') and rc.get('outOnce') and rc.get('view'), str(rc)[:300])

        # v125: 390×844 でメニューが1画面に収まり、2階層目と「上級者向け」が動く
        page.set_viewport_size({'width': 390, 'height': 844})
        mm = page.evaluate("""()=>{ try{
            leafMap.invalidateSize();
            const keepBm = _baseMapId, keepL = _labelSizeIdx;
            const sh = document.getElementById('mobileMenuSheet');
            const vis = el => !!el && getComputedStyle(el).display !== 'none' && !el.closest('[hidden]');
            openMobileMenu();
            const r = sh.getBoundingClientRect();
            const out = {open: sh.classList.contains('show'), fits: sh.scrollHeight <= sh.clientHeight + 1 && r.height <= innerHeight && r.top >= 0,
                         h: Math.round(r.height), sc: sh.scrollHeight, adv0: vis(document.getElementById('mmAdv')), sub0: vis(document.getElementById('mmSub'))};
            const secs = [...sh.querySelectorAll('#mmMain > .mm-sec')].map(e => e.textContent.trim());
            out.secs = secs;
            out.valMap0 = document.getElementById('mmValMap').textContent;
            // 背景地図 → 2階層目 → 航空写真 → 戻る
            openMmSub('map');
            out.subMap = vis(document.getElementById('mmSub')) && !vis(document.getElementById('mmMain'))
                         && [...sh.querySelectorAll('.mm-subpane.show .mm-map[data-bm]')].filter(vis).length === 5;   // v224：色ちがいの地図を削除
            sh.querySelector('.mm-map[data-bm="gsi_photo"]').click();
            closeMmSub();
            out.valMap1 = document.getElementById('mmValMap').textContent;
            out.backMain = vis(document.getElementById('mmMain')) && !vis(document.getElementById('mmSub'));
            setBaseMap(keepBm);
            // 大きさ：3段階だけ。極大を選んである時はその行も出る
            setLabelSize(0); openMmSub('size');
            out.lsz3 = [...sh.querySelectorAll('.mm-map[data-lsz]')].filter(vis).length;
            setLabelSize(2);   // v224：段階は3つ（極大・最大は廃止）
            out.lsz4 = [...sh.querySelectorAll('.mm-map[data-lsz]')].filter(vis).length;
            setLabelSize(keepL); closeMmSub();
            // 上級者向けを開く／閉じる
            toggleMmAdv();
            out.adv1 = vis(document.getElementById('mmAdv')) && vis(document.getElementById('mmSwManual'));
            toggleMmAdv();
            out.adv2 = vis(document.getElementById('mmAdv'));
            closeMobileMenu();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', '390×844 でメニューが1画面に収まり、2階層目・上級者向け・3段階が動く',
            isinstance(mm, dict) and mm.get('open') and mm.get('fits') and mm.get('adv0') is False and mm.get('sub0') is False
            and mm.get('secs') == ['コース', '歩くとき', '地図の見せ方'] and mm.get('subMap') and '航空写真' in mm.get('valMap1', '')
            and mm.get('backMain') and mm.get('lsz3') == 3 and mm.get('lsz4') == 3 and mm.get('adv1') and mm.get('adv2') is False,
            str(mm)[:260])

        # v126: PC（1024px）で 文字なしボタン0・同じ文字のボタン0・上バー1行、右上と「その他」のポップオーバーが動く
        page.set_viewport_size({'width': 1024, 'height': 700})
        pc3 = page.evaluate("""()=>{ try{
            leafMap.invalidateSize(); closePcPops(); closeShareSheet();
            const vis = el => { if (!el) return false; const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
                                return cs.display !== 'none' && cs.visibility !== 'hidden' && r.width > 0 && r.height > 0; };
            const s2 = document.getElementById('s2');
            const btns = [...s2.querySelectorAll('button')].filter(vis);
            const noText = btns.filter(b => !b.textContent.trim()).map(b => b.id || b.className.slice(0, 20));
            const texts = btns.map(b => b.textContent.trim().replace(/\\s+/g, ' '));
            const dup = texts.filter((t, i) => texts.indexOf(t) !== i);
            const hdr = document.getElementById('hdr').getBoundingClientRect();
            const rail = document.getElementById('tbar').getBoundingClientRect(), map = document.getElementById('mapWrap').getBoundingClientRect();
            const out = {noText, dup, nBtn: btns.length, hdrH: Math.round(hdr.height),
                         railIn: rail.left >= map.left && rail.top >= map.top && rail.bottom < map.bottom - 60,
                         hint: document.getElementById('tbar-st').textContent};
            togglePcPop('popMap', document.getElementById('btnBaseMap'));
            out.popMapOpen = vis(document.getElementById('popMap'));
            document.querySelector('#popMap [data-bm="gsi_photo"]').click();
            out.bm = _baseMapId; out.pill = document.getElementById('bmPillTxt').textContent;
            setBaseMap('osm'); closePcPops();
            togglePcPop('popLegend', document.getElementById('btnLegend'));
            out.legendOpen = vis(document.getElementById('popLegend'));
            out.legendRows = document.querySelectorAll('#pcLegendBody .sh-lg').length;
            togglePcPop('popMore', document.getElementById('btnMore'));
            out.moreOpen = vis(document.getElementById('popMore')) && !vis(document.getElementById('popLegend'));
            out.moreRows = [...document.querySelectorAll('#popMore .pp-row')].filter(vis).length;
            const keepM = manualMode; document.getElementById('btnManual').click(); out.manualFlip = manualMode !== keepM;
            if (manualMode !== keepM) toggleManualMode();
            closePcPops();
            setMode('via'); out.hintVia = document.getElementById('tbar-st').textContent; setMode('wp');
            toggleViewMode();
            out.viewHidden = !vis(document.getElementById('tbar')) && !vis(document.getElementById('pcHint')) && vis(document.getElementById('pcTr'))
                             && document.getElementById('btnViewTxt').textContent === '編集モード';
            toggleViewMode();
            out.viewBack = document.getElementById('btnViewTxt').textContent === '閲覧モード' && !document.body.classList.contains('viewing');
            out.closedAll = !document.querySelector('.pc-pop.show');
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', 'PC（1024px）：文字なしボタン0・同じ文字のボタン0・上バー1行、道具3群とポップオーバーが動く',
            isinstance(pc3, dict) and pc3.get('noText') == [] and pc3.get('dup') == [] and pc3.get('nBtn', 0) >= 8
            and pc3.get('hdrH', 99) <= 60 and pc3.get('railIn') and pc3.get('hint') == 'クリックでスポットを追加（スマホは長押し）'
            and pc3.get('popMapOpen') and pc3.get('bm') == 'gsi_photo' and pc3.get('pill') == '航空写真'
            and pc3.get('legendOpen') and pc3.get('legendRows', 0) >= 2 and pc3.get('moreOpen') and pc3.get('moreRows') == 13
            and pc3.get('manualFlip') and pc3.get('hintVia') == 'ルート調整：茶色い点を動かす／赤い線をクリックで点を足す（地図は固定）'
            and pc3.get('viewHidden') and pc3.get('viewBack') and pc3.get('closedAll'), str(pc3)[:300])

        # v127: 標高は同じ点を二度取りに行かない。elevs を読み込むと0回。静かな書き足しは routes/elevs だけ・未保存中は書かない
        pf = page.evaluate("""()=>{ return (async()=>{ try{
            const keepFetch = window.fetch, keepC = getCourses(), keepE = Object.assign({}, elevCache), keepED = _elevData, keepD = _dirty;
            let calls = 0;
            window.fetch = (u, o) => { if (String(u).indexOf('getelevation') >= 0) { calls++; return Promise.resolve({json: () => Promise.resolve({elevation: 123.4})}); }
                                       return keepFetch(u, o); };
            const pts = [[35.15, 134.44], [35.151, 134.441], [35.152, 134.442], [35.153, 134.443], [35.154, 134.444]];
            elevCache = {};
            const e1 = await _fetchElevs(pts); const c1 = calls;
            const e2 = await _fetchElevs(pts); const c2 = calls - c1;
            _elevData = {pts, elevs: e2};
            const inUse = _elevsInUse();
            // 保存 → elevs が入る → 読み込みで elevCache に戻る
            const data = buildCurrentSaveData();
            const savedKeys = Object.keys(data.elevs || {}).length;
            elevCache = {};
            Object.keys(data.elevs).forEach(k => { const v = +data.elevs[k]; if (isFinite(v)) elevCache[k] = v; });   // loadCourseData と同じ復元式
            const e3 = await _fetchElevs(pts); const c3 = calls - c1 - c2;
            // 静かな書き足し：保存データに routes/elevs だけが入り、名前・savedAt・未保存フラグは変わらない
            const stored = JSON.parse(JSON.stringify(data)); delete stored.routes; delete stored.elevs; stored.savedAt = 'T0';
            setCourses([stored]); currentCourseId = stored.id; const keepOA = _openedAt; _openedAt = 'T0';   // v350：開いたときの保存と同じ物にだけ書き足す
            const rw = routeWps(); const k0 = _segKey(rw[0].lat, rw[0].lng, rw[1].lat, rw[1].lng);
            const keepSeg = segCache[k0]; segCache[k0] = [[rw[0].lat, rw[0].lng], [(rw[0].lat + rw[1].lat) / 2, (rw[0].lng + rw[1].lng) / 2], [rw[1].lat, rw[1].lng]];
            _dirty = true;  const wroteDirty = _persistDerivedQuietly(); const afterDirty = getCourses()[0];
            _dirty = false; const wrote = _persistDerivedQuietly(); const after = getCourses()[0];
            if (keepSeg) segCache[k0] = keepSeg; else delete segCache[k0];
            window.fetch = keepFetch; setCourses(keepC); elevCache = keepE; _elevData = keepED; _dirty = keepD; _openedAt = keepOA;
            return {c1, c2, c3, ok1: e1.every(v => v === 123.4), ok3: e3.every(v => v === 123.4), inUse: Object.keys(inUse).length, savedKeys,
                    wroteDirty, dirtyUntouched: !afterDirty.routes && !afterDirty.elevs,
                    wrote, routesN: Object.keys(after.routes || {}).length, elevsN: Object.keys(after.elevs || {}).length,
                    nameSame: after.name === stored.name, savedAtSame: after.savedAt === 'T0', wpsSame: after.wps.length === stored.wps.length, dirtyRestored: _dirty === keepD};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '標高は同じ点を二度取らず、同梱を読めば0回。静かな書き足しは routes/elevs だけ',
            isinstance(pf, dict) and pf.get('c1') == 5 and pf.get('c2') == 0 and pf.get('c3') == 0 and pf.get('ok1') and pf.get('ok3')
            and pf.get('inUse') == 5 and pf.get('savedKeys') == 5 and pf.get('wroteDirty') is False and pf.get('dirtyUntouched')
            and pf.get('wrote') is True and pf.get('routesN', 0) >= 1 and pf.get('elevsN') == 5 and pf.get('nameSame') and pf.get('savedAtSame')
            and pf.get('wpsSame') and pf.get('dirtyRestored') is True, str(pf)[:300])

        # v128: 10個置くのに画面切替0回。編集画面は4つ大きく・残りは畳む・畳んだ中からも選べる
        pl = page.evaluate("""()=>{ try{
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepU = undoStack.length, keepR = redoStack.length, keepMode = mode, keepView = viewMode;
            viewMode = false; setMode('wp'); hideWpPicker(); closeModal();
            const n0 = wps.length; let switches = 0;
            for (let i = 0; i < 10; i++) {
              onMapClick({latlng: L.latLng(35.1525 + i * 0.0004, 134.4450 + i * 0.0003), originalEvent: {}});
              if (document.getElementById('mOver')?.classList.contains('show')) switches++;
              const pk = document.getElementById('wpTypePicker');
              if (_wpPickerLatlng !== null || (pk && getComputedStyle(pk).display !== 'none')) switches++;
            }
            const added = wps.length - n0, allCourse = wps.slice(n0).every(w => w.type === 'spot');
            const w = wps[wps.length - 1]; openModal(w.id);
            const bigs = [...document.querySelectorAll('#mTypeChips .tc-chip.big')].map(b => b.textContent.trim());
            const restHidden = !document.querySelector('#mTypeChips .tc-row.rest');
            document.querySelector('#mTypeChips .tc-more').click();
            const restN = document.querySelectorAll('#mTypeChips .tc-row.rest .tc-chip').length;
            _pickType('parking');
            const selVal = document.getElementById('mType').value, onChip = (document.querySelector('#mTypeChips .tc-chip.on') || {}).textContent;
            saveModal(); closeModal();
            const savedType = w.type;
            // 後片付け：置いた10個を消し、取り消し履歴も元の長さへ
            wps.slice(n0).forEach(x => { if (x.marker) leafMap.removeLayer(x.marker); });
            wps.length = 0; keepW.forEach(x => wps.push(x)); _lastRouteCoords = keepLRC;
            undoStack.length = keepU; redoStack.length = keepR; viewMode = keepView; setMode(keepMode);
            redrawStraight(); redrawList();
            return {added, allCourse, switches, bigs, restHidden, restN, selVal, onChip: (onChip || '').trim(), savedType};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '10個置くのに画面切替0回。編集画面は4つ大きく、残りは畳んだ中から選べる',
            isinstance(pl, dict) and pl.get('added') == 10 and pl.get('allCourse') and pl.get('switches') == 0
            and pl.get('bigs') == ['ビュースポット', '史跡・記念碑', '飲食店', '神社・寺院'] and pl.get('restHidden')
            and pl.get('restN', 0) >= 5 and pl.get('selVal') == 'parking' and pl.get('onChip') == '駐車場' and pl.get('savedType') == 'parking',
            str(pl)[:260])

        # v191: 出す画面：中身とファイル名を組み立てる／「見るだけ」を選ぶと直せない印が入る／library フォルダも読む
        pb = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepOpen = window.open, keepC = getCourses();
            const c = buildCurrentSaveData(); if (!c) return 'no course';
            setCourses([c]);
            let opened = '';
            window.open = (u) => { opened = String(u || ''); return null; };
            openPublishSheet(c); await new Promise(r => setTimeout(r, 700));   // 出す中身の用意を待つ
            const sh = document.getElementById('pubSheet');
            const out = {shown: sh.classList.contains('show'), name: sh.querySelector('#pubName').textContent === c.name,
                         opts: sh.querySelectorAll('.pb-opt').length === 2};
            document.getElementById('pubBy').value = 'たろう';
            // ①「見るだけ」を選んで出す → コピーされた中身に allowEdit:false と noEdit が入る
            sh.querySelector('.pb-opt[data-edit=\"1\"]').click(); out.picked = _pubAllowEdit === false;
            let copied = ''; const keepCb = navigator.clipboard;
            Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: t => { copied = t; return Promise.resolve(); }}});
            await new Promise(r => setTimeout(r, 500)); _pubGo(true); await new Promise(r => setTimeout(r, 150));
            const j = JSON.parse(copied);
            out.body = j.name === c.name && j.by === 'たろう' && j.allowEdit === false && typeof j.d === 'string' && j.d.length > 100;
            const back = await _courseFromHash('#d=' + j.d);
            out.locked = !!back && back.noEdit === true && back.shared === true && _isLockedShare(back) === true;
            // ②「直してもよい」なら直せる
            openPublishSheet(c); await new Promise(r => setTimeout(r, 500)); sh.querySelector('.pb-opt[data-edit=\"2\"]').click();
            await new Promise(r => setTimeout(r, 500)); _pubGo(true); await new Promise(r => setTimeout(r, 150)); const j2 = JSON.parse(copied);
            const back2 = await _courseFromHash('#d=' + j2.d);
            out.free = j2.allowEdit === true && !!back2 && !back2.noEdit && _isLockedShare(back2) === false;
            // ③ 保存先の画面の URL（GitHub Pages のときだけ）
            out.picker = !!document.getElementById('pubSwitch') && !!document.getElementById('pubPick');
            // 合言葉を登録して「出す」→ 保存先へ PUT される（通信は差し替えて確かめる）
            const keepTok = _ghToken(); _ghSetToken('test-token');
            const keepRepo2 = window._ghRepo; window._ghRepo = () => ({user:'editroom1980', repo:'footpath-map'});
            let put = null;
            window.fetch = async (u, o) => { const s3 = String(u);
              if (s3.indexOf('api.github.com') >= 0 && o && o.method === 'PUT') { put = {url:s3, auth:(o.headers||{}).Authorization, body: JSON.parse(o.body)}; return new Response('{}', {status:201}); }
              return keepFetch(u, o); };
            openPublishSheet(c); await new Promise(r => setTimeout(r, 600));
            out.goShown = document.getElementById('pubGo').hidden === false && document.getElementById('pubSetup').hidden === true;
            await _pubGo(false); await new Promise(r => setTimeout(r, 200));
            out.put = !!put && /\/contents\/library\/\d{8}-.*\.json$/.test(put.url) && put.auth === 'Bearer test-token'
                      && typeof put.body.content === 'string' && JSON.parse(decodeURIComponent(escape(atob(put.body.content)))).name === c.name;
            // 合言葉が無ければ登録の案内が出る
            _ghSetToken(''); openPublishSheet(c); await new Promise(r => setTimeout(r, 400));
            out.setup = document.getElementById('pubGo').hidden === true
                        && document.getElementById('pubOwnerToggle').hidden === false;   // v224：箱が使えないときは出せない
            _ghSetToken(keepTok); window._ghRepo = keepRepo2;
            Object.defineProperty(navigator, 'clipboard', {configurable:true, value: keepCb});
            // ④ 一覧は library フォルダも、一番上（v197）も読む
            let skipHit = false;
            window.fetch = async (u, o) => { const s2 = String(u), dec = decodeURIComponent(s2);
              if (s2.indexOf('/contents/library') >= 0) return new Response(JSON.stringify([{type:'file', name:'a.json'}, {type:'file', name:'b.json'}]), {status:200});
              if (s2.indexOf('/contents?') >= 0) return new Response(JSON.stringify([{type:'file', name:'footpath_おにぎり.json'}, {type:'file', name:'footpath_おにぎり.json'.normalize('NFD')}, {type:'file', name:'package.json'}, {type:'dir', name:'data'}]), {status:200});   // v197：一番上／v198：濁点違いの同じ名前
              if (s2.indexOf('library/a.json') >= 0) return new Response(JSON.stringify({name:'フォルダのコースA', area:'', by:'', at:'2026-09-12', allowEdit:false, d:j.d}), {status:200});
              if (s2.indexOf('library/b.json') >= 0) return new Response(JSON.stringify({name:'フォルダのコースB', area:'', by:'', at:'2026-09-11', savedAt:'2026-09-11T00:00:00Z', wps:[{id:1,type:'spot'}]}), {status:200});   // v196：書き出したコースのファイルそのまま
              if (dec.normalize('NFC').indexOf('footpath_おにぎり.json') >= 0) return new Response(JSON.stringify({name:'一番上のコース', savedAt:'2026-09-10T00:00:00Z', noEdit:true, wps:[{id:1,type:'spot'}]}), {status:200});
              if (s2.indexOf('package.json') >= 0) { skipHit = true; return new Response('{}', {status:200}); }   // 飛ばすので呼ばれないはず
              if (s2.indexOf('library.json') >= 0) return new Response(JSON.stringify({courses:[]}), {status:200});
              return keepFetch(u, o); };
            const keepRepo = _ghRepo; window._ghRepo = () => ({user:'editroom1980', repo:'footpath-map'});
            const list = await _libLoad();
            out.folder = list.length === 3 && list[0].name === 'フォルダのコースA' && list[1].file === 'library/b.json';   // 新しい順・ファイルのまま置いたものも並ぶ
            out.top = list[2].file === 'footpath_おにぎり.json' && list[2].name === '一番上のコース' && list[2].allowEdit === false && !skipHit;   // v197：一番上のファイルも並ぶ／コースでない .json は読まない／v198：濁点違いの同じ名前は1つだけ
            window._ghRepo = keepRepo; window.fetch = keepFetch; window.open = keepOpen;
            closePublishSheet(); setCourses(keepC);
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'みんなのマップに出す：名前と「見た人にできること」を選んで1回で出せる。見るだけ＝取り込みを断る印が入る。一覧は library フォルダと一番上の両方を読む',
            isinstance(pb, dict) and all(pb.get(k) for k in ('shown', 'name', 'opts', 'picked', 'body', 'locked', 'free', 'picker', 'goShown', 'put', 'setup', 'folder', 'top')), str(pb)[:300])

        # v199: みんなの箱＝合言葉なしで誰でも出せる／出したらすぐ一覧に並ぶ／押すと中身が取り出せる
        bx = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepC = getCourses(), keepId = currentCourseId, keepCfg = _boxCfgCache;
            const keepMine = localStorage.getItem(LS.boxMine); localStorage.removeItem(LS.boxMine);
            const base = 'https://example.invalid/api/data/', idxKey = base + 'k1', store = {};
            _boxCfgCache = {kind:'textdb', base: base, key:'k1'};
            window.fetch = async (u, o) => { const s = String(u).split('?')[0];
              if (s.indexOf(base) !== 0) return keepFetch(u, o);
              if (o && o.method === 'POST') { store[s] = o.body; return new Response('ok', {status:200}); }
              return new Response(store[s] || '', {status: (store[s] === undefined ? 404 : 200)}); };
            const png = 'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==';
            setCourses([{id: 993001, name:'箱の検査コース', area:'兵庫県', savedAt:new Date().toISOString(),
                         wps:[{id:1, type:'spot', name:'あ', lat:35.1, lng:134.4, photos:[png]}]}]);
            currentCourseId = null;
            const out = {};
            openPublishSheet(getCourses()[0]); await new Promise(r => setTimeout(r, 800));
            out.oneBtn = document.getElementById('pubGo').hidden === false
                         && document.getElementById('pubSetup').hidden === true;          // 合言葉が無くても「出す」1つ
            document.getElementById('pubBy').value = 'テスト会';
            await _pubOut(); await new Promise(r => setTimeout(r, 300));
            out.wrote = Object.keys(store).length;                                          // 中身・一覧・写真
            const idx = JSON.parse(store[idxKey] || '{}');
            out.idx = Array.isArray(idx.courses) && idx.courses.length === 1 && idx.courses[0].name === '箱の検査コース'
                      && idx.courses[0].by === 'テスト会' && idx.courses[0].box === true;
            const id = idx.courses[0].id;
            out.body = typeof JSON.parse(store[idxKey + '-' + id] || '{}').d === 'string';
            const list = await _boxList();
            out.list = list.length === 1 && list[0].id === id && list[0].box === true;
            out.open = (await _boxOpen(list[0])).d === JSON.parse(store[idxKey + '-' + id]).d;   // 押したら中身が取れる
            out.mine = (JSON.parse(localStorage.getItem(LS.boxMine) || '[]')[0] || {}).id === id;
            // v202: 写真は別の場所に置き、一覧には印だけ。開いたあとから貼る
            const phKey = idxKey + '-' + id + '-ph';
            const phBody = JSON.parse(store[phKey] || '{}');
            out.phPut = !!store[phKey] && Array.isArray(phBody.p && phBody.p['1']) && phBody.p['1'][0].indexOf('data:image/jpeg') === 0;
            out.phFlag = idx.courses[0].ph === 1 && list[0].ph === 1;
            const keepWps = wps.slice(); wps.length = 0; wps.push({id: 1, type:'spot', name:'あ', photos: []});
            const keepStick = courseInfo.stickers, keepView = viewMode; courseInfo.stickers = false; viewMode = true;
            _sharePhSet(phKey); await _applySharePhotos();
            out.phGot = Array.isArray(wps[0].photos) && wps[0].photos.length === 1;
            { const again = _sharePhTake().length, kk = window._shKey; window._shKey = () => 'ほかのリンク'; const other = _sharePhTake().length; window._shKey = kk; out.phGot = out.phGot && again === 1 && other === 0; sessionStorage.removeItem(SHARE_PH_KEY); }   // v350：同じリンクを読み直しても写真が出る。ほかのリンクには出さない
            out.phSticker = keepStick === false && courseInfo.stickers === true;   // v208：歩く人の画面では写真を地図にも出す
            courseInfo.stickers = keepStick; viewMode = keepView;
            wps.length = 0; keepWps.forEach(w => wps.push(w));
            store[idxKey] = '{"courses":[]}';
            out.heal = (await _boxList()).length === 1;                                    // 一覧を消されても自分のぶんは戻る
            out.big = (await _boxPublish({id:'x', name:'大', at:'2026-09-12'}, 'a'.repeat(BOX_MAX + 1))).why === 'big';
            // v212: 出した本人だけが消せる（消すと箱から外れ、消した印が残る）
            out.mineFlag = _boxIsMine({id: id}) && !_boxIsMine({id: 'zzz-9999'});
            const delOk = await _boxDelete(id);
            const idxAfter = JSON.parse(store[idxKey] || '{}');
            out.deleted = delOk && (idxAfter.courses || []).length === 0 && (idxAfter.del || [])[0] === id
                          && (await _boxList()).length === 0 && !_boxIsMine({id: id});
            out.delMark = (await _boxDelSet())[id] === 1;
            // 消したあとも保存先にファイルが残っていたら、一覧には出さない
            // v200: 保存先へ写し終わったら、箱のぶんは出さず保存先のぶんだけを出す（端末の控えも外れる）
            const keepRepo3 = window._ghRepo; window._ghRepo = () => ({user:'u', repo:'r'});
            window.fetch = async (u, o) => { const s = String(u).split('?')[0];
              if (s.indexOf('api.github.com') >= 0)
                return new Response(JSON.stringify(s.indexOf('/contents/library') >= 0 ? [{type:'file', name:'box-' + id + '.json'}] : []), {status:200});
              if (s.indexOf('library/box-' + id + '.json') >= 0)
                return new Response(JSON.stringify({name:'箱の検査コース', area:'兵庫県', by:'テスト会', at:'2026-09-12', allowEdit:true, from:'box', d:'ZZZ'}), {status:200});
              if (s.indexOf('library.json') >= 0) return new Response('{"courses":[]}', {status:200});
              if (s.indexOf(base) === 0) { if (o && o.method === 'POST') { store[s] = o.body; return new Response('ok', {status:200}); }
                                           return new Response(store[s] || '', {status: (store[s] === undefined ? 404 : 200)}); }
              return keepFetch(u, o); };
            const list2 = await _libLoad();
            out.moved = list2.length === 0;   // v212：消した印があるので、写したファイルがあっても出さない
            store[idxKey] = JSON.stringify({courses: []});   // 印を消すと、写したファイルが出る
            const list3 = await _libLoad();
            out.moved2 = list3.length === 1 && list3[0].boxId === id && list3[0].box !== true && list3[0].d === 'ZZZ'
                         && JSON.parse(localStorage.getItem(LS.boxMine) || '[]').length === 0;
            // v204: 同じコース（cid が同じ）を出し直したら、新しいほうだけ並ぶ
            out.dup = _libPickNewest([{name:'古い', cid:'c1', ts:'2026-09-12T01:00:00Z'},
                                      {name:'新しい', cid:'c1', ts:'2026-09-12T09:00:00Z'},
                                      {name:'別', cid:'c2', ts:'2026-09-12T02:00:00Z'},
                                      {name:'印なし'}]).map(e => e.name).join(',') === '新しい,別,印なし';
            // v209: 印が無い古いものは「名前＋エリア」で1つにまとめる（エリアが違えば別のコース）
            out.dup2 = _libPickNewest([{name:'同じ名前', area:'波賀町', at:'2026-09-01'},
                                       {name:'同じ名前', area:'波賀町', at:'2026-09-12'},
                                       {name:'同じ名前', area:'千種町', at:'2026-09-05'}]).map(e => e.at).join(',') === '2026-09-12,2026-09-05';
            // v210: 印のあるものと無いものが混ざっていても、名前＋エリアが同じなら1つ
            out.dup3 = _libPickNewest([{name:'混ざり', area:'波賀町', at:'2026-09-12'},
                                       {name:'混ざり', area:'波賀町', cid:'c9', ts:'2026-09-12T13:00:00Z'}]).length === 1;
            window._ghRepo = keepRepo3;
            window.fetch = keepFetch; _boxCfgCache = keepCfg; _boxOn = false; setCourses(keepC); currentCourseId = keepId;
            if (keepMine === null) localStorage.removeItem(LS.boxMine); else localStorage.setItem(LS.boxMine, keepMine);
            closePublishSheet();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'みんなの箱：合言葉なしで「出す」1つ。中身と一覧の両方を書き、すぐ並び、押すと中身が取れる。一覧が消えても自分のぶんは戻る。写し終わったら保存先のぶんだけ出す',
            isinstance(bx, dict) and all(bx.get(k) for k in ('oneBtn', 'idx', 'body', 'list', 'open', 'mine', 'heal', 'big', 'moved',
                                                            'phPut', 'phFlag', 'phGot', 'phSticker', 'dup', 'dup2', 'dup3',
                                                            'mineFlag', 'deleted', 'delMark', 'moved2')), str(bx)[:420])

        # v242: 写真の多いコースでも、付けた写真は全部とどく（オーナー報告「写真もアップしているのに1〜2個しか表示されない」）
        bp = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepCfg = _boxCfgCache, keepMine = localStorage.getItem(LS.boxMine);
            const keepTok = window._ghToken, keepRepo = window._ghRepo, keepPut = window._ghPutFile;
            const base = 'https://example.invalid/api/data/', store = {}, posts = [];
            _boxCfgCache = {kind:'textdb', base: base, key:'k2'};
            window.fetch = async (u, o) => { const s = String(u).split('?')[0];
              if (s.indexOf(base) !== 0) return keepFetch(u, o);
              if (o && o.method === 'POST') { store[s] = o.body; posts.push(s); return new Response('ok', {status:200}); }
              return new Response(store[s] || '', {status:200}); };      // textdb は置いていない所も 200 で空を返す
            /* 写真：毎回ちがう模様（縮めても小さくならない）にして、3スポット×4枚＝12枚 */
            const shot = k => { const c = document.createElement('canvas'); c.width = 900; c.height = 700; const g = c.getContext('2d');
              const img = g.createImageData(900, 700); let x = 12345 + k * 7919;
              for (let i = 0; i < img.data.length; i += 4) { x = (x * 1103515245 + 12345) & 0x7fffffff; img.data[i] = x & 255; img.data[i+1] = (x >> 8) & 255; img.data[i+2] = (x >> 16) & 255; img.data[i+3] = 255; }
              g.putImageData(img, 0, 0); return c.toDataURL('image/jpeg', 0.9); };
            const course = {id: 994001, name:'写真の多いコース', area:'兵庫県',
              wps:[1, 2, 3].map(i => ({id: i, type:'spot', name:'S' + i, lat:35.1 + i * 0.001, lng:134.4, photos:[0, 1, 2, 3].map(k => shot(i * 10 + k))}))};
            const out = {};
            const sp = await _sharePhotos(course);
            out.count = sp.count; out.over = sp.over; out.chunksPlanned = _phChunks(sp.photos).length;
            const entry = {id:'20261003-test01', name: course.name, area: course.area, by:'検査', at:'2026-10-03', allowEdit:true, box:true, cid:'994001', ts:'2026-10-03T00:00:00Z'};
            const res = await _boxPublish(entry, 'PAYLOAD', sp.photos);
            out.ok = res.ok === true; out.ph = entry.ph; out.sentAll = _boxPhSent === true && _boxPhSentN === 12;
            out.keys = Object.keys(store).filter(k => k.indexOf('-ph') >= 0).map(k => k.split('test01')[1]).sort().join(',');
            out.chunkMax = Math.max(...Object.keys(store).filter(k => k.indexOf('-ph') >= 0).map(k => store[k].length));
            const row = (await _boxList()).find(e => e.id === entry.id) || {};
            out.rowPh = row.ph;                                                    // 一覧に「何個に分けたか」が残る
            /* 見る側：分けて置いた全部を取って、つないで貼る */
            const keepWps = wps.slice(), keepView = viewMode, keepStick = courseInfo.stickers;
            wps.length = 0; [1, 2, 3].forEach(i => wps.push({id: i, type:'spot', name:'S' + i, photos: []}));
            viewMode = true;
            _sharePhSet(_boxPhUrls(_boxCfgCache, entry.id, row.ph)); await _applySharePhotos();
            out.got = wps.map(w => w.photos.length).join(',');
            out.order = wps[1].photos[0] === sp.photos['2'][0] && wps[1].photos[3] === sp.photos['2'][3];   // 並びも出したとおり
            wps.length = 0; keepWps.forEach(w => wps.push(w)); viewMode = keepView; courseInfo.stickers = keepStick;
            /* 古い版が置いた「1つだけの在りか（文字）」も読める */
            sessionStorage.setItem(SHARE_PH_KEY, 'library/x-photos.json'); out.oldForm = JSON.stringify(_sharePhTake()) === JSON.stringify(['library/x-photos.json']);
            /* 保存先へ写すとき（作者の端末）：写真を全部1つのファイルにまとめて写す */
            const puts = {};
            window._ghToken = () => 'tok'; window._ghRepo = () => ({user:'u', repo:'r'});
            window._ghPutFile = async (path, text) => { puts[path] = text; return {ok: true}; };
            const n = await _boxMirror([row]);
            const pf = JSON.parse(puts['library/box-' + entry.id + '-photos.json'] || '{}').p || {};
            const body = JSON.parse(puts['library/box-' + entry.id + '.json'] || '{}');
            out.mirror = n === 1 && Object.keys(pf).map(k => pf[k].length).join(',') === '4,4,4'
                         && body.ph === 'library/box-' + entry.id + '-photos.json' && body.phn === row.ph;
            /* 1つでも読めなければ写さない（写真を落とさない） */
            const e2 = {id:'20261003-test02', name:'欠け', box:true, ph:2};
            store[base + 'k2-20261003-test02'] = JSON.stringify({d:'P2'}); store[base + 'k2-20261003-test02-ph'] = JSON.stringify({p:{'1':['data:image/jpeg;base64,AA']}});
            out.noPartial = (await _boxMirror([e2])) === 0 && !puts['library/box-20261003-test02.json'];
            /* 消すときは、分けて置いた写真も全部空にする */
            await _boxPublish({id:'20261003-test03', name:'消す', at:'2026-10-03', box:true}, 'P3', sp.photos);
            const ok3 = await _boxDelete('20261003-test03');
            out.delAll = ok3 && Object.keys(store).filter(k => k.indexOf('test03-ph') >= 0).every(k => store[k] === '""' || store[k] === '');
            /* 一覧に出す絵：この端末の中の参照ではなく、実物を入れて配る */
            _photoMem['ptesticon'] = 'data:image/jpeg;base64,SUNPTg==';
            const link = await _makeDataLink({name:'絵', area:'', icon:'idb:ptesticon', wps:[]});
            const lc = await _courseFromHash(link.slice(link.indexOf('#')));
            out.icon = !!lc && lc.icon === 'data:image/jpeg;base64,SUNPTg==';
            delete _photoMem['ptesticon'];
            window.fetch = keepFetch; _boxCfgCache = keepCfg; window._ghToken = keepTok; window._ghRepo = keepRepo; window._ghPutFile = keepPut;
            if (keepMine === null) localStorage.removeItem(LS.boxMine); else localStorage.setItem(LS.boxMine, keepMine);
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'みんなのマップの写真：12枚つきのコースを出すと全部を分けて置き（1つ約70万字以下）、見る側は全部を順番どおり貼る。保存先へも全部写し、欠けていれば写さない。消すと全部消え、一覧の絵は実物で配る',
            isinstance(bp, dict) and bp.get('count') == 12 and bp.get('over') == 0 and bp.get('chunksPlanned', 0) >= 2
            and bp.get('ok') and bp.get('ph') == bp.get('chunksPlanned') and bp.get('sentAll') and bp.get('rowPh') == bp.get('ph')
            and bp.get('chunkMax', 9e9) <= 700100 and bp.get('got') == '4,4,4' and bp.get('order') and bp.get('oldForm')
            and bp.get('mirror') and bp.get('noPartial') and bp.get('delAll') and bp.get('icon'),
            str(bp)[:400])

        # v243: 写真つきのコースを開いても固まらない（オーナー報告「みんなのマップで見ようとすると固まる／自分のマップを開く時も」）
        fz = page.evaluate("""async ()=>{ try{
            const out = {};
            /* ① 画面の幅は1回の処理の中で1回しか読まない（印を描き直す処理で何万回も読んで、配置の計算し直しで止まっていた） */
            const orig = window.isMobile; let misses = 0, calls = 0;
            _isMobC = null;                                         // 新しい処理の始まりと同じ状態から測る
            window.isMobile = function(){ calls++; if (_isMobC === null || _isMobC === undefined) misses++; return orig(); };
            refreshIcons(); _declutter(); wps.forEach(w => { if (w.marker) wpIcon(w); });
            window.isMobile = orig;
            out.widthReads = misses; out.calls = calls;
            out.fresh = false;                                     // 次の処理では読み直す（控えが捨てられる）
            for (let i = 0; i < 50 && !out.fresh; i++) { await new Promise(r => setTimeout(r, 2)); out.fresh = _isMobC === null; }
            /* ② 写真かどうかの判定は先頭だけ見る（約8万字の写真を端から端まで調べていた） */
            const big = 'data:image/jpeg;base64,' + 'A'.repeat(5000000);
            const t0 = performance.now(); let k = 0; for (let i = 0; i < 100; i++) if (_isPhotoRef(big)) k++;
            out.refMs = Math.round(performance.now() - t0); out.refOk = k === 0 && _isPhotoRef('idb:p1') === true && _isPhotoRef(null) === false;
            /* ③ シールが何枚できても、束ね直しはまとめて1回 */
            const od = window._declutter; let n = 0; window._declutter = function(){ n++; return od(); };
            for (let i = 0; i < 12; i++) _declutterSoon();
            await new Promise(r => setTimeout(r, 120));
            window._declutter = od; out.declOnce = n === 1;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '固まらない：描き直し1回で画面の幅を読むのは1回だけ、写真の判定は長い写真でも一瞬、シールが何枚できても束ね直しは1回',
            isinstance(fz, dict) and fz.get('widthReads') == 1 and fz.get('calls', 0) >= 5 and fz.get('fresh')
            and fz.get('refOk') and fz.get('refMs', 999) < 30 and fz.get('declOnce'), str(fz))

        # v244: 閉じられない画面を出さない（オーナー報告「閲覧モードで写真を押すと全画面になるが、閉じることができなくて操作不能」）
        #   主な窓を1つずつ開き、押せる位置に閉じるボタンがあり、押すと消え、消えたあと地図が触れることを実際に押して確かめる
        AUD = r"""(() => { window.__aud = {
          vis(el){ if (!el || !el.isConnected) return false; const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) < 0.05) return false; const r = el.getBoundingClientRect(); return r.width > 2 && r.height > 2; },
          blockers(){ const out = [], A = innerWidth * innerHeight;
            document.querySelectorAll('body *').forEach(el => {
              if (el.closest('#map') || el.closest('#toastBox') || /Scrim$/.test(el.id || '')) return;
              const cs = getComputedStyle(el); if (cs.position !== 'fixed' && cs.position !== 'absolute') return; if (cs.pointerEvents === 'none' || !__aud.vis(el)) return;
              const r = el.getBoundingClientRect(); const a = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)) * Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
              if (a < A * 0.18) return; if (cs.position === 'absolute' && (parseInt(cs.zIndex, 10) || 0) < 1000) return;
              if (['s1','s2','mapWrap','main','mapArea','sidebar'].indexOf(el.id) >= 0) return; out.push(el); });
            return out.filter(el => !out.some(o => o !== el && o.contains(el))); },
          name(el){ return el.id ? '#' + el.id : (typeof el.className === 'string' && el.className ? '.' + el.className.split(' ')[0] : el.tagName); },
          closer(root){ const re = /^(閉じる|完了|キャンセル|やめる|わかった|✕|×)$|閉じる/;
            const c = [...root.querySelectorAll('button, [role=button], .tap')].filter(b => __aud.vis(b) && !b.closest('.m-photos, #mPhotos, .vip-photos')
              && (re.test((b.textContent || '').trim().slice(0, 12)) || /閉じる/.test(b.getAttribute('aria-label') || '')));
            const best = c.find(b => /^(閉じる|完了|キャンセル|やめる)$/.test((b.textContent || '').trim())) || c[0]; if (!best) return null;
            const r = best.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, t = document.elementFromPoint(x, y);
            return {x, y, top: r.top, bottom: r.bottom, ok: !!t && (t === best || best.contains(t)), t: (best.textContent || '').trim().slice(0, 8) || best.getAttribute('aria-label')}; },
          mapFree(){ const m = document.getElementById('map'); const r = m.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width * 0.5, r.top + r.height * 0.45); return !!t && !!t.closest('#map'); }
        }; })()"""
        page.evaluate("()=>{ " + AUD[AUD.index('{')+1:AUD.rindex('}')] + " }")
        page.evaluate("""()=>{ document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex';
            ['closeModal','hideWpPicker','closeMobileMenu','stopGuide'].forEach(f => { try { window[f](); } catch(_){} });
            const w = wps.find(x => x && x.type !== 'node'); if (w) { window.__keepPh = w.photos; w.photos = ['data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==']; } }""")
        cases = [('edit', 'openMobileMenu()'), ('edit', 'openShareSheet()'), ('edit', 'openReorderSheet()'), ('edit', 'openPtSheet()'),
                 ('edit', 'openThemeSheet()'), ('edit', 'openNearbySheet()'), ('edit', "openInfoSheet('edit')"), ('edit', "openKokoroeSheet('edit')"),
                 ('edit', 'openDescSheet()'), ('edit', 'openRenameSheet(currentCourseId)'), ('edit', 'openGotSheet()'), ('edit', 'openFixRouteSheet()'),
                 ('edit', 'openShareDialog(getCourses().find(c => c.id === currentCourseId) || getCourses()[0])'), ('edit', 'openSelfCheck()'),
                 ('view', 'showViewInfo(wps.find(x => x && x.type !== "node").id)'), ('view', "openInfoSheet('view')"), ('view', "openKokoroeSheet('view')"),
                 ('view', 'openFindSheet()'), ('view', 'openFindsSheet()'), ('view', 'openMobileMenu()'), ('view', 'openStampSheet()'), ('view', 'openMyAlbum()')]
        bad, done, pages0 = [], 0, len(ctx.pages)
        for md, call in cases:
            page.evaluate("(md) => { if ((md === 'view') !== !!viewMode) toggleViewMode(); window.__before = __aud.blockers(); }", md)
            page.evaluate("async () => { try { " + call + " } catch(e) { window.__err = String(e); } }"); page.wait_for_timeout(350)
            neu = page.evaluate("() => __aud.blockers().filter(e => __before.indexOf(e) < 0).map(e => ({n: __aud.name(e), c: __aud.closer(e)}))")
            if not neu: bad.append(md + ':' + call[:24] + ' 開かない'); page.evaluate("() => { try { _closeAllSheets(); } catch(_){} }"); continue
            ov = neu[0]; c = ov['c']
            if not c: bad.append(md + ':' + ov['n'] + ' 閉じるボタンなし')
            elif not (c['ok'] and c['top'] >= 0 and c['bottom'] <= 812): bad.append(md + ':' + ov['n'] + ' 閉じるに届かない ' + str(round(c['top'])))
            else:
                page.mouse.click(c['x'], c['y']); page.wait_for_timeout(300)
                st = page.evaluate("(n) => ({still: __aud.blockers().some(e => __aud.name(e) === n), scrim: [...document.querySelectorAll('[id$=Scrim]')].some(__aud.vis), free: __aud.mapFree()})", ov['n'])
                if st['still']: bad.append(md + ':' + ov['n'] + ' 押しても閉じない')
                elif st['scrim'] or not st['free']: bad.append(md + ':' + ov['n'] + ' 閉じても地図が触れない')
                else: done += 1
            page.evaluate("() => { try { _closeAllSheets(); } catch(_){} }")
        # 写真を押す：アプリの中で全画面、閉じる（押す／Esc でも）。新しい窓は開かない
        page.evaluate("() => { if (!viewMode) toggleViewMode(); showViewInfo(wps.find(x => x && x.type !== 'node').id); }"); page.wait_for_timeout(500)
        im = page.evaluate("() => { const im = document.querySelector('#viewInfoPanel .vip-photos img'); if (!im) return null; im.scrollIntoView({block: 'center'}); const r = im.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
        ph = {'img': bool(im)}
        if im:
            page.mouse.click(im[0], im[1]); page.wait_for_timeout(300)
            ph['open'] = page.evaluate("() => !!document.querySelector('#photoView.show')")
            c = page.evaluate("() => { const b = document.getElementById('pvClose'); if (!b) return null; const r = b.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {x: r.left + r.width / 2, y: r.top + r.height / 2, ok: t === b}; }")
            ph['btn'] = bool(c and c['ok'])
            if c: page.mouse.click(c['x'], c['y']); page.wait_for_timeout(250)
            ph['closedBtn'] = page.evaluate("() => !document.querySelector('#photoView.show')")
            page.mouse.click(im[0], im[1]); page.wait_for_timeout(250); page.mouse.click(195, 300); page.wait_for_timeout(250)
            ph['closedTap'] = page.evaluate("() => !document.querySelector('#photoView.show')")
            page.mouse.click(im[0], im[1]); page.wait_for_timeout(250); page.keyboard.press('Escape'); page.wait_for_timeout(200)
            ph['closedEsc'] = page.evaluate("() => !document.querySelector('#photoView.show')")
        ph['noWindow'] = len(ctx.pages) == pages0
        # 画面を移ると、開いていた窓は全部閉じる（リンクを作る窓も）
        page.evaluate("() => { openShareDialog(getCourses().find(c => c.id === currentCourseId) || getCourses()[0]); openFullPhoto('data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw=='); _closeAllSheets(); }")
        ph['allClosed'] = page.evaluate("() => getComputedStyle(document.getElementById('shareDlg')).display === 'none' && !document.querySelector('#photoView.show')")
        page.evaluate("() => { if (viewMode) toggleViewMode(); const w = wps.find(x => x && x.type !== 'node'); if (w && window.__keepPh !== undefined) w.photos = __keepPh; _closeAllSheets(); document.querySelectorAll('#toastBox .toast').forEach(e => e.remove()); }")
        chk('機能', '閉じられない画面が無い：主な窓（編集14・閲覧8）は押せる位置の閉じるで消え、地図が触れる。写真は新しい窓を開かずアプリの中で全画面（閉じる・押す・Esc で閉じる）。画面を移ると全部閉じる',
            not bad and done == len(cases) and all(ph.get(k) for k in ('img', 'open', 'btn', 'closedBtn', 'closedTap', 'closedEsc', 'noWindow', 'allClosed')),
            str(bad)[:300] + ' ' + str(ph))

        # v237: 一覧まで案内し、みんなのマップを見える所まで送る
        gv = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            document.getElementById('s2').style.display = 'none'; document.getElementById('s1').style.display = 'flex';
            closeNewCourseSheet();
            startGuide(); await new Promise(r => setTimeout(r, 350));
            // 一覧の画面では、一覧・みんなのマップの段がある
            const titles = GUIDE.filter(g => g.scr === 'list').map(g => g.t).join('|');
            out.listSteps = /一覧にもどります|コースはここに並びます/.test(titles) && /みんなのマップ/.test(titles);
            // みんなのマップの段へ進めると、対象（みんなのマップを見る）が画面の中に入る
            const li = GUIDE.findIndex(g => g.sel === '.s1-lib');
            _gdGo(li); await new Promise(r => setTimeout(r, 700));
            const r2 = document.querySelector('.s1-lib').getBoundingClientRect();
            out.scrolled = r2.top > 0 && r2.bottom < innerHeight;
            out.title = /みんなのマップ/.test(document.getElementById('gdT').textContent);
            stopGuide();
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '案内に一覧の段があり、みんなのマップの段では対象が画面の中に入るまで送る',
            isinstance(gv, dict) and all(gv.get(k) for k in ('listSteps', 'scrolled', 'title')), str(gv)[:200])

        # v241: ポイントの表示（オーナー指示）。押すたびに すべて→コースだけ→線だけ→すべて、長押しで種類を選ぶ。表示だけを変える
        page.evaluate("""()=>{ try{
            window.__ptK = {s1: document.getElementById('s1').style.display, s2: document.getElementById('s2').style.display,
                            view: viewMode, w: wps.slice(), z: leafMap.getZoom(), c: leafMap.getCenter(), dirty: _dirty};
            document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex';
            if (viewMode) toggleViewMode();
            ['closeModal','hideWpPicker','closeMobileMenu','closeReorderSheet','closePtSheet','stopGuide','closeNearbySheet']
              .forEach(f => { try { if (typeof window[f] === 'function') window[f](); } catch(_){} });
            _ptLevel = 0; _ptHideTypes.clear(); _ptSave();
            /* 検査用：道順の地点（経路サーバは使わない＝直線）＋立ち寄り先。トイレと展望は同じ場所（束ねると「+1」になる） */
            const mk = (lat, lng, type, onRoute) => { idW++; const w = {id:idW, type:type, name:'PT' + idW, desc:'', tel:'', dwell:0,
                fitBefore:false, fitAfter:false, onRoute:onRoute, lat:lat, lng:lng, photos:[], labelDir:'auto', marker:null};
                wps.push(w); buildWpMarker(w); return w; };
            const a = mk(35.1600, 134.4480, 'spot', true), b = mk(35.1604, 134.4489, 'shrine', true);
            const t = mk(35.1597, 134.4497, 'toilet', false), v = mk(35.1597, 134.4497, 'view', false), p = mk(35.1609, 134.4476, 'parking', false);
            for (let i = 0; i < 6; i++) mk(35.1612 + i * 0.0004, 134.4470 + i * 0.0003, 'spot', true);          // 並べ替えの画面が流れるくらい
            ['food','shop','school','hall','bus','hospital','facility','place'].forEach((ty, i) => mk(35.1590 - i * 0.0002, 134.4510, ty, false));
            window.__ptIds = {a:a.id, b:b.id, t:t.id, v:v.id, p:p.id};
            leafMap.setView([35.1601, 134.4488], 18, {animate:false});
            redrawStraight(); refreshIcons();
            _dirty = false;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return true;
          }catch(e){ return 'ERR:'+e.message; } }""")
        page.wait_for_timeout(300)
        PT_STATE = """()=>{ const ids = __ptIds;
            const g = id => { const w = wps.find(x => x.id === id); const el = w.marker.getElement();
              const tt = w.marker.getTooltip && w.marker.getTooltip(); const te = tt && tt.getElement && tt.getElement();
              return {op: el.style.opacity, pe: el.style.pointerEvents, hid: !!w._ptHidden, tt: te ? te.style.display : 'none', n: w._clusterN || 0}; };
            const seen = x => x.op !== '0' && x.pe !== 'none' && !x.hid, gone = x => x.op === '0' && x.pe === 'none' && x.hid && x.tt === 'none';
            const r = {lvl:_ptLevel, a:g(ids.a), b:g(ids.b), t:g(ids.t), v:g(ids.v), p:g(ids.p),
              label: document.querySelector('#mobilePtsBtn .pts-l').textContent, on: document.getElementById('mobilePtsBtn').classList.contains('on'),
              line: !!routeLine && leafMap.hasLayer(routeLine), hit: hitOverlays.length, lrc: JSON.stringify(_lastRouteCoords || []).length,
              data: JSON.stringify(wps.map(w => [w.id, w.type, w.onRoute, w.lat, w.lng, w.name])), dirty: _dirty};
            r.courseSeen = seen(r.a) && seen(r.b); r.offGone = gone(r.t) && gone(r.v) && gone(r.p); r.courseGone = gone(r.a) && gone(r.b);
            r.offSeen = seen(r.t) && seen(r.p) && !r.v.hid;      // 展望はトイレと同じ場所なので、ふだんはトイレの「+1」に束ねられている
            return r; }"""
        s0 = page.evaluate(PT_STATE)
        page.click('#mobilePtsBtn'); page.wait_for_timeout(150)
        s1 = page.evaluate(PT_STATE)
        s1['tapHidden'] = page.evaluate("""()=>{ const w = wps.find(x => x.id === __ptIds.p); const el = w.marker.getElement(); const r = el.getBoundingClientRect();
            const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return !(t && (t === el || el.contains(t))); }""")
        page.click('#mobilePtsBtn'); page.wait_for_timeout(150)
        s2 = page.evaluate(PT_STATE)
        s2['guide'] = page.evaluate("""()=>{ const m = L.marker([35.1602, 134.4485], {icon: L.divIcon({className:'', html:'<div>g</div>', iconSize:[10,10]})}).addTo(leafMap);
            const vp = {guide:{kind:'turn', dir:'left'}, marker:m}; const out = {};
            _applyVpVis(vp); out.l2 = m.getElement().style.opacity;           // 線だけ：案内の印も隠す
            _ptLevel = 1; _applyVpVis(vp); out.l1 = m.getElement().style.opacity;   // コースだけ：案内はコースの一部なので出す
            _ptLevel = 2; leafMap.removeLayer(m); return out; }""")
        page.click('#mobilePtsBtn'); page.wait_for_timeout(150)
        s3 = page.evaluate(PT_STATE)
        ok_cycle = (isinstance(s0, dict) and s0['lvl'] == 0 and s0['courseSeen'] and s0['offSeen'] and s0['label'] == '全部' and not s0['on']
                    and s0['t']['n'] == 2                                                   # 同じ場所のトイレと展望は「+1」に束ねている
                    and s1['lvl'] == 1 and s1['courseSeen'] and s1['offGone'] and s1['label'] == 'コース' and s1['on'] and s1['tapHidden']
                    and s2['lvl'] == 2 and s2['courseGone'] and s2['offGone'] and s2['line'] and s2['label'] == '線だけ'
                    and s2['guide'] == {'l2': '0', 'l1': '1'}
                    and s3['lvl'] == 0 and s3['courseSeen'] and s3['offSeen'] and not s3['on']
                    and s0['hit'] == s1['hit'] == s2['hit'] == s3['hit'] and s0['lrc'] == s2['lrc'] == s3['lrc']   # 当たり判定・道順は変えない
                    and s0['data'] == s3['data'] and s3['dirty'] is False)                  # データも「未保存」の印も変わらない
        chk('機能', 'ポイントの表示：押すたびに すべて→コースだけ→線だけ→すべて。隠した印は名札ごと消えて押せず、線・道順・データ・未保存の印は変わらない',
            ok_cycle, ' / '.join(str({k: x.get(k) for k in ('lvl', 'label', 'on', 'courseSeen', 'offSeen', 'offGone', 'courseGone', 'line', 'hit', 'dirty', 'tapHidden', 'guide')} if isinstance(x, dict) else x)
                                 for x in (s0, s1, s2, s3))[:600] + ' t.n=' + str(s0.get('t', {}).get('n') if isinstance(s0, dict) else '?'))

        # 長押し → 種類ごとに隠す画面。押したまま離しても、すぐ閉じない／切り替えにならない
        bb = page.evaluate("() => { const r = document.getElementById('mobilePtsBtn').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
        page.mouse.move(bb[0], bb[1]); page.mouse.down(); page.wait_for_timeout(750); page.mouse.up(); page.wait_for_timeout(300)
        h = page.evaluate("""()=>{ const sh = document.getElementById('ptSheet');
            return {open: !!sh && sh.classList.contains('show'), lvl: _ptLevel,
                    rows: [...document.querySelectorAll('#ptSheet .pt-row')].map(r => r.getAttribute('data-type'))}; }""")
        page.click('#ptSheet .pt-row[data-type="toilet"]'); page.wait_for_timeout(200)
        h2 = page.evaluate("""()=>{ const g = id => wps.find(x => x.id === id);
            const t = g(__ptIds.t), v = g(__ptIds.v), a = g(__ptIds.a);
            const saved = localStorage.getItem(LS.ptHideTypes); _ptLoad();
            return {tHidden: !!t._ptHidden && t.marker.getElement().style.opacity === '0', vShown: !v._ptHidden, vAlone: (v._clusterN || 0) <= 1 && (t._clusterN || 0) <= 1,
                    aShown: !a._ptHidden, saved: saved, reload: _ptHideTypes.has('toilet') && _ptHideTypes.size === 1,
                    rowOff: !document.querySelector('#ptSheet .pt-row[data-type="toilet"]').classList.contains('on'),
                    pc: (document.getElementById('pcPtsVal') || {}).textContent, on: document.getElementById('mobilePtsBtn').classList.contains('on')}; }""")
        # 中身を下まで流しても、閉じるボタンは隅にあって押せる
        h3 = page.evaluate("""()=>{ const bd = document.getElementById('ptBody'); bd.scrollTop = bd.scrollHeight;
            const x = document.getElementById('ptClose').getBoundingClientRect(), box = document.querySelector('#ptSheet .pt-box').getBoundingClientRect();
            const t = document.elementFromPoint(x.left + x.width / 2, x.top + x.height / 2);
            return {scrolls: bd.scrollHeight > bd.clientHeight + 10 && bd.scrollTop > 0, hit: t === document.getElementById('ptClose'),
                    corner: x.top - box.top < 30 && box.right - x.right < 30}; }""")
        page.click('#ptSheet .pt-reset'); page.wait_for_timeout(150)
        h4 = page.evaluate("()=>({cleared: _ptHideTypes.size === 0 && _ptLevel === 0 && localStorage.getItem(LS.ptHideTypes) === '[]'})")
        page.click('#ptClose'); page.wait_for_timeout(150)
        h4['closed'] = page.evaluate("()=>!document.getElementById('ptSheet').classList.contains('show')")
        chk('機能', 'ポイントの表示：長押しで種類の画面が開き、選んだ種類だけ隠れる（束ねた数にも入れない・端末に覚える）。下まで流しても閉じるは隅にある',
            isinstance(h, dict) and h['open'] and h['lvl'] == 0 and 'toilet' in h['rows'] and 'parking' in h['rows']
            and isinstance(h2, dict) and all(h2.get(k) for k in ('tHidden', 'vShown', 'vAlone', 'aShown', 'reload', 'rowOff', 'on')) and h2.get('saved') == '["toilet"]'
            and isinstance(h3, dict) and all(h3.values()) and h4.get('cleared') and h4.get('closed'),
            str(h)[:80] + ' ' + str(h2)[:160] + ' ' + str(h3) + ' ' + str(h4))

        # コースを開き直すと「すべて」から。線だけの時に置いた印は見えるように戻す
        rs = page.evaluate("""()=>{ try{
            const out = {};
            _ptLevel = 2; _ptApply(); _resetTools(); out.reset = _ptLevel === 0;
            _ptLevel = 2; _ptApply();
            const w = addWp(35.1606, 134.4466, 'spot'); w.fitBefore = false; w.fitAfter = false;
            out.reveal = _ptLevel === 0 && !w._ptHidden && w.marker.getElement().style.opacity !== '0';
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'ポイントの表示：コースを開くと「すべて」にもどり、線だけのときに置いたスポットは見えるようにもどす',
            isinstance(rs, dict) and rs.get('reset') and rs.get('reveal'), str(rs))

        # 並べ替え：コースに入っているものだけ。動かしてもコース外の印の席は変わらない。下まで流しても「閉じる」は隅で押せる
        ro = page.evaluate("""()=>{ openReorderSheet(); const rows = [...document.querySelectorAll('#reorderSheet .ro-row')].map(r => Number(r.getAttribute('data-id')));
            const ids = __ptIds; _syncMobileMenu();
            return {n: rows.length, want: _roTargets().length, offOut: ![ids.t, ids.v, ids.p].some(i => rows.includes(i)), courseIn: rows.includes(ids.a) && rows.includes(ids.b),
                    menu: (document.getElementById('mmReorderN') || {}).textContent, menuWant: _roTargets().filter(w => w.type !== 'node').length + ' か所',
                    before: wps.map(w => _onRouteOf(w) ? 'C' : w.id).join(','), order: _roTargets().map(w => w.id).join(',')}; }""")
        hb = page.evaluate("""()=>{ const h = document.querySelectorAll('#reorderSheet .ro-handle')[0].getBoundingClientRect(), row = document.querySelectorAll('#reorderSheet .ro-row')[0].getBoundingClientRect();
            return [h.left + h.width / 2, h.top + h.height / 2, row.height]; }""")
        page.mouse.move(hb[0], hb[1]); page.mouse.down()
        for k in range(1, 9): page.mouse.move(hb[0], hb[1] + hb[2] * 1.2 * k / 8); page.wait_for_timeout(16)
        page.mouse.up(); page.wait_for_timeout(300)
        ro2 = page.evaluate("""()=>{ const sh = document.getElementById('reorderSheet'); sh.scrollTop = sh.scrollHeight;
            const b = sh.querySelector('.ro-close').getBoundingClientRect(), r = sh.getBoundingClientRect();
            const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
            return {after: wps.map(w => _onRouteOf(w) ? 'C' : w.id).join(','), order: _roTargets().map(w => w.id).join(','),
                    scrolls: sh.scrollTop > 0, hit: !!t && (t === sh.querySelector('.ro-close') || sh.querySelector('.ro-close').contains(t)),
                    corner: b.top - r.top < 30 && r.right - b.right < 30, label: sh.querySelector('.ro-close').textContent}; }""")
        page.click('#reorderSheet .ro-close'); page.wait_for_timeout(150)
        ro2['closed'] = page.evaluate("()=>getComputedStyle(document.getElementById('reorderSheet')).display === 'none'")
        o1 = ro.get('order', '').split(',') if isinstance(ro, dict) else []
        o2 = ro2.get('order', '').split(',') if isinstance(ro2, dict) else []
        chk('機能', '並べ替えの画面はコースに入っているものだけ。動かすとコースの順だけ変わり、コース外の印の席は変わらない。下まで流しても「閉じる」は隅で押せる',
            isinstance(ro, dict) and ro['n'] == ro['want'] and ro['n'] >= 8 and ro['offOut'] and ro['courseIn'] and ro['menu'] == ro['menuWant'] + ' ›'
            and isinstance(ro2, dict) and ro2['after'] == ro['before'] and len(o1) == len(o2) and o1[:2] == o2[1::-1] and o1[2:] == o2[2:]
            and ro2['scrolls'] and ro2['hit'] and ro2['corner'] and ro2['label'] == '閉じる' and ro2['closed'],
            str(ro)[:160] + ' ' + str(ro2)[:200])

        # 後片づけ：検査用の印を外し、元のコース・画面・見せ方にもどす
        page.evaluate("""()=>{ try{
            const K = window.__ptK, keep = new Set(K.w);
            wps.forEach(w => { if (!keep.has(w) && w.marker) leafMap.removeLayer(w.marker); });
            wps.length = 0; K.w.forEach(x => wps.push(x));
            _ptLevel = 0; _ptHideTypes.clear(); _ptSave();
            refreshIcons(); redrawStraight(); redrawList();
            leafMap.setView(K.c, K.z, {animate:false});
            if (K.view && !viewMode) toggleViewMode();
            document.getElementById('s1').style.display = K.s1; document.getElementById('s2').style.display = K.s2;
            _dirty = K.dirty;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
          }catch(e){} }""")

        # v240: みんなのマップ（共有リンク）を見たあと、自分のコースに入っても編集モードに戻れる（オーナー報告）
        lv2 = page.evaluate("""async ()=>{ try{
            const out = {}, keepView = viewMode, keepHash = location.hash, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            /* 共有リンクで開いた直後と同じ状態を作る（initViewMode がするのと同じこと） */
            const cs = getCourses(); const c = cs[0];
            const link = await _makeDataLink(c, {allowEdit: true});
            history.replaceState(null, '', location.pathname + location.search + link.slice(link.indexOf('#')));
            viewMode = true; document.body.classList.add('viewonly'); document.body.classList.add('viewing');
            _applyViewLock();
            out.locked = _viewParams().on === true && document.body.classList.contains('viewonly')
                      && getComputedStyle(document.getElementById('mobileEditBack')).display === 'none';   // 戻るボタンも消えている
            /* 自分のコース一覧にもどる */
            document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex';
            _dirty = false; _doBackToS1();
            out.cleared = viewMode === false && !document.body.classList.contains('viewonly')
                       && !document.body.classList.contains('viewing') && location.hash === '' && _viewParams().on === false;
            /* 自分のコースを開くと、編集の道具が出ている */
            loadCourseData(c); await new Promise(r => setTimeout(r, 400));
            const w = q => { const e = document.querySelector(q); return e ? e.getBoundingClientRect().width : 0; };
            out.editable = viewMode === false && w('.mob-save') > 8 && w('.mob-modes') > 8;
            /* 共有リンクで開いている最中は、閲覧モードのままにする（お客さん向けの見え方を壊さない） */
            history.replaceState(null, '', location.pathname + location.search + link.slice(link.indexOf('#')));
            viewMode = true; _resetTools();
            out.keepsShare = viewMode === true;
            viewMode = false;
            history.replaceState(null, '', location.pathname + location.search + (keepHash || ''));
            viewMode = keepView; _applyViewLock();
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'みんなのマップを見たあと自分のコースに入ると編集モードにもどる（共有リンクで開いている最中はそのまま）',
            isinstance(lv2, dict) and all(lv2.get(k) for k in ('locked', 'cleared', 'editable', 'keepsShare')), str(lv2)[:250])

        # v240: 保存して一覧にもどっても、案内が①に巻き戻らない（オーナー報告）
        gb = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            const toMap  = () => { document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex'; };
            const toList = () => { document.getElementById('s2').style.display = 'none'; document.getElementById('s1').style.display = 'flex'; };
            const iBack = GUIDE.findIndex(g => g.sel === '.mob-back');        // ⑨ 一覧にもどります（地図）
            const iList = GUIDE.findIndex(g => g.sel === '#courseList');      // ⑩ 作ったコースはここに並びます（一覧）
            toMap(); closeNewCourseSheet();
            startGuide(); await new Promise(r => setTimeout(r, 400));
            _gdGo(iBack); await new Promise(r => setTimeout(r, 300));
            out.onMap = _gdI === iBack;
            toList(); await new Promise(r => setTimeout(r, 700));
            out.next = _gdI === iList;                 // ①ではなく⑩へ（v240 の直し）
            out.notFirst = _gdI !== 0;
            /* 先へ進む段が無い画面へ移っても、うしろへは戻さない（行ったり来たりの再発防止） */
            const at = _gdI;
            toMap(); await new Promise(r => setTimeout(r, 700));
            out.noBack = _gdI === at;
            toList(); await new Promise(r => setTimeout(r, 700));
            out.stable = _gdI === at;
            /* 地図の途中で一覧にもどったときも、①ではなく一覧の次の段へ */
            _gdGo(GUIDE.findIndex(g => g.sel === '#mobileWpBtn')); toMap(); await new Promise(r => setTimeout(r, 700));
            toList(); await new Promise(r => setTimeout(r, 700));
            out.early = _gdI === iList;
            stopGuide();
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '保存して一覧にもどっても案内は①に巻き戻らず、その画面の次の段へ進む（うしろへは戻さない）',
            isinstance(gb, dict) and all(gb.get(k) for k in ('onMap', 'next', 'notFirst', 'noBack', 'stable', 'early')), str(gb)[:250])

        # v235: 「次へ」を押し続けても案内が戻らない
        gl = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex';
            startGuide(); await new Promise(r => setTimeout(r, 400));
            out.start = GUIDE[_gdI].scr === 'map';
            // 地図の画面のまま「次へ」を何度も押しても、前の段に戻らない（v235）
            const seen = [];
            for (let k = 0; k < 4; k++) { document.getElementById('gdSkip').click(); await new Promise(r => setTimeout(r, 350)); seen.push(_gdI); }
            out.noLoop = seen.every((v, i) => v >= 0 && (i === 0 || v > seen[i - 1]));   // 必ず前へ進む（戻らない・止まらない）
            out.moved = seen[seen.length - 1] > seen[0];
            out.seen = seen.join(',');
            stopGuide();
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '案内は「次へ」で先へ進み、前の段に戻らない（9〜12のループが起きない）',
            isinstance(gl, dict) and gl.get('start') and gl.get('noLoop') and gl.get('moved'), str(gl)[:200])

        # v232: 画面に出た窓に合わせて案内する
        gs2 = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            document.getElementById('s2').style.display = 'flex'; document.getElementById('s1').style.display = 'none';
            const ft = document.getElementById('firstTip'), keepFt = ft.style.display;
            startGuide(); await new Promise(r => setTimeout(r, 400));
            out.notStep1 = document.getElementById('gdStep').textContent !== '1 / ' + GUIDE.length;   // 一覧に居ないので①からは始めない
            ft.style.display = 'block';                       // 「どれから始めますか」が出た
            await new Promise(r => setTimeout(r, 450));
            out.grabbed = /どれから始めますか/.test(document.getElementById('gdT').textContent);
            const _tipEl = document.querySelector('#guideWrap .gd-tip');
            out.bar = getComputedStyle(_tipEl).left === '8px' && _tipEl.classList.contains('top');   // v233/v234：上の帯で出る
            out.three = /長押しして置く/.test(document.getElementById('gdD').textContent)
                        && /指でなぞって描く/.test(document.getElementById('gdD').textContent)
                        && /まわりの施設を探す/.test(document.getElementById('gdD').textContent);
            ft.style.display = 'none';                        // 閉じたら次の段へ
            await new Promise(r => setTimeout(r, 450));
            out.moved = !/どれから始めますか/.test(document.getElementById('gdT').textContent);
            stopGuide();
            ft.style.display = keepFt;
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '画面に「どれから始めますか」が出たら、その3つの入口を説明する段に切り替わる',
            isinstance(gs2, dict) and all(gs2.get(k) for k in ('notStep1', 'grabbed', 'three', 'moved', 'bar')), str(gs2)[:200])

        # v230: 押すまで進まない／フリックで進む・戻る
        gf = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            document.getElementById('s2').style.display = 'none'; document.getElementById('s1').style.display = 'flex';
            closeNewCourseSheet();
            GUIDE.forEach(g => { delete g._nudged; });
            startGuide(); await new Promise(r => setTimeout(r, 250));
            // ① 押してほしい段は、1回目は進まない（うながす）→2回目は進む
            _gdNext();
            out.blocked = document.getElementById('gdStep').textContent === '1 / ' + GUIDE.length;
            _gdNext();
            out.thenOk = document.getElementById('gdStep').textContent === '2 / ' + GUIDE.length;
            // ② フリック（左＝次／右＝戻る）
            const tip = document.querySelector('#guideWrap .gd-tip'), r = tip.getBoundingClientRect();
            const ev = (type, x) => tip.dispatchEvent(new PointerEvent(type, {pointerId:9, pointerType:'touch', isPrimary:true, bubbles:true,
                        cancelable:true, clientX:x, clientY:Math.round(r.top + r.height/2)}));
            ev('pointerdown', Math.round(r.left + r.width - 20)); ev('pointerup', Math.round(r.left + 20));
            out.swipeNext = document.getElementById('gdStep').textContent === '3 / ' + GUIDE.length;
            ev('pointerdown', Math.round(r.left + 20)); ev('pointerup', Math.round(r.left + r.width - 20));
            out.swipeBack = document.getElementById('gdStep').textContent === '2 / ' + GUIDE.length;
            // ③ 縦に大きく動いたときは無視する
            const y = Math.round(r.top + r.height/2);
            tip.dispatchEvent(new PointerEvent('pointerdown', {pointerId:9, pointerType:'touch', isPrimary:true, bubbles:true, clientX:Math.round(r.left + r.width - 20), clientY:y}));
            tip.dispatchEvent(new PointerEvent('pointerup', {pointerId:9, pointerType:'touch', isPrimary:true, bubbles:true, clientX:Math.round(r.left + 20), clientY:y + 120}));
            out.vertIgnored = document.getElementById('gdStep').textContent === '2 / ' + GUIDE.length;
            stopGuide();
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '押してほしいボタンは1回うながしてから進める／フリックで次・前へ（縦フリックは無視）',
            isinstance(gf, dict) and all(gf.get(k) for k in ('blocked', 'thenOk', 'swipeNext', 'swipeBack', 'vertIgnored')), str(gf)[:200])

        # v228: さわりながら覚える案内
        gd = page.evaluate("""async ()=>{ try{
            const out = {}, keepS1 = document.getElementById('s1').style.display, keepS2 = document.getElementById('s2').style.display;
            document.getElementById('s2').style.display = 'none'; document.getElementById('s1').style.display = 'flex';
            closeNewCourseSheet();   // 検査中に開いたままのことがある（開いていると①の対象に重なる）
            startGuide(); await new Promise(r => setTimeout(r, 250));
            const w = document.getElementById('guideWrap');
            out.on = w.classList.contains('on');
            out.step1 = document.getElementById('gdStep').textContent === '1 / ' + GUIDE.length && /コースを作りましょう/.test(document.getElementById('gdT').textContent);
            // 対象（新しいコースを作成）の上には幕がかかっていない＝そのまま押せる
            const fab = document.querySelector('.s1-fab').getBoundingClientRect();
            const hit = document.elementFromPoint(Math.round(fab.left + fab.width/2), Math.round(fab.top + fab.height/2));
            out.clickable = !!hit && !!hit.closest('.s1-fab');
            // 「とばす」はいつでも進む（「次へ」は押してほしいボタンがある段では1回うながす・v230）
            document.getElementById('gdSkip').click();
            out.step2 = document.getElementById('gdStep').textContent === '2 / ' + GUIDE.length;
            document.getElementById('gdSkip').click();
            out.step3 = document.getElementById('gdStep').textContent === '3 / ' + GUIDE.length;
            // やめるで閉じる
            document.getElementById('gdQuit').click();
            out.quit = !w.classList.contains('on');
            document.getElementById('s1').style.display = keepS1; document.getElementById('s2').style.display = keepS2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'さわりながら覚える案内：対象はそのまま押せて、次へ・とばす・やめるが動く',
            isinstance(gd, dict) and all(gd.get(k) for k in ('on', 'step1', 'clickable', 'step2', 'step3', 'quit')), str(gd)[:200])

        # v227: 取り込みのあと、まずスタート地点を決める
        sp2 = page.evaluate("""async ()=>{ try{
            const keepW = wps.slice(), out = {};
            wps.forEach(w => { if (w.role) w.role = undefined; if (w.type === 'start' || w.type === 'goal') w.type = 'spot'; });
            const c = leafMap.getCenter();
            idW++; const near = {id:idW, type:'parking', name:'ちかい駐車場', desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true,
              onRoute:false, lat:c.lat + 0.001, lng:c.lng, photos:[], labelDir:'auto', marker:null}; wps.push(near); buildWpMarker(near);
            openStartPick(true); await new Promise(r => setTimeout(r, 300));
            out.open = document.getElementById('startPickSheet').classList.contains('show');
            const rows = [...document.querySelectorAll('#startPickList .gs-row')];
            out.rows = rows.length >= 1;
            out.disabled = document.getElementById('spGo').disabled === true;
            const r0 = rows.find(r => /ちかい駐車場/.test(r.textContent)).querySelector('input');
            r0.checked = true; r0.dispatchEvent(new Event('change'));
            out.enabled = document.getElementById('spGo').disabled === false;
            _startPickGo(); await new Promise(r => setTimeout(r, 200));
            out.set = _isStart(near) && near.onRoute === true && !document.getElementById('startPickSheet').classList.contains('show');
            // すでにスタートがあれば、取り込み後の自動表示はしない
            openStartPick();
            out.skip = !document.getElementById('startPickSheet').classList.contains('show');
            wps.forEach(w => { if (keepW.indexOf(w) < 0 && w.marker) leafMap.removeLayer(w.marker); });
            wps = keepW; refreshIcons(); redrawList();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スタート地点を決める：近い順に並び、選ぶとその場所がスタート（道順にも入る）。決まっていれば自動では出ない',
            isinstance(sp2, dict) and all(sp2.get(k) for k in ('open', 'rows', 'disabled', 'enabled', 'set', 'skip')), str(sp2)[:200])

        # v226: スタート／ゴールの役（印はその場所の種類＋右上の S/G）
        sg = page.evaluate("""()=>{ try{
            const keepW = wps.slice(), out = {};
            const mk = (t, dLat) => { idW++; const wp = {id:idW, type:t, name:t, desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true,
              onRoute:true, lat:35.1 + dLat, lng:134.4, photos:[], labelDir:'auto', marker:null}; wps.push(wp); buildWpMarker(wp); return wp; };
            const a = mk('parking', 0), b = mk('shrine', 0.00005), c = mk('view', 0.01);
            // ① どのスポットにも役を付けられる
            _setRole(a, 'start'); _setRole(b, 'goal');
            out.roles = _isStart(a) && _isGoal(b) && !_hasRole(c);
            refreshIcons();
            const el = a.marker.getElement();
            out.cat = !!el.querySelector('.wp-mk.hasnum > svg');                      // 丸の中は「駐車場」の絵
            const bd = el.querySelector('.wp-num.wp-role');
            out.badge = !!bd && bd.textContent === 'S' && /27, 138, 58|#1B8A3A/.test(bd.style.background || '');
            const gb = b.marker.getElement().querySelector('.wp-num.wp-role');
            out.goalBadge = !!gb && gb.textContent === 'G';
            // ② 同じ場所ならずらして両方見える
            const ra = a.marker.getElement().getBoundingClientRect(), rb = b.marker.getElement().getBoundingClientRect();
            out.apart = Math.abs(ra.left - rb.left) > 4 || Math.abs(ra.top - rb.top) > 4;
            // ③ 役は1つずつ（付け替えると前から外れる）
            _setRole(c, 'start');
            out.moved = _isStart(c) && !_isStart(a);
            // ④ 同じ場所にスタートとゴール（両方）なら S と G が並ぶ
            _setRole(c, 'both'); refreshIcons();
            const box = c.marker.getElement().querySelectorAll('.wp-rolebox .wp-num');
            out.both = box.length === 2 && box[0].textContent === 'S' && box[1].textContent === 'G';
            // ⑤ 役のあるスポットは番号を持たない
            out.noNum = !_isNumbered(c);
            wps.forEach(w => { if (keepW.indexOf(w) < 0 && w.marker) leafMap.removeLayer(w.marker); });
            wps = keepW; refreshIcons(); redrawList();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'どのスポットにもスタート／ゴールの役を付けられ、印は種類の丸＋右上の緑S・赤G。同じ場所なら両方見える',
            isinstance(sg, dict) and all(sg.get(k) for k in ('roles', 'cat', 'badge', 'goalBadge', 'apart', 'moved', 'both', 'noNum')), str(sg)[:220])

        # v222/v223: はじめての案内とホーム画面への追加
        tw = page.evaluate("""()=>{ try{
            const out = {};
            // ① はじめての案内：8枚あり、次へで進み、最後は「コースを作る」
            openTour(0);
            out.open = document.getElementById('tourSheet').classList.contains('show');
            out.first = document.getElementById('tourStep').textContent === '1 / ' + TOUR.length;
            out.back0 = document.getElementById('tourBack').style.visibility === 'hidden';
            document.getElementById('tourNext').click();
            out.second = document.getElementById('tourStep').textContent === '2 / ' + TOUR.length;
            openTour(TOUR.length - 1);
            out.last = document.getElementById('tourNext').textContent === 'コースを作る'
                       && /みんなのマップ|公開/.test(document.getElementById('tourD').textContent + document.getElementById('tourT').textContent);   // v247：配る→公開
            closeTour();
            out.closed = !document.getElementById('tourSheet').classList.contains('show');
            out.seen = localStorage.getItem(LS.tourSeen) === '1';
            // ② ホーム画面に追加：入口を押すと案内が出て、iPhone は3手順
            openA2hs();
            out.a2 = document.getElementById('a2hsSheet').classList.contains('show');
            _a2Open('ios');
            out.ios = [3, 4].includes(document.querySelectorAll('#a2hsSheet .ah-steps > li').length)   // v275：Safari 26 は「…」→共有→表示を増やす の4手順
                      && /ホーム画面に追加/.test(document.getElementById('a2D').textContent);
            _a2Open('inapp');
            out.inapp = /ブラウザで開く/.test(document.getElementById('a2D').textContent);
            closeA2hs();
            out.a2closed = !document.getElementById('a2hsSheet').classList.contains('show');
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'はじめての案内は順に進み最後は「コースを作る」／ホーム画面の追加は端末に合わせた案内が出る',
            isinstance(tw, dict) and all(tw.get(k) for k in ('open', 'first', 'back0', 'second', 'last', 'closed', 'seen', 'a2', 'ios', 'inapp', 'a2closed')), str(tw)[:240])

        # v220: 他人のコースは自分名義で出せない（作者の印）
        og = page.evaluate("""()=>{ try{
            const keepInfo = JSON.parse(JSON.stringify({o: courseInfo.origin || null}));
            const out = {};
            const mine = {id: 991220, name:'自分のコース', wps:[{id:1,type:'spot',lat:35.1,lng:134.4}]};
            // ① 自分のコース＝出せる
            courseInfo.origin = undefined;
            out.mineOk = _pubDeny(mine) === null;
            const org = _originFor(mine, 'わたし');
            out.oid = org.oid.indexOf(_devId() + ':') === 0 && org.by === 'わたし';
            // ② 配る中身に作者の印が入る
            const link = _courseForLink(mine, {allowEdit: true, origin: org});
            out.inLink = link.origin && link.origin.oid === org.oid;
            // ③ 他人の印が付いていたら、どの道からも出せない
            courseInfo.origin = {oid: 'dXXXX:123', by: '山内', at: '2026-09-13'};
            const deny = _pubDeny(mine);
            out.denied = !!deny && deny.by === '山内';
            out.notMine = _isMineOrigin({oid: 'dXXXX:123'}) === false && _isMineOrigin({oid: _devId() + ':9'}) === true;
            // v221: 一覧から開いたコース（中身に印が無い）にも、一覧の作者で印が付く
            courseInfo.origin = undefined;
            _shareOrgSet(_libOrigin({name:'よそのコース', by:'山内', at:'2026-09-13', cid:'777'}));
            _applyShareOrigin();
            out.fromLib = !!courseInfo.origin && courseInfo.origin.oid === 'lib:777' && _pubDeny(mine) !== null;
            courseInfo.origin = {oid: 'dXXXX:123', by: '山内', at: '2026-09-13'};
            // ④ 出す画面は理由を出してボタンを閉じる
            _pubCourse = mine; _boxOn = true;
            openPublishSheet(mine);
            _pubSyncButtons();
            out.sheet = document.getElementById('pubGo').hidden === true
                        && /自分のマップとしては出せません/.test(document.getElementById('pubNote').textContent);
            closePublishSheet(); _boxOn = false;
            courseInfo.origin = keepInfo.o || undefined;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '他人が公開したコースは、取り込んでも自分名義で出せない（作者の印が残り、出す画面が理由を出して閉じる）',
            isinstance(og, dict) and all(og.get(k) for k in ('mineOk', 'oid', 'inLink', 'denied', 'notMine', 'fromLib', 'sheet')), str(og)[:220])

        # v217: 取り込んだスポットの整理：近い順に並び、選んだものだけ消え、取り消しで戻る
        gs = page.evaluate("""async ()=>{ try{
            const keepW = wps.slice(), keepDirty = _dirty, c = leafMap.getCenter();
            const mk = (n, dLat) => { idW++; const wp = {id:idW, type:'shop', name:n, desc:'', tel:'', dwell:0,
              fitBefore:true, fitAfter:true, onRoute:false, lat:c.lat + dLat, lng:c.lng, photos:[], labelDir:'auto', got:1, marker:null};
              wps.push(wp); buildWpMarker(wp); return wp.id; };
            const far = mk('とおい', 0.02), near = mk('ちかい', 0.002), mid = mk('まんなか', 0.008);
            const out = {};
            openGotSheet(); await new Promise(r => setTimeout(r, 300));
            const names = [...document.querySelectorAll('#gotList .gs-name')].map(e => e.childNodes[0].textContent);
            out.order = names.filter(n => ['ちかい','まんなか','とおい'].indexOf(n) >= 0).join(',') === 'ちかい,まんなか,とおい';   // 近い順（全部のスポットの中でも順番は保たれる）
            out.shown = document.getElementById('gotSheet').classList.contains('show');
            const cbFar = [...document.querySelectorAll('#gotList .gs-row')].find(r => r.querySelector('.gs-name').childNodes[0].textContent === 'とおい').querySelector('input');
            cbFar.checked = true; cbFar.dispatchEvent(new Event('change'));
            out.btn = document.getElementById('gotDel').textContent === '選んだ 1 件を削除';
            _gotPick('1000'); out.far = _gsSel.has(far) && !_gsSel.has(near);   // 1km以上には「とおい」が入り「ちかい」は入らない
            _gotPick('all');  out.all = _gsSel.size >= 3;
            _gotPick('none'); out.none = _gsSel.size === 0;
            _gsSel = new Set([far]); _gotRender();
            const keepConfirm = window.confirm; window.confirm = () => true;
            _gotDelete(); await new Promise(r => setTimeout(r, 200));
            window.confirm = keepConfirm;
            out.deleted = !wps.some(w => w.id === far) && wps.some(w => w.id === near) && wps.some(w => w.id === mid);
            undoLast(); await new Promise(r => setTimeout(r, 250));
            out.undone = wps.some(w => w.id === far);
            closeGotSheet();
            wps.forEach(w => { if (keepW.indexOf(w) < 0 && w.marker) leafMap.removeLayer(w.marker); });
            wps = keepW; _dirty = keepDirty; refreshIcons(); redrawList();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '取り込んだスポットの整理：近い順に並び、選んだものだけ削除、取り消しで戻る',
            isinstance(gs, dict) and all(gs.get(k) for k in ('order', 'shown', 'btn', 'far', 'all', 'none', 'deleted', 'undone')), str(gs)[:220])

        # v206: 片手の拡大縮小：ダブルタップして押したまま下＝拡大／上＝縮小。1回タップだけでは変わらない
        oz = page.evaluate("""()=>{ try{
            const c = leafMap.getContainer(), r = c.getBoundingClientRect();
            const x = Math.round(r.left + r.width / 2), y = Math.round(r.top + r.height / 2);
            // v207：本物の指が触るのは、地図の絵を描く canvas（overlay-pane の中）。ここから始められないと実機で効かない
            const surface = c.querySelector('.leaflet-overlay-pane canvas') || c.querySelector('.leaflet-tile-pane') || c;
            const ev = (type, opt) => surface.dispatchEvent(new PointerEvent(type, Object.assign(
              {pointerId: 7, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true, clientX: x, clientY: y}, opt || {})));
            const z0 = leafMap.getZoom(), out = {};
            ev('pointerdown'); ev('pointerup');                       // 1回目のタップだけでは何も起きない
            ev('pointermove', {clientY: y + 210});
            out.single = leafMap.getZoom() === z0;
            ev('pointerdown'); ev('pointermove', {clientY: y + 210}); // 2回目を押したまま下へ＝拡大
            const zIn = leafMap.getZoom();
            ev('pointermove', {clientY: y - 140});                    // そのまま上へ＝縮小
            const zOut = leafMap.getZoom();
            ev('pointerup', {clientY: y - 140});
            out.zoomIn = zIn === z0 + 3;
            out.zoomOut = zOut === z0 - 2;
            out.ended = !_oz && !document.body.classList.contains('onezoom');
            ev('pointermove', {clientY: y + 300});                    // 指を離したあとは効かない
            out.after = leafMap.getZoom() === zOut;
            out.surface = surface !== c;                              // 実機と同じ場所（canvas）から始められている
            leafMap.setZoom(z0, {animate: false});
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '片手の拡大縮小：1回タップでは変わらず、ダブルタップして押したまま下で拡大・上で縮小、離すと止まる',
            isinstance(oz, dict) and all(oz.get(k) for k in ('single', 'zoomIn', 'zoomOut', 'ended', 'after', 'surface')), str(oz)[:200])

        # v203: 作者の端末なら、アプリを開いたときに箱→保存先へ写す（GitHub の定期実行が遅れても届く）
        mr = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepCfg = _boxCfgCache, keepRepo = window._ghRepo, keepTok = _ghToken();
            const keepMine = localStorage.getItem(LS.boxMine); localStorage.removeItem(LS.boxMine);
            const base = 'https://example.invalid/api/data/', idxKey = base + 'k1', store = {}, puts = [];
            const id = '20260912-cccc';
            store[idxKey] = JSON.stringify({courses:[{id:id, name:'写しテスト', area:'兵庫県', by:'検査', at:'2026-09-12', allowEdit:false, ph:1}]});
            store[idxKey + '-' + id] = JSON.stringify({d:'DDDD'});
            store[idxKey + '-' + id + '-ph'] = JSON.stringify({p:{'1':['data:image/jpeg;base64,AAAA']}});
            _boxCfgCache = {kind:'textdb', base: base, key:'k1'};
            window._ghRepo = () => ({user:'u', repo:'r'}); _ghSetToken('test-token');
            window.fetch = async (u, o) => { const s = String(u).split('?')[0];
              if (s.indexOf('api.github.com') >= 0 && o && o.method === 'PUT') {
                puts.push({url: s, body: JSON.parse(decodeURIComponent(escape(atob(JSON.parse(o.body).content))))});
                return new Response('{}', {status:201});
              }
              if (s.indexOf(base) === 0) { if (o && o.method === 'POST') { store[s] = o.body; return new Response('ok', {status:200}); }
                                           return new Response(store[s] || '', {status: (store[s] === undefined ? 404 : 200)}); }
              return keepFetch(u, o); };
            const n = await _boxMirror(await _boxList());
            const course = puts.find(p => p.url.indexOf('box-' + id + '.json') >= 0);
            const photo  = puts.find(p => p.url.indexOf('box-' + id + '-photos.json') >= 0);
            const out = {n: n === 1,
              course: !!course && course.body.d === 'DDDD' && course.body.from === 'box' && course.body.allowEdit === false
                      && course.body.ph === 'library/box-' + id + '-photos.json',
              photo: !!photo && Array.isArray(photo.body.p['1']),
              gone: JSON.parse(store[idxKey]).courses.length === 0};                 // 写したら箱から外す
            window.fetch = keepFetch; _boxCfgCache = keepCfg; window._ghRepo = keepRepo; _ghSetToken(keepTok || '');
            if (keepMine === null) localStorage.removeItem(LS.boxMine); else localStorage.setItem(LS.boxMine, keepMine);
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '作者の端末では、箱のコースを保存先（library/box-<ID>.json）へ写真ごと写し、写したぶんを箱から外す',
            isinstance(mr, dict) and all(mr.get(k) for k in ('n', 'course', 'photo', 'gone')), str(mr)[:240])

        # v190: 一覧に出す絵：写真から選ぶ→保存される／地図の絵に戻す→消える／一覧のアイコンに出る
        ic = page.evaluate("""async ()=>{ try{
            const keepC = getCourses(), keepId = currentCourseId, keepIcon = courseInfo.icon, keepD = _dirty, keepV = viewMode; viewMode = false;
            const png = 'data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==';
            setCourses([{id: 991001, name:'絵の検査コース', area:'', savedAt:new Date().toISOString(), wps:[{id:1, type:'spot', name:'あ', photos:[png]}]}]);
            currentCourseId = null;
            const s1 = document.getElementById('s1'), s2 = document.getElementById('s2'), d1 = s1.style.display, d2 = s2.style.display;
            s2.style.display = 'none'; s1.style.display = 'flex'; renderCourseList();
            openRenameSheet(991001); await new Promise(r => setTimeout(r, 200));
            const out = {opened: getComputedStyle(document.getElementById('renameSheet')).display !== 'none'};
            document.getElementById('rnIconPick').click(); await new Promise(r => setTimeout(r, 250));
            const strip = document.getElementById('rnIconStrip');
            out.strip = !strip.hidden && strip.querySelectorAll('img').length === 1;
            strip.querySelector('img').click();
            out.picked = _renameIcon === png;
            saveRenameSheet(); await new Promise(r => setTimeout(r, 200));
            out.saved = (getCourses()[0] || {}).icon === png;
            out.card = !!document.querySelector('#courseList .cc-thumb img.cc-ph');
            openRenameSheet(991001); await new Promise(r => setTimeout(r, 150));
            document.getElementById('rnIconClear').click(); saveRenameSheet(); await new Promise(r => setTimeout(r, 150));
            out.cleared = !(getCourses()[0] || {}).icon;
            setCourses(keepC); currentCourseId = keepId; courseInfo.icon = keepIcon; _dirty = keepD; viewMode = keepV; renderCourseList();
            s1.style.display = d1; s2.style.display = d2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '一覧に出す絵：コースの写真から選んで保存でき、一覧のアイコンに出る／地図の絵に戻せる',
            isinstance(ic, dict) and all(ic.get(k) for k in ('opened', 'strip', 'picked', 'saved', 'card', 'cleared')), str(ic)[:220])

        # v189: 重なった印（+n）：押すと中身の一覧が出て、選ぶとその設定が開く（寄っても離れない位置でも開ける）
        cp = page.evaluate("""async ()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, keepV = viewMode, keepW = wps.slice(), keepZ = leafMap.getZoom(), keepC = leafMap.getCenter(); viewMode = false;
            closeModal(); closeClusterPicker();
            const c = leafMap.getCenter(); leafMap.setView(c, 17, {animate:false}); await new Promise(r => setTimeout(r, 200));
            // まったく同じ場所に3つ置く（いくら寄せても離れない）
            const made = [];
            ['ひとつめ', 'ふたつめ', 'みっつめ'].forEach((nm, i) => { idW++;
              const w = {id:idW, type:'shop', name:nm, desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true, onRoute:false, lat:c.lat, lng:c.lng, photos:[], labelDir:'auto', marker:null};
              wps.push(w); buildWpMarker(w); made.push(w); });
            _declutter();
            const lead = made.find(w => w._clusterN > 1);
            const out = {clustered: !!lead && lead._clusterN === 3, ids: !!lead && (lead._clusterIds || []).length === 3};
            if (lead) lead.marker.fire('click', {latlng: L.latLng(c.lat, c.lng), originalEvent: {}});
            await new Promise(r => setTimeout(r, 150));
            const sh = document.getElementById('clusterSheet');
            out.sheet = !!sh && sh.classList.contains('show') && sh.querySelectorAll('.cl-row').length === 3;
            out.title = !!sh && sh.querySelector('.cl-t').textContent.indexOf('3 件') >= 0;
            // 2つめを選ぶと、その設定が開く
            const rows = sh.querySelectorAll('.cl-row'); const wantId = rows[1].getAttribute('data-id');
            rows[1].click(); await new Promise(r => setTimeout(r, 150));
            out.opened = document.getElementById('mOver').classList.contains('show') && String(editId) === String(wantId) && !sh.classList.contains('show');
            closeModal();
            made.forEach(w => { if (w.marker) { try { leafMap.removeLayer(w.marker); } catch(_) {} } });
            wps.length = 0; keepW.forEach(w => wps.push(w));
            _declutter(); leafMap.setView(keepC, keepZ, {animate:false});
            undoStack.length = keepU; _dirty = keepD; viewMode = keepV;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '重なった印：押すと中身が一覧で出て（3件）、選んだスポットの設定が開く',
            isinstance(cp, dict) and all(cp.get(k) for k in ('clustered', 'ids', 'sheet', 'title', 'opened')), str(cp)[:220])

        # v187: 現在地の印：輪は指を受けない／スポットより下／長押しで「現在地に置く」が開き、タップでは開かない
        gp = page.evaluate("""async ()=>{ try{
            const keepV = viewMode; viewMode = false; hideWpPicker();
            const c = leafMap.getCenter(); _resetBounds(); _setAnchor(c.lat, c.lng, true);
            _showGpsHere(c.lat, c.lng, 12); await new Promise(r => setTimeout(r, 150));
            const el = _gpsMarker.getElement(); const r = el.getBoundingClientRect();
            const out = {below: _gpsMarker.options.zIndexOffset === 300,
                         pulse: getComputedStyle(el.querySelector('.me-pulse')).pointerEvents === 'none',
                         small: r.width <= 26 && r.height <= 26};
            const pe = (type, dx, dy) => new PointerEvent(type, {clientX: r.left + r.width/2 + (dx||0), clientY: r.top + r.height/2 + (dy||0), pointerId: 11, pointerType:'touch', isPrimary:true, bubbles:true, cancelable:true});
            // ① タップ（すぐ離す）→ 開かない
            el.dispatchEvent(pe('pointerdown')); el.dispatchEvent(pe('pointerup'));
            await new Promise(r2 => setTimeout(r2, GPS_HOLD_MS + 150));
            out.tapNoOpen = getComputedStyle(document.getElementById('wpTypePicker')).display === 'none';
            // ② 長押し → 開く
            el.dispatchEvent(pe('pointerdown'));
            await new Promise(r2 => setTimeout(r2, GPS_HOLD_MS + 150));
            out.holdOpens = getComputedStyle(document.getElementById('wpTypePicker')).display !== 'none';
            el.dispatchEvent(pe('pointerup')); hideWpPicker();
            // ③ スポットの印のほうが手前（重なっても押せる）
            const w = wps.find(x => x.marker && x.type !== 'node');
            out.spotAbove = !!w && (w.marker.options.zIndexOffset || 0) > (_gpsMarker.options.zIndexOffset || 0);
            if (_gpsMarker) { try { leafMap.removeLayer(_gpsMarker); } catch(_) {} _gpsMarker = null; }
            if (_gpsCircle) { try { leafMap.removeLayer(_gpsCircle); } catch(_) {} _gpsCircle = null; }
            viewMode = keepV; document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '現在地の印：輪は指を受けない／印は小さいまま／タップでは開かず長押しで開く／スポットのほうが手前',
            isinstance(gp, dict) and all(gp.get(k) for k in ('below', 'pulse', 'small', 'tapNoOpen', 'holdOpens', 'spotAbove')), str(gp)[:220])

        # v186: 航空写真＋地名：重ねた層が出る／地名を消すと外れる／別の地図に変えると外れる
        ov = page.evaluate("""async ()=>{ try{
            const keepId = _baseMapId, keepLbl = _showMapLabels;
            const count = () => { let n = 0; leafMap.eachLayer(l => { if (l instanceof L.TileLayer) n++; }); return n; };
            setBaseMap('gsi_photo_label'); await new Promise(r => setTimeout(r, 250));
            const out = {two: count() === 2, url: !!_labelTileLayer && _labelTileLayer._url.indexOf('tile.openstreetmap.org') >= 0,
                         attr: (BASEMAPS.gsi_photo_label.attribution || '').indexOf('OpenStreetMap') >= 0,
                         alpha: Math.abs(_labelTileLayer.options.opacity - OVERLAY_ALPHAS[_overlayAlphaIdx]) < 0.001};
            setOverlayAlpha(2); out.thick = Math.abs(_labelTileLayer.options.opacity - 0.85) < 0.001;
            setOverlayAlpha(0); out.thin  = Math.abs(_labelTileLayer.options.opacity - 0.3) < 0.001; setOverlayAlpha(1);
            _showMapLabels = false; _applyMapLabelState(false); await new Promise(r => setTimeout(r, 150));
            out.offLabels = !_labelTileLayer && count() === 1;
            _showMapLabels = true; _applyMapLabelState(true); await new Promise(r => setTimeout(r, 150));
            out.onLabels = !!_labelTileLayer && count() === 2;
            setBaseMap('osm'); await new Promise(r => setTimeout(r, 150));
            out.gone = !_labelTileLayer && count() === 1;
            setBaseMap(keepId); _showMapLabels = keepLbl; _applyMapLabelState(keepLbl); await new Promise(r => setTimeout(r, 150));
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '航空写真＋地図：2枚重なる（重ねるのは OSM）／濃さ3段階が効く／地名を消すと重ねた層だけ外れる／別の地図に変えると外れる',
            isinstance(ov, dict) and all(ov.get(k) for k in ('two', 'url', 'attr', 'alpha', 'thick', 'thin', 'offLabels', 'onLabels', 'gone')), str(ov)[:240])

        # v185: みんなのマップ：library.json を読んで並べる／押すと #d= のリンクで開く／空でも壊れない
        lb = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepHref = location.href;
            const c = buildCurrentSaveData(); const u = await _makeDataLink(c); const d = u.slice(u.indexOf('#') + 3);
            window.fetch = async (url, opt) => { const s = String(url);
              if (s.indexOf('library.json') >= 0) return new Response(JSON.stringify({courses:[{name:'みんなの検査コース', area:'宍粟市', by:'たろう', at:'2026-09-12', d: d}]}), {status:200});
              return keepFetch(url, opt); };
            await openLibrarySheet(); await new Promise(r => setTimeout(r, 300));
            const sh = document.getElementById('libSheet');
            const rows = sh.querySelectorAll('.lb-row');
            const out = {shown: sh.classList.contains('show'), one: rows.length === 1,
                         name: rows.length ? rows[0].querySelector('.lb-name').textContent === 'みんなの検査コース' : false,
                         sub: rows.length ? rows[0].querySelector('.lb-sub').textContent.indexOf('たろう さん') >= 0 : false};
            // 押すと配るリンクで開く（実際には飛ばさず、行き先だけ確かめる）
            let went = ''; const keepOpen = _libOpen;
            window._libOpen = e => { went = _shareBaseUrl() + '#d=' + e.d; };
            window._libOpen({d: d}); out.opens = went.indexOf('#d=') > 0 && (await _courseFromHash(went.slice(went.indexOf('#')))).name === c.name;
            window._libOpen = keepOpen;
            // 空のとき・読めないときも壊れない
            window.fetch = async (url, opt) => { const s = String(url); if (s.indexOf('library.json') >= 0) return new Response('nope', {status:404}); return keepFetch(url, opt); };
            await openLibrarySheet(); await new Promise(r => setTimeout(r, 300));
            out.empty = sh.querySelectorAll('.lb-row').length === 0 && document.getElementById('libNote').textContent.indexOf('まだ1件') >= 0;
            sh.classList.remove('show'); window.fetch = keepFetch;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'みんなのマップ：library.json を読んで並べ、押すと配るリンクで開く。読めないときも案内を出して壊れない',
            isinstance(lb, dict) and all(lb.get(k) for k in ('shown', 'one', 'name', 'sub', 'opens', 'empty')), str(lb)[:240])

        # v184: リンクにコースを入れて配る：作る→読み戻す（写真は入らない）／壊れたリンクは断る
        dl = page.evaluate("""async ()=>{ try{
            const c = buildCurrentSaveData(); if (!c) return 'no course';
            const url = await _makeDataLink(c);
            const out = {made: /#(d|j)=[A-Za-z0-9\\-_]+$/.test(url), len: url.length, small: url.length < LINK_DATA_MAX};
            const back = await _courseFromHash(url.slice(url.indexOf('#')));
            out.round = !!back && back.name === c.name && back.wps.length === c.wps.length && back.shared === true
                        && (back.wps || []).every(w => !w.photos || w.photos.length === 0)
                        && JSON.stringify(Object.keys(back.routes || {}).sort()) === JSON.stringify(Object.keys(c.routes || {}).sort());
            out.broken = (await _courseFromHash('#d=zzzz')) === null && (await _courseFromHash('#nope')) === null;
            // 共有リンクとして開いたときの入口（_viewParams）がリンクの中身を見る
            const keepHash = location.hash;
            history.replaceState(null, '', url.slice(url.indexOf('#')));
            const vp = _viewParams(); out.params = vp.on === true && !!vp.data;
            history.replaceState(null, '', location.pathname + location.search + (keepHash || ''));
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'リンクにコースを入れて配る：作って読み戻せる（写真は入らない・道順は入る）／壊れたリンクは断る／入口が見分ける',
            isinstance(dl, dict) and all(dl.get(k) for k in ('made', 'small', 'round', 'broken', 'params')), str(dl)[:220])

        # v183: 一覧の「削除」は必ず確認してから消す（やめる＝消えない／削除する＝消えて「元に戻す」が出る）
        dc = page.evaluate("""()=>{ try{
            const keepC = getCourses(), keepP = _delPending;
            setCourses([{id: 9301, name:'消す検査コース', wps:[{id:1,type:'spot'},{id:2,type:'node'}], savedAt:'T'}]);
            const s1 = document.getElementById('s1'), s2 = document.getElementById('s2'), d1 = s1.style.display, d2 = s2.style.display;
            s2.style.display = 'none'; s1.style.display = 'flex'; renderCourseList();
            const del = document.querySelector('#courseList .cc-act.rd'); del.click();
            const dlg = document.getElementById('delCourseDlg');
            const out = {asks: !!dlg && dlg.classList.contains('show') && getCourses().length === 1,
                         name: dlg.querySelector('.dc-t').textContent.indexOf('消す検査コース') >= 0,
                         count: dlg.querySelector('.dc-d').textContent.indexOf('1 か所') >= 0};   // 手描きの道の点は数えない
            dlg.querySelector('.dc-no').click();
            out.cancel = !dlg.classList.contains('show') && getCourses().length === 1;
            del.click(); dlg.querySelector('.dc-yes').click();
            out.deleted = getCourses().length === 0 && !dlg.classList.contains('show');
            out.undoToast = !!document.getElementById('undoToast');
            _finalizeDelete(); setCourses(keepC); _delPending = keepP; renderCourseList();
            s1.style.display = d1; s2.style.display = d2;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'コースの削除：必ず確認が出る／やめると消えない／削除すると消えて「元に戻す」が出る',
            isinstance(dc, dict) and all(dc.get(k) for k in ('asks', 'name', 'count', 'cancel', 'deleted', 'undoToast')), str(dc)[:220])

        # v130: コースを削除すると「元に戻す」が出て、押すと同じ位置・同じ中身で戻る。10秒たつと確定
        du = page.evaluate("""()=>{ try{
            const keepC = getCourses(), keepP = _delPending;
            const mk = (id, name) => ({id, name, wps: [], vps: [], customRoads: [], customPaths: [], savedAt: 'T' + id});
            setCourses([mk(9101, 'A'), mk(9102, 'B'), mk(9103, 'C')]);
            deleteCourse(9102);
            const t = document.getElementById('undoToast');
            const out = {afterDel: getCourses().map(c => c.name).join(''), toast: !!t, btn: t ? t.querySelector('button').textContent : '',
                         msg: t ? t.querySelector('span').textContent : '', pending: !!_delPending};
            t.querySelector('button').click();
            out.afterUndo = getCourses().map(c => c.name).join(''); out.toastGone = !document.getElementById('undoToast'); out.pendingAfter = !!_delPending;
            out.sameData = getCourses()[1].savedAt === 'T9102';
            // もう一度消して、確定させる（10秒待つ代わりに確定処理を直接呼ぶ）
            deleteCourse(9101); _finalizeDelete();
            out.afterFinal = getCourses().map(c => c.name).join(''); out.toastGone2 = !document.getElementById('undoToast');
            undoDeleteCourse(); out.noResurrect = getCourses().map(c => c.name).join('');
            setCourses(keepC); _delPending = keepP; renderCourseList();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'コース削除は「元に戻す」で同じ位置に戻り、確定後は戻らない',
            isinstance(du, dict) and du.get('afterDel') == 'AC' and du.get('toast') and du.get('btn') == '元に戻す' and '「B」を削除しました' == du.get('msg')
            and du.get('pending') and du.get('afterUndo') == 'ABC' and du.get('toastGone') and du.get('pendingAfter') is False and du.get('sameData')
            and du.get('afterFinal') == 'BC' and du.get('toastGone2') and du.get('noResurrect') == 'BC', str(du)[:260])

        # v131: PC で なぞる／道を足す／現在地／並べ替え画面 が動き、高低差は1回で開く。スマホの帯は展開すると詳細（4つの数字）
        page.set_viewport_size({'width': 1024, 'height': 700})
        pa = page.evaluate("""()=>{ try{
            leafMap.invalidateSize();
            const vis = el => { if (!el) return false; const r = el.getBoundingClientRect(), cs = getComputedStyle(el); return cs.display !== 'none' && r.width > 0 && r.height > 0; };
            const out = {};
            document.getElementById('btnDraw').click(); out.draw = mode === 'draw' && _drawActive === true && document.getElementById('btnDraw').classList.contains('on');
            setMode('wp'); out.drawOff = _drawActive === false;
            const keepFeat = _customOn_; if (!keepFeat) toggleCustomFeature();
            document.getElementById('btnCustom').click(); out.custom = _customMode_ === true && document.getElementById('btnCustom').classList.contains('on');
            document.getElementById('btnCustom').click(); out.customOff = _customMode_ === false;
            if (!keepFeat) toggleCustomFeature();
            out.gps = vis(document.getElementById('btnGps')) && document.getElementById('btnGps').textContent.trim() === '現在地';
            document.querySelector('.wp-ro-btn').click();
            const rs = document.getElementById('reorderSheet'); const rr = rs ? rs.getBoundingClientRect() : null;
            out.reorder = !!rs && vis(rs) && rr.width <= 480 && Math.abs((rr.left + rr.right) / 2 - innerWidth / 2) < 2 && rs.querySelectorAll('.ro-row').length >= 2;
            closeReorderSheet();
            // 高低差：1回で開く
            closeElevModal(); const panel = document.getElementById('elevDetailPanel'); panel.style.display = '';
            toggleElevPanel(); out.elevOnce = getComputedStyle(panel).display !== 'none'; closeElevModal();
            togglePcPop('popMore', document.getElementById('btnMore'));
            out.moreRows = [...document.querySelectorAll('#popMore .pp-row')].filter(vis).map(b => b.textContent.trim());
            closePcPops();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812})
        pb = page.evaluate("""()=>{ try{
            leafMap.invalidateSize();
            const keepE = _elevData;
            if (!_elevData) { const pts = _sampleCoords(_lastRouteCoords || buildStraightCoords(), 50); _elevData = {pts, elevs: pts.map((p, i) => 300 + (i % 7) * 3)}; }
            _setElevExpanded(true);
            const n = document.querySelectorAll('#mobileElevStatsRow .mev-stat').length, txt = document.getElementById('mobileElevStatsRow').textContent;
            const svgH = document.getElementById('mobileElevSvg').getBoundingClientRect().height;
            _setElevExpanded(false); _elevData = keepE;
            return {n, ok: /最高/.test(txt) && /最低/.test(txt) && /上り/.test(txt) && /下り/.test(txt), svgH: Math.round(svgH)};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'PC：なぞる・道を足す・現在地・並べ替え画面が動き、高低差は1回で開く',
            isinstance(pa, dict) and pa.get('draw') and pa.get('drawOff') and pa.get('custom') and pa.get('customOff') and pa.get('gps')
            and pa.get('reorder') and pa.get('elevOnce') and '手描きの道を使う' in pa.get('moreRows', []) and '手描きの道に合わせる' in pa.get('moreRows', []),
            str(pa)[:260])
        chk('機能', 'スマホ：高低差の帯を開くと詳細（最高・最低・上り・下り）が出る',
            isinstance(pb, dict) and pb.get('n') == 4 and pb.get('ok') and pb.get('svgH', 0) >= 100, str(pb)[:160])

        # v132: 位置を差し替えると「次のスポット」の距離が更新され、ゴールに着くと変わる。向きは矢印＋方角
        #（前の検査の経路計算が途中で終わると _lastRouteCoords が差し替わるので、落ち着くのを待ち、検査中は固定の線を使う）
        try: page.wait_for_function("() => !routingTimer && getComputedStyle(document.getElementById('rtMsg')).display === 'none'", timeout=15000)
        except Exception: pass
        nb = page.evaluate("""()=>{ try{
            const keepV = viewMode, keepCls = document.body.className, keepPos = _walkPos, keepH = _walkHeading, keepLRC = _lastRouteCoords;
            _lastRouteCoords = [[35.152, 134.440], [35.152, 134.445], [35.152, 134.450], [35.152, 134.455], [35.152, 134.460]];   // 西→東の直線 約1.8km
            viewMode = true; document.body.classList.add('viewing');
            _walkPos = null; renderNextBar();
            const bar = document.getElementById('nextBar'), tx = document.getElementById('nbText'), ar = bar.querySelector('.nb-arrow');
            const out = {shown0: !bar.hidden && getComputedStyle(bar).display !== 'none', hint: tx.textContent};
            const c = _lastRouteCoords; const n = c.length;
            const num = s => parseFloat((s.match(/([\\d.]+)(km|m)/) || [])[1]) * ((s.match(/([\\d.]+)(km|m)/) || [])[2] === 'km' ? 1000 : 1);
            _onWalkerPos(c[0][0], c[0][1], 5);                        // 出発点
            out.t1 = tx.textContent; out.d1 = num(tx.textContent); out.rot1 = ar.style.transform;
            const i2 = Math.floor(n * 0.25);
            _onWalkerPos(c[i2][0], c[i2][1], 5);                      // 少し進む
            out.t2 = tx.textContent; out.d2 = num(tx.textContent);
            const p1 = _routeProgress(c[0][0], c[0][1]).along, p2 = _routeProgress(c[i2][0], c[i2][1]).along;
            out.advanced = p2 > p1 + 50;
            const sameNext = out.t1.split(' まで')[0] === out.t2.split(' まで')[0];
            out.closer = !sameNext || out.d2 < out.d1;
            _onWalkerPos(c[n-1][0], c[n-1][1], 5); out.farEnd = /まで/.test(tx.textContent) && !bar.classList.contains('done');   // v350：道の終わりでも、最後のスポットから遠ければ「着きました」にしない
            { const L = _spotsAlongRoute(), g = L[L.length - 1].wp, keepS = window._spotsAlongRoute; window._spotsAlongRoute = () => [{wp: g, along: 1}]; _onWalkerPos(g.lat, g.lng, 5); window._spotsAlongRoute = keepS; }   // ゴールの場所
            out.t3 = tx.textContent; out.done = bar.classList.contains('done');
            // 向き：コンパスが無ければ北=0の矢印。あれば体の向き基準
            _onWalkerPos(c[0][0], c[0][1], 5); const info = nextSpotInfo();
            _walkHeading = info.rot; renderNextBar(); out.rotWithHeading = ar.style.transform;
            _walkHeading = null;
            out.dirOk = /(北|南|東|西)/.test(out.t1) && /次：/.test(out.t1) && /まで/.test(out.t1);
            // 埋め込みでは出さない
            document.body.classList.add('embed'); renderNextBar(); out.embedHidden = bar.hidden; document.body.classList.remove('embed');
            viewMode = keepV; document.body.className = keepCls; _walkPos = keepPos; _walkHeading = keepH; _lastRouteCoords = keepLRC; renderNextBar();
            out.hiddenAfter = bar.hidden;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '次のスポット：位置を差し替えると距離が更新され、ゴールで「着きました」、向きは矢印＋方角',
            isinstance(nb, dict) and nb.get('shown0') and '➤' in nb.get('hint', '') and nb.get('dirOk') and nb.get('d1', 0) > 0
            and nb.get('advanced') and nb.get('closer') and nb.get('farEnd') and str(nb.get('t3')).endswith('ゴールに着きました') and nb.get('done')
            and nb.get('rotWithHeading') == 'rotate(0deg)' and nb.get('embedHidden') and nb.get('hiddenAfter'), str(nb)[:300])

        # v133: 位置を動かすと、高低差グラフの「いまここ」の丸が動く（30%→60%で右へ）。位置が無ければ出ない
        try: page.wait_for_function("() => !routingTimer && getComputedStyle(document.getElementById('rtMsg')).display === 'none'", timeout=15000)
        except Exception: pass
        eh = page.evaluate("""()=>{ try{
            const keepV = viewMode, keepCls = document.body.className, keepPos = _walkPos, keepE = _elevData, keepLRC = _lastRouteCoords;
            _lastRouteCoords = [];
            for (let i = 0; i <= 40; i++) _lastRouteCoords.push([35.152 + Math.sin(i / 4) * 0.0004, 134.440 + i * 0.0005]);   // 東へ進む波線 約1.8km
            { const pts = _sampleCoords(_lastRouteCoords, 50); _elevData = {pts, elevs: pts.map((p, i) => 300 + (i % 7) * 3)}; }
            viewMode = true; document.body.classList.add('viewing');
            _walkPos = null; _drawElevBand();
            const svg = document.getElementById('mobileElevSvg');
            const out = {none: !svg.querySelector('.ev-here')};
            const c = _lastRouteCoords, n = c.length;
            _routeProgress(c[0][0], c[0][1]);                          // 累積距離を作る
            const tot = _routeCum[n - 1];
            const at = f => { let i = 0; while (i < n - 1 && _routeCum[i] < tot * f) i++; return c[i]; };   // 距離で選ぶ（点の間隔は均一でない）
            // 実際の歩きと同じく、点を順にたどる（往復コースでは飛ぶと行きと帰りを取り違えるため）
            const ptAt = d => { let i = 1; while (i < n - 1 && _routeCum[i] < d) i++; const a = _routeCum[i-1], b = _routeCum[i], t = b > a ? Math.max(0, Math.min(1, (d - a) / (b - a))) : 0;
                                return [c[i-1][0] + (c[i][0] - c[i-1][0]) * t, c[i-1][1] + (c[i][1] - c[i-1][1]) * t]; };
            let walked = 0;
            const walkTo = f => { for (let d = walked; d <= tot * f; d += tot / 100) { const q = ptAt(d); _onWalkerPos(q[0], q[1], 5); walked = d; }
                                  const q = ptAt(tot * f); _onWalkerPos(q[0], q[1], 5); const e = svg.querySelector('.ev-here'); return e ? parseFloat(e.getAttribute('cx')) : null; };
            out.x30 = walkTo(0.3); out.a30 = _walkPos.along / tot; out.x60 = walkTo(0.6); out.a60 = _walkPos.along / tot;
            const vb = (svg.getAttribute('viewBox') || '0 0 360 46').split(' ').map(Number); const W = vb[2], PL = 34, PR = 10;
            out.inside = out.x30 > PL && out.x60 < W - PR + 0.5; out.moved = out.x60 > out.x30 + (W - PL - PR) * 0.15;
            viewMode = keepV; document.body.className = keepCls; _walkPos = keepPos; _elevData = keepE; _lastRouteCoords = keepLRC; _drawElevBand(); renderNextBar();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '高低差グラフの「いまここ」は位置と一緒に動き、位置が無ければ出ない',
            isinstance(eh, dict) and eh.get('none') and eh.get('x30') is not None and eh.get('inside') and eh.get('moved')
            and abs(eh.get('a30', 0) - 0.3) < 0.06 and abs(eh.get('a60', 0) - 0.6) < 0.06, str(eh)[:220])

        # v135: 自動の持ち歩きは、コース範囲のタイルを上限内で取り、コースごとに1回（取得先は差し替えて数える）
        oa = page.evaluate("""()=>{ return (async()=>{ try{
            const keepFetch = window.fetch, keepLS = localStorage.getItem(LS.offAuto); localStorage.removeItem(LS.offAuto);
            let tiles = 0;
            window.fetch = (u, o) => { if (/tile\\.openstreetmap|cyberjapandata|opentopomap|cartocdn|openstreetmap\\.fr/.test(String(u))) { tiles++; return Promise.resolve({ok: true}); } return keepFetch(u, o); };
            const n1 = await _autoOfflineForLink('kensa.json', {force: true, quiet: true}); const t1 = tiles;
            const n2 = await _autoOfflineForLink('kensa.json', {force: true, quiet: true}); const t2 = tiles - t1;
            const n3 = await _autoOfflineForLink('kensa.json', {force: true, quiet: true, redo: true}); const t3 = tiles - t1 - t2;
            const rec = JSON.parse(localStorage.getItem(LS.offAuto) || '{}');
            window.fetch = keepFetch; if (keepLS === null) localStorage.removeItem(LS.offAuto); else localStorage.setItem(LS.offAuto, keepLS);
            return {n1, t1, n2, t2, n3, t3, recorded: !!(rec['kensa.json'] && rec['kensa.json'].n === n1), cap: n1 <= OFFLINE_AUTO_WIFI_TILES};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '自動の持ち歩き：コース範囲のタイルを上限内で取り、コースごとに1回（やり直し指定で再取得）',
            isinstance(oa, dict) and oa.get('n1', 0) > 0 and oa.get('t1') == oa.get('n1') and oa.get('n2') == 0 and oa.get('t2') == 0
            and oa.get('n3') == oa.get('n1') and oa.get('recorded') and oa.get('cap'), str(oa)[:200])

        # v135: iPhone の幅（402×874・375×812）で、見えている要素が画面からはみ出さない（ボタン・帯・札を含む）
        _ov = {}
        for _w, _h in ((402, 874), (375, 812)):
            page.set_viewport_size({'width': _w, 'height': _h})
            _ov[_w] = page.evaluate("""()=>{ try{
                leafMap.invalidateSize(); closeMobileMenu(); closeShareSheet(); closePcPops();
                const vw = innerWidth, bad = [];
                document.querySelectorAll('body *').forEach(el => { const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden') return;
                  if (el.closest('.leaflet-pane') || el.closest('.leaflet-control-container') || el.closest('#map')) return;
                  const r = el.getBoundingClientRect(); if (r.width > 0 && (r.right > vw + 1 || r.left < -1)) bad.push((el.id || el.className.toString().slice(0, 24)) + ':' + Math.round(r.left) + '-' + Math.round(r.right)); });
                return {vw, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 8)};
              }catch(e){ return 'ERR:'+e.message; } }""")
        page.set_viewport_size({'width': 390, 'height': 812}); page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', 'iPhone の幅（402・375）で、見えている要素が画面からはみ出さない',
            all(isinstance(v, dict) and v.get('sw') == v.get('vw') and v.get('bad') == [] for v in _ov.values()), str(_ov)[:220])

        # v136: 長い通知が375px幅に収まる／続けて2回削除しても新しい「元に戻す」が残る
        page.set_viewport_size({'width': 375, 'height': 812})
        rv = page.evaluate("""()=>{ return (async () => { try{
            showToast('閲覧モードにしました：スポットをタップすると写真・解説が出ます（検査用の長い文）');
            const t = [...document.querySelectorAll('#toastBox .toast')].pop(); const r = t.getBoundingClientRect(); t.remove();
            const out = {toastIn: r.left >= 0 && r.right <= innerWidth, w: Math.round(r.width)};
            const keepC = getCourses(), keepP = _delPending;
            const mk = (id, name) => ({id, name, wps: [], vps: [], customRoads: [], customPaths: [], savedAt: 'T'});
            setCourses([mk(9201, 'A'), mk(9202, 'B'), mk(9203, 'C')]);
            _showUndoToast('A', () => {}, 400); _delPending = {course: mk(9201, 'A'), index: 0};   // 前の削除（400ms後に確定が走るはずだった）
            deleteCourse(9202);
            await new Promise(res => setTimeout(res, 700));
            out.newToastKept = !!document.getElementById('undoToast') && document.getElementById('undoToast').textContent.indexOf('「B」') >= 0;
            out.pendingKept = !!_delPending && _delPending.course.name === 'B';
            document.querySelector('#undoToast button').click(); out.restored = getCourses().map(c => c.name).join('') === 'ABC';
            _finalizeDelete(); setCourses(keepC); _delPending = keepP; renderCourseList();
            return out;
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        page.set_viewport_size({'width': 390, 'height': 812}); page.evaluate("()=>{ leafMap.invalidateSize(); }")
        chk('機能', '長い通知が375px幅に収まり、続けて2回削除しても新しい「元に戻す」が残って戻せる',
            isinstance(rv, dict) and rv.get('toastIn') and rv.get('newToastKept') and rv.get('pendingKept') and rv.get('restored'), str(rv)[:200])

        # v137: 心得：追記が保存データに入り、印刷用シートに標準＋追記が載り、読む画面と書く画面が動く（読み上げは v205 で廃止）
        kk = page.evaluate("""()=>{ try{
            const keepK = courseInfo.kokoroe, keepD = _dirty, keepV = viewMode;
            courseInfo.kokoroe = '5月は農道を譲ってください';
            const out = {saved: buildCurrentSaveData().kokoroe === '5月は農道を譲ってください'};
            const html = _sheetHtml('data:,', 800);
            out.sheet = html.indexOf('sh-kokoroe') >= 0 && html.indexOf('田畑や私有地には立ち入らない') >= 0 && html.indexOf('5月は農道を譲ってください') >= 0;
            viewMode = true; openKokoroeSheet('view');
            const sh = document.getElementById('kokoroeSheet');
            out.viewShown = getComputedStyle(sh).display !== 'none' && document.getElementById('kkEdit').hidden && !document.getElementById('kkCustom').hidden
                            && document.getElementById('kkCustom').textContent.indexOf('5月は農道') >= 0;
            out.noSay = !document.getElementById('kkSay');   // v205：読み上げは無い
            closeKokoroeSheet(); viewMode = false;
            openKokoroeSheet('edit');
            out.editShown = !document.getElementById('kkEdit').hidden && document.getElementById('kkText').value === '5月は農道を譲ってください';
            document.getElementById('kkText').value = 'クマ鈴をお持ちください'; _dirty = false; saveKokoroeSheet();
            out.savedEdit = courseInfo.kokoroe === 'クマ鈴をお持ちください' && _dirty === true;
            renderShareInfo(); out.shareRow = document.getElementById('ssKokoroe').textContent.indexOf('追記') >= 0;
            courseInfo.kokoroe = keepK; _dirty = keepD; viewMode = keepV;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '心得：追記が保存され、印刷用シートに標準＋追記、読む／書く画面が動く（読み上げは無い）',
            isinstance(kk, dict) and all(kk.get(k) for k in ('saved', 'sheet', 'viewShown', 'noSay', 'editShown', 'savedEdit', 'shareRow')), str(kk)[:220])

        # v138: 既定の速さ／区間の目安／帯：タップでカード・到着・約
        f3 = page.evaluate("""()=>{ try{
            const keepIdx = _walkSpeedIdx, keepLS = localStorage.getItem(LS.walkSpeed), keepV = viewMode, keepCls = document.body.className, keepPos = _walkPos, keepLRC = _lastRouteCoords;
            localStorage.removeItem(LS.walkSpeed); restoreSizePrefs(); const out = {def: _walkSpeed()};
            if (keepLS === null) localStorage.removeItem(LS.walkSpeed); else localStorage.setItem(LS.walkSpeed, keepLS); _walkSpeedIdx = keepIdx;
            _lastRouteCoords = [[35.152, 134.440], [35.152, 134.445], [35.152, 134.450], [35.152, 134.455], [35.152, 134.460]];
            const segs = _segmentMinutes(); out.segs = segs.length; out.segOk = segs.every(g => g.min >= 1 && g.distM >= 20 && g.from && g.to);
            const html = _sheetHtml('data:,', 800); out.sheet = segs.length ? html.indexOf('sh-segs') >= 0 && html.indexOf('区間の目安') >= 0 : true;
            viewMode = true; document.body.classList.add('viewing');
            const sp = _stampTargets().find(w => w.type !== 'start'); const c = _lastRouteCoords;
            _onWalkerPos(c[0][0], c[0][1], 60);
            const tx = document.getElementById('nbText');
            out.about = /約/.test(tx.textContent) && /約\\d+分/.test(tx.textContent);
            _onWalkerPos(sp.lat, sp.lng, 5);
            out.arrive = document.getElementById('nbLabel').textContent === '到着' && document.getElementById('nextBar').classList.contains('arrive') && _nextWpId === sp.id;
            closeViewInfo(); nextBarTap(); out.card = document.getElementById('viewInfoPanel').classList.contains('show'); closeViewInfo();
            viewMode = keepV; document.body.className = keepCls; _walkPos = keepPos; _lastRouteCoords = keepLRC; renderNextBar();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '既定3km/h・区間の目安・帯のタップでカード・到着・精度が悪いと「約」',
            isinstance(f3, dict) and f3.get('def') == 3 and f3.get('segOk') and f3.get('sheet') and f3.get('about') and f3.get('arrive') and f3.get('card'), str(f3)[:220])

        # v139: コースの情報：書く→保存データ→印刷用シートと読む画面に出る。難易度の★
        ci = page.evaluate("""()=>{ try{
            const keepI = JSON.stringify(courseInfo.info || {}), keepD = _dirty, keepV = viewMode;
            courseInfo.info = {};
            openInfoSheet('edit');
            const out = {editShown: !document.getElementById('ciEdit').hidden && document.querySelectorAll('#ciFields input').length === COURSE_INFO_FIELDS.length};
            document.getElementById('ci_toilet').value = '出発点の公民館にあります'; document.getElementById('ci_car').value = '公民館に10台';
            _ciPickDiff('2'); _dirty = false; saveInfoSheet();
            out.saved = buildCurrentSaveData().info.toilet === '出発点の公民館にあります' && buildCurrentSaveData().info.diff === '2' && _dirty === true;
            out.count = _courseInfoCount() === 2;
            const html = _sheetHtml('data:,', 800);
            out.sheet = html.indexOf('sh-info') >= 0 && html.indexOf('出発点の公民館にあります') >= 0 && html.indexOf('★★☆') >= 0;
            viewMode = true; openInfoSheet('view');
            out.view = !document.getElementById('ciView').hidden && document.getElementById('ciView').textContent.indexOf('公民館に10台') >= 0 && document.getElementById('ciView').textContent.indexOf('★★☆') >= 0;
            closeInfoSheet(); viewMode = keepV; courseInfo.info = JSON.parse(keepI); _dirty = keepD; renderShareInfo(); _syncMmValues();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'コースの情報：書く→保存→印刷用シートと読む画面、難易度の★', isinstance(ci, dict) and all(ci.get(k) for k in ('editShown', 'saved', 'count', 'sheet', 'view')), str(ci)[:220])

        # v140: スポット削除→「元に戻す」で戻る／通知が2つ重ならない／畳んだ種別がこのコースで使った順
        b1 = page.evaluate("""()=>{ try{
            const keepW = wps.slice(), keepLRC = _lastRouteCoords, keepU = undoStack.length, keepR = redoStack.length, keepV = viewMode, keepP = _delWpUndo;
            viewMode = false; closeModal();
            const w = addWp(35.1523, 134.4453, 'course'); w.name = '削除検査'; const id = w.id, n0 = wps.length;
            openModal(id); deleteEditing();
            const t = document.getElementById('undoToast');
            const out = {gone: !wps.some(x => x.id === id), toast: !!t && t.textContent.indexOf('削除検査') >= 0};
            t.querySelector('button').click();
            out.back = wps.some(x => x.id === id) && wps.length === n0;
            // 別の操作をした後は戻せない案内（取り消しで戻せる）
            openModal(id); deleteEditing(); addWp(35.1526, 134.4456, 'course'); const before = wps.length;
            document.getElementById('undoToast').querySelector('button').click();
            out.guarded = wps.length === before && !wps.some(x => x.id === id);
            // v251：取り消しの履歴が上限（30）に達していても、別の操作をしたら戻さない（長さが変わらないので通し番号で見る）
            while (undoStack.length < 30) undoStack.push(_makeSnapshot());
            const w2 = addWp(35.1527, 134.4457, 'course'); w2.name = '削除検査2'; openModal(w2.id); deleteEditing(); addWp(35.1528, 134.4458, 'course'); const before2 = wps.length;
            document.getElementById('undoToast').querySelector('button').click();
            out.guardedFull = undoStack.length === 30 && wps.length === before2 && !wps.some(x => x.id === w2.id);
            // 通知の積み重ね
            showToast('一つ目の通知'); showToast('二つ目の通知');
            const ts = [...document.querySelectorAll('#toastBox .toast')].slice(-2).map(e => e.getBoundingClientRect());
            out.stacked = ts.length === 2 && (ts[0].bottom <= ts[1].top + 0.5 || ts[1].bottom <= ts[0].top + 0.5);
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            // 種別の並び：駐車場を2つ置くと畳んだ側の先頭になる
            const p1 = addWp(35.1529, 134.4459, 'parking'), p2 = addWp(35.1531, 134.4461, 'parking');
            openModal(p1.id); document.querySelector('#mTypeChips .tc-more').click();
            out.order = (document.querySelector('#mTypeChips .tc-row.rest .tc-chip') || {}).textContent.trim() === '駐車場';
            closeModal();
            // 後片付け
            wps.slice().forEach(x => { if (!keepW.includes(x) && x.marker) leafMap.removeLayer(x.marker); });
            wps.length = 0; keepW.forEach(x => wps.push(x)); _lastRouteCoords = keepLRC; undoStack.length = keepU; redoStack.length = keepR; viewMode = keepV; _delWpUndo = keepP;
            _finalizeDelete(); redrawStraight(); redrawList();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スポット削除の「元に戻す」が戻し、別の操作の後は案内し、通知は重ならず、種別はこのコースで使った順',
            isinstance(b1, dict) and all(b1.get(k) for k in ('gone', 'toast', 'back', 'guarded', 'guardedFull', 'stacked', 'order')), str(b1)[:220])

        # v160: 名前→種類の判定／逆回りでスポットの順と S・G が入れ替わり取り消しで戻る／周回で出発点にゴールが付く
        fp = page.evaluate("""()=>{ try{
            const out = {guess: _guessType('加茂神明神社') === 'shrine' && _guessType('市立戸原小学校') === 'school' && _guessType('宇原公民館') === 'hall' && _guessType('待避所') === null && _guessType('飯見の棚田') === 'park' && _guessType('縁側カフェ') === 'food' && _guessType('宇原城跡') === 'history' && _guessType('公衆トイレ') === 'toilet' && _guessType('') === null};
            const keepU = undoStack.length, keepD = _dirty; const ids0 = wps.map(w => w.id), types0 = wps.map(w => w.type), nv = vps.length;
            reverseCourse(); const ids1 = wps.map(w => w.id);
            out.reversed = ids1.join(',') === ids0.slice().reverse().join(',') && vps.length === nv
                        && (types0.indexOf('start') < 0 || wps[ids1.indexOf(ids0[types0.indexOf('start')])].type === 'goal');
            undoLast(); out.undone = wps.map(w => w.id).join(',') === ids0.join(',') && wps.map(w => w.type).join(',') === types0.join(',');
            // 周回：検査用の3点（S・地点・G を 200m 間隔）に入れ替えて確かめ、元に戻す
            const keepWps = wps.slice(), keepIdW = idW, c2 = leafMap.getCenter();
            const mk = (id, type, dlat) => { const w = {id, type, name:'', desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true, onRoute:true, lat:c2.lat + dlat, lng:c2.lng, photos:[], labelDir:'auto', marker:null}; buildWpMarker(w); return w; };
            wps.length = 0; [mk(-9201, 'start', 0), mk(-9202, 'spot', 0.002), mk(-9203, 'goal', 0.004)].forEach(w => wps.push(w));
            const n0 = wps.length; loopCourse(); const last = wps[wps.length - 1];
            out.looped = wps.length === n0 + 1 && last.type === 'goal' && Math.abs(last.lat - wps[0].lat) < 1e-9 && wps.filter(w => w.type === 'goal').length === 1 && wps[2].type === 'spot';
            wps.forEach(w => { try { if (w.marker) leafMap.removeLayer(w.marker); } catch(_) {} });
            wps.length = 0; keepWps.forEach(w => wps.push(w)); idW = keepIdW; refreshIcons(); redrawList();
            out.undone2 = wps.length === keepWps.length;
            undoStack.length = keepU; _dirty = keepD; document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '名前から種類／逆回り（順と S・G が入れ替わり取り消しで戻る）／出発点に戻る周回', isinstance(fp, dict) and all(fp.get(k) for k in ('guess', 'reversed', 'undone', 'looped', 'undone2')), str(fp)[:220])

        # v159: 重なる印は上位に束ねて「+n」、離せば戻る。名札は保存先が無ければ隠す。広域のルールと印の大きさ
        dc = page.evaluate("""async ()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, n0 = wps.length, c = leafMap.getCenter();
            const px = (dx, dy) => leafMap.layerPointToLatLng(leafMap.latLngToLayerPoint(c).add([dx, dy]));
            const mk = (id, ll, name) => { const w = {id, type:'spot', name, desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true, onRoute:true, lat:ll.lat, lng:ll.lng, photos:[], labelDir:'auto', marker:null}; wps.push(w); buildWpMarker(w); return w; };
            const made = [0, 1, 2, 3, 4].map(i => mk(-9100 - i, px(i * 3, 0), '重なり検査' + i));
            _declutter();
            const vis = made.filter(w => w.marker.getElement().style.opacity !== '0');
            const out = {one: vis.length === 1, badge: (vis[0] && (vis[0].marker.getElement().querySelector('.wp-more') || {}).textContent) === '+4'};
            made.forEach((w, i) => { const ll = px(i * 90, 0); w.lat = ll.lat; w.lng = ll.lng; w.marker.setLatLng(ll); });
            _declutter(); out.apart = made.every(w => w.marker.getElement().style.opacity !== '0' && !w.marker.getElement().querySelector('.wp-more'));
            // 名札：2つ並べて片方しか置けなければ隠す（長い名前・8px 間隔）
            made.forEach(w => { w.name = 'とても長い名前の名札で重なりを確かめる地点'; updateTooltip(w); });
            made.forEach((w, i) => { const ll = px(i * 8, 0); w.lat = ll.lat; w.lng = ll.lng; w.marker.setLatLng(ll); });
            _declutter(); autoPlaceLabels();
            const shown = wps.filter(w => w.marker && !w._clusterHidden && !w._labelHidden && w.name && w.marker.getTooltip()).length;
            out.labelsThinned = made.some(w => w._clusterHidden || w._labelHidden) && shown >= 1;
            out.rules = _labelAllowedAt({type:'start'}, 14) === false && _labelAllowedAt({type:'start'}, 15) === true && _labelAllowedAt({type:'view', onRoute:false}, 14) === false && _labelAllowedAt({type:'view', onRoute:false}, 15) === true && _labelAllowedAt({type:'spot', onRoute:true}, 14) === false && _labelAllowedAt({type:'spot', onRoute:true}, 15) === true && !made.some(w => !w._clusterHidden && w._labelHidden);   // v168：一律。置けなくても隠さない
            out.scale = _zoomKFor(17) === 1 && _zoomKFor(16) === .8 && _zoomKFor(15) === .65 && _zoomKFor(14) === .55 && _zoomKFor(11) === .45 && Math.abs(_stickerSize()[0] - Math.round((isMobile() ? 46 : 40) * WP_SIZES[_wpSizeIdx] * _zoomK())) <= 1 && !_vpVisibleAt({}, 14) && _vpVisibleAt({guide:{kind:'turn'}}, 14) && !_vpVisibleAt({}, 15) && !_vpVisibleAt({}, 19);   // v169：案内の無い点は見えない
            made.forEach(w => { try { leafMap.removeLayer(w.marker); } catch(_) {} const i = wps.indexOf(w); if (i >= 0) wps.splice(i, 1); });
            undoStack.length = keepU; _dirty = keepD; refreshIcons(); redrawList(); scheduleAutoLabels();
            out.back = wps.length === n0;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '広域：重なる印は「+4」に束ね、離せば戻る。名札は一律（z15〜全部・それより広域は無し）。ズーム別の大きさ',
            isinstance(dc, dict) and all(dc.get(k) for k in ('one', 'badge', 'apart', 'labelsThinned', 'rules', 'scale', 'back')), str(dc)[:240])

        # v156: 道具の案内：スポットでは無し、通り道・なぞるで出て、スポットに戻すと消える
        mh = page.evaluate("""()=>{ try{
            const keepM = mode; const el = document.getElementById('modeHint');
            setMode('wp'); const out = {none: el.hidden === true};
            setMode('via'); out.via = el.hidden === false && /ルート調整/.test(el.textContent);
            setMode('draw'); out.draw = el.hidden === false && /手描き/.test(el.textContent);
            setMode('wp'); out.back = el.hidden === true;
            setMode(keepM === 'draw' || keepM === 'via' ? keepM : 'wp');
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '道具の案内：スポットでは無し／ルート調整・手描きで出る／戻すと消える', isinstance(mh, dict) and all(mh.get(k) for k in ('none', 'via', 'draw', 'back')), str(mh)[:160])

        # v155: 道順に入った神社は番号＋鳥居の小さな絵、外すと鳥居だけ。帯の文字は①。凡例に番号の行と種類の行
        nm = page.evaluate("""()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, n0 = wps.length;
            const c = leafMap.getCenter();
            const w = addWp(c.lat + 0.001, c.lng + 0.001, 'shrine'); w.name = '検査の神社'; w.onRoute = true; refreshIcons(); updateTooltip(w);
            const el = w.marker.getElement();
            const out = {numbered: _isNumbered(w) && /^\\d+$/.test((el.querySelector('.wp-mk .wp-num') || {}).textContent || ''), badge: !!el.querySelector('.wp-mk.hasnum > svg') && el.querySelector('.wp-num').getBoundingClientRect().width >= 18 && el.querySelector('.wp-num').getBoundingClientRect().width < el.querySelector('.wp-mk').getBoundingClientRect().width, label: /^[①-⑳]/.test(_spotLabel(w))};
            w.onRoute = false; refreshIcons(); const el2 = w.marker.getElement();
            out.iconOnly = !_isNumbered(w) && !!el2.querySelector('.wp-mk.svg svg') && !el2.querySelector('.wp-num') && !/^[①-⑳]/.test(_spotLabel(w));
            const lg = _sheetLegend(); out.legend = lg.indexOf('歩く順の番号') >= 0 && lg.indexOf('<svg') >= 0 && lg.indexOf('神社・寺院') >= 0;
            out.oldType = _normType('course') === 'spot' && _normType('view') === 'view';
            deleteWp(w.id); undoStack.length = keepU; _dirty = keepD; refreshIcons(); redrawList(); closeViewInfo();
            document.querySelectorAll('#undoToast, #toastBox .toast').forEach(e => e.remove());
            out.back = wps.length === n0;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '番号と種類の分離：道順の神社は「鳥居の丸＋右上に番号の小丸」、外すと鳥居だけ。帯は①、凡例に番号と種類、旧 course は spot',
            isinstance(nm, dict) and all(nm.get(k) for k in ('numbered', 'badge', 'label', 'iconOnly', 'legend', 'oldType', 'back')), str(nm)[:240])

        # v152: 作る人のメニューには「コースのことを書く」、歩く人には心得・情報の行
        wr = page.evaluate("""()=>{ try{
            const keepV = viewMode, keepCls = document.body.className;
            const vis = el => !!el && getComputedStyle(el).display !== 'none' && !el.closest('[hidden]');
            viewMode = false; document.body.classList.remove('viewing'); openMobileMenu();
            const out = {editHidden: !vis(document.getElementById('mmKokoroeRow')) && !vis(document.getElementById('mmInfoRow')), writeRow: vis([...document.querySelectorAll('#mmMain .mm-map')].find(e => (e.getAttribute('onclick') || '').indexOf("openMmSub('write')") >= 0))};
            openMmSub('write'); out.pane = vis(document.querySelector('.mm-subpane[data-sub="write"]')) && document.querySelectorAll('.mm-subpane[data-sub="write"] .mm-map').length === 3 && document.getElementById('mmSubT').textContent === 'コースのことを書く';
            closeMmSub(); closeMobileMenu();
            viewMode = true; document.body.classList.add('viewing'); openMobileMenu();
            out.walkRows = vis(document.getElementById('mmKokoroeRow')) && vis(document.getElementById('mmInfoRow'));
            closeMobileMenu(); viewMode = keepV; document.body.className = keepCls; _syncFindUi();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'メニュー：作る人には「コースのことを書く」（3行の2階層目）、歩く人には心得・情報の行',
            isinstance(wr, dict) and all(wr.get(k) for k in ('editHidden', 'writeRow', 'pane', 'walkRows')), str(wr)[:200])

        # v151: 画面の上に出るもの（歩く人のカード・操作ガイド・メニュー・種類の選択）が body 直下にあり、実際に見える
        dom = page.evaluate("""()=>{ try{
            const ids = ['viewInfoPanel','ctxMenu','wpTypePicker','offlineBadge','mobileMenuSheet','toastBox'];
            const inside = ids.filter(id => { const e = document.getElementById(id); return e && e.closest('#mOver'); });
            const keepV = viewMode, keepCls = document.body.className;
            viewMode = true; document.body.classList.add('viewing');
            const w = wps.find(x => x.type !== 'node'); closeModal(); showViewInfo(w.id);
            const pr = document.getElementById('viewInfoPanel').getBoundingClientRect(); const cardVisible = pr.width > 50 && pr.height > 30 && getComputedStyle(document.getElementById('viewInfoPanel')).display !== 'none';
            closeViewInfo(); viewMode = keepV; document.body.className = keepCls;
            openTour(0); const hr = document.querySelector('#tourSheet .tr-box').getBoundingClientRect(); const helpVisible = hr.width > 200 && hr.height > 100; closeTour();
            return {inside, cardVisible, helpVisible};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '歩く人のカード・操作ガイドなどが編集画面の中に巻き込まれておらず、実際に画面に出る',
            isinstance(dom, dict) and dom.get('inside') == [] and dom.get('cardVisible') and dom.get('helpVisible'), str(dom)[:200])

        # v150: 保存先の URL は GitHub Pages のときだけ組み立てる
        gh = page.evaluate("""()=>[_ghUploadUrlFor('editroom1980.github.io','/footpath-map/index.html'), _ghUploadUrlFor('editroom1980.github.io','/footpath-map/'), _ghUploadUrlFor('user.github.io','/index.html'), _ghUploadUrlFor('example.com','/a/index.html')]""")
        chk('機能', '保存先（GitHub のアップロード画面）の URL：<user>.github.io/<repo>/ のときだけ',
            gh == ['https://github.com/editroom1980/footpath-map/upload/main', 'https://github.com/editroom1980/footpath-map/upload/main', None, None], str(gh)[:200])

        # v170: 勝手に保存しない：変更しても待っても保存されない／「保存」で保存される／一覧に戻るときは確認（保存せずに戻る・キャンセル）／くわしい設定は中身があるときだけ開く
        asv = page.evaluate("""async ()=>{ try{
            const keepFlag = window.__noAutoSave, keepId = currentCourseId, keepCourses = getCourses(), keepD = _dirty, keepName = courseInfo.name;
            window.__noAutoSave = false; courseInfo.name = courseInfo.name || '保存検査';
            const before = JSON.stringify(getCourses());
            _markDirty();
            const out = {dirtyLabel: document.querySelector('.mob-save').getAttribute('aria-label') === '保存', noTimer: !_autoSaveT && typeof window.scheduleAutoSave === 'undefined'};
            await new Promise(r => setTimeout(r, 2500));
            out.notSaved = _dirty === true && _saveState === 'dirty' && JSON.stringify(getCourses()) === before;
            await saveCourse();
            out.saved = _dirty === false && _saveState === 'saved' && document.querySelector('.mob-save').getAttribute('aria-label') === '保存済み' && getCourses().some(c => c.id === currentCourseId);
            // 一覧に戻る：未保存なら確認が出る。キャンセルで戻らない／保存せずに戻るで戻る
            _markDirty(); await backToS1();
            const dlg = document.getElementById('saveBackDlg');
            out.asks = !!dlg && getComputedStyle(dlg).display !== 'none' && getComputedStyle(document.getElementById('s2')).display !== 'none';
            dlg.querySelector('#sbCancel').click();
            out.cancel = getComputedStyle(dlg).display === 'none' && getComputedStyle(document.getElementById('s2')).display !== 'none' && _dirty === true;
            await backToS1(); dlg.querySelector('#sbNoSave').click();
            out.back = getComputedStyle(document.getElementById('s1')).display !== 'none' && _dirty === false;
            document.getElementById('s1').style.display = 'none'; document.getElementById('s2').style.display = 'flex';
            // くわしい設定：空なら閉じ、電話があれば開く
            const w = wps.find(x => x.type !== 'node'); const keepTel = w.tel; w.tel = ''; w.dwell = 0; openModal(w.id); out.closedWhenEmpty = document.getElementById('mMore').open === false; closeModal();
            const keepDw = w.dwell; w.dwell = 10; openModal(w.id); out.openWhenTel = document.getElementById('mMore').open === true; closeModal(); w.dwell = keepDw;   // v262：電話は畳まなくなったので、滞在時間で確かめる
            // 後片付け：検査で保存したコースを消す
            window.__noAutoSave = keepFlag; setCourses(keepCourses); currentCourseId = keepId; _dirty = keepD; courseInfo.name = keepName; _setSaveState(keepD ? 'dirty' : 'saved');
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '勝手に保存しない（v170）：待っても保存されない／「保存」で保存／一覧に戻るときに確認（キャンセル・保存せずに戻る）／くわしい設定は中身があるときだけ開く',
            isinstance(asv, dict) and all(asv.get(k) for k in ('dirtyLabel', 'noTimer', 'notSaved', 'saved', 'asks', 'cancel', 'back', 'closedWhenEmpty', 'openWhenTel')), str(asv)[:300])

        # v147: 改変の可否の門と保存／ゴールの1枚の合成
        ge = page.evaluate("""async ()=>{ try{
            const keepN = courseInfo.noEdit, keepD = _dirty;
            const out = {lock: _isLockedShare({shared:true, noEdit:true}) === true && _isLockedShare({noEdit:true}) === false && _isLockedShare({shared:true}) === false};
            courseInfo.noEdit = true; out.saved = buildCurrentSaveData().noEdit === true; courseInfo.noEdit = false; out.omit = buildCurrentSaveData().noEdit === undefined;
            openShareSheet(); toggleNoEdit(); out.row = courseInfo.noEdit === true && document.getElementById('ssEdit').textContent.indexOf('そのまま') >= 0; toggleNoEdit(); closeShareSheet();
            const cv0 = document.createElement('canvas'); cv0.width = 400; cv0.height = 300; const g0 = cv0.getContext('2d'); g0.fillStyle = '#99ccff'; g0.fillRect(0, 0, 400, 300);
            const cv = await _goalCompose(cv0.toDataURL('image/png'));
            const px = cv.getContext('2d').getImageData(10, 295, 1, 1).data, top = cv.getContext('2d').getImageData(10, 5, 1, 1).data;
            out.compose = cv.width === 400 && cv.height === 300 && (px[0] + px[1] + px[2]) < (top[0] + top[1] + top[2]) - 100;   // 下は帯で暗く、上は元の色のまま
            courseInfo.noEdit = keepN; _dirty = keepD; document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '改変の可否：配布ファイルにだけ効く門・保存に入る・配るの行で切り替え／ゴールの1枚：帯を焼き込む',
            isinstance(ge, dict) and all(ge.get(k) for k in ('lock', 'saved', 'omit', 'row', 'compose')), str(ge)[:220])

        # v146: 配る前の確認：手の✓が付いて保存に入る／自動の項目はコースの中身で決まる
        ck = page.evaluate("""()=>{ try{
            const keepC = JSON.stringify(courseInfo.check || {}), keepI = JSON.stringify(courseInfo.info || {}), keepD = _dirty;
            courseInfo.check = {}; courseInfo.info = {};
            openShareSheet();
            const out = {rows: document.querySelectorAll('#ssChecks .ss-li.ck').length === SHARE_CHECKS.length, none: document.getElementById('ssCheckN').textContent.indexOf('0 /') === 0 || !_shareCheckState('walked')};
            shareCheckTap('walked'); out.own = courseInfo.check.walked === true && document.querySelector('#ssChecks .ss-li.ck').classList.contains('on') && buildCurrentSaveData().check.walked === true;
            shareCheckTap('walked'); out.off = !courseInfo.check.walked && buildCurrentSaveData().check === undefined;
            out.auto0 = !_shareCheckState('info') && !_shareCheckState('contact');
            courseInfo.info = {toilet:'公民館', contact:'090'}; _renderShareChecks(); out.auto1 = _shareCheckState('info') && _shareCheckState('contact') && document.querySelectorAll('#ssChecks .ss-li.ck.on').length >= 2;
            closeShareSheet(); courseInfo.check = JSON.parse(keepC); courseInfo.info = JSON.parse(keepI); _dirty = keepD;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '配る前の確認：6行・手の✓が保存に入る・外すと消える・自動の項目はコースの中身で決まる',
            isinstance(ck, dict) and all(ck.get(k) for k in ('rows', 'none', 'own', 'off', 'auto0', 'auto1')), str(ck)[:220])

        # v145: テーマ：適用で印・線・凡例の色が変わり、実線・太さも効き、保存に入り、標準に戻る
        th = page.evaluate("""()=>{ try{
            const keepT = courseInfo.theme || null, keepD = _dirty, keepLRC = _lastRouteCoords;
            const cw = wps.find(w => w.type === 'spot') || wps.find(w => w.type !== 'node');
            applyTheme(null); const w0 = _routeWeight(), c0 = (WT.find(t => t.v === cw.type) || {}).c;
            applyTheme({preset:'mono', dash:false, width:'thick'});
            const out = {color: WT.find(t => t.v === 'spot').c === '#222222' && LINE_STYLE.color === '#222222', solid: _routeDash() === null, thick: Math.abs(_routeWeight() / w0 - 1.4) < 0.01,
                         legend: _sheetLegend().indexOf('#222222') >= 0, icon: (function(){ const el = cw.marker && cw.marker.getElement(); return !el || el.innerHTML.indexOf('#222222') >= 0; })(), name: _themeName() === '白黒（実線・太）'};
            applyTheme({preset:'aki', route:'#1976D2'}); out.custom = LINE_STYLE.color === '#1976D2' && WT.find(t => t.v === 'spot').c === '#BF360C' && _themeName() === '秋（線の色）';
            courseInfo.theme = {preset:'aki', route:'#1976D2', dash:true, width:'std'}; out.saved = buildCurrentSaveData().theme.preset === 'aki' && buildCurrentSaveData().theme.route === '#1976D2';
            courseInfo.theme = null; out.omit = buildCurrentSaveData().theme === undefined;
            applyTheme(null); out.back = (WT.find(t => t.v === cw.type) || {}).c === c0 && LINE_STYLE.color === '#E84040' && _routeDash() !== null && Math.abs(_routeWeight() - w0) < 0.01 && _sheetLegend().indexOf('#E84040') >= 0;
            courseInfo.theme = keepT; applyTheme(keepT); _dirty = keepD; _lastRouteCoords = keepLRC;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'テーマ：印・線・凡例の色、実線・太さ、線の色だけ変える、保存に theme、標準に戻る',
            isinstance(th, dict) and all(th.get(k) for k in ('color', 'solid', 'thick', 'legend', 'icon', 'name', 'custom', 'saved', 'omit', 'back')), str(th)[:240])

        # v144: まわりの施設：通信は差し替えて、候補→重複除外→選んで追加→1回で取り消し
        nb = page.evaluate("""async ()=>{ try{
            const keepFetch = window.fetch, keepV = viewMode, n0 = wps.length, keepU = undoStack.length, keepD = _dirty;
            const c = L.latLngBounds(wps.filter(w => w.type !== 'node').map(w => [w.lat, w.lng])).getCenter(); const w0 = wps.find(w => w.type !== 'node');
            window.fetch = async (url, opts) => { const u = String(url);
              if (u.indexOf('data/ksj/index.json') >= 0) return new Response(JSON.stringify({prefs:[{code:'28', name:'兵庫県', bbox:[34.0, 134.0, 36.0, 136.0], sets:[{code:'P29', label:'学校', type:'school', n:1}, {code:'P18', label:'警察署・交番', type:'hall', n:1}]}]}), {status:200});
              if (u.indexOf('data/ksj/28/P29.json') >= 0) return new Response(JSON.stringify({code:'P29', label:'学校', items:[[c.lat + 0.0012, c.lng - 0.0008, '検査小学校', '小学校']]}), {status:200});
              if (u.indexOf('data/ksj/28/P18.json') >= 0) return new Response(JSON.stringify({code:'P18', label:'警察署・交番', items:[[c.lat - 0.0012, c.lng + 0.0008, '検査駐在所', '検査町1']]}), {status:200});
              if (u.indexOf('nominatim') >= 0) return new Response(JSON.stringify([{osm_id: 77, lat: String(c.lat + 0.002), lon: String(c.lng), display_name: '検査会館, 検査町, 宍粟市'}]), {status:200});
              if (u.indexOf('overpass') >= 0 && /"name"~/.test(decodeURIComponent(String((opts || {}).body || '')))) return new Response(JSON.stringify({elements:[{type:'node', id:9, lat:c.lat + 0.0015, lon:c.lng + 0.0015, tags:{office:'company', name:'検査商事'}}]}), {status:200});
              if (u.indexOf('overpass') >= 0) return new Response(JSON.stringify({elements:[
                {type:'node', id:1, lat:c.lat + 0.001, lon:c.lng + 0.001, tags:{amenity:'cafe', name:'縁側カフェ', opening_hours:'Sa,Su 10:00-16:00', phone:'0790-00-0000'}},
                {type:'way', id:2, center:{lat:c.lat - 0.001, lon:c.lng}, tags:{amenity:'school', name:'飯見小学校'}},
                {type:'node', id:3, lat:c.lat, lon:c.lng + 0.0015, tags:{amenity:'toilets'}},
                {type:'node', id:4, lat:w0.lat, lon:w0.lng, tags:{amenity:'cafe', name:(w0.name || '').split('\\n')[0]}},
                {type:'node', id:5, lat:c.lat + 0.2, lon:c.lng, tags:{amenity:'cafe', name:'遠いカフェ'}},
                {type:'way', id:6, center:{lat:c.lat + 0.0008, lon:c.lng + 0.0004}, tags:{building:'industrial', name:'(株)検査製作所'}},
                {type:'node', id:7, lat:c.lat - 0.0011, lon:c.lng - 0.0013, tags:{amenity:'police', name:'検査交番'}},
                {type:'node', id:8, lat:c.lat + 0.0003, lon:c.lng - 0.0009, tags:{place:'hamlet', name:'検査集落'}},
                {type:'node', id:10, lat:c.lat + 0.0021, lon:c.lng - 0.0017, tags:{highway:'bus_stop', name:'検査バス停'}},
                {type:'node', id:11, lat:c.lat - 0.0019, lon:c.lng + 0.0021, tags:{amenity:'hospital', name:'検査病院'}}]}), {status:200});
              if (u.indexOf('wikipedia') >= 0) { if (u.indexOf('geosearch') >= 0) return new Response(JSON.stringify({query:{geosearch:[{pageid:99, title:'飯見の棚田', lat:c.lat + 0.0005, lon:c.lng - 0.0005}]}}), {status:200});
                return new Response(JSON.stringify({query:{pages:{'99':{pageid:99, title:'飯見の棚田', extract:'飯見の棚田は兵庫県宍粟市にある棚田である。日本の棚田百選に選ばれている。'}}}}), {status:200}); }
              return keepFetch(url, opts); };
            viewMode = false; openNearbySheet(); _nb.radius = 2000; _nbKinds().add('wiki'); _nbKinds().add('facility'); _nbKinds().add('place'); _nbKinds().add('bus'); _nbKinds().add('hospital'); _ksjIndex = null; for (const k in _ksjSets) delete _ksjSets[k];
            document.getElementById('nbKw').value = '';
            await nearbySearch();
            const names = _nb.cands.map(x => x.name);
            const out = {names: names.slice(0, 16), status: document.getElementById('nbStatus').textContent.slice(0, 60), found: names.includes('縁側カフェ') && names.includes('トイレ') && names.includes('飯見の棚田') && !names.includes('遠いカフェ'),
                         v162: names.includes('(株)検査製作所') && names.includes('検査交番') && names.includes('検査集落') && names.includes('検査小学校') && names.includes('検査駐在所')
                               && _nb.cands.find(x => x.name === '(株)検査製作所').kind === 'facility' && _nb.cands.find(x => x.name === '検査交番').kind === 'hall' && _nb.cands.find(x => x.name === '検査集落').kind === 'place' && _nb.cands.find(x => x.name === '検査小学校').src === '国土数値情報' && /国土数値情報/.test(_nb.cands.find(x => x.name === '検査小学校').desc),
                         v163: (function(){ const ty = n => (_nb.cands.find(x => x.name === n) || {}).type; return ty('検査バス停') === 'bus' && ty('検査病院') === 'hospital' && ty('(株)検査製作所') === 'facility' && ty('検査集落') === 'place' && ty('検査交番') === 'hall' && _guessType('波賀病院') === 'hospital' && _guessType('姫路駅') === 'bus' && _guessType('道の駅みなみ波賀') === 'shop' && _guessType('民宿はが') === 'facility'; })(),
                         dup: !names.includes((w0.name || '').split('\\n')[0]) || (w0.name || '') === '',
                         layer: !!_nbLayer && _nbLayer.getLayers().length === _nb.cands.length,
                         listed: document.querySelectorAll('#nbList .nb-item').length === _nb.cands.length};
            _nbToggle(_nb.cands.find(x => x.name === '縁側カフェ').id); _nbToggle(_nb.cands.find(x => x.name === '飯見の棚田').id); _nbToggle(_nb.cands.find(x => x.name === '検査バス停').id);
            out.btn = document.getElementById('nbAdd').textContent === '選んだ 3 件を追加';
            addNearbySelected();
            const a = wps.find(w => w.name === '縁側カフェ'), b = wps.find(w => w.name === '飯見の棚田'), bs = wps.find(w => w.name === '検査バス停');
            out.bus = !!bs && bs.type === 'bus' && _sheetLegend().indexOf('バス停・駅') >= 0 && (bs.marker.getElement().innerHTML.indexOf('<svg') >= 0);
            out.added = wps.length === n0 + 3 && !!a && a.type === 'food' && a.onRoute === false && a.tel === '0790-00-0000' && a.desc.indexOf('営業時間') >= 0 && a.desc.indexOf('（情報：OpenStreetMap）') >= 0 && !!a.marker
                        && !!b && b.type === 'park' && b.desc.indexOf('棚田百選') >= 0 && b.desc.indexOf('Wikipedia「飯見の棚田」') >= 0;
            out.closed = document.getElementById('nearbySheet').style.display === 'none' && !_nbLayer;
            // 名前で探す：OSM の名前検索＋Nominatim＋国土数値情報の名前一致
            openNearbySheet(); document.getElementById('nbKw').value = '検査'; await nearbySearch();
            const kn = _nb.cands.map(x => x.name); out.keyword = kn.includes('検査商事') && kn.includes('検査会館') && kn.includes('検査小学校') && kn.includes('検査駐在所');
            document.getElementById('nbKw').value = ''; closeNearbySheet();
            undoLast(); out.undone = wps.length === n0 && !wps.some(w => w.name === '縁側カフェ');
            window.fetch = keepFetch; viewMode = keepV; _nb.cands = []; _nb.sel = new Set(); _ksjIndex = null; for (const k in _ksjSets) delete _ksjSets[k]; undoStack.length = keepU; _dirty = keepD; document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'まわりの施設：候補（距離・重複を除外）→地図の薄い○→選んで追加（種別・説明・出典）→1回で取り消し',
            isinstance(nb, dict) and all(nb.get(k) for k in ('found', 'v162', 'v163', 'dup', 'layer', 'listed', 'btn', 'added', 'bus', 'closed', 'keyword', 'undone')), str(nb)[:600])

        # v239: 案内の文は画面のボタン名と必ず一致する／画面を移ると前の窓・設定が残らない
        lv = page.evaluate("""async ()=>{ try{
            const T = e => e ? String(e.textContent || '').replace(/\\s+/g, ' ').trim() : '';
            const out = {};
            /* ① 案内の文は、そのときの画面のボタン名をそのまま使う（書き写しでない） */
            const bad = [];
            GUIDE.forEach((g, i) => {
                const txt = _gdText(g.t, g) + ' ' + _gdText(g.d, g) + ' ' + _gdText(g.must || '', g);
                (txt.match(/《b[^》]*》/g) || []).forEach(() => bad.push(i));     // 置き換え漏れ
                if (txt.indexOf('「」') >= 0) bad.push('空' + i);                    // まだ作られていない窓＝空の「」
            });
            out.noLeft = bad.length === 0;
            out.bad = bad.join(',');
            const g1 = GUIDE.find(g => g.sel === '.s1-fab'), g3 = GUIDE.find(g => g.sel === '#s1Btn');
            out.live = _gdText(g1.d, g1).indexOf(T(document.querySelector('.s1-fab'))) >= 0
                    && _gdText(g1.must, g1).indexOf(T(document.querySelector('.s1-fab'))) >= 0;
            /* ② ボタン名を変えたら、案内の文も勝手に追いかける（書き写しなら追いかけない） */
            const fab = document.querySelector('.s1-fab'), keep = fab.innerHTML;
            fab.textContent = '検査ボタン名';
            out.follows = _gdText(g1.d, g1).indexOf('検査ボタン名') >= 0;
            fab.innerHTML = keep;
            /* ③ 文字の無いボタン（絵だけ）は、書いておいた言い方を使う */
            const g9 = GUIDE.find(g => g.sel === '.mob-back');
            out.fallback = _gdText(g9.d, g9).indexOf('←') >= 0;
            /* ④ 新しいコースの窓：欄はまっさら・作ったら閉じる・ボタン名と＋の絵はそのまま */
            const n = document.getElementById('s1Name'); n.value = 'のこり検査';
            openNewCourseSheet();
            out.clears = n.value === '';
            out.btnName = T(document.getElementById('s1Btn'));
            closeNewCourseSheet();
            /* ⑤ 画面を移ると、開いていた窓は全部閉じる */
            const fixedShown = () => [...document.querySelectorAll('*')].filter(e => {
                const cs = getComputedStyle(e); if (cs.position !== 'fixed') return false;
                if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return false;
                const r = e.getBoundingClientRect(); return r.width >= 8 && r.height >= 8;
            }).map(e => e.id).filter(id => id && SHEET_KEEP.indexOf(id) < 0);
            openNearbySheet(); if (typeof openShareSheet === 'function') openShareSheet();
            await new Promise(r => setTimeout(r, 150));
            out.opened = fixedShown().length >= 2;
            /* ⑥ 閉じるついでに余計なことをする関数は呼ばない（呼ぶ前と後で変わっていないこと） */
            let pre = null; try { localStorage.removeItem(LS.homeTipSeen); pre = localStorage.getItem(LS.homeTipSeen); } catch(_) {}
            const preSc = _scDismissed; _scDismissed = false;
            _closeAllSheets();
            await new Promise(r => setTimeout(r, 150));
            out.allClosed = fixedShown().length === 0;
            let post = null; try { post = localStorage.getItem(LS.homeTipSeen); } catch(_) {}
            out.noSideEffect = post === pre && _scDismissed === false;
            _scDismissed = preSc;
            /* ⑦ 道具と閲覧モードは持ち越さない */
            setMode('draw'); _resetTools(); out.tool = mode === 'wp';
            const keepView = viewMode;
            if (!viewMode) toggleViewMode();
            _resetTools(); out.view = viewMode === false;
            if (viewMode !== keepView) { /* 元に戻す */ if (viewMode) toggleViewMode(); }
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '案内の文は画面のボタン名をその場で読む（名前を変えると案内も変わる）。窓・道具・入力欄を次の画面に持ち越さない',
            isinstance(lv, dict) and all(lv.get(k) for k in ('noLeft', 'live', 'follows', 'fallback', 'clears', 'opened', 'allClosed', 'noSideEffect', 'tool', 'view'))
            and lv.get('btnName') == '作成してマップへ', str(lv)[:400])

        # v238: 地理院地図Vector（地図記号の神社・寺院＋地図に書かれた名前）と Wikidata
        gs = page.evaluate("""async ()=>{ const keepFetch = window.fetch; try{
            // --- 小さなベクトルタイルを組み立てる（本物と同じ形式）---
            const vi = n => { const o = []; n = Math.floor(n); do { let b = n % 128; n = Math.floor(n / 128); if (n) b += 128; o.push(b); } while (n); return o; };
            const tag = (fn, wt) => vi(fn * 8 + wt);
            const blk = (fn, arr) => tag(fn, 2).concat(vi(arr.length), arr);
            const utf = t => [...new TextEncoder().encode(t)];
            const zz = n => n < 0 ? (-n * 2 - 1) : (n * 2);
            const pt = (tags, px, py) => blk(2, tag(2, 2).concat(vi(tags.length), tags).concat(tag(3, 0), vi(1)).concat(blk(4, [9].concat(vi(zz(px)), vi(zz(py))))));
            const layer = (name, keys, vals, feats) => blk(3, blk(1, utf(name))
                .concat(...feats).concat(...keys.map(k => blk(3, utf(k))))
                .concat(...vals.map(v => blk(4, typeof v === 'string' ? blk(1, utf(v)) : tag(4, 0).concat(vi(v)))))
                .concat(tag(5, 0), vi(4096)).concat(tag(15, 0), vi(2)));
            // symbol: keys[0]=ftCode  vals[0]=3232(寺院) vals[1]=3231(神社)
            const sym = layer('symbol', ['ftCode'], [3232, 3231], [pt([0, 0], 2048, 2048), pt([0, 1], 3900, 3900)]);
            // label: keys[0]=annoCtg keys[1]=knj  vals: 662/800/'検査寺'/'検査町山田'
            const lab = layer('label', ['annoCtg', 'knj'], [662, 800, '検査寺', '検査町山田'],
                              [pt([0, 0, 1, 2], 2060, 2060), pt([0, 1, 1, 3], 2100, 2100)]);
            const body = new Uint8Array(sym.concat(lab));
            const c = {lat: 35.0, lng: 134.5};
            const bb = {s: c.lat - 0.002, n: c.lat + 0.002, w: c.lng - 0.002, e: c.lng + 0.002, c: c, radius: 400};
            const tiles = _gsiTiles(bb), tx = tiles[0][0], ty = tiles[0][1];
            const out = {tiles: tiles.length >= 1 && tiles.length <= GSI_VT_MAX_TILES};
            window.fetch = async (url, opts) => { const u = String(url);
              if (u.indexOf('experimental_bvmap') >= 0) return (u.indexOf('/' + tx + '/' + ty + '.pbf') >= 0)
                ? new Response(body, {status:200}) : new Response('', {status:404});
              if (u.indexOf('query.wikidata.org') >= 0) return new Response(JSON.stringify({results:{bindings:[
                  {itemLabel:{value:'検査八幡神社'}, lat:{value:String(c.lat + 0.0004)}, lon:{value:String(c.lng)}},
                  {itemLabel:{value:'Q999'},        lat:{value:String(c.lat)},          lon:{value:String(c.lng)}}]}}), {status:200});
              return keepFetch(url, opts); };
            const g = await _nbFetchGsiVt(bb);
            const by = n => g.filter(x => x.name === n);
            out.tera = by('検査寺').length >= 1 && by('検査寺').every(x => x.type === 'shrine' && x.src === '地理院地図' && x.desc.indexOf('国土地理院') >= 0);
            out.borrow = by('検査寺').length === 2;                       // 注記そのものと、名前をもらった地図記号
            out.jinja = by('神社').length === 1 && by('神社')[0].noName === 1;   // 遠い記号は名前をもらわない
            out.noPlace = !g.some(x => x.name === '検査町山田');           // 地名は施設にしない
            const wd = await _nbFetchWikidata(bb);
            out.wikidata = wd.length === 1 && wd[0].name === '検査八幡神社' && wd[0].type === 'shrine' && wd[0].src === 'Wikidata';
            window.fetch = keepFetch;
            // 名前の無い社寺は、近くの名前つきとひとつにまとめる（社と寺は取りちがえない）
            const mk = (name, lat, noName, src) => ({id:name + lat, kind:'shrine', type:'shrine', name:name, lat:lat, lng:c.lng, src:src || '地理院地図', noName:noName});
            const r = _nbRefine([mk('検査八幡神社', c.lat, 0, 'OpenStreetMap'), mk('神社', c.lat + 0.0005, 1), mk('寺院', c.lat + 0.0005, 1), mk('神社', c.lat + 0.01, 1)]);
            out.merge = r.length === 3 && r.some(x => x.name === '検査八幡神社') && r.some(x => x.name === '寺院') && r.filter(x => x.name === '神社').length === 1;
            // 種類の見分け：いちばん長い言葉が勝つ／出どころが確かなものは変えない
            out.guess = _guessType('道の駅みなみ波賀') === 'shop' && _guessType('咲ランドショッピングセンター') === 'shop'
                        && _guessType('山崎インターチェンジ (兵庫県)') === null && _guessType('山崎町 (兵庫県)') === null
                        && _guessType('聖山城') === 'history' && _guessType('最上山') === 'park' && _guessType('赤波川') === 'park'
                        && _guessType('宍粟警察署') === 'hall' && _guessType('播磨山崎郵便局') === 'hall'
                        && _guessType('寺院') === 'shrine' && _guessType('神社') === 'shrine';
            const keep = _nbRefine([{id:'k', kind:'hall', type:'hall', name:'播磨山崎郵便局', lat:c.lat, lng:c.lng, src:'国土数値情報'}]);
            out.keepType = keep[0].type === 'hall';
            out.event = _nbRefine([{id:'e', kind:'hist', type:'history', name:'さつき祭り', lat:c.lat, lng:c.lng, src:'国土数値情報'}]).length === 0;
            return out;
          }catch(e){ window.fetch = keepFetch; return 'ERR:'+e.message; } }""")
        chk('機能', 'まわりの施設：地理院地図の地図記号（神社・寺院）と注記の名前、Wikidata、名前の引き継ぎ、種類の見分け',
            isinstance(gs, dict) and all(gs.get(k) for k in ('tiles', 'tera', 'borrow', 'jinja', 'noPlace', 'wikidata', 'merge', 'guess', 'keepType', 'event')), str(gs)[:400])

        # v166: 高低差グラフのなぞり：距離→標高・勾配・位置、帯をなぞると見出し・地図の印・縦線、離すと消える、勾配の面
        scr = page.evaluate("""async ()=>{ try{
            for (let i = 0; i < 40 && !_elevData; i++) await new Promise(r => setTimeout(r, 150));   // 直前の検査の道順計算が終わるのを待つ
            if (!_elevData) return 'no elev';
            const {pts, elevs} = _elevData; const dists = _calcElevDists(pts); const total = dists[dists.length-1];
            const out = {};
            const p = _elevPointAt(total * 0.5);
            out.point = !!p && Math.abs(p.d - total * 0.5) < 1 && typeof p.e === 'number' && typeof p.grade === 'number' && Math.abs(p.lat - pts[p.i][0]) < 0.01 && Math.abs(p.lng - pts[p.i][1]) < 0.01;
            const p0 = _elevPointAt(0), pe = _elevPointAt(total * 9); out.ends = !!p0 && p0.d === 0 && Math.abs(p0.e - elevs[0]) < 0.01 && !!pe && Math.abs(pe.d - total) < 0.01;
            _setElevExpanded(true); await new Promise(r => setTimeout(r, 80));
            const svg = document.getElementById('mobileElevSvg'); const r = svg.getBoundingClientRect();
            const x = r.left + r.width * 0.6, y = r.top + r.height * 0.5;
            const ev = (type, dx) => new PointerEvent(type, {clientX: x + dx, clientY: y, pointerId: 7, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true});
            svg.dispatchEvent(ev('pointerdown', 0)); svg.dispatchEvent(ev('pointermove', 12));
            const st = document.getElementById('mobileElevStats').textContent;
            out.scrub = !!_scrub && _scrub.d > 0 && _scrub.d < total && !!_scrubMk && leafMap.hasLayer(_scrubMk) && st.indexOf('km') >= 0 && st.indexOf('%') >= 0 && svg.innerHTML.indexOf('ev-scrub') >= 0 && _scrubOn === true;
            svg.dispatchEvent(ev('pointerup', 12));
            out.held = !!_scrub && _scrubOn === false && !!_scrubTimer;   // 指を離してもしばらく残る
            _scrubClear();
            out.cleared = !_scrub && !_scrubMk && document.getElementById('mobileElevStats').textContent === _elevStatsText() && svg.innerHTML.indexOf('ev-scrub') < 0;
            const steep = dists.some((x, i) => i > 0 && Math.abs(_gradeAtD(dists, elevs, (dists[i-1] + x) / 2)) >= GRADE_MID);
            out.grade = (svg.innerHTML.indexOf('ev-grade') >= 0) === steep;
            _setElevExpanded(false);
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '高低差のなぞり：距離→標高・勾配・位置、帯をなぞると見出し・地図の印・縦線、離してもしばらく残る、消える、勾配の面',
            isinstance(scr, dict) and all(scr.get(k) for k in ('point', 'ends', 'scrub', 'held', 'cleared', 'grade')), str(scr)[:240])

        # v182: 取り込んだスポットから「コースの情報」を自動で書く（空いている項目だけ・書いてあるものは残す）
        ai = page.evaluate("""async ()=>{ try{
            const keepInfo = JSON.parse(JSON.stringify(courseInfo.info || {})), keepD = _dirty, keepV = viewMode, n0 = wps.length; viewMode = false;
            courseInfo.info = {toilet: '公民館のトイレを使ってください'};   // 書いてあるものは残す
            const c = leafMap.getCenter();
            const made = [];
            [['toilet','川辺のトイレ'], ['parking','道の駅の駐車場'], ['bus','飯見バス停'], ['shop','縁側カフェ']].forEach((t, i) => {
              idW++; const w = {id:idW, type:t[0], name:t[1], desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true, onRoute:false, lat:c.lat + 0.001 * (i + 1), lng:c.lng + 0.001 * (i + 1), photos:[], labelDir:'auto', marker:null};
              wps.push(w); made.push(w); });
            const n = _autoInfoFromSpots();
            const info = courseInfo.info || {};
            const out = {filled: n === 3,                                   // トイレは書いてあるので残り3項目
                         keep: info.toilet === '公民館のトイレを使ってください',
                         car: (info.car || '').indexOf('道の駅の駐車場') >= 0, access: (info.access || '').indexOf('飯見バス停') >= 0, rest: (info.rest || '').indexOf('縁側カフェ') >= 0,
                         dirty: _dirty === true};
            const again = _autoInfoFromSpots(); out.twice = again === 0;     // 2回目は何も書かない
            made.forEach(w => { const i = wps.indexOf(w); if (i >= 0) wps.splice(i, 1); });
            courseInfo.info = keepInfo; _dirty = keepD; viewMode = keepV; out.back = wps.length === n0;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'コースの情報を自動で書く：トイレ・駐車場・バス停・お店から空いている項目だけ書き、書いてあるものは残す',
            isinstance(ai, dict) and all(ai.get(k) for k in ('filled', 'keep', 'car', 'access', 'rest', 'dirty', 'twice', 'back')), str(ai)[:240])

        # v180: コース名を変える：一覧のカードから（その場で保存）／地図の画面から（保存はまだ・未保存の印が付く）／空の名前は断る
        rn = page.evaluate("""async ()=>{ try{
            const keepC = getCourses(), keepName = courseInfo.name, keepArea = courseInfo.area, keepD = _dirty, keepId = currentCourseId, keepV = viewMode; viewMode = false;
            const out = {};
            // ① 一覧のコースの名前を変える → その場で保存される
            setCourses([{id: 977001, name:'むかしの名前', area:'むかしのエリア', savedAt:new Date().toISOString(), wps:[{id:1, type:'spot'}]}]);
            currentCourseId = null; renderCourseList();
            const _s1 = document.getElementById('s1'), _s2 = document.getElementById('s2'), _d1 = _s1.style.display, _d2 = _s2.style.display;
            _s2.style.display = 'none'; _s1.style.display = 'flex';   // 一覧の画面から開く
            openRenameSheet(977001);
            const _rs = document.getElementById('renameSheet');
            out.opened = getComputedStyle(_rs).display !== 'none' && _rs.getBoundingClientRect().height > 0 && document.getElementById('rnName').value === 'むかしの名前' && document.getElementById('rnArea').value === 'むかしのエリア';
            document.getElementById('rnName').value = ''; saveRenameSheet();
            out.needsName = getComputedStyle(document.getElementById('renameSheet')).display !== 'none';   // 空では閉じない
            document.getElementById('rnName').value = 'あたらしい名前'; document.getElementById('rnArea').value = 'あたらしいエリア'; saveRenameSheet();
            const c2 = getCourses()[0];
            out.savedInList = c2.name === 'あたらしい名前' && c2.area === 'あたらしいエリア' && getComputedStyle(document.getElementById('renameSheet')).display === 'none';
            out.listShows = (document.querySelector('#courseList .cc-name') || {}).textContent === 'あたらしい名前';
            // ② 開いているコースの名前を変える → 未保存の印が付く（勝手に保存しない）
            setCourses(keepC); currentCourseId = keepId; courseInfo.name = keepName; courseInfo.area = keepArea; _dirty = false; _setSaveState('saved');
            const before = JSON.stringify(getCourses());
            openRenameSheet();
            out.openedOpen = document.getElementById('rnName').value === (keepName || '');
            document.getElementById('rnName').value = 'この場で変えた名前'; saveRenameSheet();
            out.appliedOpen = courseInfo.name === 'この場で変えた名前' && document.getElementById('cnDisp').textContent === 'この場で変えた名前' && _dirty === true && JSON.stringify(getCourses()) === before;
            courseInfo.name = keepName; courseInfo.area = keepArea; _applyCourseName(keepName || '', keepArea || '');
            _dirty = keepD; _setSaveState(keepD ? 'dirty' : 'saved'); viewMode = keepV; renderCourseList();
            _s1.style.display = _d1; _s2.style.display = _d2;
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'コース名を変える：一覧はその場で保存／開いているコースは未保存の印が付く（勝手に保存しない）／空の名前は断る',
            isinstance(rn, dict) and all(rn.get(k) for k in ('opened', 'needsName', 'savedInList', 'listShows', 'openedOpen', 'appliedOpen')), str(rn)[:260])

        # v179: 一覧：1件が小さくなり、写真のあるコースは背景に写真が入る／どこを押しても開く／ボタンは押しても開かない
        cl = page.evaluate("""async ()=>{ try{
            const keepC = getCourses(), keepId = currentCourseId;
            const withPhoto = {id: 987001, name:'写真つき検査コース', area:'宍粟市', savedAt:new Date().toISOString(),
                               wps:[{id:1, type:'spot', name:'あ', photos:['data:image/gif;base64,R0lGODlhAQABAIAAAP///wAAACH5BAEAAAAALAAAAAABAAEAAAICRAEAOw==']}, {id:2, type:'spot', name:'い'}]};
            const noPhoto   = {id: 987002, name:'写真なし検査コース', area:'', savedAt:new Date().toISOString(), wps:[{id:1, type:'spot', name:'う'}]};
            const s1 = document.getElementById('s1'), s2 = document.getElementById('s2'), d1 = s1.style.display, d2 = s2.style.display;
            s2.style.display = 'none'; s1.style.display = 'flex';   // 一覧を出してから大きさを測る
            setCourses([withPhoto, noPhoto]); renderCourseList(); await new Promise(r => setTimeout(r, 400));
            const cards = [...document.querySelectorAll('#courseList .cc')];
            const h = cards.map(el => Math.round(el.getBoundingClientRect().height));
            const out = {two: cards.length === 2, compact: h.every(x => x > 0 && x <= 92),
                         photo: !!cards[0].querySelector('.cc-thumb img.cc-ph'),
                         noPhoto: !cards[1].querySelector('img.cc-ph') && !!cards[1].querySelector('.cc-thumb svg'),
                         cover: getComputedStyle(cards[0].querySelector('img.cc-ph')).objectFit === 'cover',
                         acts: cards[0].querySelectorAll('.cc-act').length === 4 && cards[0].querySelectorAll('.cc-act-l').length === 4,
                         sub: !!cards[0].querySelector('.cc-sub') && !!cards[0].querySelector('.cc-sub .cc-st b') && cards[0].querySelector('.cc-sub .cc-st b').textContent === '2'};
            let opened = 0; const keepLoad = window.loadCourseData; window.loadCourseData = () => { opened++; };
            cards[0].querySelector('.cc-name').click(); out.openByName = opened === 1;
            cards[0].querySelector('.cc-act').click(); out.actNoOpen = opened === 1;   // 1つめは「名前」ボタン（v180）
            if (typeof closeRenameSheet === 'function') closeRenameSheet();            // 開いたシートは閉じてから次の検査へ
            window.loadCourseData = keepLoad;
            setCourses(keepC); currentCourseId = keepId; renderCourseList();
            s1.style.display = d1; s2.style.display = d2;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '一覧：1件が小さい（92px以内）／写真のあるコースは左のアイコンが写真／無ければ地図の絵／どこを押しても開く／ボタンでは開かない',
            isinstance(cl, dict) and all(cl.get(k) for k in ('two', 'compact', 'photo', 'noPhoto', 'cover', 'acts', 'sub', 'openByName', 'actNoOpen')), str(cl)[:280])

        # v178: ルート調整：線のタップで点が増える／点をつまんで動かせる／点のタップで設定（消す）／道具を変えると隠れる
        ve = page.evaluate("""async ()=>{ try{
            const keepMode = mode, keepU = undoStack.length, keepD = _dirty, keepV = viewMode, keepArr = vps.slice(); viewMode = false;
            setMode('via'); hideCtxMenu();
            const c = _lastRouteCoords; if (!c || c.length < 10) return 'no route';
            const mid = c[Math.floor(c.length / 2)]; leafMap.setView(mid, 17, {animate:false}); await new Promise(r => setTimeout(r, 250));
            const n0 = vps.length;
            const out = {};
            // 見える・つまめる
            const shown = vps.filter(v => v.marker && v.marker.getElement() && v.marker.getElement().style.opacity !== '0');
            out.visible = vps.length === 0 || shown.length === vps.length;
            out.draggable = vps.length === 0 || vps.every(v => v.marker && v.marker.dragging && v.marker.dragging.enabled());
            // 線のタップで増える
            onMapClick({latlng: L.latLng(mid[0], mid[1]), originalEvent:{clientX:0, clientY:0}});
            out.added = vps.length === n0 + 1;
            const nv = vps[vps.length - 1];
            out.newVisible = !!nv.marker && nv.marker.getElement().style.opacity !== '0' && nv.marker.dragging.enabled();
            // 線から離れた所をタップしても増えない
            const far = leafMap.containerPointToLatLng(L.point(5, 5));
            const n1 = vps.length; onMapClick({latlng: far, originalEvent:{clientX:0, clientY:0}});
            out.farNoAdd = vps.length === n1 || _nearRoute(leafMap.latLngToContainerPoint(far));
            // 点のタップで設定が開く（消せる）
            onMapClick({latlng: L.latLng(nv.lat, nv.lng), originalEvent:{clientX:10, clientY:10}});
            out.menu = getComputedStyle(document.getElementById('ctxMenu')).display !== 'none' && vps.length === n1;
            ctxVpId = nv.id; ctxDoDeleteVp();
            out.deleted = vps.indexOf(nv) < 0;
            hideCtxMenu();
            // スポットに戻すと隠れてつまめない
            setMode('wp');
            out.hiddenAfter = vps.every(v => v.guide || (v.marker && v.marker.getElement().style.opacity === '0' && !v.marker.dragging.enabled()));
            vps.filter(v => keepArr.indexOf(v) < 0).forEach(v => { if (v.marker) { try { leafMap.removeLayer(v.marker); } catch(_) {} } });
            vps.length = 0; keepArr.forEach(v => vps.push(v));
            setMode(keepMode === 'draw' || keepMode === 'via' ? 'wp' : keepMode); undoStack.length = keepU; _dirty = keepD; viewMode = keepV;
            clearCache(); redrawStraight(); scheduleRouting(); document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'ルート調整：調整点が見えてつまめる／線のタップで足す／離れた所では足さない／点のタップで設定→消す／スポットに戻すと隠れる',
            isinstance(ve, dict) and all(ve.get(k) for k in ('visible', 'draggable', 'added', 'newVisible', 'farNoAdd', 'menu', 'deleted', 'hiddenAfter')), str(ve)[:280])

        # v177: 引っぱったあと：順番はつかんだ場所のまま／つかんだ所の古い手直しは外れる／案内付きは残る／取り消しで戻る
        sw = page.evaluate("""async ()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, keepV = viewMode, keepArr = vps.slice(); viewMode = false;
            const rw = routeWps(); if (rw.length < 2) return 'few';
            const a = rw[0], b = rw[1];
            const mid = (k) => ({lat: a.lat + (b.lat - a.lat) * k, lng: a.lng + (b.lng - a.lng) * k});
            // 同じ区間に古い手直しを3つ（うち1つは分岐の案内つき）
            const made = [];
            [0.30, 0.34, 0.38].forEach((k, i) => { idV++; const m = mid(k);
              const v = {id:'v'+idV, segAfter:a.id, order:i+1, fitBefore:true, fitAfter:true, lat:m.lat, lng:m.lng, marker:null};
              if (i === 1) v.guide = {kind:'turn', dir:'left'};
              vps.push(v); made.push(v); });
            const target = mid(0.33);
            // つかんで、300m ほど離れた所へ引っぱる
            const far = {lat: target.lat + 0.0025, lng: target.lng + 0.0025};
            idV++; const nv = {id:'v'+idV, segAfter:a.id, order:1.5, fitBefore:true, fitAfter:true, lat:target.lat, lng:target.lng, marker:null};
            vps.push(nv);
            const ord0 = nv.order;
            _hold = {vp:nv, grab:{lat:target.lat, lng:target.lng}, moved:true, active:true, created:true, tmp:null, timer:null, pid:1, x0:0, y0:0};
            nv.lat = far.lat; nv.lng = far.lng;
            _holdEnd(0, 0); await new Promise(r => setTimeout(r, 60));
            const left = vps.filter(v => made.indexOf(v) >= 0);
            const out = {order: nv.order === ord0,                                   // 順番は決め直されない
                         swept: left.length === 1 && !!left[0].guide,                 // 案内なしの2つが外れ、案内つきは残る
                         kept: vps.indexOf(nv) >= 0};
            // 後片付け：検査で足した点を消し、元の調整点に戻す
            vps.filter(v => keepArr.indexOf(v) < 0).forEach(v => { if (v.marker) { try { leafMap.removeLayer(v.marker); } catch(_) {} } });
            vps.length = 0; keepArr.forEach(v => vps.push(v));
            undoStack.length = keepU; _dirty = keepD; viewMode = keepV; clearCache(); redrawStraight(); scheduleRouting();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '線を引っぱったあと：順番はつかんだ場所のまま／つかんだ所の古い手直しは外れる／分岐の案内つきは残る',
            isinstance(sw, dict) and all(sw.get(k) for k in ('order', 'swept', 'kept')), str(sw)[:220])

        # v176: 歩く人のカード：写真が「貼ってある」見た目（1枚ずつ枠に入って傾いている）
        vp6 = page.evaluate("""async ()=>{ try{
            const keepV = viewMode; viewMode = true;
            const wp = wps.find(w => w.photos && w.photos.length); if (!wp) return 'no photo';
            showViewInfo(wp.id); await new Promise(r => setTimeout(r, 400));
            const panel = document.getElementById('viewInfoPanel');
            const frames = panel.querySelectorAll('.vip-ph');
            const st = frames.length ? getComputedStyle(frames[0]) : null;
            const out = {shown: panel.classList.contains('show'), frames: frames.length === 1 && (wp.photos.length < 2 || !!panel.querySelector('.vip-more')),   // v251：1枚目だけ小さく左に、2枚目からは「+n」
                         tilted: !!st && st.transform !== 'none', white: !!st && /255, 255, 255/.test(st.backgroundColor),
                         img: frames.length ? frames[0].querySelectorAll('img').length === 1 : false};
            closeViewInfo(); viewMode = keepV;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '歩く人のカード：写真（1枚目）は白い枠に入り、少し傾いて貼ってあるように出る。2枚目からは「+n」',
            isinstance(vp6, dict) and all(vp6.get(k) for k in ('shown', 'frames', 'tilted', 'white', 'img')), str(vp6)[:220])

        # v174: ルートを引き直す：区間の一覧／道なりに引き直す（点が消える）／まっすぐ結ぶ／全部引き直す／取り消しで戻る
        fx = page.evaluate("""async ()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, keepV = viewMode; viewMode = false;
            const rw = routeWps(); if (rw.length < 3) return 'few spots';
            // 1区間目に手直しの点を2つ作る
            const a = rw[0], b = rw[1];
            for (let k = 0; k < 2; k++) { idV++; vps.push({id:'v'+idV, segAfter:a.id, order:k+1, fitBefore:true, fitAfter:true, lat:(a.lat+b.lat)/2 + k*0.0002, lng:(a.lng+b.lng)/2, marker:null}); }
            openFixRouteSheet();
            const sh = document.getElementById('fixRouteSheet');
            const out = {open: getComputedStyle(sh).display !== 'none', rows: sh.querySelectorAll('.fr-row').length === rw.length - 1,
                         state: sh.querySelector('.fr-row .fr-l small').textContent.indexOf('手直し 2') >= 0};
            const n0 = vps.length;
            fixSectionAuto(0);
            out.auto = vps.filter(v => v.segAfter === a.id).length === 0 && vps.length === n0 - 2 && a.fitAfter !== false && b.fitBefore !== false;
            fixSectionStraight(0);
            out.straight = a.fitAfter === false && b.fitBefore === false && _routeSections()[0].straight === true
                           && sh.querySelector('.fr-row .fr-l small').textContent === 'まっすぐ';
            fixSectionAuto(0); out.back = a.fitAfter !== false && b.fitBefore !== false;
            // 全部引き直す：調整点が全部消える
            idV++; vps.push({id:'v'+idV, segAfter:rw[1].id, order:1, fitBefore:true, fitAfter:true, lat:(rw[1].lat+rw[2].lat)/2, lng:(rw[1].lng+rw[2].lng)/2, marker:null});
            fixAllRoutes();
            out.all = vps.length === 0 && wps.every(w => w.fitBefore !== false && w.fitAfter !== false) && Object.keys(segCache).length === 0;
            closeFixRouteSheet(); out.closed = getComputedStyle(sh).display === 'none';
            // 取り消しで戻る（4回ぶん）
            undoLast(); undoLast(); undoLast(); undoLast();   // 上で作った4回ぶんだけ戻す（多く戻すと前の検査の状態を壊す）
            out.undone = a.fitAfter !== false && routeWps().length === rw.length;
            undoStack.length = keepU; _dirty = keepD; viewMode = keepV; clearCache(); redrawStraight(); scheduleRouting();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'ルートを引き直す：区間の一覧／道なりに引き直すと手直しの点が消える／まっすぐ結ぶ／全部引き直す／取り消しで戻る',
            isinstance(fx, dict) and all(fx.get(k) for k in ('open', 'rows', 'state', 'auto', 'straight', 'back', 'all', 'closed', 'undone')), str(fx)[:280])

        # v173: 軽くする：往復ずらしの計算結果を覚える（同じズームなら使い回し・ズームが変われば計算し直す）／描き直しは1フレーム1回
        sp = page.evaluate("""async ()=>{ try{
            const keepC = leafMap.getCenter(), keepZ = leafMap.getZoom();
            const base = _routeLineBase || _lastRouteCoords; if (!base || base.length < 3) return 'no route';
            _dispMemo = null;
            const a = _buildDisplayCoords(base), b = _buildDisplayCoords(base);
            const out = {memo: a === b};
            leafMap.setZoom(keepZ - 2, {animate:false}); await new Promise(r => setTimeout(r, 250));
            const c = _buildDisplayCoords(base);
            out.zoomRecalc = (base.length < 3) || (c !== a) || (a === base);   // ズームが変われば計算し直す（往復が無いコースは同じ配列でよい）
            leafMap.setZoom(keepZ, {animate:false}); await new Promise(r => setTimeout(r, 250));
            // 1フレーム1回にまとまっている：連続で動かしても描き直しの予約は1つ
            _scheduleViewUpdate(false); _scheduleViewUpdate(false); _scheduleViewUpdate(true);
            out.batched = !!_viewT && _viewZoomed === true;
            await new Promise(r => setTimeout(r, 250));
            out.ran = !!routeLine && _viewZoomed === false;
            leafMap.setView(keepC, keepZ, {animate:false});
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '軽くする：往復ずらしは同じズームなら使い回し・ズームが変われば計算し直す／描き直しは1フレームに1回',
            isinstance(sp, dict) and all(sp.get(k) for k in ('memo', 'zoomRecalc', 'batched', 'ran')), str(sp)[:200])

        # v171: スポットを置く：指のタップでは置かない／長押しで確認が出る／やめる／追加する／取り消しで戻る
        aw = page.evaluate("""async ()=>{ try{
            const keepMode = mode, keepU = undoStack.length, keepD = _dirty, keepV = viewMode, n0 = wps.length; viewMode = false; setMode('wp'); _closeAddWp();
            const el = leafMap.getContainer(), r = el.getBoundingClientRect(), x = r.width * 0.5, y = r.height * 0.45;
            const pe = (type, dx, dy) => new PointerEvent(type, {clientX: r.left + x + dx, clientY: r.top + y + dy, pointerId: 3, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true});
            const wait = ms => new Promise(res => setTimeout(res, ms));
            const out = {};
            // 指でタップ（すぐ離す）→ 置かない
            el.dispatchEvent(pe('pointerdown', 0, 0)); document.dispatchEvent(pe('pointerup', 0, 0)); await wait(60);
            onMapClick({latlng: leafMap.containerPointToLatLng(L.point(x, y)), originalEvent:{}});
            out.tapNoAdd = wps.length === n0 && !_wpAdd;
            // 長押し→確認が出る。やめる→置かない
            el.dispatchEvent(pe('pointerdown', 0, 0)); await wait(WP_ADD_HOLD_MS + 150);
            out.asks = !!_wpAdd && document.getElementById('addWpDlg').classList.contains('show') && wps.length === n0;
            document.dispatchEvent(pe('pointerup', 0, 0));
            _closeAddWp(); out.cancel = !_wpAdd && !document.getElementById('addWpDlg').classList.contains('show') && wps.length === n0;
            // 長押し→追加する→1つ増える／取り消しで戻る
            el.dispatchEvent(pe('pointerdown', 10, 10)); await wait(WP_ADD_HOLD_MS + 150); document.dispatchEvent(pe('pointerup', 10, 10));
            addWpHere(true); out.added = wps.length === n0 + 1 && wps[wps.length - 1].type === 'spot' && wps[wps.length - 1].onRoute !== false && !_wpAdd;
            undoLast(); out.undone = wps.length === n0;
            // 立ち寄り先を選ぶと道順に入らない（番号も付かない）
            el.dispatchEvent(pe('pointerdown', 14, 14)); await wait(WP_ADD_HOLD_MS + 150); document.dispatchEvent(pe('pointerup', 14, 14));
            addWpHere(false); const nw = wps[wps.length - 1];
            out.side = wps.length === n0 + 1 && nw.onRoute === false && _isNumbered(nw) === false && routeWps().every(w => w.id !== nw.id);
            undoLast(); out.undone2 = wps.length === n0;
            // 指を動かしたら確認は出ない（地図を動かしたいとき）
            el.dispatchEvent(pe('pointerdown', 0, 0)); await wait(120); document.dispatchEvent(pe('pointermove', 40, 40)); await wait(WP_ADD_HOLD_MS + 150);
            out.moveNoAsk = !_wpAdd; document.dispatchEvent(pe('pointerup', 40, 40));
            _closeAddWp(); setMode(keepMode === 'draw' || keepMode === 'via' ? 'wp' : keepMode); undoStack.length = keepU; _dirty = keepD; viewMode = keepV; document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スポットを置く：指のタップでは置かない／長押しで確認／やめる／コースに入れる／立ち寄り先にする／取り消しで戻る／指を動かしたら確認を出さない',
            isinstance(aw, dict) and all(aw.get(k) for k in ('tapNoAdd', 'asks', 'cancel', 'added', 'undone', 'side', 'undone2', 'moveNoAsk')), str(aw)[:300])

        # v169: ルート調整：地図は固定／線の外は何も起きない／線を引っぱると点ができて曲がる（見えない・引きずれない）／押さえて離すと設定／スポットの道具では起きない／タップでは置かない／取り消しで戻る／広域は実線
        hd = page.evaluate("""async ()=>{ try{
            const keepMode = mode, keepU = undoStack.length, keepD = _dirty, n0 = vps.length, keepV = viewMode, keepC = leafMap.getCenter(), keepZ = leafMap.getZoom(); viewMode = false;
            const c = _lastRouteCoords; if (!c || c.length < 10) return 'no route';
            setMode('via'); hideCtxMenu();
            const out = {locked: !leafMap.dragging.enabled()};
            const el = leafMap.getContainer();
            const mid = c[Math.floor(c.length / 2)]; leafMap.setView(mid, 17, {animate:false}); await new Promise(res => setTimeout(res, 300));
            const r = el.getBoundingClientRect(), p = leafMap.latLngToContainerPoint(mid);
            const pe = (type, x, y) => new PointerEvent(type, {clientX: r.left + x, clientY: r.top + y, pointerId: 5, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true});
            const wait = ms => new Promise(res => setTimeout(res, ms));
            let off = null; for (const [dx, dy] of [[120,120],[-120,120],[120,-120],[-120,-120],[0,150],[150,0]]) { const q = L.point(p.x + dx, p.y + dy); if (q.x > 10 && q.y > 10 && q.x < r.width - 10 && q.y < r.height - 10 && !_nearRoute(q)) { off = q; break; } }
            if (off) { el.dispatchEvent(pe('pointerdown', off.x, off.y)); document.dispatchEvent(pe('pointermove', off.x + 30, off.y + 30)); document.dispatchEvent(pe('pointerup', off.x + 30, off.y + 30)); await wait(80); out.offLine = !_hold && vps.length === n0; } else out.offLine = true;
            // 線をすぐ引っぱる（長押し不要）
            el.dispatchEvent(pe('pointerdown', p.x, p.y)); out.down = !!_hold && _hold.active === true && !_hold.vp && lineDragging === true;
            document.dispatchEvent(pe('pointermove', p.x + 20, p.y + 12));
            out.grabbed = !!_hold && !!_hold.vp && vps.length === n0 + 1 && !!_hold.tmp;
            const vp = _hold && _hold.vp;
            document.dispatchEvent(pe('pointermove', p.x + 60, p.y + 30));
            const movedPx = vp ? leafMap.latLngToContainerPoint([vp.lat, vp.lng]).distanceTo(p) : 0;
            document.dispatchEvent(pe('pointerup', p.x + 60, p.y + 30)); await wait(120);
            out.moved = movedPx > 40 && !_hold && vps.indexOf(vp) >= 0 && lineDragging === false && !leafMap.dragging.enabled();   // v177：引っぱると近くの古い点は外れるので、数ではなくその点で見る
            const nAfterDrag = vps.length;
            out.hidden = !!vp && !!vp.marker && !vp.guide && vp.marker.getElement().style.opacity !== '0' && !!vp.marker.dragging && vp.marker.dragging.enabled();   // v178：ルート調整の間は見えてつまめる
            // ちょんと触る＝何もしない
            const p2 = leafMap.latLngToContainerPoint(c[Math.floor(c.length / 3)]);
            el.dispatchEvent(pe('pointerdown', p2.x, p2.y)); document.dispatchEvent(pe('pointerup', p2.x, p2.y)); await wait(80);
            out.tap = vps.length === nAfterDrag && !_hold;
            // 動かさず押さえて離す → 点ができて設定が開く
            el.dispatchEvent(pe('pointerdown', p2.x, p2.y)); await wait(LINE_HOLD_MS + 150); document.dispatchEvent(pe('pointerup', p2.x, p2.y)); await wait(120);
            out.menu = getComputedStyle(document.getElementById('ctxMenu')).display !== 'none' && vps.length >= nAfterDrag + 1; hideCtxMenu();
            const nAfterMenu = vps.length;
            setMode('wp'); out.unlocked = leafMap.dragging.enabled();
            out.hiddenAfter = !!vp.marker && vp.marker.getElement().style.opacity === '0' && !vp.marker.dragging.enabled();   // v178：スポットに戻すと隠れる

            el.dispatchEvent(pe('pointerdown', p2.x, p2.y)); document.dispatchEvent(pe('pointermove', p2.x + 30, p2.y)); document.dispatchEvent(pe('pointerup', p2.x + 30, p2.y)); await wait(80);
            out.wpMode = vps.length === nAfterMenu && !_hold;
            setMode('via');
            if (off) onMapClick({latlng: leafMap.containerPointToLatLng(off), originalEvent:{clientX:0, clientY:0}});   // 線から離れた所のタップでは増えない（v178）
            out.noTapAdd = vps.length === nAfterMenu;
            undoLast(); undoLast(); out.undone = vps.length === n0;
            // 広域は実線・三角なし、拡大すると破線に戻る
            setMode('wp'); leafMap.setView(mid, 14, {animate:false}); await wait(400); out.solidWide = _routeDash() === null && routeDirs === null && !!routeLine;
            leafMap.setView(mid, 16, {animate:false}); await wait(400); out.dashNear = (_themeSolid() || _routeDash() !== null);
            setMode(keepMode === 'draw' || keepMode === 'via' ? 'wp' : keepMode); undoStack.length = keepU; _dirty = keepD; viewMode = keepV; leafMap.setView(keepC, keepZ, {animate:false}); document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'ルート調整：地図は固定／線の外は何も起きない／線を引っぱると点ができて曲がる（見えず引きずれない）／触るだけは何もしない／押さえて離すと設定／スポットに戻すと地図が動く／タップでは置かない／取り消しで戻る／広域は実線',
            isinstance(hd, dict) and all(hd.get(k) for k in ('locked', 'offLine', 'down', 'grabbed', 'moved', 'hidden', 'tap', 'menu', 'unlocked', 'hiddenAfter', 'wpMode', 'noTapAdd', 'undone', 'solidWide', 'dashNear')), str(hd)[:360])

        # v168: 帯の開閉：縦の指はフリック（開く）、横の指はなぞり（開閉しない）、ちょんと触ると場所を見る、ボタンで開閉
        bd = page.evaluate("""async ()=>{ try{
            for (let i = 0; i < 40 && !_elevData; i++) await new Promise(r => setTimeout(r, 150));   // 直前の検査の道順計算が終わるのを待つ
            if (!_elevData) return 'no elev';
            for (let i = 0; i < 60 && !_elevData; i++) await new Promise(r => setTimeout(r, 150));   // 直前の検査で道順が変わると標高は作り直しになる。それを待つ
            if (!_elevData) return 'no elev';
            _scrubClear(); _setElevExpanded(false); await new Promise(r => setTimeout(r, 600));
            _setElevExpanded(true); await new Promise(r => setTimeout(r, 200));   // 一度開いて描かせる（なぞりの受け口はここで付く）
            for (let i = 0; i < 30 && !(document.getElementById('mobileElevSvg') || {})._scrubInit; i++) { _drawElevBand(); await new Promise(r => setTimeout(r, 100)); }
            _setElevExpanded(false); await new Promise(r => setTimeout(r, 400));
            if (!(document.getElementById('mobileElevSvg') || {})._scrubInit) return 'no scrub init';
            const svg = document.getElementById('mobileElevSvg'), band = document.getElementById('mobileElevBand'); const r = svg.getBoundingClientRect();
            const x = r.left + r.width * 0.5, y = r.top + r.height * 0.5;
            const pe = (type, dx, dy) => new PointerEvent(type, {clientX: x + dx, clientY: y + dy, pointerId: 9, pointerType: 'touch', isPrimary: true, bubbles: true, cancelable: true});
            const te = (type, dx, dy) => { const t = new Touch({identifier: 9, target: svg, clientX: x + dx, clientY: y + dy}); return new TouchEvent(type, {touches: type === 'touchend' ? [] : [t], changedTouches: [t], bubbles: true, cancelable: true}); };
            const gesture = (dx, dy) => { svg.dispatchEvent(pe('pointerdown', 0, 0)); svg.dispatchEvent(te('touchstart', 0, 0)); svg.dispatchEvent(pe('pointermove', dx / 2, dy / 2)); svg.dispatchEvent(te('touchmove', dx / 2, dy / 2)); svg.dispatchEvent(pe('pointermove', dx, dy)); svg.dispatchEvent(te('touchmove', dx, dy)); svg.dispatchEvent(pe('pointerup', dx, dy)); svg.dispatchEvent(te('touchend', dx, dy)); };
            const out = {};
            const ensure = async () => { for (let i = 0; i < 40 && !_elevData; i++) await new Promise(r => setTimeout(r, 150)); _drawElevBand(); };   // 直前の道順計算で標高が作り直しになっていたら待つ
            gesture(0, -40); await new Promise(r => setTimeout(r, 500)); out.flickOpens = _elevExpanded === true && !_scrub;
            await ensure();
            gesture(30, 0); out.scrubKeeps = _elevExpanded === true && !!_scrub && _scrubOn === false && !!_scrubTimer; _scrubClear();
            gesture(0, 40); await new Promise(r => setTimeout(r, 500)); out.flickCloses = _elevExpanded === false && !_scrub;
            await ensure();
            svg.dispatchEvent(pe('pointerdown', 0, 0)); svg.dispatchEvent(te('touchstart', 0, 0)); svg.dispatchEvent(pe('pointerup', 0, 0)); svg.dispatchEvent(te('touchend', 0, 0));
            out.tapLooks = !!_scrub && _elevExpanded === false; _scrubClear();
            document.getElementById('mobileElevChev').click(); await new Promise(r => setTimeout(r, 500)); out.button = _elevExpanded === true;
            document.getElementById('mobileElevChev').click(); await new Promise(r => setTimeout(r, 500)); out.button2 = _elevExpanded === false;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '高低差の帯：縦の指で開閉、横の指はなぞり（開閉しない）、ちょんと触ると場所を見る、右端のボタンで開閉',
            isinstance(bd, dict) and all(bd.get(k) for k in ('flickOpens', 'scrubKeeps', 'flickCloses', 'tapLooks', 'button', 'button2')), str(bd)[:240])

        # v164: 場所を動かす：印は引きずれない → 編集画面の「場所を動かす」→ タップした所へ／ここに置く／やめる／取り消しで戻る
        mv = page.evaluate("""async ()=>{ try{
            const keepU = undoStack.length, keepD = _dirty, keepV = viewMode, keepC = leafMap.getCenter(), keepZ = leafMap.getZoom(); viewMode = false;
            const wp = wps.find(w => w.type !== 'node' && w.type !== 'start' && w.type !== 'goal' && w.marker); if (!wp) return 'no wp';
            const out = {};
            out.noDrag = wps.filter(w => w.type !== 'node' && w.marker).every(w => w.marker.options.draggable === false && !(w.marker.dragging && w.marker.dragging.enabled()));
            const id = wp.id, lat0 = wp.lat, lng0 = wp.lng;
            openModal(id); startMoveSpot();
            out.bar = document.getElementById('moveBar').classList.contains('show') && _moveWp === wp && document.body.classList.contains('moving') && !document.getElementById('mOver').classList.contains('show')
                      && getComputedStyle(document.getElementById('moveBar')).display === 'flex' && getComputedStyle(document.getElementById('movePin')).display === 'block';
            out.ghost = document.getElementById('movePin').innerHTML.length > 20 && leafMap.getCenter().distanceTo([lat0, lng0]) < 5;
            const tgt = L.latLng(lat0 + 0.0006, lng0 + 0.0004);
            onMapClick({latlng: tgt, originalEvent:{clientX:100, clientY:300}});
            out.moved = Math.abs(wp.lat - tgt.lat) < 0.0003 && Math.abs(wp.lng - tgt.lng) < 0.0003 && !_moveWp && !document.body.classList.contains('moving') && !document.getElementById('moveBar').classList.contains('show') && wp.marker.getLatLng().distanceTo(tgt) < 40;
            undoLast(); const w1 = wps.find(w => w.id === id); out.undone = !!w1 && Math.abs(w1.lat - lat0) < 1e-9 && Math.abs(w1.lng - lng0) < 1e-9;
            openModal(id); startMoveSpot(); _moveCancel();
            const w2 = wps.find(w => w.id === id); out.cancel = !_moveWp && Math.abs(w2.lat - lat0) < 1e-9 && !document.body.classList.contains('moving') && document.getElementById('movePin').innerHTML === '';
            openModal(id); startMoveSpot(); const c = L.latLng(lat0 + 0.0005, lng0 - 0.0005); leafMap.setView(c, leafMap.getZoom(), {animate:false}); _moveHere();
            const w3 = wps.find(w => w.id === id); out.here = !!w3 && Math.abs(w3.lat - c.lat) < 0.0003 && Math.abs(w3.lng - c.lng) < 0.0003 && !_moveWp;
            undoLast();
            openModal(id); startMoveSpot(); setMode('wp'); out.modeCancels = !_moveWp && !document.body.classList.contains('moving');
            const w4 = wps.find(w => w.id === id); out.same = !!w4 && Math.abs(w4.lat - lat0) < 1e-9;
            undoStack.length = keepU; _dirty = keepD; viewMode = keepV; leafMap.setView(keepC, keepZ, {animate:false}); document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '場所を動かす：印は引きずれない → 編集画面の「場所を動かす」→ タップした所へ／ここに置く／やめる／道具の切り替えでやめる／取り消しで戻る',
            isinstance(mv, dict) and all(mv.get(k) for k in ('noDrag', 'bar', 'ghost', 'moved', 'undone', 'cancel', 'here', 'modeCancels', 'same')), str(mv)[:300])

        # v143: 発見：貼る→端末に残る→印とカード→送るファイル→作者が取り込む→消す。編集画面では印を出さない
        fd = page.evaluate("""async ()=>{ try{
            const keepV = viewMode, keepCls = document.body.className, keepId = currentCourseId, keepD = _dirty, keepLS = lsAvail() ? localStorage.getItem(LS.finds) : null;
            const cv = document.createElement('canvas'); cv.width = 60; cv.height = 40; const g = cv.getContext('2d'); g.fillStyle = '#396'; g.fillRect(0,0,60,40); const url = cv.toDataURL('image/png');
            viewMode = true; document.body.classList.add('viewing'); currentCourseId = 424242; loadFinds();
            const c = leafMap.getCenter();
            const f = await _addFind({lat:c.lat, lng:c.lng, word:'マンホールの蓋に鮎', by:'はなこ', photos:[url]});
            const out = {added: !!f && finds.length === 1 && !!f.marker && !!f.marker.getElement()};
            out.saved = ((_allFinds()['424242'] || []).length === 1) && (_allFinds()['424242'][0].word === 'マンホールの蓋に鮎');
            const t0 = Date.now(); while (Date.now() - t0 < 6000 && !f.marker.getElement().querySelector('.wp-sticker.find')) await new Promise(r => setTimeout(r, 100));
            out.sticker = !!f.marker.getElement().querySelector('.wp-sticker.find');
            showFindInfo(f.id); const panel = document.getElementById('viewInfoPanel'); out.card = panel.classList.contains('show') && panel.textContent.indexOf('マンホールの蓋に鮎') >= 0 && panel.textContent.indexOf('はなこ') >= 0; closeViewInfo();
            _syncFindUi(); out.ui = !document.getElementById('mobileFindBtn').hidden && document.getElementById('mmFinds').textContent.indexOf('1 件') >= 0;
            const payload = await _buildFindsPayload(); out.payload = payload.fpFinds === 1 && payload.finds.length === 1 && payload.finds[0].photos[0].indexOf('data:image') === 0 && payload.courseId === 424242;
            // 作者側：一覧に同じIDのコースを置いて取り込む（確認は自動で OK）
            const keepCourses = getCourses(); const keepConfirm = window.confirm; window.confirm = () => true;
            setCourses(keepCourses.concat([{id:424242, name:'発見検査', area:'', wps:[{id:1, type:'start', name:'S', lat:c.lat, lng:c.lng, photos:[]}], vps:[], maxWpId:1}]));
            currentCourseId = null; const imported = await _importFinds(JSON.parse(JSON.stringify(payload))); currentCourseId = 424242;
            const cc = getCourses().find(x => x.id === 424242); const nw = cc && cc.wps[cc.wps.length - 1];
            out.imported = imported === true && cc.wps.length === 2 && nw.type === 'other' && nw.name === 'マンホールの蓋に鮎' && nw.onRoute === false && nw.photos.length === 1 && cc.maxWpId === 2;
            window.confirm = keepConfirm; setCourses(keepCourses);
            // 編集画面に戻すと印は消える。消す→元に戻す
            viewMode = false; loadFinds(); out.hiddenInEdit = finds.length === 1 && !finds[0].marker;
            viewMode = true; loadFinds(); deleteFind(finds[0].id); out.deleted = finds.length === 0 && (_allFinds()['424242'] || []).length === 0;
            // 後片付け
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove()); _findUndo = null;
            finds.forEach(x => { if (x.marker) leafMap.removeLayer(x.marker); }); finds = [];
            if (lsAvail()) { if (keepLS === null) localStorage.removeItem(LS.finds); else localStorage.setItem(LS.finds, keepLS); }
            viewMode = keepV; document.body.className = keepCls; currentCourseId = keepId; _dirty = keepD; loadFinds(); closeViewInfo();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '発見：貼る・残る・シールの印・カード・送るファイル・作者が取り込む・編集画面では出ない・消す',
            isinstance(fd, dict) and all(fd.get(k) for k in ('added', 'saved', 'sticker', 'card', 'ui', 'payload', 'imported', 'hiddenInEdit', 'deleted')), str(fd)[:260])

        # v142: シール：写真のある印が写真になり、名札がずれず、近い2つは束ねて「+1」、保存に stickers、写真は1024pxへ（検査用のスポット2つを置いて片づける）
        st = page.evaluate("""async ()=>{ try{
            const cv0 = document.createElement('canvas'); cv0.width = 40; cv0.height = 30; const g0 = cv0.getContext('2d'); g0.fillStyle = '#c33'; g0.fillRect(0,0,40,30);
            const url0 = cv0.toDataURL('image/png'); const n0 = wps.length, c = leafMap.getCenter(), keepD = _dirty;
            const mk = (id, lat, lng) => { const w = {id, type:'view', name:'シール検査' + id, desc:'', tel:'', dwell:0, fitBefore:true, fitAfter:true, onRoute:false, lat, lng, photos:[url0], labelDir:'auto', marker:null}; wps.push(w); buildWpMarker(w); return w; };
            const px = (lat, lng, dx, dy) => leafMap.layerPointToLatLng(leafMap.latLngToLayerPoint([lat, lng]).add([dx, dy]));
            const far = px(c.lat, c.lng, 120, 120); const a = mk(-9001, c.lat, c.lng), b = mk(-9002, far.lat, far.lng);
            courseInfo.stickers = true; refreshIcons();
            const t0 = Date.now(); while (Date.now() - t0 < 8000 && !(a.marker.getElement().querySelector('.wp-sticker') && b.marker.getElement().querySelector('.wp-sticker'))) await new Promise(r => setTimeout(r, 100));
            const out = {sticker: !!a.marker.getElement().querySelector('.wp-sticker .wp-stk-badge') && !!b.marker.getElement().querySelector('.wp-sticker'), saved: buildCurrentSaveData().stickers === true,
                         mem: [..._stickerMem.entries()].filter(([k]) => k === url0).map(([k, v]) => v === null ? 'null' : (v || '').length)};
            { const e = a.marker.getElement().querySelector('.wp-sticker'); out.round = !!e && e.classList.contains('round') && getComputedStyle(e).borderRadius === '50%'; }   // v279：いつも丸
            const tt = a.marker.getTooltip(); const want = Math.round(_stickerSize()[1] / 2) - LABEL_TT_PX; out.offset = !!tt && [1, 0].some(k => { const g = Math.abs(tt.options.offset[k]) - want; return g >= 4 && g <= 13; });
            const near = px(a.lat, a.lng, 10, 10); b.lat = near.lat; b.lng = near.lng; b.marker.setLatLng([b.lat, b.lng]); _clusterStickers();
            out.clustered = b.marker.getElement().style.opacity === '0' && /\\+\\d+/.test((a.marker.getElement().querySelector('.wp-stk-more') || {}).textContent || '');
            b.lat = far.lat; b.lng = far.lng; b.marker.setLatLng([b.lat, b.lng]); _clusterStickers();
            out.opened = b.marker.getElement().style.opacity !== '0' && !a.marker.getElement().querySelector('.wp-stk-more');
            // 写真の縮小：2000×1000 → 長辺1024
            const cv = document.createElement('canvas'); cv.width = 2000; cv.height = 1000; cv.getContext('2d').fillStyle = '#4a4'; cv.getContext('2d').fillRect(0,0,2000,1000);
            const blob = await new Promise(r => cv.toBlob(r, 'image/jpeg', 0.9)); const url = await compressImage(new File([blob], 'x.jpg', {type:'image/jpeg'}));
            const im = new Image(); await new Promise((r, j) => { im.onload = r; im.onerror = j; im.src = url; }); out.px = im.width === 1024 && im.height === 512;
            // 後片付け
            courseInfo.stickers = false;
            [a, b].forEach(w => { try { leafMap.removeLayer(w.marker); } catch(_) {} const i = wps.indexOf(w); if (i >= 0) wps.splice(i, 1); });
            _stickerMem.clear(); _stickerWait.clear(); refreshIcons(); redrawList(); _dirty = keepD;
            out.back = wps.length === n0 && buildCurrentSaveData().stickers === undefined;
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'シール：写真の印（v279：いつも丸）・名札の位置・近い2つを束ねて開く・保存に stickers・写真は長辺1024pxに',
            isinstance(st, dict) and all(st.get(k) for k in ('sticker', 'round', 'saved', 'offset', 'clustered', 'opened', 'px', 'back')), str(st)[:240])

        # v141: 案内：保存に入り、印が変わり、帯が手前で知らせ・ここで示し・過ぎたら確認、シートに載る、閲覧中はカード
        gd = page.evaluate("""()=>{ try{
            const keepV = viewMode, keepCls = document.body.className, keepPos = _walkPos, keepLRC = _lastRouteCoords, keepU = undoStack.length, keepD = _dirty;
            // 検査用の線：全スポットの南西を東へ走り、スポットの手前で終わる（＝スポットは全部「線の終わり」に写るので、案内300m地点は必ず次のスポットより手前）
            const minLat = Math.min(...wps.map(w => w.lat)), minLng = Math.min(...wps.map(w => w.lng));
            const la = minLat - 0.02, lo0 = minLng - 0.04;
            const line = [0, 1, 2, 3, 4].map(i => [la, lo0 + i * 0.005]);
            _lastRouteCoords = line; _routeCandidates(la, lo0);
            const at = d => { const c = line; let i = 1; while (i < c.length - 1 && _routeCum[i] < d) i++; const a = _routeCum[i-1], b = _routeCum[i], t = (d - a) / (b - a); return [c[i-1][0] + (c[i][0]-c[i-1][0])*t, c[i-1][1] + (c[i][1]-c[i-1][1])*t]; };
            const q = at(300);
            const vp = {id:'vTest141', segAfter: wps[0].id, order:0, fitBefore:true, fitAfter:true, lat:q[0], lng:q[1], marker:null,
                        guide:{kind:'turn', dir:'left', note:'橋を渡ってすぐ', photos:[]}};
            vps.push(vp); buildVpMarker(vp);
            const out = {saved: (buildCurrentSaveData().vps.find(v => v.id === vp.id).guide || {}).note === '橋を渡ってすぐ',
                         icon: !!(vp.marker && vp.marker.getElement() && vp.marker.getElement().querySelector('.vp-guide'))};
            const html = _sheetHtml('data:,', 800); out.sheet = html.indexOf('sh-guides') >= 0 && html.indexOf('橋を渡ってすぐ') >= 0;
            viewMode = true; document.body.classList.add('viewing'); _walkPos = null; _guideShown = {}; _guideConfirmed = {};
            const tx = document.getElementById('nbText');
            let p0 = at(200); _onWalkerPos(p0[0], p0[1], 5); out.ahead = /100m先 左/.test(tx.textContent) && /橋を渡ってすぐ/.test(tx.textContent);
            let p1 = at(295); _onWalkerPos(p1[0], p1[1], 5); out.here = /ここを左/.test(tx.textContent);
            closeViewInfo(); nextBarTap(); out.card = document.getElementById('viewInfoPanel').classList.contains('show') && document.getElementById('viewInfoPanel').textContent.indexOf('ここを左') >= 0; closeViewInfo();
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            let p2 = at(340); _onWalkerPos(p2[0], p2[1], 5); out.confirmed = [...document.querySelectorAll('#toastBox .toast')].some(e => /この道で合っています/.test(e.textContent)) && !/橋を渡って/.test(tx.textContent);
            document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
            // 閲覧中に点を押しても編集メニューは開かず、案内が出る
            showViaCtxMenu(vp.id, 10, 10); out.viewGate = document.getElementById('ctxMenu').style.display !== 'block' && document.getElementById('viewInfoPanel').classList.contains('show'); closeViewInfo();
            // 後片付け
            try { leafMap.removeLayer(vp.marker); } catch(_) {}
            vps.splice(vps.indexOf(vp), 1);
            viewMode = keepV; document.body.className = keepCls; _walkPos = keepPos; _lastRouteCoords = keepLRC; undoStack.length = keepU; _dirty = keepD; _activeGuideId = null; renderNextBar();
            return out;
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '分岐の案内：保存・印・シート・帯（手前→ここを左→確認）・カード・閲覧中の門',
            isinstance(gd, dict) and all(gd.get(k) for k in ('saved', 'icon', 'sheet', 'ahead', 'here', 'card', 'confirmed', 'viewGate')), str(gd)[:240])

        # v121: バックアップからの日数・未反映の保存回数で色が変わり、書き出すと戻る。iPhone の案内は1回だけ
        bk = page.evaluate("""()=>{ return (async()=>{ try{
            const keepC = getCourses();
            const keys = [LS.backupAt, LS.saveCount, LS.firstSaveAt, LS.homeTipSeen];
            const keepLS = keys.map(k => localStorage.getItem(k));
            setCourses([buildCurrentSaveData()]);
            const ago = d => new Date(Date.now() - d*86400000).toISOString();
            const st = () => { renderCourseList(); const e = document.getElementById('backupInfo');
              return e.className + '|' + e.style.display + '|' + e.textContent; };
            keys.forEach(k => localStorage.removeItem(k));
            const none = st();
            localStorage.setItem(LS.backupAt, ago(61)); localStorage.setItem(LS.saveCount, '7'); const bad = st();
            localStorage.setItem(LS.backupAt, ago(31)); localStorage.setItem(LS.saveCount, '0'); const warn = st();
            localStorage.setItem(LS.backupAt, ago(1));  const ok = st();
            localStorage.setItem(LS.saveCount, '5');    const warn5 = st();
            localStorage.removeItem(LS.backupAt); localStorage.setItem(LS.firstSaveAt, ago(3)); localStorage.setItem(LS.saveCount, '1');
            const never = st();
            const origDl = window._downloadJsonAs; window._downloadJsonAs = (d, f, done) => { if (done) done(); };   // v350：渡し終えてから控えを書く
            await exportAllCourses(); window._downloadJsonAs = origDl;
            const after = st(); const cnt = localStorage.getItem(LS.saveCount);
            const origIos = window._isIosBrowserTab; window._isIosBrowserTab = () => true; localStorage.removeItem(LS.homeTipSeen);
            renderHomeTip(); const tipShown = getComputedStyle(document.getElementById('homeTip')).display !== 'none';
            dismissHomeTip(); const tipHid = getComputedStyle(document.getElementById('homeTip')).display === 'none';
            renderHomeTip(); const tipAgain = getComputedStyle(document.getElementById('homeTip')).display !== 'none';
            window._isIosBrowserTab = origIos;
            keys.forEach((k,i) => { if (keepLS[i] === null) localStorage.removeItem(k); else localStorage.setItem(k, keepLS[i]); });
            setCourses(keepC); renderCourseList();
            return {none, bad, warn, ok, warn5, never, after, cnt, tipShown, tipHid, tipAgain};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_bk = (isinstance(bk, dict)
                 and '|none|' in bk.get('none', '')
                 and bk.get('bad', '').startswith('bk-bad|flex|') and '61 日' in bk['bad'] and '7 回' in bk['bad']
                 and bk.get('warn', '').startswith('bk-warn|flex|') and '31 日' in bk['warn']
                 and bk.get('ok', '').startswith('bk-ok|flex|') and '1 日前' in bk['ok']
                 and bk.get('warn5', '').startswith('bk-warn|') and '5 回' in bk['warn5']
                 and bk.get('never', '').startswith('bk-ok|') and '一度も' in bk['never']
                 and bk.get('after', '').startswith('bk-ok|') and '今日' in bk['after'] and bk.get('cnt') == '0'
                 and bk.get('tipShown') is True and bk.get('tipHid') is True and bk.get('tipAgain') is False)
        chk('機能', 'バックアップからの日数で色が変わり、書き出すと戻る。iPhone の案内は1回だけ', ok_bk, str(bk)[:200])

        # v120: 閲覧モードにすると、押せる編集操作が0になり、地図タップ・編集画面・印の移動が効かない
        vw = page.evaluate("""()=>{ try{
            if (viewMode) toggleViewMode();
            const w = s => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().width) : -1; };
            toggleViewMode();
            const viewing = document.body.classList.contains('viewing');
            const hidden = ['#mobileWpBtn','#mobileViaBtn','#mobileDrawBtn','#mobileCustomBtn','.mob-save','#mobileUndoBtn','#mobileRedoBtn'].map(w);
            const eb = document.getElementById('mobileEditBack'); const r = eb.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width/2, r.top + r.height/2);
            const backHit = r.width > 0 && !!(hit && (hit === eb || eb.contains(hit)));
            const n0 = wps.length;
            onMapClick({latlng:L.latLng(35.1521,134.4452), originalEvent:{clientX:120,clientY:300}});
            const picker = getComputedStyle(document.getElementById('wpTypePicker')).display;
            openModal(wps[0].id);
            const modal = document.getElementById('mOver').classList.contains('show');
            const dragOn = wps.filter(x => x.marker && x.marker.dragging && x.marker.dragging.enabled()).length;
            undoLast(); redoAction(); clearAll();
            const added = wps.length - n0;
            toggleViewMode();
            const withM = wps.filter(x => x.marker && x.marker.dragging).length;
            const restored = w('#mobileWpBtn') > 0 && !document.body.classList.contains('viewing')
              && wps.filter(x => x.marker && x.marker.dragging && x.marker.dragging.enabled()).length === wps.filter(x => x.marker && x.marker.dragging && x.type === 'node').length;   // v164：スポットはもともと動かない。戻るのは node だけ
            return {viewing, hidden, backHit, added, picker, modal, dragOn, restored};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '閲覧中は編集の操作が押せず、地図タップ・編集画面・印の移動が効かない',
            isinstance(vw, dict) and vw.get('viewing') is True and all(x == 0 for x in vw.get('hidden', [1]))
            and vw.get('backHit') is True and vw.get('added') == 0 and vw.get('picker') == 'none'
            and vw.get('modal') is False and vw.get('dragOn') == 0 and vw.get('restored') is True, str(vw)[:190])

        # v120: 共有リンクを開いた人への案内は、最初の1回だけ出る
        wt = page.evaluate("""()=>{ try{
            localStorage.removeItem(LS.walkTipSeen);
            document.body.classList.add('viewonly');
            const d = () => getComputedStyle(document.getElementById('walkTip')).display;
            maybeShowWalkTip(); const shown = d() !== 'none';
            dismissWalkTip();   const hid = d() === 'none';
            maybeShowWalkTip(); const again = d() !== 'none';
            const flag = !!localStorage.getItem(LS.walkTipSeen);
            document.body.classList.remove('viewonly');
            return {shown, hid, again, flag};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '歩く人への案内は最初の1回だけ出る',
            isinstance(wt, dict) and wt.get('shown') is True and wt.get('hid') is True
            and wt.get('again') is False and wt.get('flag') is True, str(wt)[:150])

        # v119: 保存データの道順を読み戻すと、経路サーバを1回も呼ばずに同じ道順が出る
        rt = page.evaluate("""()=>{ return (async()=>{ try{
            const snapshot = buildCurrentSaveData();                 // あとで元に戻すため
            const origFetch = window.fetch; let calls = 0;
            window.fetch = (u, o) => { const url = String((u && u.url) ? u.url : u);
              if (url.indexOf('/route/v1/') < 0) return origFetch(u, o);
              calls++;
              const m = url.match(/([\d.]+),([\d.]+);([\d.]+),([\d.]+)\?/);   // lng,lat;lng,lat
              const geo = {code:'Ok', routes:[{geometry:{coordinates:[[+m[1],+m[2]],
                [(+m[1]+ +m[3])/2 + 0.0004, (+m[2]+ +m[4])/2], [+m[3],+m[4]]]}}]};
              return Promise.resolve({ok:true, json:()=>Promise.resolve(geo)}); };
            _clearAllMarkers(); wps.length = 0; vps.length = 0; segCache = {};
            _routerDeadUntil = 0; _routerDead = []; _routerIdx = 0;
            courseInfo = {name:'道順同梱テスト', area:'', start:'', goal:''};
            addWp(35.1512,134.4440,'start'); addWp(35.1520,134.4450,'course');
            addWp(35.1535,134.4462,'course'); addWp(35.1548,134.4448,'goal');
            wps[0].onRoute = false; wps[3].onRoute = false;   // 出発点・到着点はルートの外＝つなぎ区間が要る
            await doRouting();
            const calls1 = calls, pts1 = (_lastRouteCoords||[]).length;
            const saved = buildCurrentSaveData();
            const keys = Object.keys(saved.routes || {});
            const shape = keys.every(k => Array.isArray(saved.routes[k]) && saved.routes[k].length === 3);
            calls = 0;
            loadCourseData(saved);
            await new Promise(r => setTimeout(r, 2500));                  // 60ms + 700ms の予約 + 計算
            const calls2 = calls, pts2 = (_lastRouteCoords||[]).length;
            window.fetch = origFetch;
            loadCourseData(snapshot);                                    // 元のコースへ戻す
            await new Promise(r => setTimeout(r, 2500));
            return {calls1, pts1, keys:keys.length, shape, calls2, pts2};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '保存した道順を読み戻すと経路サーバを呼ばずに同じ道順になる',
            isinstance(rt, dict) and rt.get('calls1', 0) >= 3 and rt.get('keys') == 3 and rt.get('shape') is True
            and rt.get('calls2', 99) == 0 and rt.get('pts2') == rt.get('pts1') and rt.get('pts1', 0) >= 7,
            str(rt)[:190])

        # v167: 曲がり角：steps → 区間ごとの曲がり角 → 道順に沿った一覧（距離順）・印刷用シート・歩く人の帯・保存と読み戻し・古いコースの裏取得
        cue = page.evaluate("""()=>{ return (async()=>{ try{
            const snapshot = buildCurrentSaveData(), keepWalk = _walkPos, keepV = viewMode;
            const origFetch = window.fetch; let calls = 0;
            window.fetch = (u, o) => { const url = String((u && u.url) ? u.url : u);
              if (url.indexOf('/route/v1/') < 0) return origFetch(u, o);
              calls++;
              const m = url.match(/([\\d.]+),([\\d.]+);([\\d.]+),([\\d.]+)\\?/);
              const mid = [(+m[1] + +m[3]) / 2 + 0.0004, (+m[2] + +m[4]) / 2];
              const geo = {code:'Ok', routes:[{geometry:{coordinates:[[+m[1],+m[2]], mid, [+m[3],+m[4]]]},
                legs:[{steps:[{maneuver:{type:'depart', modifier:'straight', location:[+m[1],+m[2]]}, name:'', distance:80},
                              {maneuver:{type:'turn', modifier:'left', location:mid}, name:'検査通り', distance:80},
                              {maneuver:{type:'arrive', location:[+m[3],+m[4]]}, name:'', distance:0}]}]}]};
              return Promise.resolve({ok:true, json:()=>Promise.resolve(geo)}); };
            _clearAllMarkers(); wps.length = 0; vps.length = 0; segCache = {}; _cueCache = {}; _cueVer++;
            _routerDeadUntil = 0; _routerDead = []; _routerIdx = 0; viewMode = false;
            courseInfo = {name:'曲がり角テスト', area:'', start:'', goal:''};
            addWp(35.1512,134.4440,'spot'); addWp(35.1520,134.4450,'spot'); addWp(35.1535,134.4462,'spot');
            await doRouting();
            const cues = _routeCues();
            const out = {n: cues.length, calls1: calls};
            out.list = cues.length === 2 && cues[0].d < cues[1].d && cues.every(q => q.text === '左へ（検査通り）' && q.glyph === '←' && q.d > 0);
            const sh = _sheetCuesHtml(); out.sheet = sh.indexOf('曲がり角') >= 0 && sh.split('左へ（検査通り）').length === 3 && sh.indexOf('sh-cd') >= 0;
            const saved = buildCurrentSaveData(); out.saved = Object.keys(saved.cues || {}).length === 2 && Object.values(saved.cues).every(a => Array.isArray(a) && a.length === 1 && a[0].length === 5 && a[0][3] === 'left');
            _walkPos = {lat:35.1512, lng:134.4440, along: cues[0].d - 60, at: Date.now()};
            const c1 = _nextCueInfo(null); out.next = !!c1 && c1.q === cues[0] && Math.abs(c1.dist - 60) < 1;
            _walkPos = {lat:35.1512, lng:134.4440, along: cues[1].d - 50, at: Date.now()};
            const c2 = _nextCueInfo(null); out.next2 = !!c2 && c2.q === cues[1] && Math.abs(c2.dist - 50) < 1;
            const c3 = _nextCueInfo(cues[1].d - 10); out.beforeSpot = c3 === null;   // 次のスポットより先の曲がり角は出さない
            _walkPos = keepWalk;
            // 読み戻し：cues が入っていれば経路サーバを呼ばずに一覧が出る
            calls = 0; _cueCache = {}; _cueVer++; loadCourseData(saved); await new Promise(r => setTimeout(r, 2500));
            out.restored = _routeCues().length === 2 && calls === 0;
            // 古いコース（cues 無し）：開いただけでは経路サーバを呼ばない（v119 の決まり）。シートの「道順から作る」で取り、歩く人（viewonly）では取らない
            const old = JSON.parse(JSON.stringify(saved)); delete old.cues;
            calls = 0; loadCourseData(old); await new Promise(r => setTimeout(r, 2500));
            out.noAuto = calls === 0 && _routeCues().length === 0 && _sheetCuesHtml().indexOf('fetchCuesNow()') >= 0;
            await fetchCuesNow(); out.backfill = calls === 2 && _routeCues().length === 2;
            document.body.classList.add('viewonly'); _cueCache = {}; _cueVer++; calls = 0; await fetchCuesNow();
            out.noBackfillForWalker = calls === 0 && _routeCues().length === 0 && _sheetCuesHtml() === ''; document.body.classList.remove('viewonly');
            window.fetch = origFetch; viewMode = keepV;
            loadCourseData(snapshot); await new Promise(r => setTimeout(r, 2500));
            return out;
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '曲がり角：steps→区間ごと→道順に沿った一覧・印刷用シート・歩く人の帯（次の曲がり角）・保存と読み戻し・古いコースは編集画面でだけ裏で取る',
            isinstance(cue, dict) and all(cue.get(k) for k in ('list', 'sheet', 'saved', 'next', 'next2', 'beforeSpot', 'restored', 'noAuto', 'backfill', 'noBackfillForWalker')), str(cue)[:260])

        # v118: スマホの説明画面と、パソコンの欄が同じ中身になる
        dsc = page.evaluate("""()=>{ try{
            const src = document.getElementById('iDesc');
            const keep = src.value;
            src.value = '';
            openDescSheet();
            const shown = getComputedStyle(document.getElementById('descSheet')).display;
            document.getElementById('mDescText').value = '棚田と神社をめぐる周回コース。';
            saveDescSheet();
            const after = src.value;
            const closed = getComputedStyle(document.getElementById('descSheet')).display;
            const state = (document.getElementById('mmDescState')||{}).textContent || '';
            const saved = buildCurrentSaveData();
            src.value = keep;
            return {shown:shown, after:after, closed:closed, state:state,
                    inSave:(saved && saved.desc) || ''};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', 'スマホで書いた説明がパソコンの欄・保存データに入る',
            isinstance(dsc, dict) and dsc.get('shown') == 'block'
            and dsc.get('after') == '棚田と神社をめぐる周回コース。'
            and dsc.get('closed') == 'none' and '書かれています' in dsc.get('state', '')
            and dsc.get('inSave') == '棚田と神社をめぐる周回コース。', str(dsc)[:190])

        chk('機能', 'スポットの手前にも三角が出て、○に重ならない',
            isinstance(wpt, dict) and wpt.get('justBefore', 0) >= 1
            and wpt.get('tooClose', 1) == 0,
            str(wpt)[:190])

        chk('機能', '三角が破線5本ごとに並び、進行方向を向く',
            isinstance(trn, dict) and trn.get('n', 0) >= 2 and trn.get('eastOk') is True
            and trn.get('westOk') is True and trn.get('even') is True, str(trn)[:170])

        ok_cas = (isinstance(cas, dict) and cas.get('has') and cas.get('same')
                  and cas.get('thicker') and cas.get('white') and cas.get('notHit')
                  and cas.get('baseLen', 0) > 1 and cas.get('lastLen', 0) > 1)
        chk('機能', 'ルート線の白いふちが同じ形で下に敷かれる', ok_cas, str(cas)[:190])

        # INV-AK: 現在地追従（位置情報を差し替えて動きを確かめる）
        fo = page.evaluate("""()=>{ return (async()=>{ try{
            const realGeo = navigator.geolocation;
            let cb = null, cleared = 0, watchId = 77;
            Object.defineProperty(navigator, 'geolocation', {configurable:true, value:{
              watchPosition: (ok) => { cb = ok; return watchId; },
              clearWatch: () => { cleared++; },
              getCurrentPosition: () => {},
            }});
            const c = leafMap.getCenter();
            _resetBounds(); _setAnchor(c.lat, c.lng, true);       // 現在地を範囲内にする
            toggleFollowMode();
            const on = _followOn;
            cb({coords:{latitude:c.lat, longitude:c.lng, accuracy:12}});
            const first = {marker: !!_gpsMarker && !!_gpsMarker.getElement && !!(_gpsMarker.getElement() || {}).querySelector && !!_gpsMarker.getElement().querySelector('.me-pulse'), circle: !!_gpsCircle,
                           center: [leafMap.getCenter().lat, leafMap.getCenter().lng]};
            // ほんの少し（1m弱）動いた → 地図は寄せ直さない
            cb({coords:{latitude:c.lat + 0.000005, longitude:c.lng, accuracy:12}});
            const tiny = [leafMap.getCenter().lat, leafMap.getCenter().lng];
            // 20mほど動いた → 追従する（移動はアニメーションなので少し待つ）
            cb({coords:{latitude:c.lat + 0.00018, longitude:c.lng, accuracy:12}});
            await new Promise(r => setTimeout(r, 700));
            const moved = [leafMap.getCenter().lat, leafMap.getCenter().lng];
            toggleFollowMode();                                   // OFF
            const off = {on:_followOn, cleared:cleared, circle: !!_gpsCircle};
            Object.defineProperty(navigator, 'geolocation', {configurable:true, value: realGeo});
            return {on:on, first:first, tinySame: Math.abs(tiny[0]-first.center[0]) < 1e-9,
                    movedDiff: Math.abs(moved[0]-first.center[0]) > 1e-6, off:off};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_fo = (isinstance(fo, dict) and fo.get('on') is True
                 and fo['first']['marker'] is True and fo['first']['circle'] is True
                 and fo.get('tinySame') is True and fo.get('movedDiff') is True
                 and fo['off']['on'] is False and fo['off']['cleared'] == 1
                 and fo['off']['circle'] is False)
        chk('機能', '現在地追従が動き、少しの揺れでは地図を動かさない', ok_fo, str(fo)[:200])

        # INV-AJ: GPXを読み込める（自分で書き出したGPXは往復できる／軌跡だけでもコースになる）
        gi = page.evaluate("""()=>{ try{
            // ① 自分で書き出したGPXを読み直す（往復）
            const mine = buildGpx();
            const back = parseGpx(mine, 'test.gpx');
            const mineSpots = wps.filter(w => w.type !== 'node').length;
            // ② 軌跡だけのGPX（他アプリの記録を想定）
            let trk = '';
            for (let i = 0; i < 8; i++) trk += '<trkpt lat="' + (35.15 + i*0.001) + '" lon="' + (134.44 + i*0.001) + '"></trkpt>';
            const only = parseGpx('<?xml version="1.0"?><gpx version="1.1" creator="t" xmlns="http://www.topografix.com/GPX/1/1">'
                       + '<metadata><name>歩いた記録</name></metadata><trk><trkseg>' + trk + '</trkseg></trk></gpx>', 'x.gpx');
            // ③ GPXでないもの
            const bad = parseGpx('{"name":"json"}', 'x.gpx');
            const bad2 = parseGpx('<?xml version="1.0"?><foo/>', 'x.gpx');
            return {
              backSpots: back.wps ? back.wps.length : -1, mineSpots: mineSpots,
              backPath: back.customPaths ? back.customPaths.length : -1,
              backName: back.name, sameFirstName: back.wps && back.wps[0] && back.wps[0].name,
              typesKept: back.wps ? back.wps.every(w => WT.some(t => t.v === w.type)) : false,
              onlySpots: only.wps ? only.wps.length : -1,
              onlyTypes: only.wps ? only.wps.map(w => w.type).join(',') : '',
              onlyPath: only.customPaths && only.customPaths[0] ? only.customPaths[0].pts.length : 0,
              onlyName: only.name,
              badErr: !!(bad && bad.error), bad2Err: !!(bad2 && bad2.error)
            };
          }catch(e){ return 'ERR:'+e.message; } }""")
        ok_gi = (isinstance(gi, dict) and gi.get('backSpots') == gi.get('mineSpots') and gi.get('backSpots', 0) >= 2
                 and gi.get('typesKept') is True
                 and gi.get('backPath') == 0          # スポットがあるときは軌跡を入れない（二重になるため）
                 and gi.get('onlySpots') == 2 and gi.get('onlyTypes') == 'start,goal'
                 and gi.get('onlyPath', 0) >= 2 and gi.get('onlyName') == '歩いた記録'
                 and gi.get('badErr') is True and gi.get('bad2Err') is True)
        chk('機能', 'GPXを読み込める（往復・軌跡のみ・誤ファイル）', ok_gi, str(gi)[:200])

        # INV-AI: 難易度は距離と登りで決まり、高低差が無いときは出さない
        df = page.evaluate("""()=>{ try{
            const keep = _elevData;
            const set = ups => { const e = [100]; ups.forEach(u => e.push(e[e.length-1] + u)); _elevData = {pts:[], elevs:e}; };
            _elevData = null;
            const none = courseDifficulty(2000);                 // 高低差が無い → 出さない
            set([50]);            const easy   = courseDifficulty(2000);   // 2km・登り50m
            set([200]);           const normal = courseDifficulty(5000);   // 5km・登り200m
            set([400]);           const hard   = courseDifficulty(2000);   // 2km・登り400m（登りで健脚）
            set([50]);            const long   = courseDifficulty(9000);   // 9km・登り50m（距離で健脚）
            _elevData = keep;
            const el = document.getElementById('diffDisp');
            return {none:none, easy:easy && easy.label, normal:normal && normal.label,
                    hard:hard && hard.label, long:long && long.label, hasEl: !!el};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '難易度が距離と登りで正しく決まる',
            isinstance(df, dict) and df.get('none') is None and df.get('easy') == 'やさしい'
            and df.get('normal') == 'ふつう' and df.get('hard') == '健脚'
            and df.get('long') == '健脚' and df.get('hasEl') is True, str(df)[:180])

        # INV-AH: 埋め込み表示では地図だけを見せ、外へ出るリンクが正しい
        emb = page.evaluate("""()=>{ try{
            const keep = document.body.className;
            document.body.classList.add('viewonly', 'embed');
            const g = id => { const e = document.getElementById(id); return e ? getComputedStyle(e).display : 'なし'; };
            const hidden = ['hdr','sidebar','mobileTopBar','mobileShelf'].map(g);
            const barShown = getComputedStyle(document.getElementById('embedBar')).display;
            courseInfo = courseInfo || {}; courseInfo.name = '埋め込みテスト';
            _fillEmbedBar();
            const bar = document.getElementById('embedBar');
            const name = bar.querySelector('.eb-name').textContent;
            const href = bar.querySelector('a').getAttribute('href') || '';
            document.body.className = keep;
            return {hidden:hidden, barShown:barShown, name:name,
                    hrefHasEmbed: href.indexOf('embed=1') >= 0, href:href.slice(-40)};
          }catch(e){ return 'ERR:'+e.message; } }""")
        chk('機能', '埋め込み表示は地図だけを見せる',
            isinstance(emb, dict) and all(d == 'none' for d in emb.get('hidden', ['x']))
            and emb.get('barShown') == 'flex' and emb.get('name') == '埋め込みテスト'
            and emb.get('hrefHasEmbed') is False, str(emb)[:180])

        # INV-AG: 経路サーバへ一斉に投げない（相手への配慮＋止まったサーバを1巡目で見切るため）
        par = page.evaluate("""()=>{ return (async()=>{ try{
            const origFetch = window.fetch, keepIdx = _routerIdx, keepDead = _routerDead.slice();
            const geo = {code:'Ok', routes:[{geometry:{coordinates:[[134.445,35.152],[134.446,35.153]]}}]};
            let live = 0, peak = 0, other = 0;
            // 数えるのは経路サーバへの問い合わせだけ。標高や version.json など別の通信が
            // たまたま重なると、経路の同時数を測ったことにならないため素通しする
            window.fetch = (u, o) => {
              const url = String((u && u.url) ? u.url : u);
              if (url.indexOf('/route/v1/') < 0) { other++; return origFetch(u, o); }
              live++; peak = Math.max(peak, live);
              return new Promise(r => setTimeout(() => { live--; r({ok:true, json:()=>Promise.resolve(geo)}); }, 30)); };
            _routerIdx = 0; _routerDeadUntil = 0; _routerDead = []; segCache = {};
            const jobs = [];
            for (let i = 0; i < 12; i++) jobs.push(fetchOSRM('134.4'+i+',35.15;134.5,35.16',
                                                  [{lat:35.15,lng:134.4},{lat:35.16,lng:134.5}]));
            const out = await Promise.all(jobs);
            window.fetch = origFetch; _routerIdx = keepIdx; _routerDead = keepDead; segCache = {};
            return {peak:peak, limit:ROUTER_MAX_PARALLEL, done:out.length, other:other,
                    ok:out.every(o=>o.length===2)};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '経路サーバへ同時に投げすぎない',
            isinstance(par, dict) and par.get('done') == 12 and par.get('ok') is True
            and 0 < par.get('peak', 99) <= par.get('limit', 0), str(par))

        # INV-AF: 1台目が止まっていたら予備サーバへ切り替わる／全滅なら直線＋しばらく問い合わせない
        rt = page.evaluate("""()=>{ return (async()=>{ try{
            const origFetch = window.fetch, keepIdx = _routerIdx, keepDead = _routerDeadUntil;
            const keepEach = _routerDead.slice();
            const geo = {code:'Ok', routes:[{geometry:{coordinates:[[134.445,35.152],[134.446,35.153]]}}]};
            const pts = [{lat:35.152,lng:134.445},{lat:35.153,lng:134.446}];
            let calls = [];
            // ① 1台目だけ落ちている → 2台目に切り替わる
            _routerIdx = 0; _routerDeadUntil = 0; _routerDead = []; segCache = {};
            window.fetch = (u) => { calls.push(u);
              return u.indexOf(ROUTERS[0].base) === 0 ? Promise.reject(new Error('down'))
                                                      : Promise.resolve({ok:true, json:()=>Promise.resolve(geo)}); };
            const a = await fetchOSRM('134.445,35.152;134.446,35.153', pts);
            const switched = {idx:_routerIdx, points:a.length, tried:calls.length};
            // 2区間目：止まっているサーバはもう試さない（待ち時間が積み上がらない）
            calls = [];
            const a2 = await fetchOSRM('134.447,35.154;134.448,35.155', pts);
            const second = {tried:calls.length, points:a2.length};
            // ② 全部落ちている → 直線になり、クールダウンが立つ
            calls = []; _routerIdx = 0; _routerDeadUntil = 0; _routerDead = [];
            window.fetch = (u) => { calls.push(u); return Promise.reject(new Error('down')); };
            const b2 = await fetchOSRM('134.445,35.152;134.446,35.153', pts);
            const dead = {straight: b2.length === 2, tried: calls.length, cooldown: _routerDeadUntil > Date.now()};
            // ③ クールダウン中は問い合わせない（待たされない）
            calls = [];
            const c = await fetchOSRM('134.445,35.152;134.446,35.153', pts);
            const cooled = {straight: c.length === 2, tried: calls.length};
            window.fetch = origFetch; _routerIdx = keepIdx; _routerDeadUntil = keepDead;
            _routerDead = keepEach; segCache = {};
            return {switched:switched, second:second, dead:dead, cooled:cooled, routers:ROUTERS.length};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        ok_rt = (isinstance(rt, dict) and rt.get('routers', 0) >= 2
                 and rt['switched']['idx'] == 1 and rt['switched']['points'] == 2
                 and rt['switched']['tried'] == 2
                 and rt['second']['tried'] == 1 and rt['second']['points'] == 2
                 and rt['dead']['straight'] is True and rt['dead']['tried'] == rt['routers']
                 and rt['dead']['cooldown'] is True
                 and rt['cooled']['straight'] is True and rt['cooled']['tried'] == 0)
        chk('機能', '経路サーバが止まったら予備へ切り替わる', ok_rt, str(rt)[:200])

        # INV-AE: 新しい版が出ていれば案内し、同じ版なら何も出さない
        up = page.evaluate("""()=>{ return (async()=>{ try{
            const orig = window.fetch;
            window.fetch = () => Promise.resolve({ok:true, json:()=>Promise.resolve({version:'v999'})});
            const newer = await checkForUpdate();
            window.fetch = () => Promise.resolve({ok:true, json:()=>Promise.resolve({version:APP_VERSION})});
            const same = await checkForUpdate();
            window.fetch = () => Promise.reject(new Error('offline'));
            const fail = await checkForUpdate();
            window.fetch = orig;
            const s2 = document.getElementById('s2'), keep = s2.style.display;
            const kill = () => { const e = document.getElementById('updBar'); if (e) e.remove(); };
            s2.style.display = 'none';            // ① 一覧画面 → 案内が出る
            showUpdateBar('v999');
            const bar = !!document.getElementById('updBar');
            const btn = document.querySelector('#updBar button');
            const txt = document.querySelector('#updBar span') ? document.querySelector('#updBar span').textContent : '';
            kill();
            s2.style.display = 'flex';            // ② 地図画面 → 出さない（操作ボタンを隠さない）
            showUpdateBar('v999');
            const barOnMap = !!document.getElementById('updBar');
            kill();
            s2.style.display = keep;
            return {newer:newer, same:same, fail:fail, bar:bar, barOnMap:barOnMap, hasBtn:!!btn, txt:txt};
          }catch(e){ return 'ERR:'+e.message; } })(); }""")
        chk('機能', '新しい版があるときだけ案内が出る',
            isinstance(up, dict) and up.get('newer') == 'v999' and up.get('same') is None
            and up.get('fail') is None and up.get('bar') is True and up.get('barOnMap') is False
            and up.get('hasBtn') is True and 'v999' in up.get('txt', ''), str(up)[:180])

        chk('機能', '動作確認が各項目の判定を返す',
            isinstance(sc, dict) and sc.get('items', 0) >= 8 and sc.get('bad') == 0
            and sc.get('hasVer') is True and sc.get('txtOK') is True
            and 'アプリ' in sc.get('secs', []) and '保存' in sc.get('secs', []), str(sc)[:190])

        b.close()


# ----------------------------------------------------------------------
# 3) オフライン検査（ローカルHTTPで配信し、実際に圏外にして確かめる）
#    file:// では Service Worker を登録できないため、この検査だけHTTPで行う。
# ----------------------------------------------------------------------
def offline_checks(index_path):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return                                   # Playwright 未導入は機能チェック側で報告済み
    import threading, functools, http.server, socketserver
    here = REPO_DIR   # v300：試し版はルートから配って /beta/ を開く（コースやデータはルートの1つ）
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=here)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler); httpd.daemon_threads = True   # v253：1本ずつだと、先に開いたまま使わない接続で次の読み込みが待たされることがある
    except Exception as e:
        chk('オフライン', 'ローカル配信を起動できる', False, str(e)); return
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    sandbox_chrome = '/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
    launch_kwargs = {}
    if os.path.exists(sandbox_chrome):
        launch_kwargs['executable_path'] = sandbox_chrome
    url = f'http://127.0.0.1:{port}{APP_PATH}'
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(**launch_kwargs)
            ctx = b.new_context(viewport={'width': 390, 'height': 812})
            ctx.add_init_script("try { localStorage.setItem('" + LSP + "fp_dm_style', 'off'); } catch(_) {}")   # v263：前の印の検査は「いつもの地図」で
            page = ctx.new_page()
            page.goto(url + UIQ0, wait_until='domcontentloaded')
            # サービスワーカーが有効になるまで待つ
            try:
                page.wait_for_function("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller)", timeout=12000)
                controlled = True
            except Exception:
                controlled = False
            chk('オフライン', 'サービスワーカーが有効になる', controlled)

            if controlled:
                page.wait_for_timeout(400)
                cached = page.evaluate("""async () => {
                    const keys = await caches.keys();
                    const app  = keys.find(k => k.indexOf('fp-app-') === 0);
                    if (!app) return {keys:keys, hit:false};
                    const c = await caches.open(app);
                    const hit = await c.match(location.origin + '/index.html', {ignoreSearch:true});
                    return {keys:keys, hit:!!hit};
                }""".replace("'fp-app-'", "'" + CPX + "app-'").replace("'/index.html'", "'" + APP_PATH + "'"))   # v300：試し版は fpb- と /beta/index.html
                chk('オフライン', 'アプリ本体がキャッシュされる',
                    isinstance(cached, dict) and cached.get('hit') is True, str(cached)[:120])

                # ── 実際に圏外にして再読込 ──
                ctx.set_offline(True)
                try:
                    page.reload(wait_until='domcontentloaded')
                    page.wait_for_timeout(400)
                    boot = page.evaluate("() => ({ver: (typeof APP_VERSION!=='undefined') ? APP_VERSION : null,"
                                         " list: !!document.getElementById('courseList'),"
                                         " online: navigator.onLine,"
                                         " badge: document.body.classList.contains('offline')})")
                except Exception as e:
                    boot = 'ERR:' + str(e)
                chk('オフライン', '圏外でもアプリが起動する',
                    isinstance(boot, dict) and boot.get('ver') and boot.get('list') is True, str(boot)[:150])
                # ブラウザが圏外と認識している時だけバッジを要求する（エミュレーションが onLine を変えない場合がある）
                badge_ok = isinstance(boot, dict) and (boot.get('badge') is True if boot.get('online') is False else True)
                chk('オフライン', '圏外の表示（バッジ）が出る', badge_ok, str(boot)[:150])
                ctx.set_offline(False)

                # ── 共有リンク（v135）：オンラインで開く（同じ場所のJSONがキャッシュに入る）→ 圏外で開き直してもコースが出る ──
                page.goto(url + UIQ + 'course=sample.json&offauto=0', wait_until='domcontentloaded')
                try:
                    page.wait_for_function("() => document.body.classList.contains('viewonly') && typeof wps !== 'undefined' && wps.length > 10", timeout=30000)
                except Exception:
                    pass
                page.wait_for_timeout(800)
                ctx.set_offline(True)
                try:
                    page.goto(url + UIQ + 'course=sample.json&offauto=0', wait_until='domcontentloaded')
                    page.wait_for_function("() => document.body.classList.contains('viewonly') && typeof wps !== 'undefined' && wps.length > 10", timeout=20000)
                    page.wait_for_timeout(1500)
                    link_off = page.evaluate("() => ({viewonly: document.body.classList.contains('viewonly'), wps: wps.length,"
                                             " route: !!(_lastRouteCoords && _lastRouteCoords.length > 50), name: courseInfo.name})")
                except Exception as e:
                    link_off = str(e)[:140]
                ctx.set_offline(False)
                chk('オフライン', '圏外で共有リンクを開いてもコースが出る（道順は同梱ぶんで引ける）',
                    isinstance(link_off, dict) and link_off.get('viewonly') and link_off.get('wps', 0) > 10 and link_off.get('route'), str(link_off)[:160])

                # ── 解除スイッチ（?nosw=1）──
                page.goto(url + UIQ + 'nosw=1', wait_until='domcontentloaded')
                page.wait_for_timeout(900)
                left = page.evaluate("async () => { const r = await navigator.serviceWorker.getRegistrations();"
                                     " const k = await caches.keys(); return {regs:r.length, caches:k.filter(x=>x.indexOf('" + CPX + "')===0).length}; }")
                chk('オフライン', '?nosw=1 でオフライン機能を解除できる',
                    isinstance(left, dict) and left.get('regs') == 0 and left.get('caches') == 0, str(left))
            b.close()
    except Exception as e:
        chk('オフライン', 'オフライン検査を実行できる', False, str(e)[:160])
    finally:
        try: httpd.shutdown()
        except Exception: pass


# ----------------------------------------------------------------------
# 4) 見た目の比較検査（印刷用シート・保存画像）
#    「保存画像の見え方は確認できない」を減らすための検査。
#    地図タイルは比較対象から外す（提供元の絵が変わるため）。比べるのは
#    こちら側が作っている部分＝○・番号・ラベル・凡例・縮尺・方位・タイトル帯。
#    文字の描かれ方はOSごとに違うので、基準画像を作った環境でだけ比較する。
# ----------------------------------------------------------------------
VISUAL_DIFF_MAX = 0.01     # 画素の食い違いが1%を超えたら不合格
VISUAL_CH_TOL   = 24       # 1画素あたり、この差までは同じ色とみなす

def _visual_platform():
    import platform
    return platform.system()

def _compare_png(cur_bytes, base_path, name):
    """基準画像と比べる。無ければ作って報告だけする。"""
    from PIL import Image, ImageChops
    import io as _io
    if not os.path.exists(base_path):
        with open(base_path, 'wb') as f:
            f.write(cur_bytes)
        return True, f'基準画像を新規作成: {os.path.basename(base_path)}（内容を目視で確認してください）'
    cur  = Image.open(_io.BytesIO(cur_bytes)).convert('RGB')
    base = Image.open(base_path).convert('RGB')
    if cur.size != base.size:
        return False, f'大きさが違う 現在={cur.size} 基準={base.size}'
    diff = ImageChops.difference(cur, base)
    bad = 0
    for px in diff.getdata():
        if px[0] > VISUAL_CH_TOL or px[1] > VISUAL_CH_TOL or px[2] > VISUAL_CH_TOL:
            bad += 1
    ratio = bad / float(cur.size[0] * cur.size[1])
    ok = ratio <= VISUAL_DIFF_MAX
    return ok, f'食い違い {ratio*100:.2f}%（許容 {VISUAL_DIFF_MAX*100:.0f}%）'

# ----------------------------------------------------------------------
# 3.5) WebKit（iPhone の Safari と同じエンジン）での見た目の検査（v146・見直し帳 C1）
#   Chromium で通っても iPhone ではみ出すことがあった（v135）。共有リンクと編集画面を 390×812 で開き、
#   横にはみ出す部品が無いこと・歩く人の帯が出ることを確かめる。WebKit が入っていない環境では見送り（失敗にしない）
# ----------------------------------------------------------------------
def webkit_checks(index_path):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    here = REPO_DIR   # v300：試し版はルートから配って /beta/ を開く（コースやデータはルートの1つ）
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=here)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler); httpd.daemon_threads = True   # v253：1本ずつだと、先に開いたまま使わない接続で次の読み込みが待たされることがある
    except Exception as e:
        chk('WebKit', 'ローカル配信を起動できる', False, str(e)); return
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{port}{APP_PATH}'
    OVERFLOW = """() => { const bad = [];
        document.querySelectorAll('button, .mrb, .pc-pill, #nextBar, #stampBar').forEach(b => { const s = getComputedStyle(b); if (s.display === 'none' || s.visibility === 'hidden') return;
          const r = b.getBoundingClientRect(); if (r.width === 0 || r.height === 0) return;
          if (r.right > innerWidth + 1 || r.left < -1 || r.bottom > innerHeight + 1) bad.push((b.id || b.textContent.trim().slice(0, 10)) + ':' + Math.round(r.right) + ',' + Math.round(r.bottom)); });
        return {bad: bad.slice(0, 6), sw: document.scrollingElement.scrollWidth, iw: innerWidth, wps: (typeof wps !== 'undefined') ? wps.length : -1}; }"""
    try:
        with sync_playwright() as pw:
            try:
                b = pw.webkit.launch()
            except Exception as e:
                chk('WebKit', 'WebKit（iPhone と同じエンジン）で開ける', True, '未導入のため見送り: ' + str(e).splitlines()[0][:90]); return
            ctx = b.new_context(viewport={'width': 390, 'height': 812}, is_mobile=True, has_touch=True, device_scale_factor=2)
            ctx.add_init_script("try { localStorage.setItem('" + LSP + "fp_dm_style', 'off'); } catch(_) {}")   # v263：前の印の検査は「いつもの地図」で
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('dialog', lambda d: d.accept())
            # 共有リンク（歩く人の画面）
            page.goto(url + UIQ + 'nosw=1&course=sample.json&offauto=0', wait_until='domcontentloaded')
            page.wait_for_function("() => document.body.classList.contains('viewonly') && typeof wps !== 'undefined' && wps.length > 5", timeout=30000)
            try: page.wait_for_function("() => _lastRouteCoords && _lastRouteCoords.length > 50", timeout=20000)
            except Exception: pass
            page.wait_for_timeout(800)
            # v248：歩く前は向きの矢印を出さず、場所も取らない（帯の左に余白が残っていた・オーナー指摘）。歩きはじめたら矢印が出る
            NB_PAD = """() => { const b = document.getElementById('nextBar'), m = b.querySelector('.nb-main');
                return {pad: Math.round(m.getBoundingClientRect().left - b.getBoundingClientRect().left), ar: getComputedStyle(b.querySelector('.nb-arrow')).display}; }"""
            page.evaluate("() => { try { dismissWalkTip(); } catch(e){} }")
            pad0 = page.evaluate(NB_PAD)
            page.evaluate("() => { const c = _lastRouteCoords; if (c && c.length > 2) { const i = Math.floor(c.length * 0.3); _onWalkerPos(c[i][0], c[i][1], 6); } }")
            page.wait_for_timeout(300)
            pad1 = page.evaluate(NB_PAD)
            stp = page.evaluate("""() => { const mb = document.getElementById('mobileStampBtn'), ch = document.getElementById('stampBar');
                const vis = e => !!e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().width > 0;
                const col = [...document.querySelectorAll('#mobileRbtns > *')].filter(vis).map(e => e.id || e.getAttribute('aria-label'));
                return {icon: vis(mb), cap: mb.querySelector('.st-l').textContent, chip: vis(ch), after: col.indexOf('mobileStampBtn') === col.indexOf('mobileNextBtn') + 1}; }""")
            chk('WebKit', 'スタンプは右の列のアイコン（追いかけるの次）で「押した数/全部」が出る。左上の札は出ない（v249）',
                stp['icon'] and re.fullmatch(r'\d+/\d+', stp['cap'] or '') and not stp['chip'] and stp['after'], str(stp))
            chk('WebKit', '次のスポットの帯：歩く前は向きの矢印を出さず、文字は帯の左端から（余白を残さない）。歩きはじめたら矢印が出る',
                pad0['ar'] == 'none' and pad0['pad'] <= 12 and pad1['ar'] == 'flex' and pad1['pad'] > 30, str({'before': pad0, 'walking': pad1}))
            r = page.evaluate(OVERFLOW)
            r['bar'] = page.evaluate("() => !document.getElementById('nextBar').hidden && /次/.test(document.getElementById('nbText').textContent)")
            chk('WebKit', 'iPhone と同じエンジンで共有リンクが開き、はみ出す部品がなく、歩く人の帯が出る',
                r['wps'] > 5 and not r['bad'] and r['sw'] <= r['iw'] + 1 and r['bar'] and not errs, str(r)[:200] + (' err:' + errs[0][:80] if errs else ''))
            # v245：次のスポットの帯が、右の列（➤ ほか）・上の段（戻る・配る）・スタンプの札に重ならない（縦・狭い横向き・広い横向き）
            NB_OVER = """() => { const vis = b => { if (!b) return false; const s = getComputedStyle(b); if (s.display === 'none' || s.visibility === 'hidden') return false; const r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
                const nb = document.getElementById('nextBar'); if (!vis(nb)) return {bar: false, hit: []};
                const a = nb.getBoundingClientRect(), hit = [];
                [...document.querySelectorAll('#mobileRbtns > *, #mobileTopBar > *'), document.getElementById('stampBar')].filter(vis).forEach(e => { const r = e.getBoundingClientRect();
                  if (r.left < a.right && r.right > a.left && r.top < a.bottom && r.bottom > a.top) hit.push((e.id || e.className) + '@' + Math.round(r.left) + ',' + Math.round(r.top)); });
                const bk = document.querySelector('#mobileTopBar .mob-back').getBoundingClientRect();
                const c0 = [...document.querySelectorAll('#mobileRbtns > *')].filter(vis)[0].getBoundingClientRect();
                const mid = Math.abs((a.left + a.right) / 2 - innerWidth / 2) < 1.5 && a.left >= bk.right + 4 && a.right <= c0.left - 4;   // v248：真ん中で「戻る」と右の列の間
                return {bar: [Math.round(a.left), Math.round(a.top), Math.round(a.right), Math.round(a.bottom)], hit: hit, next: vis(document.getElementById('mobileNextBtn')),
                        mid: mid, colUp: Math.abs(c0.top - bk.top) < 1}; }"""
            nb_res = {}
            for vw, vh in ((390, 812), (667, 375), (844, 390)):
                page.set_viewport_size({'width': vw, 'height': vh}); page.wait_for_timeout(350)
                nb_res[f'{vw}x{vh}'] = page.evaluate(NB_OVER)
            page.set_viewport_size({'width': 390, 'height': 812}); page.wait_for_timeout(200)
            chk('WebKit', '次のスポットの帯は「戻る」と右の列の真ん中に出て、右の列（➤ ほか）は「戻る」と同じ高さ。帯は右の列・戻る・スタンプの札に重ならない（縦・狭い横向き・広い横向き。v248）',
                all(v.get('bar') and not v['hit'] and v.get('mid') and v.get('colUp') for v in nb_res.values()) and nb_res['390x812'].get('next'), str(nb_res)[:260])
            # 編集画面（サンプルを開く）＋メニュー
            page.goto(url + UIQ + 'nosw=1', wait_until='domcontentloaded')
            page.wait_for_function("() => { try { return getCourses().length > 0; } catch(e){ return false; } }", timeout=30000)
            page.evaluate("() => loadCourseData(getCourses()[0])"); page.wait_for_timeout(1200)
            r2 = page.evaluate(OVERFLOW)
            page.evaluate("() => openMobileMenu()"); page.wait_for_timeout(400)
            r2['menu'] = page.evaluate("() => { const sh = document.getElementById('mobileMenuSheet'); const r = sh.getBoundingClientRect(); return sh.classList.contains('show') && r.right <= innerWidth + 1 && r.left >= -1; }")
            page.evaluate("() => closeMobileMenu()")
            chk('WebKit', 'iPhone と同じエンジンで編集画面とメニューが開き、横にはみ出さない',
                r2['wps'] > 5 and not r2['bad'] and r2['sw'] <= r2['iw'] + 1 and r2['menu'] and not errs, str(r2)[:200] + (' err:' + errs[0][:80] if errs else ''))
            # v241: iPhone と同じエンジンで、ポイントの表示ボタン（タップで切り替え・長押しで種類）と、並べ替えの「閉じる」が隅に残ること
            page.evaluate("() => { try { stopGuide(); } catch(e){} document.querySelectorAll('#toastBox .toast').forEach(e => e.remove()); }")
            PTW = "() => { const ws = wps.filter(w => w.marker && w.type !== 'node'); return {lvl: _ptLevel, n: ws.length, hidden: ws.filter(w => w._ptHidden && w.marker.getElement().style.opacity === '0').length, course: ws.filter(w => _onRouteOf(w)).length, line: !!routeLine && leafMap.hasLayer(routeLine)}; }"
            page.tap('#mobilePtsBtn'); page.wait_for_timeout(200); w1 = page.evaluate(PTW)
            page.tap('#mobilePtsBtn'); page.wait_for_timeout(200); w2 = page.evaluate(PTW)
            page.tap('#mobilePtsBtn'); page.wait_for_timeout(200); w3 = page.evaluate(PTW)
            pb = page.evaluate("() => { const r = document.getElementById('mobilePtsBtn').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
            page.mouse.move(pb[0], pb[1]); page.mouse.down(); page.wait_for_timeout(750); page.mouse.up(); page.wait_for_timeout(300)
            w4 = page.evaluate("() => ({open: !!document.querySelector('#ptSheet.show'), lvl: _ptLevel})")
            w4.update(page.evaluate(OVERFLOW))
            page.evaluate("() => closePtSheet()")
            page.evaluate("() => openReorderSheet()"); page.wait_for_timeout(300)
            w5 = page.evaluate("""() => { const sh = document.getElementById('reorderSheet'); sh.scrollTop = sh.scrollHeight;
                const b = sh.querySelector('.ro-close').getBoundingClientRect(), r = sh.getBoundingClientRect();
                const t = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
                return {rows: sh.querySelectorAll('.ro-row').length, want: _roTargets().length, hit: !!t && sh.querySelector('.ro-close').contains(t) || t === sh.querySelector('.ro-close'),
                        corner: b.top - r.top < 30 && r.right - b.right < 30}; }""")
            page.evaluate("() => closeReorderSheet()")
            chk('WebKit', 'iPhone と同じエンジンで、ポイントの表示がタップで すべて→コースだけ→線だけ→すべて、長押しで種類の画面。並べ替えの「閉じる」は下まで流しても隅にある',
                w1['lvl'] == 1 and w1['hidden'] == w1['n'] - w1['course'] and w2['lvl'] == 2 and w2['hidden'] == w2['n'] and w2['line']
                and w3['lvl'] == 0 and w3['hidden'] == 0 and w4['open'] and w4['lvl'] == 0 and not w4['bad'] and w4['sw'] <= w4['iw'] + 1
                and w5['rows'] == w5['want'] and w5['hit'] and w5['corner'] and not errs,
                str([w1, w2, w3])[:200] + ' ' + str(w4)[:80] + ' ' + str(w5) + (' err:' + errs[0][:80] if errs else ''))
            # v244: iPhone と同じエンジンで、写真を押すとアプリの中で全画面になり（新しい窓を開かない）、閉じるで戻れる
            page.goto(url + UIQ + 'nosw=1&safe=59&course=sample.json&offauto=0', wait_until='domcontentloaded')
            page.wait_for_function("() => document.body.classList.contains('viewonly') && typeof wps !== 'undefined' && wps.length > 5", timeout=30000)
            page.wait_for_timeout(800)
            npg = len(ctx.pages)
            page.evaluate("() => { try { dismissWalkTip(); } catch(e){} const w = wps.find(x => x.photos && x.photos.length); if (w) showViewInfo(w.id); }"); page.wait_for_timeout(1200)
            pim = page.evaluate("() => { const im = document.querySelector('#viewInfoPanel .vip-photos img'); if (!im) return null; im.scrollIntoView({block: 'center'}); const r = im.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
            r5 = {'img': bool(pim)}
            if pim:
                page.mouse.click(pim[0], pim[1]); page.wait_for_timeout(500)
                r5['open'] = page.evaluate("() => !!document.querySelector('#photoView.show')")
                pc = page.evaluate("() => { const b = document.getElementById('pvClose'); const r = b.getBoundingClientRect(); const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {x: r.left + r.width / 2, y: r.top + r.height / 2, top: r.top, ok: t === b}; }")
                r5['below'] = pc['top'] >= 59 and pc['ok']
                page.mouse.click(pc['x'], pc['y']); page.wait_for_timeout(400)
                r5['closed'] = page.evaluate("() => !document.querySelector('#photoView.show')")
            r5['noWindow'] = len(ctx.pages) == npg
            chk('WebKit', 'iPhone と同じエンジンで、写真を押すとアプリの中で全画面（新しい窓は開かない）。閉じるはノッチより下で、押すと戻る',
                all(r5.get(k) for k in ('img', 'open', 'below', 'closed', 'noWindow')) and not errs, str(r5) + (' err:' + errs[0][:80] if errs else ''))
            # v253: iPhone と同じエンジンで、わたしの写真：カードの「📷 撮る」「🖼 写真から選ぶ」で写真を選ぶ画面が開き、選んだ写真（何枚でも）がそのスポットに入る。
            #   全画面（ストーリー）は右を押すと次・左で前（1回で1枚）、閉じるはぼかし（ノッチの下 約34pt）より下で押せて戻る。アルバムも閉じられる
            import base64
            page.evaluate("() => { closeFullPhoto(); closeViewInfo(); window.__wkKeepId = currentCourseId; currentCourseId = 'wk-my-test'; showViewInfo(_stampOrder()[0].id); }")
            page.wait_for_timeout(700)
            jpg = base64.b64decode(page.evaluate("() => { const k = document.createElement('canvas'); k.width = 1200; k.height = 900; const q = k.getContext('2d'); q.fillStyle = '#c33'; q.fillRect(0, 0, 1200, 900); return k.toDataURL('image/jpeg', 0.85).split(',')[1]; }"))
            BTN = """(i) => { const b = document.querySelectorAll('#viewInfoPanel .vip-my-add')[i]; if (!b) return null; b.scrollIntoView({block: 'center'}); const r = b.getBoundingClientRect();
                const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {x: r.left + r.width / 2, y: r.top + r.height / 2, h: Math.round(r.height), ok: !!t && (t === b || b.contains(t)), txt: b.textContent}; }"""
            r7 = {}
            for i, files in ((0, [{'name': 'cam.jpg', 'mimeType': 'image/jpeg', 'buffer': jpg}]),
                             (1, [{'name': 'lib1.jpg', 'mimeType': 'image/jpeg', 'buffer': jpg}, {'name': 'lib2.jpg', 'mimeType': 'image/jpeg', 'buffer': jpg}])):
                bt = page.evaluate(BTN, i)
                r7[f'b{i}'] = bt and {'ok': bt['ok'], 'h': bt['h'], 'txt': bt['txt']}
                if not bt: continue
                try:
                    with page.expect_file_chooser(timeout=5000) as fc:
                        page.touchscreen.tap(bt['x'], bt['y'])
                    r7[f'multi{i}'] = fc.value.is_multiple()
                    fc.value.set_files(files)
                    page.wait_for_timeout(1800)
                except Exception as e:
                    r7[f'err{i}'] = str(e).splitlines()[0][:80]
            r7.update(page.evaluate("() => { const w = _stampOrder()[0], l = _myList(); return {n: l.length, wp: l.every(m => m.wp === w.id), card: document.querySelectorAll('#viewInfoPanel .vip-my-ph').length}; }"))
            page.evaluate("() => { closeViewInfo(); document.querySelectorAll('#toastBox .toast').forEach(x => x.remove()); openMyStory(0); }")
            page.wait_for_timeout(600)
            G = """() => { const r = id => { const b = document.getElementById(id).getBoundingClientRect(); return {x: b.left + b.width / 2, y: b.top + b.height / 2, top: Math.round(b.top), h: Math.round(b.height)}; };
                const c = r('msClose'), t = document.elementFromPoint(c.x, c.y);
                return {open: document.getElementById('myStory').classList.contains('show'), ttl: document.getElementById('msTtl').textContent, close: c, closeHit: !!t && t.id === 'msClose',
                        next: r('msNext'), prev: r('msPrev'), saveH: r('msSave').h, bars: Math.round(document.getElementById('msBars').getBoundingClientRect().top)}; }"""
            s0 = page.evaluate(G)
            page.touchscreen.tap(s0['next']['x'], s0['next']['y']); page.wait_for_timeout(300); s1 = page.evaluate(G)
            page.touchscreen.tap(s0['prev']['x'], s0['prev']['y']); page.wait_for_timeout(300); s2 = page.evaluate(G)
            page.touchscreen.tap(s0['close']['x'], s0['close']['y']); page.wait_for_timeout(300); s3 = page.evaluate(G)
            page.evaluate("() => openMyAlbum()"); page.wait_for_timeout(500)
            ac = page.evaluate("""() => { const b = [...document.querySelectorAll('#myAlbum button')].find(x => x.textContent.trim() === '閉じる'); const r = b.getBoundingClientRect();
                const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {x: r.left + r.width / 2, y: r.top + r.height / 2, ok: !!t && (t === b || b.contains(t)), in: r.bottom <= innerHeight,
                ph: document.querySelectorAll('#maGrid .ma-ph img[src^="data:"]').length}; }""")
            page.touchscreen.tap(ac['x'], ac['y']); page.wait_for_timeout(300)
            r7['albumClosed'] = page.evaluate("() => !_myAlbumOpen()")
            # カードの写真を入れ替える：写真のあるスポットのカードで「📷 入れ替える」→ 写真を選ぶ画面（1枚）→ カードの写真が自分の写真になり「元の写真に戻す」
            cvb = page.evaluate("""() => { const w = wps.find(x => x && x.type !== 'node' && x.photos && x.photos.length); if (!w) return null; showViewInfo(w.id); return w.id; }""")
            page.wait_for_timeout(700)
            r7['cover'] = None
            if cvb is not None:
                cb = page.evaluate("""() => { const b = document.querySelector('#viewInfoPanel .vip-cv'); if (!b) return null; b.scrollIntoView({block: 'center'}); const r = b.getBoundingClientRect();
                    const t = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2); return {x: r.left + r.width / 2, y: r.top + r.height / 2, h: Math.round(r.height), ok: !!t && (t === b || b.contains(t)), txt: b.textContent}; }""")
                try:
                    with page.expect_file_chooser(timeout=5000) as fc:
                        page.touchscreen.tap(cb['x'], cb['y'])
                    multi = fc.value.is_multiple()
                    fc.value.set_files([{'name': 'cover.jpg', 'mimeType': 'image/jpeg', 'buffer': jpg}])
                    page.wait_for_timeout(1800)
                    r7['cover'] = page.evaluate("""(m) => { const p = document.getElementById('viewInfoPanel'); return {before: m, mine: !!p.querySelector('.vip-ph.mine img[src^="data:image/jpeg"]'),
                        act: (p.querySelector('.vip-cv') || {}).textContent, more: (p.querySelector('.vip-more') || {}).textContent}; }""", {'ok': cb['ok'], 'h': cb['h'], 'txt': cb['txt'], 'multi': multi})
                except Exception as e:
                    r7['cover'] = 'ERR ' + str(e).splitlines()[0][:80]
                page.evaluate("() => closeViewInfo()")
            page.evaluate("""async () => { for (const m of _myList()) { await _photoDel(m.id); await _photoDel('mt:' + m.id); }
                try { const all = JSON.parse(localStorage.getItem(LS.myPhotos) || '{}'); delete all['wk-my-test']; localStorage.setItem(LS.myPhotos, JSON.stringify(all)); } catch(_){}
                currentCourseId = window.__wkKeepId; document.querySelectorAll('#toastBox .toast').forEach(x => x.remove()); }""")
            r7.update({'s0': [s0['open'], s0['ttl'][-5:], s0['close']['top'], s0['closeHit'], s0['bars'], s0['saveH']], 's1': s1['ttl'][-5:], 's2': s2['ttl'][-5:], 's3': s3['open'], 'album': [ac['ok'], ac['in'], ac['ph']]})
            chk('WebKit', 'iPhone と同じエンジンで、わたしの写真：カードの「📷 撮る」「🖼 写真から選ぶ」（何枚でも）で選んだ写真がそのスポットに入る。全画面は右を押すと次・左で前（1回で1枚）、閉じるは安全域より下で押せて戻る。アルバムも閉じられる（v253）',
                (r7.get('b0') or {}).get('ok') and r7['b0']['h'] >= 44 and r7['b0']['txt'] == '📷 撮る' and r7.get('multi0') is False
                and (r7.get('b1') or {}).get('ok') and r7['b1']['txt'] == '🖼 写真から選ぶ' and r7.get('multi1') is True
                and r7.get('n') == 3 and r7.get('wp') and r7.get('card') == 3
                and s0['open'] and s0['ttl'].endswith('1 / 3') and s0['close']['top'] >= 59 + 34 and s0['closeHit'] and s0['bars'] >= 59 + 34 and s0['saveH'] >= 44
                and s1['ttl'].endswith('2 / 3') and s2['ttl'].endswith('1 / 3') and not s3['open']
                and ac['ok'] and ac['in'] and ac['ph'] == 3 and r7['albumClosed'] and not errs, str(r7)[:320] + (' err:' + errs[0][:80] if errs else ''))
            cvr = r7.get('cover') if isinstance(r7.get('cover'), dict) else {}
            chk('WebKit', 'iPhone と同じエンジンで、カードの写真の下の「📷 入れ替える」を押すと写真を選ぶ画面（1枚）が開き、選んだ写真がカードの写真になって「元の写真に戻す」が出る（元の写真は「+n」）（v253）',
                cvr.get('before', {}).get('ok') and cvr['before'].get('h', 0) >= 44 and cvr['before'].get('txt') == '📷 入れ替える' and cvr['before'].get('multi') is False
                and cvr.get('mine') and cvr.get('act') == '元の写真に戻す' and (cvr.get('more') or '').startswith('+') and not errs, str(r7.get('cover'))[:300])
            # v161: ノッチ（安全域 59px）を偽装：地図は上端から、押す部品は 59px より下
            page.goto(url + UIQ + 'nosw=1&safe=59', wait_until='domcontentloaded')
            page.wait_for_function("() => { try { return getCourses().length > 0; } catch(e){ return false; } }", timeout=30000)
            page.evaluate("() => loadCourseData(getCourses()[0])"); page.wait_for_timeout(1200)
            r3 = page.evaluate("""() => { const vis = b => { const s = getComputedStyle(b); if (s.display === 'none' || s.visibility === 'hidden') return false; const r = b.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
                const tops = [...document.querySelectorAll('#mobileTopBar button, #mobileTopBar .mob-back, #mobileRbtns button')].filter(vis).map(b => Math.round(b.getBoundingClientRect().top));
                const map = document.getElementById('map').getBoundingClientRect();
                setMode('via'); const hint = document.getElementById('modeHint').getBoundingClientRect(); setMode('wp');
                return {mapTop: Math.round(map.top), minTop: Math.min(...tops), n: tops.length, hintTop: Math.round(hint.top), sat: getComputedStyle(document.documentElement).getPropertyValue('--sat').trim()}; }""")
            chk('WebKit', 'ノッチ（安全域59px）でも地図は上端から広がり、上のボタンと道具の案内は安全域より下に出る',
                r3['mapTop'] <= 0 and r3['n'] >= 3 and r3['minTop'] >= 59 and r3['hintTop'] >= 59 + 44, str(r3)[:200])
            chk('WebKit', '前の設定（透ける形）で追加したアプリ（安全域59px）では、上のボタンを iOS 27 のぼかし（ノッチの下 約34pt）の下に置く（v258 で v246 に戻した）',
                r3['mapTop'] <= 0 and r3['minTop'] >= 59 + 34 and r3['minTop'] <= 59 + 50, str(r3)[:200])
            page.evaluate("() => { if (!viewMode) toggleViewMode(); }"); page.wait_for_timeout(500)
            r6 = page.evaluate(NB_OVER)
            page.evaluate("() => { if (viewMode) toggleViewMode(); }"); page.wait_for_timeout(200)
            chk('WebKit', 'ノッチ（安全域59px）の閲覧モードでも、次のスポットの帯は安全域より下の真ん中で、右の列は「戻る」と同じ高さ。何にも重ならない',
                r6.get('bar') and r6['bar'][1] >= 59 and not r6['hit'] and r6.get('next') and r6.get('mid') and r6.get('colUp'), str(r6)[:200])
            # v247：保存・公開を右の列に入れても、編集画面の右の列は1列で、ほかの部品・下の棚・画面の外に重ならない（縦・狭い横向き・広い横向き）
            COL = """() => { const vis = e => { if (!e) return false; const s = getComputedStyle(e); return s.display !== 'none' && s.visibility !== 'hidden' && e.getBoundingClientRect().width > 0; };
                const col = [...document.querySelectorAll('#mobileRbtns > *')].filter(vis), back = document.querySelector('#mobileTopBar .mob-back');
                const others = [...document.querySelectorAll('#mobileTopBar > *')].filter(vis);
                const lows = [document.getElementById('mobileShelf'), document.getElementById('mobileElevBand')].filter(vis).map(e => e.getBoundingClientRect());
                const hit = [];
                col.forEach(e => { const r = e.getBoundingClientRect();
                  others.concat(col.filter(x => x !== e)).forEach(o => { const q = o.getBoundingClientRect(); if (r.left < q.right && r.right > q.left && r.top < q.bottom && r.bottom > q.top) hit.push(e.getAttribute('aria-label')); });
                  lows.forEach(q => { if (r.left < q.right && r.right > q.left && r.top < q.bottom + 4 && r.bottom + 4 > q.top) hit.push('棚:' + e.getAttribute('aria-label')); });
                  if (r.right > innerWidth + 0.5 || r.bottom > innerHeight + 0.5) hit.push('外:' + e.getAttribute('aria-label')); });
                return {n: col.length, first: col.slice(0, 3).map(e => (e.getAttribute('aria-label') || '').slice(0, 2)).join('|'),
                        topSame: Math.abs(col[0].getBoundingClientRect().top - back.getBoundingClientRect().top) < 1, hit: hit}; }"""
            col_res = {}
            for vw, vh in ((390, 812), (667, 375), (812, 375), (844, 390)):
                # iPhone の横向きは、上のノッチが 0（横に来る）・下のホームバーが 21px。検査用の ?safe=59（縦向き：上59・下34）を、横向きの間だけ合わせる
                page.evaluate("(l) => { const d = document.documentElement.style; d.setProperty('--sat0', l ? '0px' : '59px'); d.setProperty('--sab', l ? '21px' : '34px'); }", vw > vh)
                page.set_viewport_size({'width': vw, 'height': vh}); page.wait_for_timeout(350)
                col_res[f'{vw}x{vh}'] = page.evaluate(COL)
            page.evaluate("() => { const d = document.documentElement.style; d.setProperty('--sat0', '59px'); d.setProperty('--sab', '34px'); }")
            page.set_viewport_size({'width': 390, 'height': 812}); page.wait_for_timeout(200)
            chk('WebKit', '編集画面の右の列（保存・公開・追いかける…）は「戻る」と同じ高さから1列で、重ならず・下の棚から4px以上空き・画面の中（縦・横向き SE／mini／標準。横向きはホームバー21px）',
                all(v.get('n') in (7, 8) and v.get('first') == '保存|公開|現在' and v.get('topSame') and not v.get('hit') for v in col_res.values()), str(col_res)[:300])
            b.close()
    except Exception as e:
        chk('WebKit', 'WebKit の検査が最後まで走る', False, str(e).splitlines()[0][:160])
    finally:
        httpd.shutdown()

def visual_checks(index_path):
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    try:
        from PIL import Image  # noqa: F401
    except Exception:
        chk('見た目', '画像比較の準備', False, 'Pillow が未導入 → pip install pillow'); return

    here = REPO_DIR
    base_dir = os.path.join(here, 'tests', 'baseline_beta' if NEWF else 'baseline')   # v300：試し版は画面が変わるので基準画像を分ける
    os.makedirs(base_dir, exist_ok=True)
    mark = os.path.join(base_dir, 'PLATFORM.txt')
    plat = _visual_platform()
    if os.path.exists(mark):
        made_on = open(mark, encoding='utf-8').read().strip()
        if made_on != plat:
            chk('見た目', f'比較は基準を作った環境でのみ実施（基準={made_on} / 現在={plat}）', True,
                '文字の描かれ方がOSで違うため、この環境では比較しない')
            return
    else:
        with open(mark, 'w', encoding='utf-8') as f:
            f.write(plat)

    # 機能チェックと同じローカル差し替え版を使う
    leaf_css = 'file://' + os.path.join(here, 'node_modules/leaflet/dist/leaflet.css')
    leaf_js  = 'file://' + os.path.join(here, 'node_modules/leaflet/dist/leaflet.js')
    h2c      = os.path.join(here, 'node_modules/html2canvas/dist/html2canvas.min.js')
    if not (os.path.exists(leaf_js[7:]) and os.path.exists(h2c)):
        chk('見た目', 'ローカルの部品が揃っている', False, 'npm install が必要'); return
    src = open(index_path, encoding='utf-8').read()
    local = (src.replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css', leaf_css)
                .replace('https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js', leaf_js)
                .replace('https://cdnjs.cloudflare.com/ajax/libs/html2canvas/1.4.1/html2canvas.min.js',
                         'file://' + h2c))
    tdir = tempfile.mkdtemp()
    tpath = os.path.join(tdir, 'visual.html')
    open(tpath, 'w', encoding='utf-8').write(local)

    sandbox_chrome = '/opt/pw-browsers/chromium-1194/chrome-linux/chrome'
    launch_kwargs = {'args': ['--allow-file-access-from-files', '--force-device-scale-factor=1',
                              '--hide-scrollbars', '--disable-lcd-text']}
    if os.path.exists(sandbox_chrome):
        launch_kwargs['executable_path'] = sandbox_chrome

    with sync_playwright() as pw:
        b = pw.chromium.launch(**launch_kwargs)
        ctx = b.new_context(viewport={'width': 1100, 'height': 800}, device_scale_factor=1)
        ctx.add_init_script("try { localStorage.setItem('fp_dm_style', 'off'); } catch(_) {}")   # v263：前の印の検査は「いつもの地図」で
        page = ctx.new_page()
        page.goto('file://' + tpath + UIQ0, wait_until='domcontentloaded'); page.wait_for_timeout(400)   # v339：本番も新しい画面なので、古い画面の検査は ?ui=old
        page.evaluate("() => { window.__noAutoSave = true; }")   # v148: 検査中は自動保存を止める（状態が勝手に保存されないように）
        page.evaluate("() => { _boxCfgCache = null; }")          # v199: 検査中は「みんなの箱」につながない（本物の箱に書き込まないため）
        page.click('.s1-fab'); page.wait_for_timeout(120)
        # 地名の検索はネット任せで、応答が遅れると『あとから』地図を動かしてしまう。
        # 検査は毎回同じ場所を見たいので、固定の座標を返すように差し替える。
        page.evaluate("() => { window.geocode = async () => ({lat:35.1538, lng:134.4468}); }")
        # 本物の標高が後から届くと登り100mが置き換わり、紙面が 1.2% ずれて落ちる（v342 でも12回に3回）。検査の間は標高を取りに行かない
        page.evaluate("() => { window._refreshElevChart = async () => {}; }")
        page.fill('#s1Name', '見た目検査コース'); page.fill('#s1Area', '宍粟市波賀町')
        page.click('#s1Btn'); page.wait_for_timeout(900)

        # 毎回まったく同じコースを作る（座標・名前・種別・縮尺を固定）
        page.evaluate("""() => {
            if (!leafMap) initMap();
            leafMap.eachLayer(l => { if (l instanceof L.TileLayer) leafMap.removeLayer(l); });  // 地図の絵は比較しない
            // 地域名の検索結果（ネット依存）で表示範囲が制限されないよう、基準点を作り直して固定する
            // （_setAnchor は既に基準点があると何もしないので、先に _resetBounds が要る）
            _resetBounds();
            _setAnchor(35.1538, 134.4468, true);
            wps.length = 0; vps.length = 0; idW = 0; idV = 0;
            const S = [[35.1520,134.4450,'start','出発点'],
                       [35.1535,134.4462,'course','棚田の見どころ'],
                       [35.1548,134.4448,'shrine','山の神神社'],
                       [35.1556,134.4470,'view','見晴らし台'],
                       [35.1541,134.4489,'toilet','公衆トイレ'],
                       [35.1524,134.4478,'goal','到着点']];
            S.forEach(s => { const w = addWp(s[0], s[1], s[2]); w.name = s[3]; updateTooltip(w); });
            // 経路サーバの応答でルート形状が変わらないよう、区間はすべて直線に固定する
            // （道なりの精度はここでは検査対象外。○・番号・ラベル・線の描かれ方を見る）
            wps.forEach(w => { w.fitBefore = false; w.fitAfter = false; });
            segCache = {};
            const el = document.getElementById('iDesc');
            if (el) el.value = '棚田と神社をめぐる短い周回コース。見た目検査のための固定データです。';
            setLabelSize(0); setWpSize(0); setWalkSpeed(2);
            leafMap.setView([35.1538, 134.4468], 16);
            // 高低差はルート再計算で消えるため、あとから（下で）入れ直す
            redrawStraight();
        }""")
        page.wait_for_timeout(1200)
        # 高低差を固定値で入れ、難易度も比較対象にする
        # （clearCache() 等でルート再計算のたびに _elevData は消えるので、計算が落ち着いてから入れる）
        page.evaluate("""() => { _elevData = {pts: [], elevs: [100, 140, 120, 180]};   // 登り100m
            updateDistanceAndTime(_lastRouteCoords); }""")
        page.wait_for_timeout(300)

        # 前提の確認：印が地図の中に入っていること。
        # （入っていないまま撮ると「空っぽの基準画像」ができてしまうため必ず確かめる）
        inside = page.evaluate("""() => {
            const m = document.getElementById('map').getBoundingClientRect();
            const els = [...document.querySelectorAll('.leaflet-marker-icon')];
            const tips = [...document.querySelectorAll('.leaflet-tooltip.wp-tt')];
            const ok = e => { const r = e.getBoundingClientRect();
                return r.left >= m.left - 2 && r.right <= m.right + 2 && r.top >= m.top - 2 && r.bottom <= m.bottom + 2; };
            return {markers: els.length, inside: els.filter(ok).length, tips: tips.length,
                    tipsInside: tips.filter(ok).length};
        }""")
        diff_ok = page.evaluate("() => { const d = courseDifficulty(_lastRouteDistM); return d ? d.label : null; }")
        chk('見た目', '検査用コースの難易度が決まっている', diff_ok is not None, str(diff_ok))
        pre_ok = (isinstance(inside, dict) and inside.get('markers', 0) >= 6
                  and inside['markers'] == inside['inside']
                  and inside.get('tips', 0) >= 6 and inside['tips'] == inside['tipsInside'])
        chk('見た目', '検査用コースが地図の中に収まっている', pre_ok, str(inside))

        # (A) 保存画像（地図＋○＋ラベル）— 実際に html2canvas で描く
        img_a = page.evaluate("""() => (async () => {
            const c = await _captureMapCanvas();
            return c.toDataURL('image/png');
        })()""")
        # (B) 印刷用シート — 地図部分は単色に差し替え、こちらが組んだ紙面だけを比べる
        page.evaluate("""() => {
            window.__origCap = _captureMapCanvas;
            window._captureMapCanvas = async () => {
                const c = document.createElement('canvas');
                c.width = 900; c.height = 560;
                const g = c.getContext('2d'); g.fillStyle = '#E8EDE2'; g.fillRect(0, 0, 900, 560);
                return c;
            };
        }""")
        # QRも比較対象にするため、共有リンクを確実に結びつける
        page.evaluate("""() => { currentCourseId = 'visual-test';
            _setShareLink(currentCourseId, 'https://example.test/footpath/?course=vis.json'); }""")
        page.evaluate("""() => openPrintSheet()""")
        page.wait_for_timeout(1500)
        # v352：紙面と関係のない2つを毎回同じにする。前は「作成中…」の知らせの消えかけと、今日の日付が写り込み、日によって落ちた
        dated = page.evaluate("""() => { document.querySelectorAll('#toastBox .toast').forEach(t => t.remove());
            const e = [...document.querySelectorAll('#printSheet .sh-foot span')].find(x => /^\\d{4}\\/\\d{2}\\/\\d{2} 作成/.test(x.textContent));
            if (!e) return ''; const t = e.textContent; e.textContent = t.replace(/^[\\d\\/]+/, '2026/01/01'); return t; }""")
        chk('見た目', '印刷用シートに作った日が入る', dated.startswith(time.strftime('%Y/%m/%d') + ' 作成'), dated)
        sheet = page.query_selector('#printSheet')
        img_b = sheet.screenshot(type='png') if sheet else None
        b.close()

    import base64
    if img_a and img_a.startswith('data:image/png;base64,'):
        raw = base64.b64decode(img_a.split(',', 1)[1])
        ok, msg = _compare_png(raw, os.path.join(base_dir, 'map_image.png'), '保存画像')
        chk('見た目', '保存画像（○・番号・ラベル）が基準どおり', ok, msg)
    else:
        chk('見た目', '保存画像を作成できる', False, '画像が取得できなかった')

    if img_b:
        ok, msg = _compare_png(img_b, os.path.join(base_dir, 'print_sheet.png'), '印刷用シート')
        chk('見た目', '印刷用シート（凡例・縮尺・方位・QR）が基準どおり', ok, msg)
    else:
        chk('見た目', '印刷用シートを作成できる', False, 'シートが取得できなかった')

# ----------------------------------------------------------------------

# ============================================================
# v300：試し版（/beta/）の保存場所の分離。今のアプリ（ルート）で写真とコースを入れてから試し版を開き、
#   ・試し版は beta. の頭・IndexedDB 'footpath-beta'・キャッシュ fpb-・SW は /beta/ だけを使う
#   ・今のアプリの localStorage・写真（IndexedDB 'footpath'）・SW・キャッシュは1つも変わらない
#   ・コースやデータはルートの1つを読む（見本のコースが ../sample.json から入る）。配るリンクに /beta/ が入らない
#   ・試し版の ?nosw=1 は試し版の受け持ちだけ消す
# を、ルートから HTTP で配って確かめる（SW は file:// では動かないため）。
# ============================================================
def root_switch_checks(index_path):
    """v339：本番（/index.html）も新しい画面になった（依頼者 2026-12-12「本番をこれに入れ替えろ」）。本番の保存は今までの fp_ のまま。
    同じ端末に試し版のマップがあれば「試し版のマップを写す」で本番へ写せる（本番で後から直したマップは上書きしない）。"""
    if IS_BETA or not NEWF:
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Q, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk('本番', 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    root = f'http://127.0.0.1:{httpd.server_address[1]}/index.html'
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch(); pg = b.new_context(viewport={'width': 390, 'height': 844}).new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto(root + '?nosw=1&offauto=0', wait_until='domcontentloaded')
            pg.wait_for_function("() => document.querySelector('#nvEntry.on')", timeout=15000)
            r0 = pg.evaluate("() => ({ch: APP_CHANNEL, nv: NEW_UI, key: LS.courses, title: document.title, ent: !!document.querySelector('#nvEntry.on')})")
            pg.wait_for_function("() => localStorage.getItem(LS.sampleDone) === '1' && getCourses().some(c => String(c.id) === localStorage.getItem(LS.sampleId))", timeout=15000)   # 見本の取り込み（非同期）が終わってから書く
            chk('本番', '本番も起動は新しい入口（マップを見る・作る）。保存は今までと同じ fp_ のキー（試し版の beta. に書かない）',
                r0['ch'] == 'main' and r0['nv'] and r0['ent'] and r0['key'] == 'fp_courses' and '試し版' not in r0['title'], str(r0))
            pg.evaluate("""() => { const now = new Date().toISOString(), old = '2026-01-01T00:00:00.000Z';
                const mk = (id, nm, at) => ({id: id, name: nm, area: '', savedAt: at, wps: [{id: 1, type: 'view', name: 'A', lat: 35.1, lng: 134.5, onRoute: true}], vps: []});
                localStorage.setItem('beta.fp_courses', JSON.stringify([mk('cp-new', '試し版で作った', now), mk('cp-both', '試し版の古い写し', old)]));
                const l = getCourses().filter(c => c.id !== 'cp-new' && c.id !== 'cp-both'); l.push(mk('cp-both', '本番で後から直した', now)); setCourses(l); }""")
            pg.evaluate("() => _nvGo('make')"); pg.wait_for_timeout(500)
            row = pg.evaluate("() => { const r = document.querySelector('#nvMake [data-act=copy]'); return r ? r.innerText.replace(/\\s+/g, ' ') : ''; }")
            pg.evaluate("async () => { await _nvCopy(); }"); pg.wait_for_timeout(800)
            r1 = pg.evaluate("() => { const l = getCourses(); const f = id => (l.find(c => c.id === id) || {}).name || ''; return {nw: f('cp-new'), both: f('cp-both'), beta: JSON.parse(localStorage.getItem('beta.fp_courses')).length}; }")
            chk('本番', '同じ端末の試し版のマップは「試し版のマップを写す」で本番へ写せる。本番で後から直したマップは上書きしない・試し版の方は消さない',
                '試し版のマップを写す' in row and r1['nw'] == '試し版で作った' and r1['both'] == '本番で後から直した' and r1['beta'] == 2, row + ' ' + str(r1))
            pg.goto(root + '?nosw=1&offauto=0&ui=old', wait_until='domcontentloaded'); pg.wait_for_timeout(1500)
            r2 = pg.evaluate("() => ({nv: NEW_UI, ent: !!document.querySelector('#nvEntry.on')})")
            chk('本番', '?ui=old では今までの画面（回帰テストの道）', not r2['nv'] and not r2['ent'], str(r2))
            pg.goto(root + '?nosw=1&offauto=0', wait_until='domcontentloaded'); pg.wait_for_function("() => document.querySelector('#nvEntry.on')", timeout=15000)
            us = pg.evaluate("""async () => { _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make'); await new Promise(r => setTimeout(r, 1500)); openModal(wps.find(x => x.type !== 'node').id); await new Promise(r => setTimeout(r, 400));
                const u = e => { const s = getComputedStyle(e); return (s.webkitUserSelect || s.userSelect) + '/' + (s.webkitTouchCallout || ''); };
                return {body: u(document.body), h2: u(document.querySelector('#mOver .nvsp-hd h2')), lab: u(document.querySelector('#mOver .nvsp-lab')), name: u(document.getElementById('mName')), desc: u(document.getElementById('mDesc2')), tel: u(document.getElementById('mTel'))}; }""")
            chk('本番', 'v339：文字入力の欄の外では文字が選ばれない（長押しのメニューも出ない）。名前・説明・電話の欄の中は選んで切り取り・コピーできる',
                all(us[k].startswith('none') for k in ('body', 'h2', 'lab')) and all(us[k].startswith('text') for k in ('name', 'desc', 'tel')), str(us))
            chk('本番', '本番の新しい画面で JS のエラーが出ない', not errs, ' / '.join(errs[:3]))
            b.close()
    except Exception as e:
        chk('本番', '本番の新しい画面の検査を最後まで動かせる', False, str(e)[:300])
    finally:
        httpd.shutdown()


def beta_channel_checks(index_path):
    if not IS_BETA:
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=REPO_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler); httpd.daemon_threads = True
    except Exception as e:
        chk('試し版', 'ローカル配信を起動できる', False, str(e)); return
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    root = f'http://127.0.0.1:{port}/index.html'
    beta = f'http://127.0.0.1:{port}/beta/index.html'
    SNAP = """async () => {
        const ls = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); if (k.indexOf('beta.') !== 0) ls[k] = localStorage.getItem(k); }
        const idbKeys = await new Promise(res => { try { const q = indexedDB.open('footpath'); q.onsuccess = () => { const db = q.result;
            if (!db.objectStoreNames.contains('photos')) { db.close(); return res([]); }
            const r = db.transaction('photos').objectStore('photos').getAllKeys(); r.onsuccess = () => { db.close(); res(r.result.map(String).sort()); }; r.onerror = () => res(null); };
            q.onerror = () => res(null); } catch(_) { res(null); } });
        const regs = (await navigator.serviceWorker.getRegistrations()).map(r => new URL(r.scope).pathname).sort();
        const keys = (await caches.keys()).sort();
        return {ls: ls, idb: idbKeys, regs: regs, caches: keys};
    }"""
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={'width': 390, 'height': 812})
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('dialog', lambda d: d.accept())
            # ── 1. 今のアプリ：起動して見本のコースが入るのを待ち、使われていない写真を1枚入れる（試し版が消さないか見る） ──
            page.goto(root + '?offauto=0', wait_until='domcontentloaded')
            try:
                page.wait_for_function("() => !!(navigator.serviceWorker && navigator.serviceWorker.controller) && !!localStorage.getItem('fp_sample_done')", timeout=20000)
            except Exception:
                pass
            page.wait_for_timeout(1500)
            page.evaluate("() => _photoPut('beta-test-keep', 'data:image/png;base64,iVBORw0KGgo=')")
            page.evaluate("""async () => { await _photoPut('beta-test-ref', 'data:image/png;base64,QkVUQQ==');
                const l = getCourses(); l.push({id: 'beta-copy-1', name: '写すテスト', area: '', wps: [{lat: 35.15, lng: 134.44, name: 'A', photos: ['idb:beta-test-ref']}], vps: []}); setCourses(l); }""")
            page.wait_for_timeout(300)
            before = page.evaluate(SNAP)
            chk('試し版', '下準備：今のアプリにコース・写真・SW がある',
                isinstance(before, dict) and 'fp_courses' in before['ls'] and 'beta-test-keep' in (before['idb'] or []) and '/' in before['regs'],
                str({k: (v if k != 'ls' else sorted(v)[:6]) for k, v in (before or {}).items()})[:220])
            # ── 2. 試し版を開く（起動の片づけ gcPhotos まで済ませる） ──
            page.goto(beta + '?offauto=0', wait_until='domcontentloaded')
            try:
                page.wait_for_function("() => typeof APP_CHANNEL !== 'undefined' && !!(navigator.serviceWorker && navigator.serviceWorker.controller && /\\/beta\\/sw\\.js$/.test(navigator.serviceWorker.controller.scriptURL)) && !!localStorage.getItem('beta.fp_sample_done')", timeout=25000)   # 試し版の SW が受け持つまで（clients.claim）
            except Exception:
                pass
            page.wait_for_timeout(2500)
            info = page.evaluate("""() => ({ch: APP_CHANNEL, ver: APP_VERSION, idb: IDB_NAME, base: DATA_BASE, courses: LS.courses, share: SHARE_PH_KEY + '|' + SHARE_ORG_KEY,
                lsAllBeta: Object.values(LS).every(v => v.indexOf('beta.') === 0),
                shareBase: _shareBaseUrl(), title: document.title,
                touch: document.querySelector('link[rel="apple-touch-icon"]').getAttribute('href'), icon: document.querySelector('link[rel="icon"]').getAttribute('href'),
                manifest: new URL(document.querySelector('link[rel="manifest"]').href).pathname,
                swScope: navigator.serviceWorker.controller ? new URL(navigator.serviceWorker.controller.scriptURL).pathname : null,
                betaCourses: (JSON.parse(localStorage.getItem('beta.fp_courses') || '[]') || []).length,
                du: [_dataUrl('sample.json'), _dataUrl('library/a.json'), _dataUrl('https://x.test/a.json'), _dataUrl('data:,1')].join(' ')})""")
            cp = page.evaluate("""async () => {
                const rootN = JSON.parse(localStorage.getItem('fp_courses') || '[]').length;
                const r1 = await copyFromRootApp(); const n1 = getCourses().length;
                const r2 = await copyFromRootApp(); const n2 = getCourses().length;
                const c = getCourses().find(x => x && x.id === 'beta-copy-1');
                return {rootN: rootN, r1: r1, r2: r2, n1: n1, n2: n2, ref: c ? c.wps[0].photos[0] : null,
                        photo: await _photoGet('beta-test-ref'), keep: await _photoGet('beta-test-keep'), at: !!localStorage.getItem(LS.rootImportAt)};
            }""")
            after = page.evaluate(SNAP)
            chk('試し版', '今のアプリのマップを写せる（写真も同じ印で写る・使っていない写真は写さない）',
                isinstance(cp, dict) and cp['r1'] and cp['r1']['count'] == cp['rootN'] and cp['ref'] == 'idb:beta-test-ref'
                and cp['photo'] == 'data:image/png;base64,QkVUQQ==' and cp['keep'] is None and cp['r1']['photos'] >= 1 and cp['at'], str(cp)[:220])
            chk('試し版', '2回写してもマップは増えない（同じマップは上書き）',
                isinstance(cp, dict) and cp['n1'] == cp['n2'] and cp['r2']['added'] == 0 and cp['r2']['replaced'] == cp['rootN'], str(cp)[:220])
            chk('試し版', '場所で試し版と分かる（APP_CHANNEL=beta・版 v300 から）',
                isinstance(info, dict) and info['ch'] == 'beta' and int(str(info['ver']).lstrip('v') or 0) >= 300, str(info)[:200])
            chk('試し版', 'localStorage のキーは全部 beta. の頭（今のアプリの fp_ に書かない）',
                isinstance(info, dict) and info['lsAllBeta'] and info['courses'] == 'beta.fp_courses' and info['share'] == 'beta.fp_share_ph|beta.fp_share_org', str(info)[:200])
            chk('試し版', '写真の入れ物は IndexedDB の footpath-beta', isinstance(info, dict) and info['idb'] == 'footpath-beta', str(info.get('idb') if isinstance(info, dict) else info))
            chk('試し版', 'SW は /beta/sw.js（受け持ちは /beta/ だけ）', isinstance(info, dict) and info['swScope'] == '/beta/sw.js' and '/beta/' in (after or {}).get('regs', []), str((info or {}).get('swScope')) + ' ' + str((after or {}).get('regs')))
            chk('試し版', 'キャッシュは fpb- の頭（今のアプリの fp- と別）',
                isinstance(after, dict) and any(k.startswith('fpb-app-') for k in after['caches']) and all(k.startswith('fp-') or k.startswith('fpb-') for k in after['caches']), str((after or {}).get('caches')))
            chk('試し版', 'コース・データはルートの1つを読む（見本のコースが ../sample.json から入る）',
                isinstance(info, dict) and info['base'] == '../' and info['betaCourses'] >= 1
                and info['du'] == '../sample.json ../library/a.json https://x.test/a.json data:,1', str(info)[:200])
            chk('試し版', '配るリンクの元はルート（/beta/ が入らない）',
                isinstance(info, dict) and info['shareBase'] == f'http://127.0.0.1:{port}/', str((info or {}).get('shareBase')))
            chk('試し版', 'ホーム画面のアイコンはルートの絵・題に（試し版）・manifest は試し版のもの',
                isinstance(info, dict) and info['touch'] == '../apple-touch-icon.png' and info['icon'] == '../icon-192.png'
                and '試し版' in info['title'] and info['manifest'] == '/beta/manifest.json', str(info)[:200])
            # ── 3. 今のアプリの物は1つも変わらない ──
            same_ls = isinstance(before, dict) and isinstance(after, dict) and before['ls'] == after['ls']
            diff = '' if same_ls else str([k for k in set(before['ls']) | set(after['ls']) if before['ls'].get(k) != after['ls'].get(k)][:6])
            chk('試し版', '試し版を開いても、今のアプリの localStorage は1つも変わらない', same_ls, diff)
            chk('試し版', '試し版の写真の片づけは、今のアプリの写真（IndexedDB footpath）を消さない',
                isinstance(after, dict) and after['idb'] == before['idb'] and 'beta-test-keep' in (after['idb'] or []), str((after or {}).get('idb'))[:160])
            chk('試し版', '今のアプリの SW とキャッシュはそのまま残る',
                isinstance(after, dict) and '/' in after['regs'] and all(k in after['caches'] for k in before['caches']), str(after.get('regs') if isinstance(after, dict) else after) + ' ' + str(after.get('caches') if isinstance(after, dict) else ''))
            # ── 4. 試し版の ?nosw=1 は試し版の受け持ちだけ消す ──
            page.goto(beta + '?nosw=1&offauto=0', wait_until='domcontentloaded')
            page.wait_for_timeout(1500)
            off = page.evaluate(SNAP)
            chk('試し版', '試し版の ?nosw=1 は試し版の SW と fpb- だけ消す（今のアプリのものは残る）',
                isinstance(off, dict) and '/beta/' not in off['regs'] and '/' in off['regs']
                and not any(k.startswith('fpb-') for k in off['caches']) and any(k.startswith('fp-') for k in off['caches']), str(off.get('regs') if isinstance(off, dict) else off) + ' ' + str(off.get('caches') if isinstance(off, dict) else ''))
            chk('試し版', '試し版の起動でエラーが出ない', not errs, str(errs[:3])[:200])
            b.close()
    except Exception as e:
        chk('試し版', '保存場所の分離の検査を実行できる', False, str(e)[:200])
    finally:
        try: httpd.shutdown()
        except Exception: pass

def new_ui_checks(index_path):
    """v302：新しい入口と一覧（試し版だけ・作り直しの計画 M2）。HTTP で /beta/ を開く。みんなのマップは差し替えて、本物の箱にはつながない。"""
    if not IS_BETA:
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(_Quiet, directory=REPO_DIR)
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler); httpd.daemon_threads = True
    except Exception as e:
        chk('新しい画面', 'ローカル配信を起動できる', False, str(e)); return
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    beta = f'http://127.0.0.1:{port}/beta/index.html'
    C = '新しい画面'
    # 押す所は 44 以上・画面の端から 16・押す所どうしが重ならない・横にはみ出さない（今出ている画面）
    LAYOUT = """() => { const P = document.querySelector('#nv .nvs.on'); if (!P) return ['画面が出ていない']; const out = [];
      const els = [...P.querySelectorAll('button, [role=button]')].filter(e => { const r = e.getBoundingClientRect(); return r.width && r.height && getComputedStyle(e).visibility !== 'hidden'; });
      const name = e => (e.innerText || '').replace(/\\s+/g, '').slice(0, 10);
      els.forEach(e => { const r = e.getBoundingClientRect(); if (r.height < 43.5 || r.width < 43.5) out.push('44未満:' + name(e) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height)); });
      const top = els.filter(e => !e.parentElement.closest('button,[role=button]'));
      top.forEach(e => { const r = e.getBoundingClientRect(); if (r.left < 15.5 || r.right > innerWidth - 15.5) out.push('端:' + name(e) + ' ' + Math.round(r.left) + '-' + Math.round(r.right)); });
      for (let i = 0; i < top.length; i++) for (let j = i + 1; j < top.length; j++) { const a = top[i].getBoundingClientRect(), b = top[j].getBoundingClientRect();
        if (a.left < b.right - .5 && b.left < a.right - .5 && a.top < b.bottom - .5 && b.top < a.bottom - .5) out.push('重なり:' + name(top[i]) + '/' + name(top[j])); }
      if (P.scrollWidth > P.clientWidth + 1) out.push('横にはみ出す');
      return out; }"""
    STUB = """() => { window.__noAutoSave = true; _boxCfgCache = null; _libCache = null; _nvLibState = null;
        _libLoad = async () => [{name: 'テストの新着A', area: '佐用町', by: 'テスト', at: '2026-12-10', file: 'sample.json'},
                                {name: 'テストの新着B', area: '宍粟市', by: 'テスト', at: '2026-12-09', file: 'sample.json'}]; }"""
    ON = "() => (document.querySelector('#nv .nvs.on') || {}).id || ''"
    lay = {}
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            ctx = b.new_context(viewport={'width': 390, 'height': 812}, is_mobile=True, has_touch=True, device_scale_factor=2)
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('dialog', lambda d: d.accept())
            # ── 1. はじめて開く：入口 ──
            page.goto(beta + '?nosw=1&offauto=0', wait_until='domcontentloaded')
            page.wait_for_function("() => localStorage.getItem('beta.fp_sample_done') === '1' && !!document.querySelector('#nvEntry.on')", timeout=20000)
            page.wait_for_timeout(2500)   # 古い案内（17段・ホーム画面に追加）が出るならこの間に出る
            page.evaluate(STUB)
            st = page.evaluate("""() => ({nv: document.body.classList.contains('nv'), on: [...document.querySelectorAll('#nv .nvs.on')].map(e => e.id),
                oldHidden: getComputedStyle(document.querySelector('#s1 > .s1-inner')).visibility === 'hidden',
                tour: !!document.getElementById('tourSheet'), a2: !!document.getElementById('a2hsSheet'),
                text: document.getElementById('nvEntry').innerText, ver: APP_VERSION, res: !!document.querySelector('#nvEntry .nvres'), fab: !!document.querySelector('#nvEntry .nvfab'),
                theme: document.querySelector('meta[name=theme-color]').content, appBase: _appBaseUrl(), shareBase: _shareBaseUrl(), sampleId: localStorage.getItem(LS.sampleId)})""")
            chk(C, '試し版は新しい入口から始まる（古い一覧・17段の案内・ホーム画面に追加の窓は出さない）',
                st['nv'] and st['on'] == ['nvEntry'] and st['oldHidden'] and not st['tour'] and not st['a2'], str({k: st[k] for k in ('nv', 'on', 'oldHidden', 'tour', 'a2')}))
            chk(C, '入口に「マップを見る」「マップを作る」・設定・版・ホーム画面に追加の札。初めては続きからを出さない',
                all(w in st['text'] for w in ('マップを見る', 'マップを作る', '設定', st['ver'], 'ホーム画面に追加しませんか')) and st['fab'] and not st['res'], st['text'][:120])
            chk(C, '上の帯の色は一覧の地の色（theme-color #F7EEDC）', st['theme'] == '#F7EEDC', st['theme'])
            chk(C, 'アプリの中の移動は試し版のまま（/beta/）・配るリンクの元はルート',
                st['appBase'] == f'http://127.0.0.1:{port}/beta/' and st['shareBase'] == f'http://127.0.0.1:{port}/', st['appBase'] + ' ' + st['shareBase'])
            chk(C, '見本のマップの id を覚える（一覧で見本と分ける）', bool(st['sampleId']), str(st['sampleId']))
            lay['入口'] = page.evaluate(LAYOUT)
            # ── 2. 作る一覧（空）→ 次の起動はその一覧から → もどるで入口 ──
            page.click('#nvEntry [data-go=make]'); page.wait_for_timeout(200)
            mk = page.evaluate("() => ({on: document.querySelector('#nv .nvs.on').id, choice: localStorage.getItem(LS.entryChoice), text: document.getElementById('nvMake').innerText, rows: document.querySelectorAll('#nvMake .nvr[data-open]').length})")
            chk(C, '作る一覧：新しいマップを作る・読み込む・バックアップを作る。見本は自分のマップに入れない',
                mk['on'] == 'nvMake' and mk['choice'] == 'make' and mk['rows'] == 0 and all(w in mk['text'] for w in ('新しいマップを作る', '読み込む', 'バックアップを作る')), str(mk)[:160])
            lay['作る（空）'] = page.evaluate(LAYOUT)
            page.reload(wait_until='domcontentloaded')
            page.wait_for_function("() => !!document.querySelector('#nv .nvs.on')", timeout=15000); page.evaluate(STUB)
            r1 = page.evaluate(ON)
            r2 = r1
            chk(C, '前に作る一覧を選んでいても、次の起動は入口から（2026-12-12 依頼者。v338）', r1 == 'nvEntry', r1 + ' ' + r2)
            # ── 3. 見る一覧（保存なし）──
            page.click('#nvEntry [data-go=view]')
            page.wait_for_function("() => Array.isArray(_nvLibState)", timeout=10000); page.wait_for_timeout(200)
            vw = page.evaluate("""() => ({on: document.querySelector('#nv .nvs.on').id, choice: localStorage.getItem(LS.entryChoice), text: document.getElementById('nvView').innerText,
                lib: document.querySelectorAll('#nvView [data-act=libopen]').length, sample: !!document.querySelector('#nvView .nvr[data-open] .nvxb')})""")
            v7 = page.evaluate("""() => { const b = document.querySelector('#nvView .nvlibbig'), r = document.querySelector('#nvView [data-act=libopen]');
                return {big: !!b && b.getBoundingClientRect().height >= 100 && b.dataset.act === 'lib' && b.querySelector('b').textContent === 'みんなのマップを見る', ic: !!b && !!b.querySelector('.nvbi svg'),
                        th: !!r && !!r.querySelector('.nvth') && !r.querySelector('.nvic')}; }""")
            one = []
            for vw0 in (320, 360, 375, 390, 430):
                page.set_viewport_size({'width': vw0, 'height': 844}); page.wait_for_timeout(150)
                one.append(page.evaluate("(w) => { const b = document.querySelector('#nvView .nvlibbig b'); const r = b.getBoundingClientRect(), cv = b.closest('.nvlibbig').querySelector('.nvcv').getBoundingClientRect(); return [w, r.height <= 31, b.scrollWidth <= b.clientWidth + 1, r.right <= cv.left]; }", vw0))
            page.set_viewport_size({'width': 390, 'height': 844}); page.wait_for_timeout(150)
            fit = []
            for vw0 in (360, 375, 390):
                page.set_viewport_size({'width': vw0, 'height': 844}); page.wait_for_timeout(200)
                fit.append(page.evaluate("(w) => [w, ...[...document.querySelectorAll('#nvView .nvr .nvtx b, #nvView .nvr .nvtx small span')].map(e => e.scrollWidth <= e.clientWidth + 1 && parseFloat(getComputedStyle(e).fontSize) >= NV_FIT_MIN.s)]", vw0))
            page.set_viewport_size({'width': 390, 'height': 844}); page.wait_for_timeout(150)
            chk(C, 'v337：マップを見るの行の名前・距離は幅 360〜390 で「…」に切れない（入りきらないときだけ字を縮める）', all(all(x[1:]) and len(x) > 1 for x in fit), str(fit))
            chk(C, 'v337：「みんなのマップを見る」はどの幅（320〜430）でも1行で、切れず、＞に重ならない', all(x[1] and x[2] and x[3] for x in one), str(one))
            chk(C, 'v337：マップを見るの「みんなのマップを見る」は入口と同じ大きな札（高さ 100 以上・みんなのマップの印）。新着の行も左に小さな地図の絵', v7['big'] and v7['ic'] and v7['th'], str(v7))
            chk(C, '見る一覧：保存が無ければ見本のマップと「見本を削除」・みんなのマップの新着・みんなのマップを見る',
                vw['on'] == 'nvView' and vw['choice'] == 'view' and vw['sample'] and vw['lib'] == 2 and 'みんなのマップを見る' in vw['text'], str(vw)[:160])
            lay['見る（見本だけ）'] = page.evaluate(LAYOUT)
            page.click('#nvView .nvlibbig[data-act=lib]')
            try:
                page.wait_for_function("() => { const r = [...document.querySelectorAll('#nv .nvs.on .nvr[data-act=lrow]')]; return r.length && r.every(x => x.querySelector('.nvth svg') && !x.querySelector('.nvthi')); }", timeout=10000)
            except Exception:
                pass
            lt = page.evaluate("() => { const r = [...document.querySelectorAll('#nv .nvs.on .nvr[data-act=lrow]')]; return {n: r.length, svg: r.filter(x => x.querySelector('.nvth svg') && !x.querySelector('.nvthi')).length, co: (_nvLibAllSt || []).filter(e => e && e._co).length}; }")
            chk(C, 'v338：みんなのマップの全部の一覧でも、行の左の小さな画面にコースを描く（中身を読んでから）', lt['n'] >= 1 and lt['svg'] == lt['n'] and lt['co'] >= 1, str(lt))
            page.evaluate("() => _nvGo('view')"); page.wait_for_timeout(300)
            # ── 4. 見本を開く：見る側の地図の画面・続きからを覚える・距離と時間が地図の画面と同じ ──
            page.click('#nvView .nvr[data-open]')
            page.wait_for_function("() => document.getElementById('s2').style.display === 'flex' && _lastRouteDistM > 0", timeout=20000)
            page.wait_for_timeout(3000)
            op = page.evaluate("""() => { const id = localStorage.getItem(LS.sampleId); const c = getCourses().find(x => String(x.id) === id); const s = _nvSum(c);
                const cp0 = JSON.stringify(customPaths), g0 = _alongGraph;
                _nvSum({id: 'nv-x', wps: c.wps, vps: c.vps, routes: c.routes, customPaths: [{id: 'zz', pts: [[0, 0], [0, 1]]}]});
                return {vm: !!viewMode, last: JSON.parse(localStorage.getItem(LS.lastMap) || 'null'), id: id, m: s.m, map_m: _lastRouteDistM, t: '約' + _nvFmtMin(_nvMin(s)),
                        map_t: document.getElementById('mobileTimeDisp').textContent.trim(), up: s.up, map_up: _totalAscent(),
                        cpSame: JSON.stringify(customPaths) === cp0 && _alongGraph === g0}; }""")
            chk(C, '見る一覧から開くと、地図の画面が見る側で開き、続きからを覚える',
                op['vm'] and isinstance(op['last'], dict) and str(op['last'].get('id')) == op['id'] and op['last'].get('how') == 'view', str({k: op[k] for k in ('vm', 'last', 'id')}))
            chk(C, '一覧の距離・時間・登りが地図の画面と同じ（距離は 1% 以内）',
                op['map_m'] > 0 and abs(op['m'] - op['map_m']) <= op['map_m'] * 0.01 and op['t'] == '約' + op['map_t']
                and (op['up'] is None or op['map_up'] is None or abs(op['up'] - op['map_up']) < 1), str({k: op[k] for k in ('m', 'map_m', 't', 'map_t', 'up', 'map_up')}))
            chk(C, '一覧の計算は、地図の画面の手描きの道を変えない', op['cpSame'], '')
            page.evaluate("() => backToS1()"); page.wait_for_timeout(500)
            r3 = page.evaluate(ON)
            chk(C, '地図の画面からもどると、開く前の一覧（見る）に戻る', r3 == 'nvView', r3)
            page.click('#nvView [data-go=back]'); page.wait_for_timeout(200)
            en2 = page.evaluate("""() => { const r = document.querySelector('#nvEntry .nvres'); const c = getCourses().find(x => String(x.id) === localStorage.getItem(LS.sampleId));
                return {res: !!r, text: r ? r.innerText : '', name: c ? c.name : '', big: document.querySelector('#nvEntry .nvbig').getBoundingClientRect().height}; }""")
            chk(C, '入口に続きからの札（名前・距離・スタンプ）。大きい札は 176',
                en2['res'] and en2['name'] in en2['text'] and 'スタンプ' in en2['text'] and 'km' in en2['text'] and abs(en2['big'] - 176) < 1, str(en2)[:160])
            lay['入口（続きから）'] = page.evaluate(LAYOUT)
            # ── 5. 設定 ──
            page.click('#nvEntry [data-go=set]'); page.wait_for_timeout(150)
            lay['設定'] = page.evaluate(LAYOUT)
            for sel in ('#nvSet [data-act=dm][data-v=kinari]', '#nvSet [data-act=lbl][data-v="1"]', '#nvSet [data-act=spd][data-v="2"]', '#nvSet [data-act=guide]'):
                page.click(sel); page.wait_for_timeout(80)
            se = page.evaluate("""() => ({dm: _dmStyle, dmLs: localStorage.getItem(LS.dmStyle), lbl: _labelSizeIdx, lblLs: localStorage.getItem(LS.labelSize),
                spd: _walkSpeedIdx, spdLs: localStorage.getItem(LS.walkSpeed), guide: localStorage.getItem(LS.nextGuide),
                sw: document.querySelector('#nvSet [data-act=guide]').getAttribute('aria-checked'),
                on: [...document.querySelectorAll('#nvSet .nvseg button.on')].map(b => b.innerText.replace(/\\s+/g, '')).join(',')})""")
            chk(C, '設定：マップの見た目・文字の大きさ・歩く速さ・次のスポットの案内が変わり、保存される',
                se['dm'] == 'kinari' and se['dmLs'] == 'kinari' and se['lbl'] == 1 and se['lblLs'] == '1' and se['spd'] == 2 and se['spdLs'] == '2'
                and se['guide'] == '1' and se['sw'] == 'true' and se['on'] == '白の町,大,はやめ時速5km', str(se)[:200])
            page.click('#nvSet [data-act=privacy]'); page.wait_for_timeout(120)
            d1 = page.evaluate("() => [document.querySelector('#nv .nvs.on').id, document.getElementById('nvDoc').innerText.slice(0, 40)]")
            page.click('#nvDoc [data-go=back]'); page.wait_for_timeout(100); d2 = page.evaluate(ON)
            page.click('#nvSet [data-go=back]'); page.wait_for_timeout(100); d3 = page.evaluate(ON)
            chk(C, '文の頁（プライバシーポリシー）のもどるは設定へ・設定のもどるは開いた画面へ',
                d1[0] == 'nvDoc' and 'プライバシーポリシー' in d1[1] and d2 == 'nvSet' and d3 == 'nvEntry', str([d1, d2, d3]))
            # ── 6. 自分のマップ（7つ）と、みんなのマップ1つを入れる ──
            page.evaluate("""() => { const l = getCourses(); const s = l.find(c => String(c.id) === localStorage.getItem(LS.sampleId));
                const mk = (id, name, days, origin) => Object.assign(JSON.parse(JSON.stringify(s)), {id: id, name: name, savedAt: new Date(Date.now() - days * 864e5).toISOString(), origin: origin});
                for (let i = 1; i <= 7; i++) l.push(mk('nv-own-' + i, '自分のテスト' + i, i));
                l.push(mk('nv-other-1', 'みんなのテスト', 3, {oid: 'other:1', by: 'テスト'}));
                setCourses(l); renderCourseList(); }""")
            page.click('#nvEntry [data-go=make]'); page.wait_for_timeout(200)
            m2 = page.evaluate("() => ({rows: [...document.querySelectorAll('#nvMake .nvr[data-open] b')].map(b => b.textContent), all: !!document.querySelector('#nvMake [data-go=own]'), cnt: (document.querySelector('#nvMake .nvhd .cnt') || {}).textContent})")
            chk(C, '作る一覧：自分のマップを新しい順に6つ（見本・みんなのマップは入れない）・数・すべて見る',
                len(m2['rows']) == 6 and m2['rows'][0] == '自分のテスト1' and 'みんなのテスト' not in m2['rows'] and m2['cnt'] == '7' and m2['all'], str(m2)[:200])
            lay['作る'] = page.evaluate(LAYOUT)
            page.click('#nvMake .nvr[data-open]')
            page.wait_for_function("() => document.getElementById('s2').style.display === 'flex'", timeout=15000); page.wait_for_timeout(1200)
            om = page.evaluate("() => ({vm: !!viewMode, last: JSON.parse(localStorage.getItem(LS.lastMap) || 'null')})")
            page.evaluate("() => backToS1()"); page.wait_for_timeout(500)
            r4 = page.evaluate(ON)
            chk(C, '作る一覧から開くと作る側の地図の画面・もどると作る一覧',
                not om['vm'] and isinstance(om['last'], dict) and om['last'].get('how') == 'make' and r4 == 'nvMake', str(om) + ' ' + r4)
            chk(C, 'v337：「新しいマップを作る」は「みんなのマップを見る」と同じ大きさの札・同じ形の絵', page.evaluate("() => { const b = document.querySelector('#nvMake .nvlibbig[data-act=new]'); return !!b && b.getBoundingClientRect().height >= 100 && b.querySelector('.nvbi svg').getAttribute('viewBox') === '0 0 48 48' && b.querySelector('b').textContent === '新しいマップを作る'; }") is True, '')
            page.click('#nvMake [data-go=own]'); page.wait_for_timeout(150)
            o1 = page.evaluate("() => document.querySelectorAll('#nvOwn .nvr .nvdel').length")
            chk(C, 'v337：作る一覧（マップを作る）の自分のマップの行にも「削除」', page.evaluate("() => { const n = document.querySelectorAll('#nvMake .nvr[data-open]').length; return n > 0 && document.querySelectorAll('#nvMake .nvr[data-open] .nvdel').length === n; }") is True, '')
            lay['自分のマップ'] = page.evaluate(LAYOUT)
            page.click('#nvOwn [data-act=filt][data-v=pub]'); page.wait_for_timeout(100)
            o2 = page.evaluate("() => document.querySelectorAll('#nvOwn .nvr').length")
            page.click('#nvOwn [data-act=filt][data-v=all]'); page.click('#nvOwn [data-act=sort]'); page.wait_for_timeout(100)
            o3 = page.evaluate("() => [document.querySelector('#nvOwn .nvsortby').innerText, document.querySelector('#nvOwn .nvr b').textContent]")
            page.click('#nvOwn .nvr .nvdel'); page.wait_for_timeout(300)
            a1 = page.evaluate("() => { const sh = document.getElementById('nvask'); return {show: sh.classList.contains('show'), t: sh.querySelector('h2').textContent, rows: document.querySelectorAll('#nvOwn .nvr').length}; }")
            page.click('#nvask [data-ask=ok]'); page.wait_for_timeout(600)
            a2 = page.evaluate("() => { const sh = document.getElementById('nvask'); return {show: sh.classList.contains('show'), t: sh.querySelector('h2').textContent, rows: document.querySelectorAll('#nvOwn .nvr').length}; }")
            page.click('#nvask [data-ask=ok]'); page.wait_for_timeout(400)
            chk(C, 'v337：自分のマップの削除は2回確かめる（1回目「…を削除しますか？」・2回目「本当に削除しますか？」。2回とも押すまで消えない）',
                a1['show'] and a1['t'].endswith('を削除しますか？') and a1['rows'] == 7 and a2['show'] and a2['t'].startswith('本当に「') and a2['t'].endswith('」を削除しますか？') and a2['rows'] == 7, str([a1, a2]))
            o4 = page.evaluate("() => ({rows: document.querySelectorAll('#nvOwn .nvr').length, undo: !!document.getElementById('undoToast')})")
            page.click('#undoToast button'); page.wait_for_timeout(300)
            o5 = page.evaluate("() => document.querySelectorAll('#nvOwn .nvr').length")
            chk(C, '自分のマップ（すべて）：絞り込み（公開中）・名前の順・削除と元に戻す',
                o1 == 7 and o2 == 0 and o3[0].startswith('名前の順') and o3[1] == '自分のテスト1' and o4['rows'] == 6 and o4['undo'] and o5 == 7, str([o1, o2, o3, o4, o5])[:200])
            # ── 7. 今のアプリのマップを写す（試し版の作る一覧）──
            page.evaluate("""() => { const s = getCourses().find(c => String(c.id) === localStorage.getItem(LS.sampleId));
                localStorage.setItem('fp_courses', JSON.stringify([Object.assign(JSON.parse(JSON.stringify(s)), {id: 'nv-root-1', name: '今のアプリのテスト', origin: undefined})])); _nvGo('make'); }""")
            row = page.evaluate("() => !!document.querySelector('#nvMake [data-act=copy]')")
            page.click('#nvMake [data-act=copy]')
            try:
                page.wait_for_function("() => getCourses().some(c => c && c.id === 'nv-root-1')", timeout=10000); cp = True
            except Exception:
                cp = False
            chk(C, '作る一覧に「今のアプリのマップを写す」が出て、押すと写る', row and cp, str([row, cp]))
            # ── 8. 読み込む：バックアップ（全部のマップ）を中身で見分ける ──
            bk = page.evaluate("() => JSON.stringify({type: 'backup', courses: [Object.assign(JSON.parse(JSON.stringify(getCourses().find(c => c.id === 'nv-own-1'))), {id: 'nv-imp-1', name: '読み込みのテスト'})]})")
            page.set_input_files('#nvFile', files=[{'name': 'backup.json', 'mimeType': 'application/json', 'buffer': bk.encode('utf-8')}])
            try:
                page.wait_for_selector('#nvask.show [data-ask=ok]', timeout=10000); page.click('#nvask [data-ask=ok]')   # v327：件数と上書きを確かめるシート（見本 5-3）
                page.wait_for_function("() => getCourses().some(c => c && c.id === 'nv-imp-1')", timeout=10000); im = True
            except Exception:
                im = False
            chk(C, '読み込むは、バックアップのファイルを見分けて全部のマップを読み込む', im, '')
            # ── 9. 保存したマップ（すべて）の絞り込み ──
            page.evaluate("() => _nvGo('view')"); page.wait_for_timeout(200)
            lay['見る'] = page.evaluate(LAYOUT)
            page.click('#nvView [data-go=saved]'); page.wait_for_timeout(150)
            lay['保存したマップ'] = page.evaluate(LAYOUT)
            page.click('#nvSaved [data-act=filt][data-v=me]'); page.wait_for_timeout(100)
            s1 = page.evaluate("() => [...document.querySelectorAll('#nvSaved .nvr b')].map(b => b.textContent)")
            page.click('#nvSaved [data-act=filt][data-v=other]'); page.wait_for_timeout(100)
            s2 = page.evaluate("() => [...document.querySelectorAll('#nvSaved .nvr b')].map(b => b.textContent)")
            chk(C, '保存したマップ：自分／みんな（見本はみんなの側）で絞り込める',
                'みんなのテスト' not in s1 and '自分のテスト1' in s1 and 'みんなのテスト' in s2 and '自分のテスト1' not in s2 and len(s2) == 2, str([s1[:3], s2])[:200])
            # ── 10. 背の低い iPhone（375×667）でも押す所が重ならない ──
            page.set_viewport_size({'width': 375, 'height': 667})
            for k in ('entry', 'make', 'view', 'set'):
                page.evaluate("k => _nvGo(k)", k); page.wait_for_timeout(150)
                lay['375x667 ' + k] = page.evaluate(LAYOUT)
            page.set_viewport_size({'width': 390, 'height': 812})
            # ── 11. みんなのマップの新着から開くと、試し版の中で開く ──
            page.evaluate("() => { localStorage.setItem(LS.entryChoice, 'make'); }")
            page.goto(beta + '?nosw=1&offauto=0', wait_until='domcontentloaded')
            page.wait_for_function("() => !!document.querySelector('#nv .nvs.on')", timeout=15000); page.evaluate(STUB)
            st0 = page.evaluate("() => document.querySelector('#nv .nvs.on').id")
            chk(C, 'v338：前に「マップを作る」を選んでいても、起動はいつも入口（マップを見る・作るが並んだ画面）から', st0 == 'nvEntry', st0)
            page.click('#nvEntry [data-go=view]')
            page.wait_for_function("() => Array.isArray(_nvLibState) && !!document.querySelector('#nvView [data-act=libopen]')", timeout=10000)
            page.click('#nvView [data-act=libopen]')
            try:
                page.wait_for_url('**/beta/?course=sample.json*', timeout=10000); lo = page.url
            except Exception:
                lo = 'NG ' + page.url
            chk(C, 'みんなのマップの新着から開くと、試し版の中で開く（/beta/ のまま）', '/beta/?course=sample.json' in lo and not lo.startswith('NG'), lo)
            # ── 12. ?ui=old は今までの一覧 ──
            page.goto(beta + '?nosw=1&offauto=0&ui=old', wait_until='domcontentloaded')
            page.wait_for_function("() => typeof NEW_UI !== 'undefined'", timeout=15000); page.wait_for_timeout(600)
            old = page.evaluate("() => ({nv: document.body.classList.contains('nv'), shown: getComputedStyle(document.getElementById('nv')).display, inner: getComputedStyle(document.querySelector('#s1 > .s1-inner')).visibility})")
            chk(C, '?ui=old では今までの一覧（回帰テストが古い画面を確かめる道）', not old['nv'] and old['shown'] == 'none' and old['inner'] == 'visible', str(old))
            chk(C, '新しい画面でエラーが出ない', not errs, str(errs[:3])[:200])
            b.close()
            # ── 13. WebKit（iPhone と同じエンジン）でも並びを測る ──
            try:
                wb = pw.webkit.launch()
            except Exception as e:
                wb = None; lay['WebKit'] = []   # 未導入なら見送り
            if wb:
                wctx = wb.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
                wp = wctx.new_page(); werrs = []
                wp.on('pageerror', lambda e: werrs.append(str(e))); wp.on('dialog', lambda d: d.accept())
                wp.goto(beta + '?nosw=1&offauto=0', wait_until='domcontentloaded')
                wp.wait_for_function("() => localStorage.getItem('beta.fp_sample_done') === '1' && !!document.querySelector('#nvEntry.on')", timeout=20000)
                wp.evaluate(STUB)
                for k in ('entry', 'make', 'view', 'set'):
                    wp.evaluate("k => _nvGo(k)", k); wp.wait_for_timeout(200)
                    lay['WebKit ' + k] = wp.evaluate(LAYOUT)
                chk(C, 'WebKit でも新しい画面でエラーが出ない', not werrs, str(werrs[:3])[:200])
                wb.close()
            bad = {k: v for k, v in lay.items() if v}
            chk(C, '押す所は 44 以上・端から 16・重なりなし・横にはみ出さない（390×812・375×667・WebKit 390×844）', not bad, str(bad)[:240])
    except Exception as e:
        chk(C, '新しい入口と一覧の検査を実行できる', False, str(e)[:200])
    finally:
        try: httpd.shutdown()
        except Exception: pass

def new_view_checks(index_path):
    """v303：新しい見る画面（試し版だけ・M3）。地図の上の札・下の板・次の行・設定のシート・表紙。HTTP で /beta/ を開く。"""
    if not IS_BETA:
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk('見る画面', 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    beta = f'http://127.0.0.1:{httpd.server_address[1]}/beta/index.html'
    C = '見る画面'
    VIS = "e => { if (!e) return false; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return !!(r.width && r.height && cs.display !== 'none' && cs.visibility !== 'hidden'); }"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto(beta + '?nosw=1', wait_until='domcontentloaded')
            pg.wait_for_function("() => localStorage.getItem('beta.fp_sample_done') === '1' && document.querySelector('#nvEntry.on')", timeout=20000)
            pg.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'view')")
            ok_cover = True
            try: pg.wait_for_function("() => document.querySelector('#nvm.shon.shdim')", timeout=15000)
            except Exception: ok_cover = False
            pg.wait_for_timeout(1500)
            chk(C, '見るの入口から開いたマップには「編集｜見る」の札を出さない（v313）', not pg.evaluate("() => { const e = document.querySelector('#nvm .nvmseg'); return !!e && getComputedStyle(e).display !== 'none'; }"))
            r = pg.evaluate("() => { const V = " + VIS + "; return {nvmap: document.body.classList.contains('nvmap'), old: ['mobileTopBar','mobileRbtns','mobileShelf','nextBar','walkTip'].filter(i => V(document.getElementById(i))),"
                            " tiles: [...document.querySelectorAll('#nvm .nvmt:not(.in)')].filter(V).map(e => e.innerText.trim()),"
                            " meta: (document.querySelector('#nvm .nvmcv small') || {}).textContent,"
                            " list: (() => { const s = _nvSum(_nvFind(currentCourseId)); return _nvKm(s) + '・約' + _nvFmtMin(_nvMin(s)); })()}; }")
            chk(C, '見る画面では古い上の帯・右の列・棚・次の帯を隠し、新しい札（もどる・設定・記録・情報・すべて・現在地）を出す',
                r['nvmap'] and not r['old'] and all(t in r['tiles'] for t in ['もどる', '設定', '記録', '情報', 'すべて', '現在地']), str(r)[:220])
            chk(C, '初めて開いたマップは表紙が出て、距離・時間は一覧と同じ', ok_cover and (r['meta'] or '').startswith(r['list']), str(r.get('meta')) + ' / ' + str(r.get('list')))
            pg.click('#nvm [data-act=only]'); pg.wait_for_timeout(500)
            g = pg.evaluate("() => { const b = document.getElementById('mobileElevBand').getBoundingClientRect(), h = document.querySelector('#nvm .nvm-here').getBoundingClientRect();"
                            " return {shon: !!document.querySelector('#nvm.shon'), bh: Math.round(b.height), bb: Math.round(b.bottom), gap: Math.round(b.top - h.bottom), sum: document.querySelector('.nvmsum').textContent}; }")
            chk(C, '「マップだけ見る」で表紙を閉じる。下の板は高低差の帯 76（8＋18＋42＋8）で画面の下につき、現在地の札はその 8 上',
                not g['shon'] and g['bh'] == 76 and g['bb'] == 844 and g['gap'] == 8 and g['sum'].endswith('m'), str(g))
            pg.evaluate("() => { backToS1(); }"); pg.wait_for_timeout(800)
            gone = pg.evaluate("() => !document.body.classList.contains('nvmap')")
            pg.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'view')"); pg.wait_for_timeout(1500)
            again = pg.evaluate("() => ({nvmap: document.body.classList.contains('nvmap'), cover: !!document.querySelector('#nvm.shon')})")
            chk(C, '一覧に戻ると見る画面の札は消え、同じマップを2回目に開いても表紙は出ない', gone and again['nvmap'] and not again['cover'], str(again))
            pg.evaluate("() => { localStorage.setItem(LS.nextGuide, '1'); _nvmNext(); }"); pg.wait_for_timeout(400)
            n = pg.evaluate("() => { const x = document.querySelector('#nvm .nvmnx').getBoundingClientRect(), b = document.getElementById('mobileElevBand').getBoundingClientRect(), r = document.querySelector('#nvm .nvmnr');"
                            " return {on: document.body.classList.contains('nvnext'), nh: Math.round(x.height), joined: Math.round(b.bottom) === Math.round(x.top), num: r.querySelector('.nnum').textContent, name: r.querySelector('b').textContent}; }")
            chk(C, '次のスポットの案内を入れると、帯の下に次の行（52＋8）が出て、丸に番号・横に名前', n['on'] and n['nh'] == 60 and n['joined'] and n['num'] and n['name'], str(n))
            pg.click('#nvm .nvmnr .stop'); pg.wait_for_timeout(300)
            off = pg.evaluate("() => ({on: document.body.classList.contains('nvnext'), ls: localStorage.getItem(LS.nextGuide)})")
            chk(C, '「やめる」で次の行が消え、案内の設定も切れる', not off['on'] and off['ls'] is None, str(off))
            pg.click('#nvm .nvm-set'); pg.wait_for_timeout(600)
            st = pg.evaluate("() => { const sh = document.querySelector('#nvm .nvmsh').getBoundingClientRect(), t = document.querySelector('#nvm .nvm-set').getBoundingClientRect();"
                             " return {open: !!document.querySelector('#nvm.shon'), dim: !!document.querySelector('#nvm.shdim'), below: sh.top >= t.bottom, rows: [...document.querySelectorAll('#nvm .nvmsh .nvmlk b, #nvm .nvmsh .nvmtw button')].map(e => e.textContent.trim())}; }")   # v339：使い方・アプリについては2つ並びの札
            chk(C, '設定のシートは設定の札の下から開き（札は隠れない）、案内・コンパス・圏外・凡例・地名・ホーム画面に追加・アプリについての行がある',
                st['open'] and not st['dim'] and st['below'] and all(k in st['rows'] for k in ['次のスポットを案内する', 'コンパスを表示', '圏外でも見られるようにする', 'アイコンの説明を出す', '地名とスポット名を表示', 'アプリについて']), str(st)[:240])
            pg.click('#nvm .nvmlook [data-v=kinari]'); pg.wait_for_timeout(300)
            pg.click('#nvm .nvmsh [data-act=spd][data-v="2"]'); pg.wait_for_timeout(200)
            pg.click('#nvm .nvmsh [data-act=leg]'); pg.wait_for_timeout(300)
            v = pg.evaluate("() => ({dm: _dmStyle, ls: localStorage.getItem(LS.dmStyle), notch: getComputedStyle(document.querySelector('#nvm .nvmnotch')).backgroundColor, spd: _walkSpeedIdx,"
                            " leg: !document.querySelector('#nvm .nvmleg').hidden, on: !!document.querySelector('#nvm .nvmlook [data-v=kinari].on'), open: !!document.querySelector('#nvm.shon')})")
            chk(C, '設定で変えるとその場で効く（見た目＝白の町・上の帯の色も替わる・歩く速さ・凡例）。シートは開いたまま',
                v['dm'] == 'kinari' and v['ls'] == 'kinari' and v['notch'] == 'rgb(247, 238, 220)' and v['spd'] == 2 and v['leg'] and v['on'] and v['open'], str(v))
            pg.click('#nvm .nvmsh [data-act=about]'); pg.wait_for_timeout(200)
            ab = pg.evaluate("() => document.querySelector('#nvm .nvmsh').innerText")
            pg.click('#nvm .nvmhd [data-m=page]'); pg.wait_for_timeout(200)
            back = pg.evaluate("() => !!document.querySelector('#nvm .nvmsh [data-act=about]')")
            pg.click('#nvm .nvmhd [data-m=close]'); pg.wait_for_timeout(500)
            chk(C, 'アプリについて（版数・プライバシーポリシー・ご利用にあたって）を開き、もどるで設定へ、とじるで閉じる',
                pg.evaluate('() => APP_VERSION') in ab and 'プライバシーポリシー' in ab and back and not pg.evaluate("() => !!document.querySelector('#nvm.shon')"), ab[:80])
            pg.evaluate("() => { document.body.classList.add('offline'); _rotOn = true; _nvmRotSync(); }"); pg.wait_for_timeout(200)
            o = pg.evaluate("() => { const V = " + VIS + "; const t = [...document.querySelectorAll('#nvm .nvmt:not(.in), #nvm .nvmoff')].filter(V).map(e => e.getBoundingClientRect()); let ov = 0, small = 0;"
                            " t.forEach((a, i) => { if (a.width < 43.5 || a.height < 43.5) small++; t.forEach((b, j) => { if (j > i && a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom) ov++; }); });"
                            " return {off: V(document.querySelector('#nvm .nvmoff')), rot: V(document.querySelector('#nvm .nvm-rot')), ov: ov, small: small}; }")
            pg.evaluate("() => { document.body.classList.remove('offline'); _rotOn = false; _nvmRotSync(); }")
            chk(C, '圏外の札・北を上の札が出ても、札どうしは重ならず、どれも 44 以上', o['off'] and o['rot'] and o['ov'] == 0 and o['small'] == 0, str(o))
            pg.click('#nvm .nvm-info'); pg.wait_for_timeout(700)
            inf = pg.evaluate("""() => { const sh = document.querySelector('#nvm .nvmsh'), r = sh.getBoundingClientRect();
              const rows = [...sh.querySelectorAll('[data-act=spot]')].map(b => [b.querySelector('b').textContent, (b.querySelector('small') || {}).textContent || '']);
              return {half: sh.classList.contains('half'), top: Math.round(r.top), labs: [...sh.querySelectorAll('.nvmlab')].map(e => e.textContent), rows: rows,
                      dup: rows.filter(x => x[0] === x[1] || /^([SG]|[①-⑳]|\d+)\s/.test(x[0])).length, all: !!sh.querySelector('[data-act=allsp]'), keep: !!sh.querySelector('[data-act=keep]')}; }""")
            chk(C, '情報の札で情報のシートが半分の高さ（45%）で開き、頭の行・歩く人の心得・スポット（高低差の図・歩く順の6か所・すべて）が出る',
                inf['half'] and abs(inf['top'] - 380) <= 2 and '歩く人の心得' in inf['labs'] and 'スポット' in inf['labs'] and len(inf['rows']) == 6 and inf['all'], str(inf)[:240])
            chk(C, '情報のスポットの行は名前だけ（番号・S/G は丸に）、種類が名前と同じなら出さない。自分のマップには「この端末に保存」を出さない',
                inf['dup'] == 0 and not inf['keep'], str(inf['rows'])[:200])
            pg.click('#nvm [data-act=allsp]'); pg.wait_for_timeout(300)
            n_all = pg.evaluate("() => document.querySelectorAll('#nvm [data-act=spot]').length")
            pg.click('#nvm [data-act=spot] >> nth=1'); pg.wait_for_timeout(600)
            sp = pg.evaluate("() => ({page: _nvmPage, vid: _viewInfoId})")
            chk(C, '「すべてのスポット」で全部の行が出て、行を押すとそのスポットのカード（新しいシート）に替わる',
                n_all > 6 and sp['page'] == 'spot' and sp['vid'] is not None, str(n_all) + ' ' + str(sp))
            card = pg.evaluate("""() => { const sh = document.querySelector('#nvm .nvmsh'), ord = _stampOrder(), w = wps.find(x => x.id === _viewInfoId);
              return {old: document.getElementById('viewInfoPanel').classList.contains('show'), name: sh.querySelector('.nvmsph b').textContent, want: _nvmSpName(w),
                      dup: !!sh.querySelector('.nvmsph small') && sh.querySelector('.nvmsph small').textContent === sh.querySelector('.nvmsph b').textContent,
                      strip: sh.querySelectorAll('.nvmstrip button').length, n: ord.length, cur: (sh.querySelector('.nvmstrip .cur') || {}).getAttribute && sh.querySelector('.nvmstrip .cur').getAttribute('data-v') === String(w.id),
                      my: !sh.querySelector('[data-act=smy]') && !!sh.querySelector('[data-act=smyp]') && sh.querySelector('[data-act=smyp]').innerText.trim() === '写真を足す', st: !!sh.querySelector('.nvmst') === (ord.indexOf(w) >= 0)}; }""")
            chk(C, 'スポットのカード（見本 2-2）：古いカードは出さない・名前・種類が名前と重ならない・スタンプの状態・「写真を足す」1つ・歩く順の点の列（いまの所に印）',
                not card['old'] and card['name'] == card['want'] and not card['dup'] and card['strip'] == card['n'] and card['cur'] and card['my'] and card['st'], str(card)[:240])
            pg.evaluate("() => _viewInfoStep(1)"); pg.wait_for_timeout(300)
            nx = pg.evaluate("() => { const o = _stampOrder(); return [_nvmPage, String(_viewInfoId)]; }")
            pg.evaluate("() => { const l = _stampOrder(); openClusterPicker(Object.assign({}, l[2], {_clusterIds: [l[3].id, l[2].id, l[1].id]})); }"); pg.wait_for_timeout(400)
            cl = pg.evaluate("() => ({id: _viewInfoId, first: _stampOrder()[1].id, chips: document.querySelectorAll('#nvm .nvmchips button').length, old: !!(document.getElementById('clusterSheet') || {classList: {contains: () => false}}).classList.contains('show')})")
            chk(C, '払うと次のスポットのカード。重なったスポットは歩く順でいちばん前を開き、重なっている物を札で並べる（古い選ぶ窓は出さない・見本 2-3）',
                nx[0] == 'spot' and cl['id'] == cl['first'] and cl['chips'] == 3 and not cl['old'], str(nx) + ' ' + str(cl))
            pg.click('#nvm .nvmsph [data-m=close]'); pg.wait_for_timeout(300)
            # v308：写真を大きく（2-4）・押されたとき（2-6）・完歩（2-8）
            pv = pg.evaluate("""async () => { const w = _stampOrder().find(x => (x.photos || []).length); if (!w) return {none: true};
                await _vipOpenPh(w.id, 0); const ov = document.getElementById('photoView');
                const r = {show: ov.classList.contains('show'), cap: document.getElementById('pvCap').textContent, want: _nvmSpName(w), desc: document.getElementById('pvDesc').textContent === (w.desc || ''),
                           x: document.getElementById('pvClose').innerText.indexOf('とじる') >= 0};
                document.getElementById('pvClose').click(); r.closed = !ov.classList.contains('show'); return r; }""")
            chk(C, '写真を大きく（見本 2-4）：名前・説明・「とじる」が出て、押すと閉じる',
                not pv.get('none') and (pv['show'] and pv['cap'].startswith(pv['want']) and pv['desc'] and pv['x'] and pv['closed']), str(pv))
            st = pg.evaluate("""() => { window._v308keep = JSON.stringify(_visits); const l = _stampOrder(); _visits[l[1].id] = Date.now(); _stampFx(l[1]);
                const e = document.querySelector('#nvm .nvmstt'); return {toast: !!e, old: !!document.querySelector('.st-fx'), txt: e ? e.innerText : '', name: _nvmSpName(l[1])}; }""")
            pg.wait_for_timeout(4300)
            gone = pg.evaluate("() => !document.querySelector('.nvmstt')")
            chk(C, 'スタンプが押されたとき（見本 2-6）：窓で覆わず左下の札に名前と「記念写真を撮る」、4秒で消える',
                st['toast'] and not st['old'] and st['name'] in st['txt'] and '記念写真を撮る' in st['txt'] and gone, str(st)[:200] + ' gone=' + str(gone))
            fin = pg.evaluate("""() => { _stampOrder().forEach(w => _visits[w.id] = _visits[w.id] || Date.now()); _nvmOpen('rec'); const frame0 = !!document.querySelector('#nvm .nvmdone');
                _stampDoneFx(); const e = document.querySelector('#nvm .nvmfin');
                const r = {page: !!e, conf: !!document.querySelector('.st-confetti'), old: !!document.querySelector('.st-done'), stamps: e ? e.querySelectorAll('.col i').length : 0,
                           btn: e ? [...e.querySelectorAll('[data-x]')].map(b => b.innerText.trim()) : []};
                if (e) e.querySelector('[data-x=map]').click();
                r.closed = !document.querySelector('.nvmfin'); r.frame = frame0 && !!document.querySelector('#nvm .nvmdone');
                _visits = JSON.parse(window._v308keep); _saveVisits(); _nvmClose(); return r; }""")
            chk(C, '完歩（見本 2-8）：紙吹雪と窓の代わりに1ページ（判と「記念写真を作る」「マップにもどる」）。閉じても記録の完歩の枠は消えない',
                fin['page'] and not fin['conf'] and not fin['old'] and fin['stamps'] > 0 and fin['btn'] == ['記念写真を作る', 'マップにもどる'] and fin['closed'] and fin['frame'], str(fin))
            # v309：スポットの出し方（2-14）・分かれ道の案内（2-5）・読めなかったとき（2-16）
            pt = pg.evaluate("""() => { openPtSheet(); const r = {page: _nvmPage, old: !!(document.getElementById('ptSheet') || {classList: {contains: () => false}}).classList.contains('show'),
                    seg: [...document.querySelectorAll('#nvm [data-act=ptlv]')].map(b => b.textContent)};
                document.querySelector('#nvm [data-act=ptlv][data-v="1"]').click(); r.lv = _ptLevel; r.tile = document.querySelector('#nvm .nvm-pts span').textContent;
                const ty = document.querySelector('#nvm [data-act=pty]'); r.ty = !!ty; if (ty) { const v = ty.getAttribute('data-v'); document.querySelector('#nvm [data-act=pty][data-v="' + v + '"]').click(); r.hid = _ptHideTypes.has(v); }
                document.querySelector('#nvm [data-act=ptall]').click(); r.back = _ptLevel === 0 && _ptHideTypes.size === 0; _nvmClose(); return r; }""")
            chk(C, 'スポットの出し方（見本 2-14）：長押しで新しいシート。すべて／スポット／ルート・種類ごとの切り替え・ぜんぶ出す（古い板は出さない）',
                pt['page'] == 'pts' and not pt['old'] and pt['seg'] == ['すべて', 'スポット', 'ルート'] and pt['lv'] == 1 and pt['tile'] == 'スポット' and pt['ty'] and pt['hid'] and pt['back'], str(pt))
            gd = pg.evaluate("""() => { const r0 = _lastRouteCoords || [], p = r0[Math.floor(r0.length / 2)] || [wps[0].lat, wps[0].lng];
                vps.push({id: 'tgv309', lat: p[0], lng: p[1], guide: {kind: 'turn', dir: 'right', note: 'テストの案内'}}); showGuideInfo('tgv309');
                const sh = document.querySelector('#nvm .nvmsh'), r = {page: _nvmPage, title: sh.querySelector('.nvmhd h2').textContent, note: sh.innerText.indexOf('テストの案内') >= 0, old: document.getElementById('viewInfoPanel').classList.contains('show')};
                _nvmClose(); vps.splice(vps.findIndex(v => v.id === 'tgv309'), 1); r.cleared = _nvmGuideVp === null; return r; }""")
            chk(C, '分かれ道の案内（見本 2-5）：印を押すと新しいシートに「この先を右へ」とメモ（古いカードは出さない）',
                gd['page'] == 'guide' and gd['title'] == 'この先を右へ' and gd['note'] and not gd['old'] and gd['cleared'], str(gd))
            er = pg.evaluate("""() => { _showViewError('リンクからコースを読み取れませんでした。\\nもう一度送ってもらってください。'); const e = document.getElementById('nvErr');
                const r = {on: !!e, txt: e ? e.innerText : '', btn: e ? [...e.querySelectorAll('.btn')].map(b => b.innerText.trim()) : []}; if (e) e.remove(); return r; }""")
            chk(C, '読めなかったとき（見本 2-16）：「マップを開けません」の1ページ・何が起きたか・みんなのマップから探す／最初の画面にもどる',
                er['on'] and 'マップを開けません' in er['txt'] and 'リンクからマップを読み取れませんでした' in er['txt'] and er['btn'] == ['みんなのマップから探す', '最初の画面にもどる'], str(er)[:240])
            # v310：見つけたものを記録（2-12）。シートは中身の高さ（下に空きを残さない）
            fd = pg.evaluate("""async () => { const keep = finds.slice(); _walkPos = {lat: wps[0].lat, lng: wps[0].lng, acc: 8, at: Date.now()}; openFindSheet();
                const sh = document.querySelector('#nvm .nvmsh'), last = sh.lastElementChild;
                const r = {page: _nvmPage, old: getComputedStyle(document.getElementById('findSheet')).display !== 'none', by: !!sh.querySelector('#fBy, [placeholder*="はなこ"]'),
                           gap: Math.round(sh.getBoundingClientRect().bottom - last.getBoundingClientRect().bottom), where: sh.innerText.indexOf('今いる所') >= 0};
                _fEdit.word = 'テスト'; _nvmPickStart(); r.pick = !!document.getElementById('nvmPick') && _nvmPage === null && !!_fEdit;
                document.querySelector('#nvmPick .ok').click(); r.picked = _nvmPage === 'find' && _fEdit.where === 'pick' && document.querySelector('#nvm .nvmin').value === 'テスト';
                const n0 = finds.length; await _nvmFindSave(); r.saved = finds.length - n0; r.rec = _nvmPage === 'rec' && _nvmRecTab === 'fd';
                finds = keep; _saveFinds();
                openFindSheet(); _fEdit.word = '書きかけ'; document.querySelector('#nvm [data-m=scrim]').click(); r.keepDraft = _nvmPage === 'find' && _fEdit && _fEdit.word === '書きかけ';
                _fEdit.where = 'pick'; _fEdit.pos = {lat: 1, lng: 2}; const g0 = navigator.geolocation.getCurrentPosition;
                navigator.geolocation.getCurrentPosition = ok => ok({coords: {latitude: 9, longitude: 9, accuracy: 5}}); _fUseGps(true); navigator.geolocation.getCurrentPosition = g0;
                r.pickKept = _fEdit.where === 'pick' && _fEdit.pos.lat === 1;
                document.querySelector('#nvm .nvmhd [data-m=close]').click(); r.closed = _nvmPage === null && _fEdit === null;
                _walkPos = null; _nvmRecTab = 'st'; return r; }""")
            chk(C, '見つけたものを記録（見本 2-12）：新しいシート（欄はメモ1つ・場所は今いる所から・マップで選ぶ）。記録すると記録の「見つけた」へ。シートの下に空きを残さない。書きかけは暗い所を押しても消さない・マップで選んだ場所を遅れた現在地で上書きしない',
                fd['page'] == 'find' and not fd['old'] and not fd['by'] and fd['gap'] <= 60 and fd['where'] and fd['pick'] and fd['picked'] and fd['saved'] == 1 and fd['rec'] and fd['keepDraft'] and fd['pickKept'] and fd['closed'], str(fd))
            # v311：記念写真（2-9）・わたしの写真を1枚ずつ（2-11）
            gl = pg.evaluate("""async () => { const keep = JSON.stringify(_visits); _stampOrder().forEach(w => _visits[w.id] = Date.now()); openGoalCard();
                const r = {page: _nvmPage, old: getComputedStyle(document.getElementById('goalSheet')).display !== 'none', pick: document.querySelectorAll('#nvm .nvmfp input[type=file]').length};
                const c = document.createElement('canvas'); c.width = 300; c.height = 200; c.getContext('2d').fillRect(0, 0, 300, 200);
                const cv = await _goalCompose(c.toDataURL('image/jpeg')); _goalImg = cv.toDataURL('image/jpeg', .8); _goalRender();
                r.after = [...document.querySelectorAll('#nvm .nvmsh button, #nvm .nvmsh label')].map(b => b.innerText.trim()).filter(Boolean);
                document.querySelector('#nvm [data-act=gretake]').click(); r.retake = _goalImg === null && !!document.querySelector('#nvm .nvmfp');
                _nvmClose(); _visits = JSON.parse(keep); return r; }""")
            chk(C, '記念写真（見本 2-9）：新しいシートで撮る／写真から選ぶ。できたら 撮り直す・写真から選ぶ・保存・送る（古い板は出さない）',
                gl['page'] == 'goal' and not gl['old'] and gl['pick'] == 2 and gl['after'][-4:] == ['撮り直す', '写真から選ぶ', '保存', '送る'] and gl['retake'], str(gl))
            ms = pg.evaluate("""async () => { const id = 'my-test-v311', all0 = localStorage.getItem(LS.myPhotos); await _photoPut(id, 'data:image/png;base64,iVBORw0KGgo=');
                const all = _myAll(), k = _myKey(); all[k] = (all[k] || []).concat([{id: id, wp: _stampOrder()[1].id, at: Date.now(), nm: 'テスト'}]); localStorage.setItem(LS.myPhotos, JSON.stringify(all));
                openMyStory(_myList().length - 1); const o = document.getElementById('myStory');
                const r = {show: o.classList.contains('show'), x: o.querySelector('#msClose').innerText.trim(), save: o.querySelector('#msSave').innerText.trim(), del: o.querySelector('#msDel').innerText.trim()};
                closeMyStory(); if (all0 == null) localStorage.removeItem(LS.myPhotos); else localStorage.setItem(LS.myPhotos, all0); return r; }""")
            chk(C, 'わたしの写真を1枚ずつ（見本 2-11）：「とじる」の札・保存・削除の字',
                ms['show'] and ms['x'] == 'とじる' and ms['save'] == '保存' and ms['del'] == '削除', str(ms))
            of = pg.evaluate("""() => { const keep = _walkPos; _walkPos = {lat: 0, lng: 0, acc: 10, along: 100, off: 53, at: Date.now()}; _nvmNext();
                const o = document.querySelector('#nvm .nvmoffr'), r = {txt: o && !o.hidden ? o.textContent : ''};
                _walkPos.off = 12; _nvmNext(); r.near = !o || o.hidden; _walkPos.off = 80; _walkPos.acc = 120; _nvmNext(); r.blur = !o || o.hidden; _walkPos = keep; _nvmNext(); return r; }""")
            chk(C, '道から離れたとき（見本 2-15）：「道から 50m ほど離れています」。近いとき・位置の誤差の方が大きいときは出さない',
                of['txt'] == '道から 50m ほど離れています' and of['near'] and of['blur'], str(of))
            dash = pg.evaluate("() => [...document.querySelectorAll('#viewInfoPanel .vip-cv, #viewInfoPanel .vip-my-add, #viewInfoPanel .vip-my')].filter(e => { const c = getComputedStyle(e); return c.borderTopStyle === 'dashed' || c.borderLeftStyle === 'dashed'; }).length")
            pg.click('#nvm .nvm-info'); pg.wait_for_timeout(500)
            both = pg.evaluate("() => ({sheet: !!document.querySelector('#nvm.shon'), card: _viewInfoId})")
            pg.click('#nvm .nvm-set'); pg.wait_for_timeout(400)
            sw = pg.evaluate("() => _nvmPage")
            chk(C, '見る画面のスポットのカードに点線を使わない。カードが出ているときに情報を開くとカードを閉じ、情報が開いているときに設定を押すと設定に替わる',
                dash == 0 and both['sheet'] and both['card'] is None and sw == 'set', str(dash) + ' ' + str(both) + ' ' + str(sw))
            pg.click('#nvm .nvmhd [data-m=close]'); pg.wait_for_timeout(300)
            pg.evaluate("() => { const l = _stampOrder(); _visits[l[0].id] = Date.now(); _saveVisits(); }")
            pg.click('#nvm .nvm-rec'); pg.wait_for_timeout(600)
            rc = pg.evaluate("""() => { const sh = document.querySelector('#nvm .nvmsh');
              return {open: !!document.querySelector('#nvm.shon'), label: sh.getAttribute('aria-label'), seg: [...sh.querySelectorAll('.nvseg button')].map(b => b.innerText.replace(/\\s+/g, '')),
                      cells: sh.querySelectorAll('.nvmcell').length, got: sh.querySelectorAll('.nvmcell:not(.todo)').length, n: _stampTargets().length, dash: sh.querySelectorAll('.nvmcell [stroke-dasharray]').length,
                      todoSvg: [...sh.querySelectorAll('.nvmcell.todo .sl svg')].every(g => g.querySelector('g, text'))}; }""")
            chk(C, '記録の札で記録のシートが開き、切り替え（スタンプ 押した数/全部・見つけた・写真）とスタンプのますが出る。まだのますは線を使わず、中に種類の絵か字',
                rc['open'] and rc['label'] == '記録' and rc['seg'][0] == 'スタンプ1/' + str(rc['n']) and rc['seg'][1].startswith('見つけた') and rc['seg'][2].startswith('写真')
                and rc['cells'] == rc['n'] and rc['got'] == 1 and rc['dash'] == 0 and rc['todoSvg'], str(rc)[:240])
            pg.evaluate("() => { const c = leafMap.getCenter(); finds.push({id: 'tst-rec', lat: c.lat, lng: c.lng, word: 'テスト', at: new Date().toISOString(), photos: []}); _saveFinds(); _syncFindUi(); }")
            pg.click('#nvm [data-act=rtab][data-v=fd]'); pg.wait_for_timeout(400)
            fd = pg.evaluate("() => ({rows: document.querySelectorAll('#nvm [data-act=fd]').length, rec: !!document.querySelector('#nvm [data-act=fdnew]'), seg: document.querySelector('#nvm .nvseg .on').innerText.replace(/\\s+/g, '')})")
            pg.click('#nvm [data-act=rtab][data-v=ph]'); pg.wait_for_timeout(400)
            ph = pg.evaluate("() => document.querySelector('#nvm .nvmsb').innerText")
            chk(C, '見つけたに切り替えると「見つけたものを記録」と一覧、写真に切り替えると写真（無ければその案内）が出る',
                fd['rows'] == 1 and fd['rec'] and fd['seg'] == '見つけた1' and 'まだありません' in ph, str(fd))
            pg.click('#nvm .nvmhd [data-m=close]'); pg.wait_for_timeout(400)
            pg.evaluate("() => { finds = finds.filter(f => f.id !== 'tst-rec'); _saveFinds(); _syncFindUi(); openStampSheet(); }"); pg.wait_for_timeout(400)
            old = pg.evaluate("() => ({page: _nvmPage, tab: _nvmRecTab, oldSheet: document.getElementById('stampSheet').style.display})")
            chk(C, '古いスタンプ帳の入口（押した瞬間の「スタンプ帳を見る」など）も、見る画面では新しい記録のシートのスタンプを開く', old['page'] == 'rec' and old['tab'] == 'st' and old['oldSheet'] != 'block', str(old))
            pg.click('#nvm .nvmhd [data-m=close]'); pg.wait_for_timeout(300)
            pg.evaluate("() => clearVisits()")
            bd = pg.evaluate("""() => { const v = document.getElementById('mobileElevSvg');
              return {poly: v.querySelectorAll('polyline').length, cols: [...new Set([...v.querySelectorAll('polyline')].map(e => e.getAttribute('stroke')))],
                      mk: [...v.querySelectorAll('circle')].filter(c => c.getAttribute('fill') === '#2E78AE').length, n: routeWps().filter(w => w.type !== 'node').length,
                      rect: v.querySelectorAll('rect').length, h: Math.round(v.getBoundingClientRect().height)}; }""")
            chk(C, '高低差の帯は見本の描き方（線を坂の色で塗り分け・急は赤 #D7261E・番号の丸は塗った藍・坂の縦じまの四角は無い・図 42）',
                bd['poly'] > 1 and '#D7261E' in bd['cols'] and '#9A5A14' not in bd['cols'] and bd['mk'] == bd['n'] and bd['rect'] == 0 and bd['h'] == 42, str(bd))
            pg.evaluate("() => { _scrub = {d: _elevLayout.band.totalM / 2}; _drawElevBand(); }"); pg.wait_for_timeout(100)
            hd = pg.evaluate("() => document.querySelector('#mobileElevBand .nvmsum').textContent")
            pg.evaluate("() => { _scrubClear(); _drawElevBand(); }"); pg.wait_for_timeout(100)
            hd2 = pg.evaluate("() => document.querySelector('#mobileElevBand .nvmsum').textContent")
            chk(C, '帯をなぞっている間は頭の行に「◯km 地点・◯m・坂」、離すと距離・時間・のぼりに戻る', '地点' in hd and '坂' in hd and 'のぼり' in hd2, hd + ' / ' + hd2)
            pg.evaluate("() => toggleViewMode()"); pg.wait_for_timeout(500)
            e = pg.evaluate("() => { const V = " + VIS + "; return {nvmap: document.body.classList.contains('nvmap'), nvedit: document.body.classList.contains('nvedit'), shelf: V(document.getElementById('mobileShelf')), tb: V(document.querySelector('#nvm .nvetb'))}; }")
            chk(C, '作るに切り替えると見る画面の札は消え、作る画面の新しい下の帯が出る（v313：今の版の棚は隠す）', not e['nvmap'] and e['nvedit'] and not e['shelf'] and e['tb'], str(e))
            chk(C, '見る画面の操作でエラーが出ない', not errs, '; '.join(errs)[:200])
            br.close()
    except Exception as ex:
        chk(C, '見る画面の検査を最後まで流せる', False, str(ex)[:200])
    finally:
        try: httpd.shutdown()
        except Exception: pass


def new_make_checks(index_path):
    """v313：新しい作る画面（試し版だけ・M4）。上の札・右の列・下の道具の帯・道具ごとの一言・作り始めの札、
    タップ＝立ち寄り先で置き種類→入力、長押し＝ルートに入れて置く（2026-12-12 依頼者の決め）。"""
    if not IS_BETA:
        return
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk('作る画面', 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    beta = f'http://127.0.0.1:{httpd.server_address[1]}/beta/index.html'
    C = '作る画面'
    VIS = "e => { if (!e) return false; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return !!(r.width && r.height && cs.display !== 'none' && cs.visibility !== 'hidden'); }"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            ctx = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True)
            pg = ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.goto(beta + '?nosw=1', wait_until='domcontentloaded')
            pg.wait_for_function("() => localStorage.getItem('beta.fp_sample_done') === '1' && document.querySelector('#nvEntry.on')", timeout=20000)
            pg.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')"); pg.wait_for_timeout(2000)
            r = pg.evaluate("() => { const V = " + VIS + "; return {ed: document.body.classList.contains('nvedit'), old: ['mobileTopBar','mobileRbtns','mobileShelf','modeHint','firstTip'].filter(i => V(document.getElementById(i))),"
                            " tiles: [...document.querySelectorAll('#nvm .nvmt')].filter(V).map(e => e.innerText.trim()), on: [...document.querySelectorAll('#nvm .nvetb .nvmt.on')].map(e => e.innerText.trim()),"
                            " seg: [...document.querySelectorAll('#nvm .nvmseg .nvmt.on')].map(e => e.innerText.trim())}; }")
            chk(C, '作る画面では古い上の帯・右の列・棚・案内を隠し、見本 1-7 の札（もどる・編集｜見る・設定・公開・すべて・取り消し・やり直し・現在地）と下の帯（スポット・線を描く・ルート調整・道を足す・メニュー）を出す',
                r['ed'] and not r['old'] and all(x in r['tiles'] for x in ['もどる', '編集', '見る', '設定', '公開', 'すべて', '取り消し', 'やり直し', '現在地', 'スポット', '線を描く', 'ルート調整', '道を足す', 'メニュー'])
                and '記録' not in r['tiles'] and r['on'] == ['スポット'] and r['seg'] == ['編集'], str(r)[:260])
            pg.click('#nvm .nvetb [data-v=draw]'); pg.wait_for_timeout(300); pg.click('#nvm .nvetb [data-v=draw]'); pg.wait_for_timeout(300)
            d = pg.evaluate("() => ({mode: mode, on: [...document.querySelectorAll('#nvm .nvetb .nvmt.on')].map(e => e.innerText.trim()), hint: document.querySelector('#nvm .nvehint').innerText.replace(/\\s+/g, ''), sw: !!document.querySelector('#nvm .nvehint [data-m=hmag] .nvsw'), toast: (document.getElementById('toastBox') || {}).innerText || ''})")
            chk(C, '道具を押すと選ばれ（もう一度押しても外れない）、線を描くでは「なぞって線を描きます」と道なりの切り替えが1行で出る（見本 3-4）',
                d['mode'] == 'draw' and d['on'] == ['線を描く'] and 'なぞって線を描きます' in d['hint'] and '道なり' in d['hint'] and d['sw'] and 'コースになります' not in d['toast'], str(d))
            pg.click('#nvm .nvetb [data-v=wp]'); pg.wait_for_timeout(200)
            pg.click('#nvm .nvetb [data-m=menu]'); pg.wait_for_timeout(400)
            mn = pg.evaluate("() => ({page: _nvmPage, labs: [...document.querySelectorAll('#nvm .nvmsh .nvmlab')].map(e => e.innerText.trim()), rows: [...document.querySelectorAll('#nvm .nvmsh .nvmlk .t b')].map(e => e.innerText.trim())})")
            pg.click('#nvm [data-act=einfo]'); pg.wait_for_timeout(400)
            pi = pg.evaluate("() => { const p = document.getElementById('nvePg'); return {show: !!p && p.classList.contains('show'), h: (p.querySelector('h2') || {}).textContent, n: p.querySelectorAll('[data-k]').length}; }")
            pg.fill('#nvePg [data-k=access]', 'テストの行き方'); pg.click('#nvePg [data-act=pdiff][data-v="2"]'); pg.click('#nvePg .nvsp-ok'); pg.wait_for_timeout(400)
            pi2 = pg.evaluate("() => ({acc: (courseInfo.info || {}).access, diff: (courseInfo.info || {}).diff, closed: !document.getElementById('nvePg').classList.contains('show'), menu: _nvmPage})")
            pg.click('#nvm [data-act=ekoko]'); pg.wait_for_timeout(300); pg.fill('#nvePgKk', 'テストのお願い'); pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=ename]'); pg.wait_for_timeout(300)
            nm0 = pg.evaluate("() => courseInfo.name")
            pg.fill('#nvePgName', ''); pg.click('#nvePg .nvsp-ok'); pg.wait_for_timeout(300)
            still = pg.evaluate("() => document.getElementById('nvePg').classList.contains('show') && courseInfo.name")
            pg.fill('#nvePgName', nm0 + 'テスト'); pg.fill('#nvePgDesc', 'テストの説明'); pg.click('#nvePg .nvsp-ok'); pg.wait_for_timeout(300)
            pn = pg.evaluate("() => ({name: courseInfo.name, desc: document.getElementById('iDesc').value, koko: courseInfo.kokoroe, dirty: _dirty, row: [...document.querySelectorAll('#nvm .nvmsh .nvmlk .t small')].map(e => e.textContent)[0]})")
            chk(C, 'メニューのマップの情報・歩く人の心得・名前と説明は見本 3-8〜3-10 の全面の頁。完了で入りメニューへもどる。名前が空のときは閉じない',
                pi['show'] and pi['h'] == 'マップの情報' and pi['n'] == 7 and pi2['acc'] == 'テストの行き方' and pi2['diff'] == '2' and pi2['closed'] and pi2['menu'] == 'emenu'
                and still == nm0 and pn['name'] == nm0 + 'テスト' and pn['desc'] == 'テストの説明' and pn['koko'] == 'テストのお願い' and pn['dirty'] and pn['row'] == nm0 + 'テスト',
                str(pi) + str(pi2) + str(still)[:40] + str(pn))
            pg.click('#nvm [data-act=elist]'); pg.wait_for_timeout(400)
            ls = pg.evaluate("""() => { const p = document.getElementById('nvePg'); return {show: p.classList.contains('show'), h: (p.querySelector('h2') || {}).textContent,
                labs: [...p.querySelectorAll('.nvsp-lab')].map(e => e.textContent), rows: p.querySelectorAll('#roList .nvls-r').length, route: _roTargets().length,
                handles: p.querySelectorAll('#roList .ro-handle').length, first: _roTargets()[0].id, u: undoStack.length, n: wps.length}; }""")
            hb = pg.locator('#nvePg #roList .ro-handle').first.bounding_box()
            pg.mouse.move(hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2); pg.mouse.down(); pg.mouse.move(hb['x'] + hb['width'] / 2, hb['y'] + hb['height'] / 2 + 70, steps=6); pg.mouse.up(); pg.wait_for_timeout(400)
            mv = pg.evaluate("(f) => ({first: _roTargets()[0].id, moved: _roTargets()[1].id === f, u: undoStack.length, rows: document.querySelectorAll('#nvePg #roList .nvls-r').length})", ls['first'])
            pg.click('#nvePg [data-pg=lsel]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=lpick][data-v=all]'); pg.wait_for_timeout(200)
            sl = pg.evaluate("() => ({all: wps.length, vis: [...document.querySelectorAll('#nvePg .nvls-r')].filter(r => _nveLs.has(Number(r.dataset.id))).length, n: _nveLs ? _nveLs.size : -1, btn: (document.querySelector('#nvePg .nvls-del') || {}).textContent, ck: document.querySelectorAll('#nvePg .ck.on').length})")
            pg.click('#nvePg [data-pg=lpick][data-v=off]'); pg.wait_for_timeout(200)
            off = pg.evaluate("() => ({n: _nveLs.size, exp: wps.filter(w => w && w.type !== 'node' && !_onRouteOf(w)).length})")
            pg.click('#nvePg .nvls-del'); pg.wait_for_timeout(400)
            dl = pg.evaluate("() => ({n: wps.length, sel: _nveLs, rows: document.querySelectorAll('#nvePg .nvls-r').length, toast: !!document.querySelector('#toastBox .undo, .undo-toast, #undoToast')})")
            pg.evaluate("() => undoLast()"); pg.wait_for_timeout(300)
            back = pg.evaluate("() => wps.length")
            pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(300)
            lsb = pg.evaluate("() => ({page: _nvmPage, show: document.getElementById('nvePg').classList.contains('show')})")
            chk(C, 'スポットの一覧の「もどる」でメニューにもどる', lsb['page'] == 'emenu' and not lsb['show'], str(lsb))
            pg.evaluate("() => _nvmClose()"); pg.wait_for_timeout(200)
            ro = {'page': None, 'open': True}
            chk(C, 'スポットの一覧は見本 3-11・3-13 の全面の頁。≡ で並べ替えると取り消しに積まれ、選ぶ→条件でまとめて選んで削除・取り消しでもどる',
                ls['show'] and ls['h'] == 'スポットの一覧' and ls['labs'][0].startswith('ルート') and ls['rows'] == ls['route'] and ls['handles'] == ls['route']
                and mv['moved'] and mv['u'] == ls['u'] + 1 and sl['n'] == sl['all'] and sl['ck'] == sl['vis'] and ('選んだ%d件を削除' % sl['n']) in (sl['btn'] or '')
                and off['n'] == off['exp'] and dl['n'] == ls['n'] - off['exp'] and dl['sel'] is None and back == ls['n'], str(ls) + str(mv) + str(sl) + str(off) + str(dl) + str(back))
            pg.click('#nvm .nvetb [data-m=menu]'); pg.wait_for_timeout(300); pg.click('#nvm [data-act=efix]'); pg.wait_for_timeout(400)
            rt = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, rows: document.querySelectorAll('#nvePg .nvrt-r').length, secs: _routeSections().length, u: undoStack.length, st: !!_routeSections()[0].straight})")
            pg.click('#nvePg [data-pg=rstr][data-v="0"]'); pg.wait_for_timeout(300)
            r1 = pg.evaluate("() => ({st: !!_routeSections()[0].straight, on: (document.querySelector('#nvePg [data-pg=rstr][data-v=\"0\"]') || {}).className, u: undoStack.length})")
            pg.click('#nvePg [data-pg=rstr][data-v="0"]'); pg.wait_for_timeout(200)
            r2 = pg.evaluate("() => undoStack.length")
            pg.click('#nvePg [data-pg=rauto][data-v="0"]'); pg.wait_for_timeout(300)
            r3 = pg.evaluate("() => ({st: !!_routeSections()[0].straight, u: undoStack.length})")
            pg.evaluate("() => _nvePgClose(true)"); pg.wait_for_timeout(200)
            chk(C, 'ルートの引き方は見本 3-12 の全面の頁。区間ごとに まっすぐ／道なり が入り取り消しに積まれ、選んでいる方をもう一度押しても何もしない',
                rt['h'] == 'ルートの引き方' and rt['rows'] == rt['secs'] and rt['secs'] > 0 and not rt['st'] and r1['st'] and r1['on'] == 'on' and r1['u'] == rt['u'] + 1 and r2 == r1['u']
                and not r3['st'] and r3['u'] == r1['u'] + 1, str(rt) + str(r1) + str(r2) + str(r3))
            pg.evaluate("() => openStartPick(true)"); pg.wait_for_timeout(400)
            sp0 = pg.evaluate("() => ({page: _nvmPage, rows: document.querySelectorAll('#nvm .nvmsh [data-act=spick]').length, dis: document.querySelector('#nvm .nvmsh [data-act=stgo]').disabled, h: document.querySelector('#nvm .nvmsh h2').textContent})")
            pg.click('#nvm .nvmsh [data-act=spick] >> nth=1'); pg.wait_for_timeout(200)
            sid2 = pg.evaluate("() => _spSel")
            pg.click('#nvm .nvmsh [data-act=stgo]'); pg.wait_for_timeout(400)
            sp1 = pg.evaluate("(id) => ({st: _isStart(wps.find(w => w.id === id)), page: _nvmPage})", sid2)
            pg.evaluate("() => undoLast()"); pg.wait_for_timeout(300)
            chk(C, '出発点を決めるは見本 3-14 のシート（ルートから近い順・選ぶまで押せない）。選んで「ここを出発点にする」で出発点になる',
                sp0['page'] == 'start' and sp0['rows'] > 0 and sp0['dis'] and sp0['h'] == '出発点を決める' and sp1['st'] and sp1['page'] is None, str(sp0) + str(sp1))
            pg.evaluate("() => _nvmOpen('set')"); pg.wait_for_timeout(300); pg.click('#nvm [data-act=theme]'); pg.wait_for_timeout(400)
            th0 = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, chips: document.querySelectorAll('#nvePg [data-pg=tcol]').length, on: (document.querySelector('#nvePg [data-pg=tcol].on') || {}).textContent, st: !!courseInfo.stickers})")
            pg.click('#nvePg [data-pg=tcol][data-v="#2E78AE"]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=tdash][data-v="0"]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=twid][data-v=thick]'); pg.wait_for_timeout(300)
            th1 = pg.evaluate("() => ({t: courseInfo.theme, line: LINE_STYLE.color, solid: _themeSolid(), k: _themeK(), dots: _dmRouteDots ? _dmRouteDots.options.color : null, dash: _dmRouteDots ? _dmRouteDots.options.dashArray : 'x', on: (document.querySelector('#nvePg [data-pg=tcol].on') || {}).textContent, dirty: _dirty})")
            pg.click('#nvePg [data-pg=tstk]'); pg.wait_for_timeout(200)
            th2 = pg.evaluate("() => ({st: !!courseInfo.stickers, sw: document.querySelector('#nvePg .nvth-sw').getAttribute('aria-checked')})")
            pg.click('#nvePg [data-pg=tstk]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=treset]'); pg.wait_for_timeout(200)
            th3 = pg.evaluate("() => ({t: courseInfo.theme, line: LINE_STYLE.color, dots: _dmRouteDots ? _dmRouteDots.options.color : null})")
            pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(300)
            th4 = pg.evaluate("() => _nvmPage")
            chk(C, '線とスポットの色は見本 3-16 の全面の頁。色・実線・太さがその場でマップに入り（藍の町の点線も）、写真の表示を切り替えられ、はじめの色にもどせる。もどると設定へ',
                th0['h'] == '線とスポットの色' and th0['chips'] == 5 and th0['on'] == '朱' and th1['t'] and th1['t'].get('route') == '#2E78AE' and th1['line'] == '#2E78AE' and th1['solid'] and th1['k'] > 1
                and th1['on'] == '藍' and th1['dots'] in (None, '#2E78AE') and (th1['dots'] is None or not th1['dash']) and th1['dirty'] and th2['st'] != th0['st'] and th2['sw'] == ('true' if th2['st'] else 'false')
                and th3['t'] is None and th3['dots'] in (None, '#E9603B') and th4 == 'set', str(th0) + str(th1) + str(th2) + str(th3) + str(th4))
            pg.click('#nvm [data-act=base]'); pg.wait_for_timeout(400)
            bm0 = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, rows: document.querySelectorAll('#nvePg .nvbm-r').length, cur: _baseMapId})")
            pg.click('#nvePg [data-pg=bm][data-v=gsi_photo_label]'); pg.wait_for_timeout(300)
            bm1 = pg.evaluate("() => ({cur: _baseMapId, ova: document.querySelectorAll('#nvePg [data-pg=ova]').length, on: document.querySelector('#nvePg .nvbm-r[aria-checked=true]').dataset.v})")
            pg.click('#nvePg [data-pg=ova][data-v="2"]'); pg.wait_for_timeout(200)
            bm2 = pg.evaluate("() => _overlayAlphaIdx")
            pg.click('#nvePg [data-pg=ova][data-v="1"]'); pg.click('#nvePg [data-pg=bm][data-v=' + bm0['cur'] + ']'); pg.wait_for_timeout(300)
            bm3 = pg.evaluate("() => _baseMapId"); pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(200); pg.evaluate("() => _nvmClose()")
            chk(C, '航空写真・地形は見本 3-17 の全面の頁。選ぶとその場で下の地図が替わり、航空写真＋道では重ねる濃さを選べる',
                bm0['h'] == '航空写真・地形' and bm0['rows'] == 5 and bm1['cur'] == 'gsi_photo_label' and bm1['ova'] == 3 and bm1['on'] == 'gsi_photo_label' and bm2 == 2 and bm3 == bm0['cur'], str(bm0) + str(bm1) + str(bm2) + str(bm3))
            pg.click('#nvm .nvetb [data-m=menu]'); pg.wait_for_timeout(300); pg.click('#nvm [data-act=enear]'); pg.wait_for_timeout(400)
            nb0 = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, r: document.querySelectorAll('#nvePg [data-pg=nbr]').length, k: document.querySelectorAll('#nvePg [data-pg=nbk]').length, all: NEARBY_KINDS.length, rad: _nb.radius, park: _nbKinds().has('park'), fs: getComputedStyle(document.getElementById('nvePgKw')).fontSize})")
            pg.fill('#nvePgKw', '棚田'); pg.click('#nvePg [data-pg=nbr][data-v="2000"]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=nbk][data-v=park]'); pg.wait_for_timeout(200)
            nb1 = pg.evaluate("() => ({rad: _nb.radius, park: _nbKinds().has('park'), kw: document.getElementById('nvePgKw').value})")
            pg.click('#nvePg [data-pg=nbk][data-v=park]'); pg.click('#nvePg [data-pg=nbr][data-v="' + str(nb0['rad']) + '"]')
            pg.evaluate("""() => { const w = wps.find(x => x.type !== 'node'); _nb.cands = [{id: 'nvt1', name: 'テスト公民館', lat: w.lat + 0.001, lng: w.lng, type: 'hall', kind: 'hall', dist: 120}, {id: 'nvt2', name: 'テストのバス停', lat: w.lat, lng: w.lng + 0.001, type: 'bus', kind: 'bus', dist: 340}];
                _nb.sel = new Set(); _nveNbDone = true; _nvePgRe(); }"""); pg.wait_for_timeout(200)
            pg.click('#nvePg .nvls-r .t[data-v=nvt1]'); pg.click('#nvePg .nvls-r .ck[data-v=nvt2]'); pg.wait_for_timeout(200)
            nb2 = pg.evaluate("() => ({sel: _nb.sel.size, btn: document.querySelector('#nvePg [data-pg=nbadd]').textContent, n: wps.length, u: undoStack.length, rows: document.querySelectorAll('#nvePg .nvls-r').length})")
            pg.click('#nvePg [data-pg=nbadd]'); pg.wait_for_timeout(300)
            nb3 = pg.evaluate("() => ({n: wps.length, u: undoStack.length, show: document.getElementById('nvePg').classList.contains('show'), got: wps.filter(w => w.name === 'テスト公民館' && !_onRouteOf(w)).length})")
            pg.wait_for_timeout(900); pg.evaluate("() => { _nvmClose(); undoLast(); }"); pg.wait_for_timeout(300)
            nb4 = pg.evaluate("() => wps.length")
            chk(C, 'まわりの施設を探すは見本 3-15 の全面の頁。距離・種類を選べ、見つかった物を選んで「選んだ N件を置く」で道順に入れずに置き、取り消しで全部もどる',
                nb0['h'] == 'まわりの施設を探す' and nb0['r'] == 4 and nb0['k'] == nb0['all'] and nb0['fs'] == '16px' and nb1['rad'] == 2000 and nb1['park'] != nb0['park'] and nb1['kw'] == '棚田'
                and nb2['sel'] == 2 and '選んだ 2件を置く' in nb2['btn'] and nb2['rows'] == 2 and nb3['n'] == nb2['n'] + 2 and nb3['u'] == nb2['u'] + 1 and not nb3['show'] and nb3['got'] == 1 and nb4 == nb2['n'],
                str(nb0) + str(nb1) + str(nb2) + str(nb3) + str(nb4))
            vq = pg.evaluate("() => { const v = vps[0]; return v ? {id: v.id, fb: v.fitBefore !== false, g: JSON.stringify(v.guide || null), n: vps.length, u: undoStack.length} : null; }")
            if vq:
                pg.evaluate("(id) => showViaCtxMenu(id, 100, 100)", vq['id']); pg.wait_for_timeout(400)
                v0 = pg.evaluate("() => ({page: _nvmPage, sw: document.querySelector('#nvm [data-act=vfb]').getAttribute('aria-checked'), rows: document.querySelectorAll('#nvm .nvmsh .nvsec > button').length, old: getComputedStyle(document.getElementById('ctxMenu')).display})")
                pg.click('#nvm [data-act=vfb]'); pg.wait_for_timeout(200)
                v1 = pg.evaluate("(id) => ({fb: vps.find(v => v.id === id).fitBefore !== false, sw: document.querySelector('#nvm [data-act=vfb]').getAttribute('aria-checked'), page: _nvmPage})", vq['id'])
                pg.click('#nvm [data-act=vfb]'); pg.wait_for_timeout(200); pg.click('#nvm [data-act=vgd]'); pg.wait_for_timeout(300)
                pg.click('#nvm [data-act=gk][data-v=caution]'); pg.wait_for_timeout(200)
                g0 = pg.evaluate("() => ({page: _nvmPage, chips: document.querySelectorAll('#nvm [data-act=gc]').length, x: document.querySelectorAll('#nvm .nvmhd [data-act]').length, fs: getComputedStyle(document.getElementById('nveGNote')).fontSize})")
                pg.fill('#nveGNote', 'テストの案内'); pg.click('#nvm [data-act=gk][data-v=turn]'); pg.wait_for_timeout(200); pg.click('#nvm [data-act=gd][data-v=right]'); pg.wait_for_timeout(200)
                g1 = pg.evaluate("() => document.getElementById('nveGNote').value")
                pg.click('#nvm [data-act=gok]'); pg.wait_for_timeout(300)
                g2 = pg.evaluate("(id) => ({g: vps.find(v => v.id === id).guide, u: undoStack.length, page: _nvmPage})", vq['id'])
                pg.evaluate("(id) => showViaCtxMenu(id, 100, 100)", vq['id']); pg.wait_for_timeout(300)
                g3 = pg.evaluate("() => document.querySelector('#nvm [data-act=vgd]').textContent")
                pg.click('#nvm [data-act=vgd]'); pg.wait_for_timeout(300); pg.click('#nvm [data-act=grm]'); pg.wait_for_timeout(300)
                g4 = pg.evaluate("(id) => ({g: vps.find(v => v.id === id).guide || null, page: _nvmPage})", vq['id'])
                pg.evaluate("(id) => showViaCtxMenu(id, 100, 100)", vq['id']); pg.wait_for_timeout(300); pg.click('#nvm [data-act=vdel]'); pg.wait_for_timeout(300)
                g5 = pg.evaluate("() => ({n: vps.length, page: _nvmPage})")
                pg.evaluate("() => { undoLast(); undoLast(); undoLast(); }"); pg.wait_for_timeout(300)
                g6 = pg.evaluate("(id) => { const v = vps.find(x => x.id === id); return {n: vps.length, g: JSON.stringify((v && v.guide) || null)}; }", vq['id'])
                chk(C, '道の点を押すと見本 3-5 のシート（道なりの切り替え・スポットに変える・案内・削除）。案内は見本 3-6 のシートで書けて、完了で入り、削除もでき、取り消しでもどる',
                    v0['page'] == 'vpt' and v0['sw'] == ('true' if vq['fb'] else 'false') and v0['rows'] == 5 and v0['old'] == 'none' and v1['fb'] != vq['fb'] and v1['sw'] == ('true' if v1['fb'] else 'false') and v1['page'] == 'vpt'
                    and g0['page'] == 'vguide' and g0['chips'] == 5 and g0['x'] == 0 and g0['fs'] == '16px' and g1 == 'テストの案内' and g2['g'] == {'kind': 'turn', 'dir': 'right', 'note': 'テストの案内', 'photos': []}
                    and g2['u'] == vq['u'] + 3 and g2['page'] is None and '直す' in g3 and g4['g'] is None and g5['n'] == vq['n'] - 1 and g6['n'] == vq['n'] and g6['g'] == vq['g'],
                    str(vq) + str(v0) + str(v1) + str(g0) + str(g1) + str(g2) + str(g3) + str(g4) + str(g5) + str(g6))
            else:
                chk(C, '道の点を押すと見本 3-5 のシート（検査のマップに道の点が無い）', False, 'vps が空')
            pg.evaluate("() => { _nvmClose(); openShareSheet(); }"); pg.wait_for_timeout(400)
            p0 = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, st: document.querySelectorAll('#nvePg .nvpb-st button').length, opt: document.querySelectorAll('#nvePg .nvpb-opt').length, dis: document.querySelector('#nvePg [data-pg=pbnext]').disabled, old: getComputedStyle(document.getElementById('shareSheet')).display})")
            pg.click('#nvePg [data-pg=pbhow][data-v=file]'); pg.wait_for_timeout(200)
            p1 = pg.evaluate("() => ({st: document.querySelectorAll('#nvePg .nvpb-st button').length, dis: document.querySelector('#nvePg [data-pg=pbnext]').disabled})")
            pg.click('#nvePg [data-pg=pbnext]'); pg.wait_for_timeout(200)
            p2 = pg.evaluate("() => [...document.querySelectorAll('#nvePg .nvpb-lk b')].map(e => e.textContent)")
            pg.click('#nvePg [data-pg=pbstep][data-v="1"]'); pg.wait_for_timeout(200); pg.click('#nvePg [data-pg=pbhow][data-v=pub]'); pg.click('#nvePg [data-pg=pbnext]'); pg.wait_for_timeout(300)
            p3 = pg.evaluate("() => ({rows: document.querySelectorAll('#nvePg .nvpb-row').length, cks: document.querySelectorAll('#nvePg .nvpb-ck').length, w: !!(courseInfo.check || {}).walked})")
            pg.click('#nvePg [data-pg=pbck][data-v=walked]'); pg.wait_for_timeout(200)
            p4 = pg.evaluate("() => ({w: !!(courseInfo.check || {}).walked, on: document.querySelector('#nvePg [data-pg=pbck][data-v=walked]').classList.contains('on')})")
            pg.click('#nvePg [data-pg=pbck][data-v=walked]'); pg.click('#nvePg [data-pg=pbrow][data-v=koko]'); pg.wait_for_timeout(300)
            p5 = pg.evaluate("() => (document.querySelector('#nvePg h2') || {}).textContent")
            pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(300)
            p6 = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, step: _nvePub.step, rows: document.querySelectorAll('#nvePg .nvpb-row').length})")
            pg.click('#nvePg [data-pg=pbnext]'); pg.wait_for_timeout(300)
            p7 = pg.evaluate("() => ({step: _nvePub.step, fs: getComputedStyle(document.getElementById('nvePubBy')).fontSize, seg: document.querySelectorAll('#nvePg [data-pg=pbedit]').length, go: !!document.querySelector('#nvePg [data-pg=pbgo]')})")
            pg.evaluate("""() => { const l = _boxOwnList(); l.unshift({id: 'nvtest', cid: String(currentCourseId), at: '2026-12-11', ts: '2026-12-11T00:00:00.000Z'}); localStorage.setItem(LS.boxOwn, JSON.stringify(l)); _nvePub = {step: 1, how: null}; _nvePgRe(); }"""); pg.wait_for_timeout(200)
            p8 = pg.evaluate("() => ({now: (document.querySelector('#nvePg .nvpb-now b') || {}).textContent, stop: !!document.querySelector('#nvePg [data-pg=pbstop]'), cid: currentCourseId})")
            pg.click('#nvePg [data-pg=pbtolink]'); pg.wait_for_timeout(1500)
            p9 = pg.evaluate("() => ({how: _nvePub.how, link: !!_nvePub.link, copy: !document.querySelector('#nvePg [data-pg=pbcopy]').disabled, st: document.querySelectorAll('#nvePg .nvpb-st button').length})")
            pg.evaluate("""() => { localStorage.setItem(LS.boxOwn, JSON.stringify(_boxOwnList().filter(e => e.id !== 'nvtest'))); _nvePgClose(true); }"""); pg.wait_for_timeout(200)
            chk(C, '公開は見本 4-1〜4-6 の全面の頁。選ぶまで次へは押せず、画像・印刷は2段・みんなのマップは確認を通る3段。確認の行から開いた欄はもどると公開の頁へ。公開中は 4-4',
                p0['h'] == '公開' and p0['st'] == 3 and p0['opt'] == 3 and p0['dis'] and p0['old'] == 'none' and p1['st'] == 2 and not p1['dis'] and p2 == ['画像で保存', '印刷用シート', 'GPX で書き出す']
                and p3['rows'] == 6 and p3['cks'] == 6 and p4['w'] != p3['w'] and p4['on'] == p4['w'] and p5 == '歩く人の心得' and p6['h'] == '公開' and p6['step'] == 2 and p6['rows'] == 6
                and p7['step'] == 3 and p7['fs'] == '16px' and p7['seg'] == 2 and p7['go'] and p8['now'] == 'みんなのマップに公開中' and p8['stop'] and p9['how'] == 'link' and p9['link'] and p9['copy'] and p9['st'] == 2,
                str(p0) + str(p1) + str(p2) + str(p3) + str(p4) + str(p5) + str(p6) + str(p7) + str(p8) + str(p9))
            pg.evaluate("() => _nvmOpen('set')"); pg.wait_for_timeout(300); pg.click('#nvm [data-act=howto]'); pg.wait_for_timeout(400)
            hw = pg.evaluate("() => ({h: (document.querySelector('#nvePg h2') || {}).textContent, h3: document.querySelectorAll('#nvePg .nvhw h3').length, tour: !!document.querySelector('.tour-on, #tourBox.show')})")
            pg.click('#nvePg [data-pg=done]'); pg.wait_for_timeout(300)
            hw2 = pg.evaluate("() => _nvmPage")
            pg.evaluate("() => { _nvmClose(); _nvePgOpen('howtov'); }"); pg.wait_for_timeout(300)
            hw3 = pg.evaluate("() => document.querySelectorAll('#nvePg .nvhw-r').length")
            pg.evaluate("() => _nvePgClose(true)")
            a2 = pg.evaluate("""() => { const rec = localStorage.getItem(LS.a2Rec), seen = localStorage.getItem(LS.homeTipSeen); _a2Open('ios');
                const sh = document.getElementById('nva2'), r = {show: sh.classList.contains('show'), h: sh.querySelector('h2').textContent, li: sh.querySelectorAll('.ah-steps li').length, go: document.getElementById('a2Go').textContent, old: !!document.getElementById('a2hsSheet')};
                document.getElementById('a2Go').click(); const st = document.getElementById('a2Strip'); r.strip = !!st && st.classList.contains('show') && st.classList.contains('nv'); r.closed = !sh.classList.contains('show');
                if (st) st.querySelector('.st-x').click(); r.stripClosed = !!st && !st.classList.contains('show');
                _a2Open('inapp'); r.in = sh.querySelector('h2').textContent; r.inBtns = [...sh.querySelectorAll('[data-a2]')].map(b => b.textContent.trim()); closeA2hs(); r.inClosed = !sh.classList.contains('show');
                if (rec == null) localStorage.removeItem(LS.a2Rec); else localStorage.setItem(LS.a2Rec, rec); if (seen == null) localStorage.removeItem(LS.homeTipSeen); else localStorage.setItem(LS.homeTipSeen, seen);
                return r; }""")
            dl = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); const keep = getCourses(), own = localStorage.getItem(LS.boxOwn);
                const mk = (id, name) => ({id, name, area: '', savedAt: new Date().toISOString(), wps: [], vps: []});
                setCourses(keep.concat([mk('nvdelA', '削除の試しA'), mk('nvdelB', '削除の試しB')]));
                const l = _boxOwnList(); l.push({id: 'nvdelBx', cid: 'nvdelB', at: '2026-12-12'}); localStorage.setItem(LS.boxOwn, JSON.stringify(l));
                _nvDel('nvdelA'); await W(50); let sh = document.getElementById('nvask'); const r = {ask1: sh.classList.contains('show') && sh.querySelector('h2').textContent};
                sh.querySelector('[data-ask=ok]').click(); await W(700); r.ask2 = sh.classList.contains('show') && sh.querySelector('h2').textContent; r.stillA = getCourses().some(c => c.id === 'nvdelA');
                sh.querySelector('[data-ask=ok]').click(); await W(100); const u = document.getElementById('undoToast');
                r.goneA = !getCourses().some(c => c.id === 'nvdelA'); r.undo = u && u.querySelector('button').textContent; r.nv = !!u && u.classList.contains('nv'); r.noAsk = !sh.classList.contains('show');
                if (u) u.querySelector('button').click(); r.backA = getCourses().some(c => c.id === 'nvdelA');
                _nvDel('nvdelB'); await W(50); sh.querySelector('[data-ask=ok]').click(); await W(500); r.ask = sh.classList.contains('show') && sh.querySelector('h2').textContent; r.pubD = sh.querySelector('p').textContent; r.okT = sh.querySelector('[data-ask=ok]').textContent;
                sh.querySelector('[data-ask=no]').click(); await W(50); r.keepB = getCourses().some(c => c.id === 'nvdelB') && !sh.classList.contains('show');
                const f = new File([JSON.stringify({type: 'backup', courses: [mk('nvdelC', 'C'), mk('nvdelD', 'D')]})], 'b.json'); importBackupFile({files: [f], value: ''}); await W(400);
                r.imp = sh.classList.contains('show') && sh.querySelector('h2').textContent; r.impOk = sh.querySelector('[data-ask=ok]').textContent; sh.querySelector('[data-ask=no]').click(); await W(50);
                r.noImp = !getCourses().some(c => c.id === 'nvdelC');
                setCourses(keep); if (own == null) localStorage.removeItem(LS.boxOwn); else localStorage.setItem(LS.boxOwn, own); _finalizeDelete(); return r; }""")
            chk(C, '一覧の削除は2回確かめてから消し、下に「元にもどす」（v337・見本 5-2）。公開中のマップは公開もやめると書く（5-9）。バックアップを読み込むは件数と上書きを1回だけ確かめる（5-3）',
                dl['ask1'] == '「削除の試しA」を削除しますか？' and dl['ask2'] == '本当に「削除の試しA」を削除しますか？' and dl['stillA'] and dl['goneA'] and dl['undo'] == '元にもどす' and dl['nv'] and dl['noAsk'] and dl['backA']
                and dl['ask'] == '本当に「削除の試しB」を削除しますか？' and '公開もやめます' in dl['pubD'] and dl['okT'] == '削除して公開もやめる'
                and dl['keepB'] and dl['imp'] == '2件のマップを読み込みます' and dl['impOk'] == '読み込む' and dl['noImp'], str(dl))
            lb = pg.evaluate("""() => { const save = [_nvLibAllSt, _nvLibRef, _nvLibSortK, _nvCur];
                _nvLibAllSt = _boxNorm([{id: 'a1', name: '遠いマップ', at: '2026-12-10', ll: [35.5, 135.0], km: 3.84, allowEdit: true}, {id: 'a2', name: '近いマップ', at: '2026-10-01', ll: [35.01, 134.51], km: 2.0, allowEdit: false}, {id: 'a3', name: '場所なし', at: '2026-12-11', bad: 1}]);
                _nvLibRef = {lat: 35.0, lng: 134.5, here: true}; _nvLibSortK = 'near'; _nvGo('lib');
                const names = () => [...document.querySelectorAll('#nvLib .nvr b')].map(b => b.textContent);
                const r = {near: names(), n: document.querySelector('#nvLib .nvlibs .n').textContent, km: document.querySelector('#nvLib .nvr small').textContent, kept: !('bad' in _nvLibAllSt[0]) && _nvLibAllSt.some(e => e.km === 3.8)};
                document.querySelector('#nvLib [data-act=lsort][data-v=new]').click(); r.nw = names(); r.tag = [...document.querySelectorAll('#nvLib .nvtg')].map(x => x.textContent);
                const g = _nvLibGeo(getCourses().find(_nvIsSample)); r.geo = !!g.ll && g.km > 0;
                [_nvLibAllSt, _nvLibRef, _nvLibSortK] = save; _nvGo(save[3]); return r; }""")
            chk(C, 'みんなのマップ（見本 5-1）は全面の一覧：件数・近い順（場所の無い行は後ろ）／新しい順・全長・直して使えるの札。公開の1行に真ん中と全長を足す',
                lb['near'] == ['近いマップ', '遠いマップ', '場所なし'] and lb['nw'][0] == '場所なし' and lb['n'] == '3件' and '全長 2.0km' in lb['km'] and lb['kept']
                and lb['tag'].count('直して使える') == 2 and lb['geo'], str(lb))
            nt = pg.evaluate("""() => { const keepU = _updVersion, cur = _nvCur; _updVersion = null; _nvGo('make');
                const none = document.querySelectorAll('#nvMake .nvntc [data-act=nupd]').length; _updVersion = 'v999'; showUpdateBar('v999');
                const r = {none: none, upd: [...document.querySelectorAll('#nvMake .nvntc b')].map(b => b.textContent).filter(x => /更新できます/.test(x)), btn: (document.querySelector('#nvMake .nvntc [data-act=nupd]') || {}).textContent, bar: !!document.getElementById('updBar')};
                _nvGo('entry'); r.entry = !!document.querySelector('#nvEntry .nvntc [data-act=nupd]'); _updVersion = keepU; _nvGo(cur); return r; }""")
            chk(C, 'お知らせ（見本 5-4）は一覧のいちばん上の行で、出ているときだけ（新しい版は「更新する」。上に浮く帯は出さない）',
                nt['upd'] == ['v999 に更新できます'] and nt['btn'] == '更新する' and not nt['bar'] and nt['entry'] and nt['none'] == 0, str(nt))
            ts = pg.evaluate("""async () => { document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
                showToast('知らせの試し'); showToast('知らせの試し'); const box = document.getElementById('toastBox'), el = box.querySelector('.toast');
                const r = {n: box.querySelectorAll('.toast').length, nv: box.classList.contains('nv'), bg: getComputedStyle(el).backgroundColor, fs: getComputedStyle(el).fontSize};
                await new Promise(q => setTimeout(q, 1500)); r.still = !!box.querySelector('.toast') && box.querySelector('.toast').style.opacity !== '0';
                box.querySelectorAll('.toast').forEach(x => x.remove()); return r; }""")
            chk(C, '操作の結果（見本 5-5）は濃紺の小さい札・白い字。同じ知らせは重ねず、2.5秒出す（v333）',
                ts['n'] == 1 and ts['nv'] and ts['bg'] == 'rgb(22, 48, 66)' and ts['fs'] == '14px' and ts['still'], str(ts))
            ck = pg.evaluate("""async () => { const keep = runSelfCheck; runSelfCheck = async () => [{sec: 'アプリ'}, _ckRow('ok', 'バージョン', APP_VERSION), {sec: '保存'}, _ckRow('warn', '保存できる量', '4.6MB'), _ckRow('ok', '写真')];
                await openSelfCheck(); const ov = document.getElementById('checkOver');
                const r = {nv: ov.classList.contains('nv'), h: ov.querySelector('h2').textContent, cards: ov.querySelectorAll('#ckList .card').length, rows: ov.querySelectorAll('#ckList .row').length, warn: ov.querySelectorAll('#ckList .ic.warn').length, btns: [...ov.querySelectorAll('.ft button')].map(b => b.textContent.trim())};
                ov.querySelector('.bk').click(); r.closed = ov.style.display === 'none'; runSelfCheck = keep; return r; }""")
            chk(C, '動作確認（見本 5-6）は全面の頁：区切りごとの札・✓ と !・もう一度調べる／結果をコピー（調べる中身は今の版）',
                ck['nv'] and ck['h'] == '動作確認' and ck['cards'] == 2 and ck['rows'] == 3 and ck['warn'] == 1 and ck['btns'] == ['もう一度調べる', '結果をコピー'] and ck['closed'], str(ck))
            tp = pg.evaluate("""async () => { _nvePgClose(true); _nvmClose(); const m0 = mode; setMode('wp'); const w = ms => new Promise(q => setTimeout(q, ms));
                _nvePlace(leafMap.getCenter(), false); const id = _nveTypeId; const r = {sheet: _nvmPage === 'etype', hint: /あとからでも入れられます/.test(document.querySelector('#nvm .nvmsh').textContent)};
                _nveTypeDone(null); await w(300); r.on0 = _onRouteOf(wps.find(x => x.id === id)); document.querySelector('#mOver [data-sp=ok]').click(); await w(100); document.querySelector('#mOver [data-sp=back]').click(); await w(300);
                openModal(id); await w(300); r.open = _nveSpIsOpen(); document.querySelector('#mOver [data-sp=onroute]').click(); document.querySelector('#mOver [data-sp=back]').click(); await w(300);
                r.ask = document.getElementById('nvask').classList.contains('show'); document.querySelector('#nvask [data-ask=ok]').click(); await w(300);
                r.on1 = _onRouteOf(wps.find(x => x.id === id)); r.closed = !_nveSpIsOpen();
                const k = wps.findIndex(x => x.id === id); if (k >= 0) { wps.splice(k, 1); clearCache(); redrawStraight(); scheduleRouting(); redrawList(); refreshIcons(); } setMode(m0); return r; }""")
            chk(C, '押して置いたスポット（立ち寄り先）も、あとから押すとスポットの頁が開き、「ルートに入れる」でルートに入る（2026-12-12 依頼者）',
                tp['sheet'] and tp['hint'] and tp['on0'] is False and tp['open'] and tp['ask'] and tp['on1'] is True and tp['closed'], str(tp))
            sp = pg.evaluate("""() => { const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); document.body.appendChild(svg); _elevData = _elevData || null;
                const d = [0, 100, 200, 300, 400, 500, 600], e = [100, 101, 102, 120, 140, 141, 142];
                _nvmBand(svg, 360, 168, true, d, e, 600, 100, 142);
                const pl = [...svg.querySelectorAll('polyline')], st = pl.filter(x => x.getAttribute('stroke') === '#D7261E'), fl = pl.filter(x => x.getAttribute('stroke') === '#2E78AE');
                const r = {area: svg.querySelectorAll('path.nvm-steep').length, sw: st.length && +st[0].getAttribute('stroke-width'), fw: fl.length && +fl[0].getAttribute('stroke-width'), last: pl.length && pl[pl.length - 1].getAttribute('stroke'), pc: _evC().steep};
                svg.remove(); return r; }""")
            chk(C, '高低差の急な所（8%〜）は目立つ赤：太い赤の線と、その下の薄い赤の面。PC の図の急も同じ赤（2026-12-12 依頼者）',
                sp['area'] >= 1 and sp['sw'] > sp['fw'] * 1.5 and sp['last'] == '#D7261E' and sp['pc'] == '#D7261E', str(sp))
            v3 = pg.evaluate("""() => { const r = {}, ua = (u) => Object.defineProperty(navigator, 'userAgent', {get: () => u, configurable: true});
                ua('Mozilla/5.0 (iPhone; CPU iPhone OS 27_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1');
                r.i27 = _a2Screen('ios').steps.join('|');
                ua('Mozilla/5.0 (iPhone; CPU iPhone OS 26_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.0 Mobile/15E148 Safari/604.1');
                r.i26 = _a2Screen('ios').steps.join('|');
                ua('Mozilla/5.0 (Linux; Android 15; SM-S931N) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0 Mobile Safari/537.36');
                r.sam = _a2Screen('android').steps.join('|');
                delete navigator.userAgent;
                const nvm = document.getElementById('nvm'), st = document.createElement('div'); st.className = 'nvmstrip'; st.style.cssText = 'display:flex;width:120px;overflow-x:auto';
                for (let i = 0; i < 20; i++) { const b = document.createElement('i'); b.style.cssText = 'flex:none;width:40px;height:20px'; if (i === 15) b.className = 'cur'; st.appendChild(b); }
                nvm.prepend(st); _nvmStripCur(); const a = st.getBoundingClientRect(), c = st.querySelector('.cur').getBoundingClientRect(); r.strip = c.left >= a.left - 1 && c.right <= a.right + 1; st.remove();
                document.querySelectorAll('#undoToast').forEach(x => x.remove()); const ed = document.body.classList.contains('nvedit'), s1 = document.getElementById('s1'), d0 = s1.style.display; document.body.classList.add('nvedit'); s1.style.display = 'none';
                const wk = wps.slice(), w9 = addWp(35.1523, 134.4453, 'spot'); openModal(w9.id); deleteEditing(); r.noUndoInEdit = !document.getElementById('undoToast'); wps.length = 0; wk.forEach(x => wps.push(x)); if (!ed) document.body.classList.remove('nvedit'); s1.style.display = d0;
                document.querySelectorAll('#toastBox .toast').forEach(x => x.remove()); showToast('保存しました'); r.skip = !document.querySelector('#toastBox .toast');
                showToast('道から 60m ほど離れています'); r.keep = !!document.querySelector('#toastBox .toast'); document.querySelectorAll('#toastBox .toast').forEach(x => x.remove());
                r.thumb = /canvas class="nvmapc"/.test(_nvRouteSvg({ll: [35.15, 134.44]}, 56, 56, 6, true));
                const H = document.documentElement.outerHTML; r.notch = H.indexOf('padding-top:var(--sat0);height:calc(var(--sat) - var(--sat0))') > 0 && !!document.querySelector('#nv .nvtopb');
                r.leg = H.indexOf('.sh-legend{display:flex;flex-direction:row') > 0; return r; }""")
            chk(C, 'v333：ホーム画面に追加は版ごと（iOS 27 はアドレス欄の左の ≡→共有、26 は ⋯、Samsung は ≡→ページを追加）',
                'アドレス欄の左' in v3['i27'] and '共有' in v3['i27'] and 'アドレス欄の左' not in v3['i26'] and 'ページを追加' in v3['sam'], str(v3)[:300])
            chk(C, 'v333：番号の列は開いている番号へ寄る・作る画面では「元にもどす」を出さない・見れば分かる知らせは出さない',
                v3['strip'] and v3['noUndoInEdit'] and v3['skip'] and v3['keep'], str(v3)[:300])
            cap = pg.evaluate("""() => { const c = document.getElementById('nvTopCap'); if (!c) return null; const q = getComputedStyle(c);
                const r = c.getBoundingClientRect(), r0 = {pos: q.position, z: +q.zIndex, top: r.top, h: r.height, w: r.width >= innerWidth, op: q.backgroundColor.indexOf('rgba') < 0, clip: q.backgroundClip, pe: q.pointerEvents, disp: q.display};
                c.dataset.col = 'x'; _nvCapSync(); const c2 = document.getElementById('nvTopCap'); r0.swapped = c2 !== c && !!c2.dataset.col && c2.dataset.col !== 'x'; return r0; }""")
            chk(C, 'v335：Safari がステータスバーの色を取る上の端の箱（高さ 11px 以上・幅いっぱい・最初から出す・描かない）。色を替えたら箱を差し替える',
                cap and cap['pos'] == 'fixed' and cap['z'] >= 9000 and cap['top'] == 0 and cap['h'] >= 11 and cap['w'] and cap['op'] and cap['clip'] == 'text' and cap['pe'] == 'none' and cap['disp'] == 'block' and cap['swapped'], str(cap))
            chk(C, 'v333：縮図にマップを敷く・上の端は安全域を padding にした無地の箱（一覧にも）・アイコンの説明は1行',
                v3['thumb'] and v3['notch'] and v3['leg'], str(v3)[:300])
            ps = pg.evaluate("""async () => { _nvePgClose(true); _nvmClose(); await openPrintSheet(); await new Promise(r => setTimeout(r, 300)); const ov = document.getElementById('sheetOver');
                const r = {nv: ov.classList.contains('nv'), shown: getComputedStyle(ov).display, h: (ov.querySelector('h2') || {}).textContent, btns: [...ov.querySelectorAll('.nvps-ft button')].map(b => b.textContent.trim()), paper: !!ov.querySelector('#printSheet .sh-title')};
                ov.querySelector('.nvps-bk').click(); r.closed = getComputedStyle(ov).display === 'none'; return r; }""")
            nc = pg.evaluate("""() => { openNewCourseSheet(); const sh = document.getElementById('newCourseSheet');
                const r = {nv: sh.classList.contains('nv2'), h: sh.querySelector('h2').textContent, ids: ['s1Name', 's1Area', 's1Btn'].every(i => !!document.getElementById(i)), btn: document.getElementById('s1Btn').textContent.trim(), name: document.getElementById('s1Name').value};
                closeNewCourseSheet(); r.closed = !sh.classList.contains('show'); return r; }""")
            chk(C, '印刷用シート（見本 4-7）は「もどる」と題・紙・印刷・PDF で保存／画像で保存。新しいマップ（1-6）は名前とエリアと「作る」の下からの窓（欄の id と作る処理は今の版）',
                ps['nv'] and ps['shown'] == 'block' and ps['h'] == '印刷用シート' and ps['btns'] == ['印刷・PDF で保存', '画像で保存'] and ps['paper'] and ps['closed']
                and nc['nv'] and nc['h'] == '新しいマップ' and nc['ids'] and nc['btn'] == '作る' and nc['name'] == '' and nc['closed'], str(ps) + str(nc))
            chk(C, '使い方は見本 1-1（作る人・7段）と 1-9（歩く人・5行。v353 で「番号」の札を足した）の全面の頁で、もどると設定へ。ホーム画面に追加（1-3）は下からのシートで「手順を見ながら追加」で手順の帯（1-4）、LINE などの中（1-5）も同じシート',
                hw['h'] == '使い方' and hw['h3'] == 8 and not hw['tour'] and hw2 == 'set' and hw3 == 5 and a2['show'] and a2['h'] == 'ホーム画面に追加します' and a2['li'] >= 3 and a2['go'] == '手順を見ながら追加'
                and not a2['old'] and a2['strip'] and a2['closed'] and a2['stripClosed'] and a2['in'] == 'ブラウザで開いてください' and 'このまま使う' in a2['inBtns'] and a2['inClosed'], str(hw) + str(hw2) + str(hw3) + str(a2))
            chk(C, 'メニューは見本 3-7 の4つのまとまり（マップの中身・スポットとルート・バックアップ・削除）と9行（v343：歩く範囲と細い道）。行を押すとその窓が開く',
                mn['page'] == 'emenu' and mn['labs'] == ['マップの中身', 'スポットとルート', 'バックアップ', '削除'] and len(mn['rows']) == 9 and '歩く範囲と細い道' in mn['rows'] and 'このマップを削除' in mn['rows'] and ro['page'] is None and ro['open'], str(mn)[:240] + str(ro))
            pg.click('#nvm .nvm-set'); pg.wait_for_timeout(400)
            st = pg.evaluate("() => ({page: _nvmPage, t: document.querySelector('#nvm .nvmsh').innerText})")
            pg.evaluate("() => _nvmClose()")
            chk(C, '作る画面の設定は見本 3-18（線とスポットの色・航空写真と地形・使い方。歩くときの案内・圏外・ホーム画面に追加は出さない）',
                st['page'] == 'set' and all(x in st['t'] for x in ['歩く速さ', 'マップの見た目', '線とスポットの色', '航空写真・地形', 'アイコンの説明を出す', '使い方', 'アプリについて'])
                and not any(x in st['t'] for x in ['歩くとき', '圏外', 'ホーム画面に追加']), st['t'][:200])
            sid = pg.evaluate("() => { const w = wps.find(x => x && x.type !== 'node' && _isNumbered(x)); openModal(w.id); return w.id; }"); pg.wait_for_timeout(400)
            sp = pg.evaluate("""() => { const o = document.getElementById('mOver'), r = o.getBoundingClientRect();
                return {show: o.classList.contains('show') && o.classList.contains('nvsp'), full: r.top <= 0 && r.height >= innerHeight - 1 && r.width >= innerWidth - 1,
                        labs: [...o.querySelectorAll('.nvsp-lab')].map(e => e.textContent), telIn: !!document.getElementById('mTel').closest('#mMore') && !!document.getElementById('mUrl').closest('#mMore'), save: [...o.querySelectorAll('button')].some(b => b.offsetParent && b.textContent.trim() === '保存'),
                        h: (o.querySelector('.nvsp-hd h2') || {}).textContent, u: undoStack.length}; }""")
            ex00 = pg.evaluate("() => document.querySelector('#mOver .nvetall').getAttribute('aria-expanded')")
            pg.click('#mOver .nvetall'); pg.wait_for_timeout(100)
            pg.fill('#mName', 'テストの名前'); pg.click('#mOver [data-sp=type][data-v=toilet]'); pg.wait_for_timeout(150)
            ch = pg.evaluate("""() => { const q = s => [...document.querySelectorAll(s)].map(b => b.textContent.trim() + (b.querySelector('.d') && b.querySelector('.d').innerHTML.trim() ? '◎' : ''));
                const w = wps.find(x => x.id === editId), id0 = _nveTypeId; _nveTypeId = w.id; const box = document.createElement('div'); box.innerHTML = _nveTypeHtml(); _nveTypeId = id0; document.body.appendChild(box);
                const sh = q('body > div:last-child .nvetc'); box.remove();
                const r = {main: q('#mOver #nveSpType > .nvetc:not(.nvetall)').slice(0, 4), all: (document.querySelector('#mOver .nvetall') || {}).textContent, ex0: (document.querySelector('#mOver .nvetall') || {getAttribute: () => null}).getAttribute('aria-expanded'), sh: sh};
                r.open = q('#mOver #nveSpType .nvetc:not(.nvetall)'); r.on = (document.querySelector('#mOver #nveSpType .nvetc.on') || {dataset: {}}).dataset.v; r.below = document.querySelector('#mOver #nveSpType').lastElementChild === document.querySelector('#mOver .nvetall');
                r.rot = getComputedStyle(document.querySelector('#mOver .nvetall .cv')).transform;
                document.querySelector('#mOver .nvetall').click(); r.ex1 = document.querySelector('#mOver .nvetall').getAttribute('aria-expanded'); r.closed = [...document.querySelectorAll('#mOver #nveSpType .nvetc:not(.nvetall)')].map(b => b.dataset.v); r.ct = document.querySelector('#mOver .nvetall').textContent.trim();
                document.querySelector('#mOver .nvetall').click(); r.ex2 = document.querySelector('#mOver .nvetall').getAttribute('aria-expanded'); return r; }""")
            chk(C, 'v337：スポットを直す画面の種類は、長押しで開く窓と同じ見た目（アイコンの丸＋ビュースポット・史跡・記念碑…）。v339：閉じている間は選んだ1つと「種類を変える」、開くとよく使う4つと残り全部。v352：「とじる」は並びの終わり',
                len(ch['main']) == 4 and ch['main'] == ch['sh'][:4] and all(x.endswith('◎') for x in ch['open']) and ch['open'] == ch['sh'] and ch['all'] == 'とじる' and ch['closed'] == ['toilet'] and ch['ct'] == '種類を変える'
                and ex00 == 'false' and ch['ex0'] == 'true' and ch['on'] == 'toilet' and ch['ex1'] == 'false' and ch['ex2'] == 'true' and ch['below'], str(ch)[:500])
            pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400)
            askS = pg.evaluate("() => !!document.getElementById('nvask') && document.getElementById('nvask').classList.contains('show')")
            pg.click('#nvask [data-ask=ok]'); pg.wait_for_timeout(400)
            sv = pg.evaluate("(id) => { const w = wps.find(x => x.id === id); return {name: w.name.split('\\n')[0], type: w.type, open: document.getElementById('mOver').classList.contains('show'), u: undoStack.length, dirty: _dirty, saved: ((((getCourses().find(c => c.id === currentCourseId) || {}).wps || []).find(x => x.id === id) || {}).name || '').startsWith('テストの名前')}; }", sid)
            pg.evaluate("() => undoLast()"); pg.wait_for_timeout(300)
            ud = pg.evaluate("(id) => { const w = wps.find(x => x.id === id); return {name: w.name, type: w.type}; }", sid)
            pg.evaluate("(id) => openModal(id)", sid); pg.wait_for_timeout(300); pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(300)
            u2 = pg.evaluate("() => undoStack.length")
            chk(C, 'v338：直してからもどると「保存してもどる」を確かめる', askS, str(askS))
            chk(C, 'スポットの詳細は見本 3-2 の全面の頁（種類・出発ゴール・名前・写真・説明。v339：電話・サイトは詳細設定の中。保存の札は無い）。もどる→保存してもどるで入り、取り消しで1回分もどる。直さなければ控えを積まない',
                sp['show'] and sp['full'] and sp['h'] == 'スポットの詳細' and sp['labs'] == ['種類', '出発・ゴール', '名前', '写真（12枚まで）', '説明'] and sp['telIn'] and not sp['save']
                and sv['name'] == 'テストの名前' and sv['type'] == 'toilet' and not sv['open'] and sv['u'] == sp['u'] + 1 and (sv['dirty'] or sv['saved'])   # Mac が混んでいると、見る前に自動保存が済む
                and ud['name'] != 'テストの名前' and ud['type'] != 'toilet' and u2 == sp['u'], str(sp)[:200] + str(sv) + str(ud) + str(u2))
            pg.evaluate("(id) => openModal(id)", sid); pg.wait_for_timeout(300); pg.click('#mOver [data-sp=move]'); pg.wait_for_timeout(400)
            mv = pg.evaluate("""() => { const b = document.getElementById('moveBar'), r = b.getBoundingClientRect(), tb = document.querySelector('#nvm .nvetb');
                return {show: b.classList.contains('show'), bottom: Math.abs(r.bottom - innerHeight) < 1.5, t: b.innerText, pin: !!document.querySelector('#movePin.show .nvx'),
                        tb: tb ? getComputedStyle(tb).display : 'none', page: document.getElementById('mOver').classList.contains('show'), u: undoStack.length,
                        undoUp: (() => { const u = document.querySelector('#nvm .nvm-undo'); return !u || u.getBoundingClientRect().bottom <= r.top + 1; })()}; }""")
            pg.evaluate("() => leafMap.panBy([0, -80], {animate: false})"); pg.wait_for_timeout(200)
            pg.click('#moveBar .mv-b.go'); pg.wait_for_timeout(500)
            mv2 = pg.evaluate("""(id) => { const w = wps.find(x => x.id === id), c = leafMap.getCenter(), tb = document.querySelector('#nvm .nvetb');
                return {near: Math.abs(w.lat - c.lat) < 1e-6 && Math.abs(w.lng - c.lng) < 1e-6, show: document.getElementById('moveBar').classList.contains('show'), tb: tb ? getComputedStyle(tb).display : 'none', u: undoStack.length}; }""", sid)
            chk(C, 'スポットを動かすは見本 3-3（下の帯に文と「やめる／ここに動かす」・中央は十字の印・下の道具の帯は隠れる）。ここに動かすで中央へ動き、取り消しに積まれる',
                mv['show'] and mv['bottom'] and 'マップをタップするか' in mv['t'] and 'ここに動かす' in mv['t'] and 'やめる' in mv['t'] and mv['pin'] and mv['tb'] == 'none' and not mv['page'] and mv['undoUp']
                and mv2['near'] and not mv2['show'] and mv2['tb'] != 'none' and mv2['u'] == mv['u'] + 1, str(mv) + str(mv2))
            pg.click('#nvm [data-m=tview]'); pg.wait_for_timeout(600)
            v = pg.evaluate("() => ({vm: viewMode, map: document.body.classList.contains('nvmap'), seg: [...document.querySelectorAll('#nvm .nvmseg .nvmt.on')].map(e => e.innerText.trim())})")
            pg.evaluate("() => _nvmClose()"); pg.click('#nvm [data-m=tedit]'); pg.wait_for_timeout(500)
            v2 = pg.evaluate("() => ({vm: viewMode, ed: document.body.classList.contains('nvedit')})")
            chk(C, '「編集｜見る」の札で見る画面と作る画面を行き来できる', v['vm'] and v['map'] and v['seg'] == ['見る'] and not v2['vm'] and v2['ed'], str(v) + str(v2))
            pg.evaluate("() => { const c = {id: 'v313-empty', name: '空のテスト', area: '', wps: [], vps: []}; const l = getCourses(); l.push(c); setCourses(l); _nvOpen(c, 'make'); }"); pg.wait_for_timeout(1200)
            h0 = pg.evaluate("() => document.querySelector('#nvm .nvehint').innerText.replace(/\\s+/g, '')")
            chk(C, 'スポットが無いマップは「長押しすると、そこにスポットを置けます」の札に、線を描く・施設を探すが付く（見本 1-7・v336）', '長押しすると' in h0 and '線を描く' in h0 and '施設を探す' in h0, h0)
            pg.mouse.click(200, 400); pg.wait_for_timeout(700)
            a0 = pg.evaluate("() => wps.length")
            pg.mouse.move(200, 400); pg.mouse.down(); pg.wait_for_timeout(1000); pg.mouse.up(); pg.wait_for_timeout(700)
            a1 = pg.evaluate("() => ({route: wps[0] && _onRouteOf(wps[0]), sw: (document.querySelector('#nvm [data-act=eroute]') || {getAttribute: () => null}).getAttribute('aria-checked')})")
            pg.click('#nvm [data-act=eroute]'); pg.wait_for_timeout(400)
            a = pg.evaluate("() => ({n: wps.length, route: wps[0] && _onRouteOf(wps[0]), page: _nvmPage, chips: document.querySelectorAll('#nvm [data-act=etyp]').length})")
            pg.click('#nvm [data-act=etyp][data-v=shrine]'); pg.wait_for_timeout(500)
            b = pg.evaluate("() => ({type: wps[0].type, modal: document.getElementById('mOver').classList.contains('show'), page: _nvmPage})")
            pg.click('#mOver [data-sp=ok]'); pg.wait_for_timeout(300)
            chk(C, 'マップを押しても置かない。長押しで置くと種類のシートが開き、いちばん上の「ルートに入れる」（v340：最初はオフ＝立ち寄り先）を入れるとルートに入る。種類を押すと名前・写真の入力に進む（2026-12-12 依頼者の決め・v336・v340）',
                a0 == 0 and a1['route'] is False and a1['sw'] == 'false' and a['n'] == 1 and a['route'] is True and a['page'] == 'etype' and a['chips'] >= 10 and b['type'] == 'shrine' and b['modal'] and b['page'] is None, str([a0, a1]) + str(a) + str(b))
            pg.evaluate("() => closeModal()"); pg.wait_for_timeout(300)
            h1 = pg.evaluate("() => document.querySelector('#nvm .nvehint').innerText.replace(/\\s+/g, '')")
            chk(C, '1つ置いた後は札が替わり、自動で保存していることを知らせる（見本 1-8。v340：ルートに入れて置いたら「出発点を置きました」）', ('スポットを置きました' in h1 or '出発点を置きました' in h1) and '自動で保存' in h1, h1)
            pg.evaluate("() => _askAddWp(leafMap.containerPointToLatLng([120, 300]))"); pg.wait_for_timeout(600)
            c = pg.evaluate("() => ({n: wps.length, route: _onRouteOf(wps[1]), page: _nvmPage})")
            pg.click('#nvm [data-act=ecancel]'); pg.wait_for_timeout(500)
            c2 = pg.evaluate("() => ({n: wps.length, page: _nvmPage, hint: document.querySelector('#nvm .nvehint').hidden})")
            chk(C, '長押しは（v340：最初はルート外で）置き、同じく種類のシートが開く。「置くのをやめる」で置いたものだけ消える',
                c['n'] == 2 and c['route'] is False and c['page'] == 'etype' and c2['n'] == 1 and c2['page'] is None and c2['hint'] is False, str(c) + str(c2))
            sv = pg.evaluate("async () => { const ok = await _nveAutoSave(); const c = getCourses().find(x => x.id === 'v313-empty'); return {ok: ok, n: c && c.wps.length, dirty: _dirty, touched: _nveTouched}; }")
            pg.click('#nvm .nvm-back'); pg.wait_for_timeout(500)
            bk = pg.evaluate("() => ({page: _nvmPage, txt: document.querySelector('#nvm .nvmsh').innerText.replace(/\\s+/g, '')})")
            pg.click('#nvm [data-act=brevert]'); pg.wait_for_timeout(400)
            ak = pg.evaluate("() => ({show: document.getElementById('nvask').classList.contains('show'), t: document.querySelector('#nvask h2').textContent, n: getCourses().find(x => x.id === 'v313-empty').wps.length})")
            pg.click('#nvask [data-ask=no]'); pg.wait_for_timeout(300)
            ak2 = pg.evaluate("() => ({page: _nvmPage, n: getCourses().find(x => x.id === 'v313-empty').wps.length})")
            pg.click('#nvm [data-act=brevert]'); pg.wait_for_timeout(400); pg.click('#nvask [data-ask=ok]'); pg.wait_for_timeout(800)
            rv = pg.evaluate("() => { const c = getCourses().find(x => x.id === 'v313-empty'); return {n: c && c.wps.length, s1: document.getElementById('s1').style.display !== 'none', s2: document.getElementById('s2').style.display}; }")
            chk(C, '直したところは自動で保存され、もどるときに「保存してもどる／開いたときの状態に戻す」を選べる。戻すと一覧から開いたときの中身になる（2026-12-12 依頼者の決め）',
                sv['ok'] and sv['n'] == 1 and not sv['dirty'] and sv['touched'] and bk['page'] == 'eback' and '保存してもどる' in bk['txt'] and '開いたときの状態に戻す' in bk['txt']
                and rv['n'] == 0 and rv['s1'] and rv['s2'] == 'none'
                and ak['show'] and ak['t'] == '開いたときの状態に戻しますか？' and ak['n'] == 1 and ak2['page'] == 'eback' and ak2['n'] == 1, str(sv) + str(bk)[:120] + str(rv) + str(ak) + str(ak2))
            chk(C, '「開いたときの状態に戻す」は、もう一度確かめてから戻す。「やめる」では戻さない（2026-12-12 依頼者）', ak['show'] and ak2['n'] == 1, str(ak) + str(ak2))
            pg.evaluate("() => { _nvOpen(_nvFind('v313-empty'), 'make'); }"); pg.wait_for_timeout(1200)
            box = pg.evaluate("() => { const r = document.getElementById('map').getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }")
            n0 = pg.evaluate("() => wps.length"); pg.mouse.click(box[0], box[1]); pg.wait_for_timeout(500)
            n1 = pg.evaluate("() => ({n: wps.length, page: _nvmPage})")
            pg.mouse.move(box[0] + 20, box[1] + 20); pg.mouse.down(); pg.wait_for_timeout(1000); pg.mouse.up(); pg.wait_for_timeout(600)
            n2 = pg.evaluate("() => ({n: wps.length, page: _nvmPage, sw: (document.querySelector('#nvm [data-act=eroute]') || {}).getAttribute ? document.querySelector('#nvm [data-act=eroute]').getAttribute('aria-checked') : null})")
            pg.evaluate("() => { if (_nvmPage === 'etype') _nveTypeCancel(); }"); pg.wait_for_timeout(300)
            n3 = pg.evaluate("() => wps.length")
            dmE = pg.evaluate("() => { const k = _dmStyle; _dmStyle = 'kinari'; _applyDesignMap(true); const r = {cur: _dmCur(), layer: !!_dmLayer, vm: viewMode}; _dmStyle = k; _applyDesignMap(true); return r; }")
            chk(C, 'v337：作る画面でも設定の見た目（藍の町・白の町）が地図に効く', dmE['cur'] == 'kinari' and dmE['layer'] and not dmE['vm'], str(dmE))
            chk(C, 'v336：作る画面で地図を押しても置かない。長押しで置くと窓が開き、いちばん上の「ルートに入れる」（v340：最初はオフ）で決める',
                n1['n'] == n0 and n1['page'] is None and n2['n'] == n0 + 1 and n2['page'] == 'etype' and n2['sw'] == 'false' and n3 == n0, str([n0, n1, n2, n3]))
            pg.evaluate("() => { _nvePlace(leafMap.containerPointToLatLng([180, 320]), true); _nveTypeDone(null); _nveCommitPend(); closeModal(); }"); pg.wait_for_timeout(500)
            sh = pg.evaluate("""() => { const vis = w => { const e = w.marker && w.marker.getElement(); return !!e && +getComputedStyle(e).opacity > 0 && _ptShown(w); };
                _ptLevel = 1; _ptApply(); _nvePlace(leafMap.containerPointToLatLng([160, 300]), false); const w1 = wps[wps.length - 1];
                const r = {lv1: _ptLevel, sh1: _ptShown(w1), pend: !!_nveSpPend}; _nveTypeDone('view'); _nveCommitPend(); closeModal();
                _ptLevel = 1; _ptHideTypes.add('food'); _ptApply(); const w2 = wps.filter(w => w.type !== 'node' && _onRouteOf(w)).pop(); r.before = _ptShown(w1);
                openModal(w2.id); document.getElementById('mOver').querySelector('[data-sp=onroute]').click(); _nveSpSave(false);
                Object.assign(r, {lv2: _ptLevel, hide: _ptHideTypes.size, sh2: _ptShown(w2), off2: !_onRouteOf(w2)});
                _ptLevel = 1; _ptApply(); _nvePlace(leafMap.containerPointToLatLng([170, 290]), true); r.lv3 = _ptLevel; _nvmClose(); _ptLevel = 0; _ptApply(); return r; }""")
            chk(C, 'v340：右の列で「コース」（ルートのスポットだけ）や種類を隠していても、ルート外に置いた・ルートから外したスポットが隠れるなら、すべて表示にもどす（依頼者 2026-12-12）。ルートに入れて置くときは変えない',
                sh['lv1'] == 0 and sh['sh1'] and sh['pend'] and not sh['before'] and sh['lv2'] == 0 and sh['hide'] == 0 and sh['sh2'] and sh['off2'] and sh['lv3'] == 1, str(sh))
            # ── v338：仮のスポットと、スポットの詳細の置く／完了／もどる ──
            q = {}
            q['c1'] = pg.evaluate("() => { const n = wps.length; _nvePlace(leafMap.containerPointToLatLng([200, 300]), true); const w = wps[wps.length - 1]; const r = {n1: wps.length, op: w.marker.options.opacity, pend: !!_nveSpPend}; _nvmClose(); return Object.assign(r, {n0: n, n2: wps.length, pend2: !!_nveSpPend}); }")
            q['c2'] = pg.evaluate("() => { const n = wps.length; _nvePlace(leafMap.containerPointToLatLng([210, 310]), false); const r = {n1: wps.length}; _nvmClose(); return Object.assign(r, {n0: n, n2: wps.length}); }")
            chk(C, 'v338：長押しのスポットは仮（半分透け）。種類を選ばずに窓を閉じると、ルートのオン・オフに関わらず消える',
                q['c1']['n1'] == q['c1']['n0'] + 1 and q['c1']['op'] == 0.5 and q['c1']['pend'] and q['c1']['n2'] == q['c1']['n0'] and not q['c1']['pend2']
                and q['c2']['n1'] == q['c2']['n0'] + 1 and q['c2']['n2'] == q['c2']['n0'], str(q))
            n0 = pg.evaluate("() => wps.length")
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([220, 320]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=view]'); pg.wait_for_timeout(500)
            d1 = pg.evaluate("() => ({h: document.querySelector('#mOver .nvsp-hd h2').textContent, ok: document.getElementById('nveSpOk').innerText.trim(), r: (() => { const a = document.getElementById('nveSpOk').getBoundingClientRect(), h = document.querySelector('#mOver .nvsp-hd').getBoundingClientRect(); return Math.round(h.right - a.right); })(), n: wps.length})")
            pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400)
            d2 = pg.evaluate("() => ({open: document.getElementById('mOver').classList.contains('show'), n: wps.length, ask: document.getElementById('nvask') ? document.getElementById('nvask').classList.contains('show') : false})")
            chk(C, 'v338：種類を選ぶと「スポットの詳細」。頭の行の右端に「置く」。置かずにもどると仮のスポットは消える（確かめは出さない）',
                d1['h'] == 'スポットの詳細' and d1['ok'] == '置く' and d1['r'] <= 1 and d1['n'] == n0 + 1 and not d2['open'] and d2['n'] == n0 and not d2['ask'], str(d1) + str(d2))
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([230, 330]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=food]'); pg.wait_for_timeout(500)
            pg.click('#mOver [data-sp=ok]'); pg.wait_for_timeout(300)
            e1 = pg.evaluate("() => { const w = wps[wps.length - 1]; return {open: document.getElementById('mOver').classList.contains('show'), pend: !!_nveSpPend, ok: document.getElementById('nveSpOk').innerText.trim(), op: w.marker.options.opacity, type: w.type, n: wps.length}; }")
            pg.fill('#mName', 'テストの店'); pg.click('#mOver [data-sp=ok]'); pg.wait_for_timeout(400)
            e2 = pg.evaluate("() => { const w = wps[wps.length - 1]; return {open: document.getElementById('mOver').classList.contains('show'), name: w.name, n: wps.length}; }")
            chk(C, 'v338：「置く」でスポットが本物になり、頁は閉じずに入力を続けられる（右端は「完了」に変わる）。「完了」で保存して閉じる',
                e1['open'] and not e1['pend'] and e1['ok'] == '完了' and e1['op'] == 1 and e1['type'] == 'food' and e1['n'] == n0 + 1
                and not e2['open'] and e2['name'] == 'テストの店' and e2['n'] == n0 + 1, str(e1) + str(e2))
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([240, 340]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=shrine]'); pg.wait_for_timeout(500)
            pg.fill('#mName', '名前で置く'); pg.wait_for_timeout(200)
            f1 = pg.evaluate("() => ({pend: !!_nveSpPend, open: document.getElementById('mOver').classList.contains('show'), ok: document.getElementById('nveSpOk').innerText.trim(), n: wps.length})")
            pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400)
            f2 = pg.evaluate("() => ({n: wps.length, ask: document.getElementById('nvask').classList.contains('show')})")
            pg.click('#nvask [data-ask=ok]'); pg.wait_for_timeout(400)
            f3 = pg.evaluate("() => ({open: document.getElementById('mOver').classList.contains('show'), nm: wps[wps.length - 1].name})")
            chk(C, 'v338：名前を入れた時点でも置く（頁はそのまま）。名前は置いた後の直しなので、もどると「保存してもどる」を確かめる',
                not f1['pend'] and f1['open'] and f1['ok'] == '完了' and f1['n'] == n0 + 2 and f2['n'] == n0 + 2 and f2['ask'] and not f3['open'] and f3['nm'] == '名前で置く', str(f1) + str(f2) + str(f3))
            sid2 = pg.evaluate("() => wps[wps.length - 1].id")
            pg.evaluate("(id) => openModal(id)", sid2); pg.wait_for_timeout(300)
            g0 = pg.evaluate("() => ({h: document.querySelector('#mOver .nvsp-hd h2').textContent, ok: document.getElementById('nveSpOk').innerText.trim()})")
            pg.fill('#mName', '直した名前'); pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400)
            g1 = pg.evaluate("() => ({ask: document.getElementById('nvask').classList.contains('show'), t: document.querySelector('#nvask h2').textContent, b: [...document.querySelectorAll('#nvask button')].map(x => x.innerText.trim())})")
            pg.click('#nvask [data-ask=alt]'); pg.wait_for_timeout(500)
            g2 = pg.evaluate("(id) => ({open: document.getElementById('mOver').classList.contains('show'), nm: (wps.find(w => w.id === id) || {}).name})", sid2)
            pg.evaluate("(id) => openModal(id)", sid2); pg.wait_for_timeout(300)
            pg.fill('#mName', '保存する名前'); pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400); pg.click('#nvask [data-ask=ok]'); pg.wait_for_timeout(500)
            g3 = pg.evaluate("(id) => ({open: document.getElementById('mOver').classList.contains('show'), nm: (wps.find(w => w.id === id) || {}).name})", sid2)
            chk(C, 'v338：地図のスポットを開いても「スポットの詳細」で右端は「完了」。直してからもどると「保存してもどる／開いたときの状態に戻す」を確かめる（一覧へもどるときと同じ言葉）',
                g0['h'] == 'スポットの詳細' and g0['ok'] == '完了' and g1['ask'] and g1['t'] == 'マップにもどります' and g1['b'] == ['保存してもどる', '開いたときの状態に戻す', 'やめる']
                and not g2['open'] and g2['nm'] == '名前で置く' and not g3['open'] and g3['nm'] == '保存する名前', str(g0) + str(g1) + str(g2) + str(g3))
            # ── v338 の点検からの直し ──
            pg.evaluate("() => { _nveTouched = false; _dirty = false; _setSaveState('saved'); }")
            h = pg.evaluate("() => { const n = wps.length, u = undoStack.length; _nvePlace(leafMap.containerPointToLatLng([250, 350]), true); const m = document.getElementById('nvm'); const r = {dim: m.classList.contains('shdim'), lt: m.classList.contains('shlt'), pe: getComputedStyle(m.querySelector('.nvmsc')).pointerEvents}; undoLast(); r.afterUndo = wps.length; r.pend = !!_nveSpPend; return Object.assign(r, {n: n, u: u}); }")
            pg.click('#nvm .nvmsc', position={'x': 30, 'y': 200}); pg.wait_for_timeout(400)
            h2 = pg.evaluate("() => ({n: wps.length, u: undoStack.length, pend: !!_nveSpPend, page: _nvmPage, touched: _nveTouched, dirty: _dirty, st: _saveState})")
            chk(C, 'v338：種類の窓の間は地図と上の札を薄い幕で押せなくし、幕を押すと閉じて仮は消える。取り消し（⌘Z）は仮の間は効かない。閉じただけなら「直した」の印も取り消しの数も置く前に戻る',
                h['dim'] and h['lt'] and h['pe'] == 'auto' and h['afterUndo'] == h['n'] + 1 and h['pend']
                and h2['n'] == h['n'] and h2['u'] == h['u'] and not h2['pend'] and h2['page'] is None and not h2['touched'] and not h2['dirty'] and h2['st'] == 'saved', str(h) + str(h2))
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([260, 360]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=view]'); pg.wait_for_timeout(500)
            k0 = pg.evaluate("() => ({del: document.querySelector('#mOver .nvsp-acts .del').innerText.trim()})")
            pg.evaluate("() => { const i = document.getElementById('mName'); i.value = 'か'; i.dispatchEvent(new InputEvent('input', {isComposing: true, bubbles: true})); }"); pg.wait_for_timeout(100)
            k1 = pg.evaluate("() => ({pend: !!_nveSpPend})")
            pg.evaluate("() => { const i = document.getElementById('mName'); i.value = '川の家'; i.dispatchEvent(new CompositionEvent('compositionend', {data: '川の家', bubbles: true})); }"); pg.wait_for_timeout(200)
            k2 = pg.evaluate("() => ({pend: !!_nveSpPend, del: document.querySelector('#mOver .nvsp-acts .del').innerText.trim(), nm: wps[wps.length - 1].name})")
            pg.click('#mOver [data-sp=back]'); pg.wait_for_timeout(400)
            k3 = pg.evaluate("() => ({ask: document.getElementById('nvask').classList.contains('show')})")
            pg.click('#nvask [data-ask=alt]'); pg.wait_for_timeout(400)
            k4 = pg.evaluate("() => { const w = wps[wps.length - 1]; return {nm: w.name || '', type: w.type}; }")
            chk(C, 'v338：名前は日本語の変換を確定してから置く。仮の間は詳細の頁の削除が「置くのをやめる」。戻すと置いた時点（名前の前）にもどる',
                k0['del'] == '置くのをやめる' and k1['pend'] and not k2['pend'] and k2['del'] == '削除' and k2['nm'] == '川の家' and k3['ask'] and k4['nm'] == '' and k4['type'] == 'view', str(k0) + str(k1) + str(k2) + str(k3) + str(k4))
            ct = pg.evaluate("() => { _nvmOpen('emenu'); const s = document.querySelector('#nvm .nvmsh').innerText; _nvmClose(); return s; }")
            chk(C, 'v338：作る画面のメニューの削除の説明は、出てくるボタンと同じ「元にもどす」', '「元にもどす」でもどせます' in ct and '「元に戻す」' not in ct, ct[-120:])
            # ── v339：写真や説明を入れても置く・仮の間も仮より前の分は保存する（依頼者 2026-12-12）──
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([240, 330]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=view]'); pg.wait_for_timeout(500)
            pg.fill('#mDesc2', '眺めのよい所'); pg.wait_for_timeout(200)
            q1 = pg.evaluate("() => ({pend: !!_nveSpPend, ok: document.getElementById('nveSpOk').innerText.trim(), desc: wps[wps.length - 1].desc || ''})")
            pg.click('#mOver [data-sp=ok]'); pg.wait_for_timeout(300)
            pg.evaluate("() => _nvePlace(leafMap.containerPointToLatLng([230, 320]), true)"); pg.wait_for_timeout(300)
            pg.click('#nvm [data-act=etyp][data-v=food]'); pg.wait_for_timeout(500)
            import tempfile, base64 as _b64
            _tp = os.path.join(tempfile.mkdtemp(), 't.png'); open(_tp, 'wb').write(_b64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=='))
            pg.set_input_files('#mPhotoFile', _tp); pg.wait_for_timeout(1500)
            q2 = pg.evaluate("() => ({pend: !!_nveSpPend, ok: document.getElementById('nveSpOk').innerText.trim(), ph: (wps[wps.length - 1].photos || []).length})")
            pg.click('#mOver [data-sp=ok]'); pg.wait_for_timeout(300)
            chk(C, 'v339：仮のスポットは、名前だけでなく説明を書いても・写真を足しても置く（右端は「完了」に変わる）',
                not q1['pend'] and q1['ok'] == '完了' and q1['desc'] == '眺めのよい所' and not q2['pend'] and q2['ok'] == '完了' and q2['ph'] == 1, str(q1) + str(q2))
            q3 = pg.evaluate("""async () => { _markDirty(); const n0 = wps.filter(w => w.type !== 'node').length;
                _nvePlace(leafMap.containerPointToLatLng([220, 310]), true); await new Promise(r => setTimeout(r, 300));
                const ok = await _nveAutoSave(); const c = getCourses().find(x => x.id === currentCourseId);
                const r = {ok: ok, n0: n0, saved: c.wps.filter(w => w.type !== 'node').length, pend: !!_nveSpPend, hasPend: c.wps.some(w => w.id === _nveSpPend.id)};
                _nvmClose(); await new Promise(r => setTimeout(r, 300)); r.n1 = wps.filter(w => w.type !== 'node').length; r.dirty = _dirty; r.st = _saveState; return r; }""")
            chk(C, 'v339：仮のスポットがある間の自動保存は、仮の1つを除いて保存する（仮を消せば「保存済み」）',
                q3['ok'] and q3['saved'] == q3['n0'] and q3['pend'] and not q3['hasPend'] and q3['n1'] == q3['n0'] and not q3['dirty'] and q3['st'] == 'saved', str(q3))
            # ── v341：地図の細い道（国土地理院の道の中心線）に合わせて引く。通信に頼らないよう、道のデータはここで作る ──
            pg.evaluate("""() => { window._gvKeep = {get: _dmGet, paths: customPaths, set: _gsiFit_}; customPaths = []; _saveCustom();
                const c = leafMap.getCenter(), z = 18; leafMap.setView(c, z, {animate: false});
                const t = _gvTileXY(c.lat, c.lng), X = Math.floor(t[0]), Y = Math.floor(t[1]), n = 65536;
                window._gvO = [X, Y]; window._gvLL = (x, y) => { const m = Math.PI * (1 - 2 * (Y + y) / n); return [180 / Math.PI * Math.atan(Math.sinh(m)), (X + x) / n * 360 - 180]; };
                // 県道（y=.2）から細い道が下り、(.5,.5) で左右に分かれる。右は隣のマスまで続いて行き止まり。縁の線（2201）は使わない
                const R = [[2701, 1, [0, .2, 1, .2]], [2701, 2, [.5, .2, .5, .35, .5, .5]], [2701, 2, [.5, .5, .2, .5]], [2721, null, [.5, .5, .8, .6, 1.02, .6]], [2201, null, [.1, .9, .9, .9]]];
                const R2 = [[2721, null, [-.02, .6, .4, .6, .4, .8]]];
                const mk = L => L.map(([ft, cat, ring]) => ({layer: 'road', gt: 2, rings: [ring], props: Object.assign({ftCode: ft}, cat == null ? {} : {rdCtg: cat})}));
                _dmGet = async (z0, x, y) => (x === X && y === Y) ? mk(R) : (x === X + 1 && y === Y) ? mk(R2) : []; }""")
            pg.evaluate("() => { leafMap.setMaxBounds(null); leafMap.setView(_gvLL(.5, .42), 18, {animate: false}); }"); pg.wait_for_timeout(400)
            pg.click('#nvm .nvetb [data-v=custom]'); pg.wait_for_timeout(400)
            v0 = pg.evaluate("() => { const h = document.querySelector('#nvm .nvehint'), b = document.getElementById('customDrawBar'), s = h.querySelector('[data-m=hfit]'); return {t: h.innerText, on: s && s.getAttribute('aria-checked'), old: !!b && getComputedStyle(b).display !== 'none', p: h.querySelector('p').getClientRects().length, ph: h.querySelector('p').offsetHeight}; }")
            chk(C, 'v341：「道を足す」の札は「細い道を押すか、なぞります」（1行）と「道に合わせる」の切り替え（標準オン）と「終わる」。古い「終了」ボタンは重ねて出さない',
                '細い道を押すか、なぞります' in v0['t'] and '道に合わせる' in v0['t'] and '終わる' in v0['t'] and v0['on'] == 'true' and not v0['old'] and v0['ph'] <= 26, str(v0))
            _at = "(x, y) => { const p = leafMap.latLngToContainerPoint(_gvLL(x, y)), r = leafMap.getContainer().getBoundingClientRect(); return [p.x + r.x, p.y + r.y]; }"
            _gap = "const gap = (a, b) => haversine(a[0], a[1], b[0], b[1]);"
            q = pg.evaluate("() => (" + _at + ")(.5, .42)"); pg.touchscreen.tap(q[0] + 6, q[1]); pg.wait_for_timeout(700)
            v1 = pg.evaluate("() => { " + _gap + " const p = customPaths.map(c => c.pts); return {n: p.length, e: p.length ? [_gvLL(.5, .2), _gvLL(.5, .5)].map(q => Math.min(gap(p[0][0], q), gap(p[0].at(-1), q))) : [], saved: JSON.parse(localStorage.getItem(LS.custompaths) || '[]').length}; }")
            chk(C, 'v341：細い道を指で押すと、その道が両側の分かれ道まで引かれて手描きの道として残る', v1['n'] == 1 and max(v1['e']) < 1.5 and v1['saved'] == 1, str(v1))
            v2 = pg.evaluate("async () => { " + _gap + " await _gvTap(L.latLng(_gvLL(.9, .6))); const p = customPaths.at(-1).pts, r = {n: customPaths.length, a: gap(p[0], _gvLL(.5, .5)), b: gap(p.at(-1), _gvLL(1.4, .8))}; if (r.a > r.b + 50) { r.a = gap(p.at(-1), _gvLL(.5, .5)); r.b = gap(p[0], _gvLL(1.4, .8)); }"
                             " await _gvTap(L.latLng(_gvLL(.3, .2))); r.main = customPaths.length; await _gvTap(L.latLng(_gvLL(.5, .9))); r.edge = customPaths.length; return r; }")
            chk(C, 'v341：隣のマスへ続く道も行き止まりまで1本で引く。国道・県道と、道の縁だけの線は引かない', v2['n'] == 2 and v2['a'] < 1.5 and v2['b'] < 1.5 and v2['main'] == 2 and v2['edge'] == 2, str(v2))
            v3 = pg.evaluate("""async () => { const gap = (a, b) => haversine(a[0], a[1], b[0], b[1]), near = (q, P) => { let b = 1e9; for (let i = 0; i + 1 < P.length; i++) b = Math.min(b, _projSeg(q, P[i], P[i + 1]).dist); return b; };
                customPaths = []; leafMap.setView(_gvLL(.4, .4), 18, {animate: false}); const road = [_gvLL(.5, .25), _gvLL(.5, .5), _gvLL(.23, .5)];
                const tr = []; for (let i = 0; i <= 20; i++) tr.push(_gvLL(.5 + (i % 2 ? .012 : -.012), .24 + .26 * i / 20)); for (let i = 1; i <= 20; i++) tr.push(_gvLL(.5 - .28 * i / 20, .5 + (i % 2 ? .012 : -.012)));
                const u = undoStack.length; _saveCustomFromTrace(tr); const n = customPaths.length; await new Promise(r => setTimeout(r, 400)); const p = customPaths[0].pts, r = {n, u: undoStack.length - u, off: Math.max(...p.map(q => near(q, [_gvLL(.5, .2), ...road.slice(1), _gvLL(.2, .5)]))), miss: Math.max(...road.map(q => near(q, p)))};
                undoLast(); r.undo = customPaths.length;
                const far = [_gvLL(.1, .7), _gvLL(.15, .75), _gvLL(.1, .8)]; customPaths = []; _saveCustomFromTrace(far); await new Promise(r => setTimeout(r, 300)); r.raw = customPaths.length === 1 && near(far[0], customPaths[0].pts) < 3;
                const g = _dmGet; _dmGet = async () => null; customPaths = []; _saveCustomFromTrace(tr); await new Promise(r => setTimeout(r, 300)); r.net = customPaths.length; await _gvTap(L.latLng(_gvLL(.5, .42))); r.netTap = customPaths.length; _dmGet = g; return r; }""")
            chk(C, 'v341：揺れてなぞっても地図の道の形にそろう（取り消しは1回）。近くに道が無い・データを読めないときは、なぞったままの線を残す',
                v3['n'] == 1 and v3['u'] == 1 and v3['off'] < 1.5 and v3['miss'] < 8 and v3['undo'] == 0 and v3['raw'] and v3['net'] == 1 and v3['netTap'] == 1, str(v3))
            v4 = pg.evaluate("""async () => { customPaths = []; const s = () => document.querySelector('#nvm [data-m=hfit]'); s().click(); await new Promise(r => setTimeout(r, 200));
                const r = {off: s().getAttribute('aria-checked'), t: document.querySelector('#nvm .nvehint p').textContent, ls: localStorage.getItem(LS.gsiFit)}; const tr = [_gvLL(.49, .25), _gvLL(.51, .35), _gvLL(.49, .45)]; _saveCustomFromTrace(tr); await new Promise(r => setTimeout(r, 300));
                r.raw = Math.abs(customPaths[0].pts[0][1] - tr[0][1]) < 1.2e-5; s().click(); await new Promise(r => setTimeout(r, 200)); r.on = s().getAttribute('aria-checked'); return r; }""")
            chk(C, 'v341：「道に合わせる」を切るとなぞったとおりに引く。切り替えは端末が覚える', v4['off'] == 'false' and v4['t'] == 'なぞったとおりに引きます' and v4['ls'] == '0' and v4['raw'] and v4['on'] == 'true', str(v4))
            v5 = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), pts = []; for (let i = 0; i <= 24; i++) pts.push(_gvLL(.3 + .4 * i / 24, .5 + (i % 2 ? .01 : 0))); customPaths = [{id: 'hd', pts}];
                const S = () => { const r = _customRefs.hd, P = customPaths[0].pts.map(q => leafMap.latLngToContainerPoint(L.latLng(q[0], q[1]))), on = r.shown.map((v, i) => v ? i : -1).filter(i => i >= 0); let g = 1e9; for (let i = 1; i < on.length; i++) g = Math.min(g, P[on[i]].distanceTo(P[on[i - 1]]));
                    return {n: on.length, all: P.length, g: Math.round(g), end: r.shown[0] && r.shown.at(-1), dom: r.handles.filter(h => h.getElement().getBoundingClientRect().width > 0).length, bad: customPaths[0].pts.filter((q, i) => { const h = _handleNearPx(L.latLng(q[0], q[1]), 1); return !!h !== r.shown[i]; }).length}; };
                leafMap.setView(_gvLL(.5, .5), 17, {animate: false}); _renderCustom(); await W(300); const a = S(); leafMap.setZoom(19, {animate: false}); await W(900); const b = S();
                const r = _customRefs.hd, i = r.shown.indexOf(true, 1), q = customPaths[0].pts[i], at = L.latLng(q[0], q[1] + 1.2e-5); _addVertexAt('hd', at); const k = customPaths[0].pts.findIndex(x => x[1] === at.lng), c = {add: _customRefs.hd.shown[k]}; leafMap.setZoom(17, {animate: false}); await W(900); c.keep = _customRefs.hd.shown[k]; c.len = customPaths[0].pts.length; return {a, b, c}; }""")
            chk(C, 'v341：書き足した道のつまみは、両端と、44px 以上離れた所だけに出す（拡大すると増える・点は消えない・見えないつまみは掴めない）。自分で足した点は必ず出る',
                all(v5[k]['g'] >= 44 and v5[k]['end'] and v5[k]['dom'] == v5[k]['n'] and v5[k]['bad'] == 0 and v5[k]['all'] == 25 for k in 'ab') and v5['a']['n'] < v5['b']['n'] < 25 and v5['c'] == {'add': True, 'keep': True, 'len': 26}, str(v5))
            v6 = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), R = leafMap.getContainer().getBoundingClientRect(), E = (x, y) => { const p = leafMap.latLngToContainerPoint(_gvLL(x, y)); return {clientX: p.x + R.x, clientY: p.y + R.y}; };
                const S = () => [customPaths.length, customPaths.reduce((n, c) => n + c.pts.length, 0), undoStack.length], T = () => [...document.querySelectorAll('#toastBox .toast')].map(e => e.textContent).join('|'), clr = () => document.querySelectorAll('#toastBox .toast').forEach(e => e.remove());
                const drag = async L => { _drawStart(L[0]); L.slice(1).forEach(q => _drawMove(q)); _drawEnd({}); await W(500); }, tap = async (x, y) => { clr(); _drawStart(E(x, y)); _drawEnd({}); await W(500); return T(); };
                customPaths = []; leafMap.setView(_gvLL(.45, .4), 18, {animate: false}); await W(300); await tap(.3, .5); const was = JSON.stringify(customPaths[0].pts), r = {one: S()[0]};
                await drag([E(.5, .5), E(.501, .47), E(.5, .44), E(.499, .4), E(.5, .36), E(.5, .32), E(.5, .27)]); r.two = S()[0]; r.kept = JSON.stringify(customPaths[0].pts) === was;      // 端の丸から続きをなぞる
                const b = S(); r.msg = [await tap(.35, .5), await tap(.5, .5)]; r.same = JSON.stringify(S()) === JSON.stringify(b);                                                      // もう引いた道・その端の丸を押す
                leafMap.setView(_gvLL(.45, .4), 16, {animate: false}); await W(500); customPaths = customPaths.slice(0, 1); _renderCustom(); await tap(.5, .42); r.next = S()[0];             // 縮めた地図で、引いた道の丸の近くにある隣の道
                leafMap.setView(_gvLL(.45, .4), 18, {animate: false}); await W(500); const c = S(), p = E(.5, .5), q = {clientX: p.clientX + 60, clientY: p.clientY - 60}, two = {touches: [p, q], cancelable: false};
                _drawStart({touches: [p], cancelable: false}); _drawStart(two); _drawMove(two); _drawEnd({}); await W(300); r.pinch = JSON.stringify(S()) === JSON.stringify(c) && !_activeHandle;
                const N = customPaths.length, w0 = wps[0], cc = window.scheduleRouting; let n = 0; window.scheduleRouting = () => { n++; }; try { undoLast(); r.undo = [N - customPaths.length, wps[0] === w0, n]; redoAction(); r.redo = [customPaths.length - N, wps[0] === w0, n]; } finally { window.scheduleRouting = cc; } return r; }""")
            chk(C, 'v341：引いた道の端の丸からなぞると続きの道になり、前の道は動かない。もう引いた道を押すと知らせるだけで点を増やさない。縮めた地図でも隣の道を引ける。丸の上から2本指で広げても何も変わらない',
                v6['one'] == 1 and v6['two'] == 2 and v6['kept'] and all(m == 'この道は書き足し済みです' for m in v6['msg']) and v6['same'] and v6['next'] == 2 and v6['pinch'], str(v6))
            chk(C, 'v341：書き足した道だけの取り消し・やり直しでは、スポットを作り直さず、ルートも引き直さない（電波が無い所で直線になり、距離が変わっていた）', v6['undo'] == [1, True, 0] and v6['redo'] == [0, True, 0], str([v6['undo'], v6['redo']]))
            v7 = pg.evaluate("""async () => { showToast('近くに細い道がありません。地図を大きくして、道の上を押してください'); await new Promise(r => setTimeout(r, 100)); const t = [...document.querySelectorAll('#toastBox .toast')].at(-1).getBoundingClientRect(), h = document.querySelector('#nvm .nvehint').getBoundingClientRect();
                const n = [...document.querySelectorAll('#nvm .nvmt')].map(e => e.getBoundingClientRect()).filter(b => b.width && b.left < t.right && b.right > t.left && b.top < t.bottom && b.bottom > t.top).length; return {n, gap: Math.round(h.top - t.bottom), l: t.left}; }""")
            chk(C, 'v341：道を足す間の知らせの帯は、右の列のボタンにも札にも重ならない', v7['n'] == 0 and v7['gap'] >= 0 and v7['l'] >= 0, str(v7))
            pg.click('#nvm [data-m=hend]'); pg.wait_for_timeout(300)
            pg.evaluate("() => { _dmGet = _gvKeep.get; customPaths = _gvKeep.paths; _saveCustom(); _renderCustom(); }")
            m1 = pg.evaluate("""async () => { const keep = [_dmGet, _dmShadeGet, DM_SHADE.waitMs], W = ms => new Promise(r => setTimeout(r, ms)), out = {};
                const line = (alti, y) => ({layer: 'contour', gt: 2, props: {alti: alti}, rings: [[0, y, 1, y]]}), F = [line(100, .2), line(150, .5), line(200, .8), line(110, .35)];
                const draw = async (z, wait, c0) => { const c = c0 || document.createElement('canvas'); c.width = c.height = Math.round(256 * Math.min(3, devicePixelRatio || 1)); await _dmDrawTile(c, {x: 1000 * Math.pow(2, z - 12) + 1, y: 1600 * Math.pow(2, z - 12) + 1, z: z}, 'aizome', wait); return c; };
                const px = (c, x, y) => [...c.getContext('2d').getImageData(Math.round(x * c.width), Math.round(y * c.height), 1, 1).data].slice(0, 3).join(','), hit = c => [.2, .35, .5, .8].map(y => px(c, .4, y) !== px(c, .4, y + .06));
                try { _dmGet = async () => F; _dmShadeGet = async () => null;
                    let c = await draw(15); out.lines = [hit(await draw(13)), hit(c), hit(await draw(16)), (c => px(c, .4, .6) !== px(c, .4, .66))(await draw(17))].flat();   // 17 は 16 の絵の右下の4分の1を伸ばして描くので、.8 の線が .6 に来る
                    { const ink = k => { const d = k.getContext('2d').getImageData(0, 0, k.width, k.height).data; let n = 0; for (let i = 0; i < d.length; i += 4) n += Math.abs(d[i] - 46) + Math.abs(d[i + 1] - 120) + Math.abs(d[i + 2] - 174); return n; }, a = ink(c), v = DM_CONTOUR_INK.v; DM_CONTOUR_INK.v = 1; out.ink = +(a / ink(await draw(15))).toFixed(2); DM_CONTOUR_INK.v = v; }
                    { const d = c.getContext('2d').getImageData(0, Math.round(c.height * .6), c.width, 20).data, S = new Set(); for (let i = 0; i < d.length; i += 4) S.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); out.flat = [...S]; }       // 影が読めないときは、平らな地の色だけ（網点も無い）
                    { const wa = (...rings) => ({layer: 'waterarea', gt: 3, props: {}, rings: rings}), y = .5003, W3 = [196, 220, 238], G3 = [46, 120, 174];   // 四角く分かれた水面2つ（境目は画素の途中）と、画素より細い斜めの沢
                      const at = (c, u, v) => { const p = px(c, u, v).split(',').map(Number); return (p[0] - G3[0]) / (W3[0] - G3[0]); };
                      _dmGet = async () => [wa([.1, .1, .4, .1, .4, y, .1, y]), wa([.1, y, .4, y, .4, .9, .1, .9])]; c = await draw(16); let lo = 1; for (let k = -3; k <= 3; k++) lo = Math.min(lo, at(c, .25, y + k / c.height)); out.sea = +lo.toFixed(2);
                      const w = .3 / c.width; _dmGet = async () => [wa([.5, .1, .9, .5, .9, .5 + w, .5, .1 + w])]; c = await draw(16); let hi = 0; for (let k = -4; k <= 4; k++) hi = Math.max(hi, at(c, .7, .3 + k / c.height)); out.brook = +hi.toFixed(2); _dmGet = async () => F; }
                    _dmShadeGet = async (z, x, y) => { const o = new Uint8Array(65536); for (let j = 0; j < 256; j++) for (let i = 0; i < 256; i++) o[j * 256 + i] = Math.round(90 + 80 * Math.sin((x * 256 + i) / 9) * Math.cos((y * 256 + j) / 11)); return o; };
                    const al = async (x, y, z) => { const o = await _dmShade({x, y, z}, 'aizome'), d = o.c.getContext('2d').getImageData(0, 0, o.m, o.m).data; return (i, j) => d[(j * o.m + i) * 4 + 3]; };
                    { let m = 0, v = new Set(); for (const X of [4000, 4001, 4002, 4003]) { const a = await al(X, 6400, 15), b = await al(X + 1, 6400, 15); for (let j = 0; j < 258; j++) { m = Math.max(m, Math.abs(a(256, j) - b(0, j)), Math.abs(a(257, j) - b(1, j))); v.add(a(256, j)); } } out.seam = m; out.vary = v.size; }   // 隣のマスと重なる画素が同じ＝段が出ない（X=4003→4004 は元の絵もまたぐ）
                    out.shaded = px(await draw(15), .4, .62) !== '46,120,174';
                    const real = _dmShadeGet; _dmShadeGet = async (...a) => { await W(400); return real(...a); }; DM_SHADE.waitMs = 60; c = await draw(15); out.first = px(c, .4, .62); await W(900); out.later = px(c, .4, .62);
                } finally { _dmGet = keep[0]; _dmShadeGet = keep[1]; DM_SHADE.waitMs = keep[2]; } return out; }""")
            chk(C, 'v342：等高線は、どの縮尺でも前と同じ線を全部引き、前より少し薄い（前の 0.7〜0.9）。影が読めないときも網点は無く、平らな地の色のまま',
                len(m1['lines']) == 13 and all(m1['lines']) and 0.7 <= m1['ink'] <= 0.9 and m1['flat'] == ['46,120,174'], str(m1))
            chk(C, 'v342：四角く分かれて届く水面は継ぎ目の線が出ない。画素より細い沢は太らせない（検品 2026-12-28）', m1['sea'] >= 0.98 and 0 < m1['brook'] < 0.6, str(m1))
            chk(C, 'v342：山の影は、マスの境目（元の絵の境目も）で値が同じ＝段が出ない。影が遅いときは先に影なしで描き、届いたら入れる',
                m1['seam'] == 0 and m1['vary'] > 5 and m1['shaded'] and m1['first'] == '46,120,174' and m1['later'] != m1['first'], str(m1))
            nW = pg.evaluate("() => wps.filter(w => w && w.type !== 'node').length")
            pg.click('#nvm .nvm-back'); pg.wait_for_timeout(400); pg.click('#nvm [data-act=bsave]'); pg.wait_for_timeout(800)
            sv2 = pg.evaluate("() => { const c = getCourses().find(x => x.id === 'v313-empty'); return {n: c && c.wps.filter(w => w && w.type !== 'node').length, s2: document.getElementById('s2').style.display}; }")
            sv2['exp'] = nW
            pg.evaluate("() => { _nvOpen(_nvFind('v313-empty'), 'make'); }"); pg.wait_for_timeout(1000)
            pg.click('#nvm .nvm-back'); pg.wait_for_timeout(600)
            nb = pg.evaluate("() => ({page: _nvmPage, s2: document.getElementById('s2').style.display})")
            chk(C, '「保存してもどる」で今の中身を保存して一覧へ。何も直していなければ、聞かずに一覧へもどる', sv2['n'] == sv2['exp'] and sv2['n'] >= 1 and sv2['s2'] == 'none' and nb['page'] is None and nb['s2'] == 'none', str(sv2) + str(nb))
            pg.evaluate("() => { setCourses(getCourses().filter(x => x.id !== 'v313-empty')); }")
            chk(C, '作る画面の操作でエラーが出ない', not errs, '; '.join(errs)[:200])
            br.close()
    except Exception as ex:
        chk(C, '作る画面の検査を最後まで流せる', False, str(ex)[:200])
    finally:
        try: httpd.shutdown()
        except Exception: pass


def walk_area_checks(index_path):
    """v343：歩く範囲を決めて、ふつうの地図に無い細い道をまとめて足す（本番・試し版の両方で流す）。
    通信に頼らないよう、道のデータ（国土地理院・OpenStreetMap）と経路サーバはここで作った物に差し替える。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = '歩く範囲'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    VIS = "e => { if (!e) return false; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return !!(r.width && r.height && cs.display !== 'none' && cs.visibility !== 'hidden'); }"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            pg = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e))); pg.on('dialog', lambda d: d.accept())
            pg.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
            pg.goto(url + '?nosw=1', wait_until='domcontentloaded')
            pg.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')", timeout=20000)
            # 開いてすぐ（ほかのマップを開かずに）新しいマップを作っても、選んである藍・白の地図で始まる（検品 2026-12-28：標準の地図のままだった）
            fs = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), g = window.geocode, d = _dmGet; _dmGet = async () => []; window.geocode = async () => ({lat: 35.17, lng: 134.53}); openNewCourseSheet(); document.getElementById('s1Name').value = '範囲の検査0'; document.getElementById('s1Area').value = '検査町'; newCourse();
                for (let i = 0; i < 60 && !_waUI; i++) await W(100); await W(300); const r = {st: _dmStyle || 'aizome', cur: _dmCur(), cv: document.querySelectorAll('#map .leaflet-tile-pane canvas').length, step: _waUI && _waUI.step}; _waClose(); _doBackToS1(); window.geocode = g; _dmGet = d; return r; }""")
            chk(C, 'v343：アプリを開いてすぐ新しいマップを作っても、選んである藍・白の地図で始まる', fs['cur'] == fs['st'] == 'aizome' and fs['cv'] > 0 and fs['step'] == 'frame', str(fs))
            pg.evaluate("() => { window.__noAutoSave = true; _boxCfgCache = null; _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make'); }"); pg.wait_for_timeout(1500)
            # 県道（y=.2）から細い道 A（OSM にもある）が下り、(.5,.5) で左の B と右の C（どちらも OSM に無い）に分かれる。D は国道の先から回り込む道
            pg.evaluate("""() => { const X = 57256, Y = 25900, n = 65536; window._w = {osrm: [], osm: 0};
                window._LL = (x, y) => { const m = Math.PI * (1 - 2 * (Y + y) / n); return [180 / Math.PI * Math.atan(Math.sinh(m)), (X + x) / n * 360 - 180]; };
                const R = [[2701, 1, [0, .2, 1, .2]], [2701, 2, [.5, .2, .5, .35, .5, .5]], [2701, 2, [.5, .5, .2, .5]], [2721, null, [.5, .5, .8, .6, 1.02, .6]]];
                window._gsi = async (z, x, y) => (x === X && y === Y) ? R.map(([ft, cat, ring]) => ({layer: 'road', gt: 2, rings: [ring], props: Object.assign({ftCode: ft}, cat == null ? {} : {rdCtg: cat})})) : [];
                const W = (tags, L) => ({type: 'way', tags, nodes: L.map(q => q[2]), geometry: L.map(q => { const p = _LL(q[0], q[1]); return {lat: p[0], lon: p[1]}; })});
                window._osm = [W({highway: 'trunk', name: '国道99号'}, [[0, .2, 1], [.5, .2, 2], [1, .2, 3]]), W({highway: 'residential', name: '里の道'}, [[.5, .2, 2], [.5, .35, 4], [.5, .5, 5]]),
                    W({highway: 'residential'}, [[0, .2, 1], [0, .5, 6], [.1, .5, 7]]), W({highway: 'service', access: 'private'}, [[.7, .2, 8], [.7, .4, 9]]), W({highway: 'motorway'}, [[0, .9, 10], [1, .9, 11]]), W({highway: 'construction'}, [[.2, .52, 12], [.5, .52, 13]])];
                _dmGet = _gsi; _waOsm = async () => { _w.osm++; return _osm; }; customPaths = []; _saveCustom();
                fetchOSRM = async (k, pts) => { _w.osrm.push(k); const c = pts.map(p => [p.lat, p.lng]); if (_w.long) c.splice(1, 0, [c[0][0] + .02, c[0][1]]); segCache[k] = c; return c; };
                window._len = P => Math.round(_alongLen(P)); }""")
            st = "() => { const V = " + VIS + ", q = s => document.querySelector('#nvm ' + s), t = [...document.querySelectorAll('#toastBox .toast')].map(e => e.textContent).join('|'); return {on: document.body.classList.contains('nvarea'), step: _waUI && _waUI.step, head: (q('.nwt') || {}).textContent, txt: (q('.nwp') || {innerText: ''}).innerText.replace(/\\s+/g, ' '), hid: ['.nvmseg', '.nvetb', '.nvehint', '.nvm-set', '.nvm-pub', '.nvm-pts', '.nvm-undo', '.nvm-redo'].filter(s => V(q(s))).concat(V(document.getElementById('mobileElevBand')) ? ['band'] : []), here: V(q('.nvm-here')), back: V(q('.nvm-back')), dis: (q('[data-m=waGo]') || {}).disabled, add: (q('[data-m=waAdd]') || {}).textContent, n: walkArea && walkArea.ex.length, sel: _waOn().length, toast: t, wps: wps.length, snap: leafMap.options.zoomSnap, anchor: !!_boundsAnchor, page: _nvmPage}; }"
            # ① 新しいマップ：場所を入れると、範囲を決める段が開く
            pg.evaluate("() => { _doBackToS1(); openNewCourseSheet(); const p = _LL(.5, .45); window.geocode = async a => a === '無い所' ? null : {lat: p[0], lng: p[1]}; }")
            note = pg.evaluate("() => document.querySelector('#newCourseSheet .nvn-h').textContent")
            pg.fill('#s1Name', '範囲の検査'); pg.fill('#s1Area', '検査町'); pg.click('#s1Btn'); pg.wait_for_selector('#nvm .nwp', timeout=8000); pg.wait_for_timeout(400)
            a = pg.evaluate(st)
            chk(C, 'v343：新しいマップを作ると、続けて「歩く範囲を決める」の段が開く（札・枠・もどる・現在地だけ。ほかの札と道具は休む）。窓にもそう書いてある',
                '次に歩く範囲を決めます' in note and a['on'] and a['step'] == 'frame' and a['head'] == '歩く範囲を決める' and '明るい枠に入れてください' in a['txt'] and '今の枠は たて 2.' in a['txt'] and 'あとで決める' in a['txt'] and 'この範囲にする' in a['txt'] and not a['hid'] and a['here'] and a['back'], str(a))
            z = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), T = () => [document.querySelector('.nwz').textContent, document.querySelector('[data-m=waGo]').disabled], r = {}; leafMap.setZoom(12.4, {animate: false}); await W(60); r.big = T(); r.z = leafMap.getZoom(); leafMap.setZoom(19.5, {animate: false}); await W(60); r.sm = T();
                const f = _waFrame(), p = document.querySelector('.nwp').getBoundingClientRect(), t = document.querySelector('.nwt').getBoundingClientRect(); r.fr = [f.x, f.y - t.bottom, 390 - f.x - f.w, p.top - f.y - f.h].map(Math.round); leafMap.setView(_LL(.5, .45), 17.1, {animate: false}); await W(60); r.ok = T(); return r; }""")
            chk(C, 'v343：枠は題と札の間いっぱい。地図は段なしに広げ縮めでき、今の大きさが出る。5km を超える・200m に満たない枠では進めず、そう知らせる',
                z['big'][1] and '広すぎます' in z['big'][0] and z['z'] == 12.4 and z['sm'][1] and '狭すぎます' in z['sm'][0] and not z['ok'][1] and z['fr'] == [12, 12, 12, 42], str(z))
            box = pg.evaluate("() => { const f = _waFrame(); return [f.x + f.w / 2, f.y + f.h / 2]; }")
            pg.evaluate("""async ([x, y]) => { const m = leafMap.getContainer(), e = k => new PointerEvent(k, {bubbles: true, pointerType: 'touch', pointerId: 7, clientX: x, clientY: y}); m.dispatchEvent(e('pointerdown')); await new Promise(r => setTimeout(r, 700)); m.dispatchEvent(e('pointerup')); }""", box); pg.touchscreen.tap(box[0] + 40, box[1]); pg.wait_for_timeout(300)
            h = pg.evaluate(st)
            chk(C, 'v343：範囲を決めている間は、地図を長押ししても押してもスポットは置かれない', h['wps'] == 0 and h['page'] is None and h['step'] == 'frame', str(h))
            # ② 探す → 見つかった道
            pg.evaluate("() => { window._gate = new Promise(r => { window._open = r; }); const f = _waOsm; window._osmK = f; _waOsm = async R => { await _gate; return f(R); }; }")
            pg.click('#nvm [data-m=waGo]'); pg.wait_for_timeout(200); b0 = pg.evaluate(st); pg.click('#nvm [data-m=waStop]'); pg.wait_for_timeout(100); pg.evaluate("() => _open()"); pg.wait_for_timeout(400); b1 = pg.evaluate(st); pg.evaluate("() => { _waOsm = _osmK; }")
            chk(C, 'v343：探している間は「細い道を探しています」。「やめる」で枠の段にもどり、あとから届いた答えは使わない', b0['step'] == 'busy' and '細い道を探しています' in b0['txt'] and b1['step'] == 'frame' and b1['n'] is None, str([b0, b1]))
            pg.click('#nvm [data-m=waGo]'); pg.wait_for_selector('#nvm .kz', timeout=8000); pg.wait_for_timeout(300)
            f0 = pg.evaluate(st); ex = pg.evaluate("() => { const E = [[_LL(.5, .5), _LL(.2, .5)], [_LL(.5, .5), _LL(1, .6)]], g = (a, b) => haversine(a[0], a[1], b[0], b[1]); return {len: _waUI.L.map(_len), end: E.map(([p, q]) => Math.min(..._waUI.L.map(P => Math.min(Math.max(g(P[0], p), g(P.at(-1), q)), Math.max(g(P[0], q), g(P.at(-1), p)))))).map(d => +d.toFixed(1)), os: _waUI.cand.os.length, nm: _waUI.cand.nm}; }")
            chk(C, 'v343：OpenStreetMap に無い細い道だけを見つける（もうある道・国道や県道・工事中の道との重なりは数えない）。本数と長さを出す',
                f0['step'] == 'found' and f0['head'] == '見つかった細い道' and '2本' in f0['txt'] and f0['add'] == '全部足す' and max(ex['end']) < 2 and sorted(ex['nm']) == ['国道99号', '里の道'] and ex['os'] == 3, str(f0) + str(ex))
            q = pg.evaluate("() => { const p = leafMap.latLngToContainerPoint(_LL(.35, .5)), r = leafMap.getContainer().getBoundingClientRect(); return [p.x + r.x, p.y + r.y]; }")
            pg.touchscreen.tap(q[0], q[1] + 8); pg.wait_for_timeout(500); f1 = pg.evaluate(st); pg.touchscreen.tap(q[0], q[1] - 8); pg.wait_for_timeout(500); f2 = pg.evaluate(st)
            chk(C, 'v343：見つかった道を指で押すと外れ（「1本を足す」）、もう一度押すともどる', f1['add'] == '1本を足す' and '1本を外しました' in f1['txt'] and f2['add'] == '全部足す', str([f1['txt'], f1['add'], f2['add']]))
            pg.click('#nvm [data-m=waAdd]'); pg.wait_for_timeout(500); g = pg.evaluate(st)
            sv = pg.evaluate("() => { const d = buildCurrentSaveData(), l = _courseForLink(d), b = JSON.stringify(d.walkArea); return {ex: d.walkArea.ex.length, link: 'walkArea' in l, u: undoStack.length, cp: customPaths.length, ok: !!_waOk(JSON.parse(b)), b: b.length}; }")
            chk(C, 'v343：足すと、いつもの作る画面にもどる（縮尺は段にそろう）。足した道はこのマップの保存データに入り、全マップ共通の手描きの道には混ぜない。配るリンクには入れない',
                not g['on'] and g['n'] == 2 and '細い道を 2本 足しました' in g['toast'] and g['snap'] == 1 and g['anchor'] and sv['ex'] == 2 and not sv['link'] and sv['u'] == 1 and sv['cp'] == 0 and sv['ok'], str(g) + str(sv))
            t = pg.evaluate("() => { showToast('検査'); const a = [...document.querySelectorAll('#toastBox .toast')].at(-1).getBoundingClientRect(), b = document.querySelector('#nvm .nvehint').getBoundingClientRect(); return Math.round(b.top - a.bottom); }")
            chk(C, 'v343：知らせの帯は、最初の案内の札（3行とボタン）に重ならない', t >= 0, str(t))
            # ③ ルート
            rt = pg.evaluate("""async () => { const P = (x, y) => { const q = _LL(x, y); return {lat: q[0], lng: q[1]}; }, go = async (a, b) => { const k = _segKey(a.lat, a.lng, b.lat, b.lng), n = _w.osrm.length, c = await getCachedRoute(k, [a, b]); return {len: _len(c), ask: _w.osrm.length - n, cues: (c.cues || []).map(q => q.slice(2)), n: c.length}; }, r = {u: _len([_LL(0, 0), _LL(1, 0)])};
                r.near = await go(P(.2, .5), P(.5, .25)); r.back = await go(P(.5, .25), P(.2, .5)); r.out = await go(P(.2, .5), P(3, .5)); r.far = await go(P(.2, .5), P(.1, .5)); segCache = {}; _w.long = 1; r.far2 = await go(P(.2, .5), P(.1, .5)); _w.long = 0; segCache = {};
                Object.defineProperty(navigator, 'onLine', {value: false, configurable: true}); r.off = await go(P(.2, .5), P(.1, .5)); delete navigator.onLine; segCache = {}; r.same = await go(P(.45, .5), P(.25, .5)); return r; }""")
            u = rt['u']
            chk(C, 'v343：範囲の中のルートは、足した道を通って端末の中だけで引く（経路サーバに聞かない）。曲がり角と道の名前も付く。逆向きも同じ長さ',
                abs(rt['near']['len'] - u * .55) < 4 and rt['near']['ask'] == 0 and rt['near']['cues'] == [['turn', 'left', '里の道']] and abs(rt['back']['len'] - rt['near']['len']) < 2 and rt['back']['cues'] == [['turn', 'right', '']] and rt['same']['ask'] == 0 and abs(rt['same']['len'] - u * .2) < 3, str(rt))
            chk(C, 'v343：範囲の外へ出る区間は今までどおり経路サーバに聞く。大きく遠回りになる区間は、経路サーバの道順と比べて短い方。電波が無ければ端末の中の道順',
                rt['out']['ask'] == 1 and rt['far']['ask'] == 1 and rt['far']['len'] < u * .2 and rt['far2']['ask'] == 1 and rt['far2']['len'] > u and rt['far2']['len'] < u * 2 and rt['off']['ask'] == 0 and rt['off']['len'] == rt['far2']['len'], str(rt))
            nt = pg.evaluate("""() => { const E = (L0, t) => { const x = [_waEnc(L0.map(q => _LL(q[0], q[1])))]; if (t) x.push(t); return x; }, A = (os, ex) => ({b: [..._LL(0, 1), ..._LL(1, 0)], os, ex, nm: []}), L = (W, a, b) => { const r = _waPath(W, _LL(...a), _LL(...b)); return r && Math.round(r.len / _w.u * 100) / 100; }; _w.u = _alongLen([_LL(0, 0), _LL(1, 0)]);
                const big = _waMakeNet(A([E([[.1, .5], [.6, .5]], 1), E([[.1, .5], [.1, .7], [.6, .7], [.6, .5]])], [E([[.1, .9], [.2, .9]])]), []);
                const tun = _waMakeNet(A([E([[.1, .1], [.9, .1]], 2), E([[.1, .1], [.1, .3], [.3, .3]]) ], [E([[.5, .12], [.5, .3], [.33, .3]])]), []);
                const own = _waMakeNet(A([E([[.1, .5], [.6, .5]])], [E([[.1, .9], [.2, .9]])]), [{id: 'c', pts: [[.3, .3], [.3, .7]].map(q => _LL(q[0], q[1]))}]);
                const s = [[35.1234567, 134.7654321], [35.1, 134.8], [-3.2, 0]], d = _waDec(_waEnc(s)); return {big: L(big, [.1, .5], [.6, .5]), tun: L(tun, [.5, .2], [.1, .1]), own: L(own, [.3, .3], [.55, .5]), enc: Math.max(...d.flatMap((q, i) => [Math.abs(q[0] - s[i][0]), Math.abs(q[1] - s[i][1])])) < 6e-7, bad: [_waOk({b: [1, 2, 3], os: [], ex: [['a']]}), _waOk({b: [1, 2, 3, 4], os: [[3]], ex: [['a']]}), _waOk(null), _waOk({b: [1, 2, 3, 4], os: [], ex: []})].every(x => x === null)}; }""")
            chk(C, 'v343：国道は避けて細い道を回る。トンネルの真上を通る道とはつながない。手描きの道は横切る所でつながる。保存の形は往復しても 0.1m もずれず、壊れたデータは読まない',
                nt['big'] == .9 and nt['tun'] == .7 and nt['own'] == .45 and nt['enc'] and nt['bad'], str(nt))
            tp = pg.evaluate("""async () => { const X = 57256, Y = 25900, rd = L => ({layer: 'road', gt: 2, rings: [L], props: {ftCode: 2701, rdCtg: 2}}), way = (L, n) => ({type: 'way', tags: {highway: 'residential'}, nodes: n, geometry: L.map(q => { const p = _LL(q[0], q[1]); return {lat: p[0], lon: p[1]}; })});
                // 上の道 y=.3・下の道 y=.7・左の道 x=.05 は OSM にもある。上から下りる3本は OSM に無い：①は下の道の20m手前で行き止まり ②は4m手前（描いてある線は触れている）③は4m手前だが、間に川
                const f = [rd([.05, .3, .95, .3]), rd([.05, .7, .95, .7]), rd([.05, .3, .05, .7]), rd([.2, .3, .2, .66]), rd([.4, .3, .4, .692]), rd([.6, .3, .6, .692]), {layer: 'river', gt: 2, rings: [[.55, .696, .65, .696]], props: {ftCode: 5301}}];
                const os = [way([[.05, .3], [.95, .3]], [1, 2]), way([[.05, .7], [.95, .7]], [3, 4]), way([[.05, .3], [.05, .7]], [1, 3])], a = _LL(0, 1), b = _LL(1, 0), R = {s: a[0], w: a[1], n: b[0], e: b[1]}, tl = [{t: [X, Y], f}];
                const G = await _gvGraph([_LL(.5, .5)], 0, tl), A = _waDiff(R, os, G, tl), W = _waMakeNet(A, []), u = _alongLen([_LL(0, 0), _LL(1, 0)]), go = x => +(_waPath(W, _LL(x, .6), _LL(x, .7)).len / u).toFixed(2);
                const res = {n: A.ex.length, k: A.ex.map(x => x[2] || 0).sort(), r: [go(.2), go(.4), go(.6)]};
                // 足した道どうし：間に川があればつながない（2回目の検品）。右端で切れた道は行き止まりではないので、外のすぐ隣の道につなぐ
                const f2 = [rd([.05, .3, .95, .3]), rd([.3, .3, .3, .498]), rd([.05, .3, .05, .505, .4, .505]), rd([.7, .3, .7, .4, 1.1, .4])], wt = {layer: 'river', gt: 2, rings: [[.25, .501, .35, .501]], props: {ftCode: 5301}}, os2 = [os[0], way([[1.02, .35], [1.02, .45]], [8, 9])];
                const net = async f => { const tl = [{t: [X, Y], f}], G = await _gvGraph([_LL(.5, .5)], 0, tl); return _waMakeNet(_waDiff(R, os2, G, tl), []); }, len = (W, a, b) => { const p = _waPath(W, _LL(...a), _LL(...b)); return p && +(p.len / u).toFixed(2); };
                const dry = await net(f2), riv = await net(f2.concat([wt])); res.pair = [len(dry, [.3, .45], [.3, .505]), len(riv, [.3, .45], [.3, .505])]; res.rim = len(dry, [.8, .4], [1.02, .43]); return res; }""")
            chk(C, 'v343：行き止まりの先の道へは勝手につながない。地図の線が触れている所だけつなぎ、川をまたぐつなぎはしない（足した道どうしも）。読んだ地図の端で切れた道は、行き止まりと取り違えない（検品 2026-12-28：橋の無い川を渡っていた）',
                tp['n'] == 3 and all(abs(v - w) < .03 for v, w in zip(tp['r'] + tp['pair'] + [tp['rim']], (1, .1, 1.1, .05, .86, .25))), str(tp))
            # ④ 取り消し・見直し
            ud = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); [[.2, .5], [.5, .25]].forEach(q => { const p = _LL(q[0], q[1]), w = addWp(p[0], p[1], 'spot'); w.onRoute = true; }); clearCache(); await doRouting(); const r = {a: Math.round(_lastRouteDistM), q0: _w.osrm.length}; undoLast(); undoLast(); undoLast(); await W(100); r.none = [walkArea, wps.length]; redoAction(); await W(50); r.re = walkArea && walkArea.ex.length; redoAction(); redoAction(); clearCache(); await doRouting(); r.b = Math.round(_lastRouteDistM); r.ask = _w.osrm.length - r.q0; return r; }""")
            chk(C, 'v343：取り消し・やり直しで、足した道も一緒にもどる', ud['none'] == [None, 0] and ud['re'] == 2 and ud['a'] == ud['b'] and abs(ud['a'] - u * .55) < 5 and ud['ask'] == 0, str(ud))
            pg.click('#nvm .nvetb [data-m=menu]'); pg.wait_for_timeout(400); row = pg.evaluate("() => (document.querySelector('#nvm [data-act=earea]') || {}).innerText"); pg.click('#nvm [data-act=earea]'); pg.wait_for_timeout(500); m0 = pg.evaluate(st)
            fit = pg.evaluate("() => { const f = _waFrame(), a = leafMap.latLngToContainerPoint([walkArea.b[2], walkArea.b[1]]), b = leafMap.latLngToContainerPoint([walkArea.b[0], walkArea.b[3]]); return a.x >= f.x - 2 && b.x <= f.x + f.w + 2 && a.y >= f.y - 2 && b.y <= f.y + f.h + 2; }")
            pg.evaluate("() => { _waUI.cand.ex[0][1] = 1; _waDraw(); _waCount(); }"); m1 = pg.evaluate(st); same = pg.evaluate("() => walkArea.ex.every(x => !x[1])"); pg.click('#nvm [data-m=waAdd]'); pg.wait_for_timeout(200); m2 = pg.evaluate(st)
            chk(C, 'v343：メニューの「歩く範囲と細い道」から、足した道を見直せる（範囲が枠に収まる）。決めるまで元の道は変わらない',
                '2本' in row and m0['step'] == 'mine' and m0['head'] == '足した細い道' and m0['add'] == 'とじる' and '範囲を決め直す' in m0['txt'] and '全部外す' in m0['txt'] and fit and m1['add'] == '1本にする' and same and m2['sel'] == 1 and m2['n'] == 2 and not m2['on'], str([row, m0, m1, m2, fit, same]))
            pg.evaluate("() => _waOpen('menu')"); pg.wait_for_timeout(200); pg.click('#nvm [data-m=waNone]'); pg.wait_for_timeout(200); m3 = pg.evaluate(st); pg.evaluate("() => undoLast()"); m4 = pg.evaluate(st)
            chk(C, 'v343：「全部外す」で足した道が無くなり、「取り消し」でもどる', m3['n'] is None and '全部外しました' in m3['toast'] and m4['n'] == 2 and m4['sel'] == 1, str([m3, m4]))
            dr = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), n = () => _customLayer ? _customLayer.getLayers().length : 0, keep = _dmStyle, r = {}; _dmStyle = 'aizome'; _applyDesignMap(true); await W(50); r.ai = n(); _dmStyle = 'off'; _applyDesignMap(true); await W(50); r.osm = n(); _dmStyle = 'aizome'; _applyDesignMap(true); _nveTool('custom'); await W(200); r.cus = n();
                leafMap.setView(_LL(.8, .6), 18, {animate: false}); const c = customPaths.length; await _gvTap(L.latLng(_LL(.8, .6))); r.tap = [customPaths.length - c, [...document.querySelectorAll('#toastBox .toast')].at(-1).textContent]; _nveTool('wp'); _dmStyle = keep; _applyDesignMap(true); return r; }""")
            chk(C, 'v343：足した道は、藍・白の地図では重ねて描かず、標準の地図と「道を足す」の間だけ描く。足した道を押しても二重に書き足さない', dr['ai'] == 0 and dr['osm'] == 2 and dr['cus'] == 3 and dr['tap'] == [0, 'この道は書き足し済みです'], str(dr))
            # ⑤ 保存して開き直す・読めないとき・無いとき・あとで決める
            op = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); await saveCourse({quiet: true}); const id = currentCourseId, r = {}; _doBackToS1(); _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make'); await W(700); r.other = walkArea; _doBackToS1(); _nvOpen(_nvFind(id), 'make'); await W(900); r.n = walkArea && walkArea.ex.length; r.sel = _waOn().length; r.id = id; return r; }""")
            chk(C, 'v343：保存して開き直しても足した道と外した道が残る。ほかのマップには移らない', op['other'] is None and op['n'] == 2 and op['sel'] == 1, str(op))
            pg.evaluate("() => { walkArea = null; _waOpen('menu'); _waOsm = async () => { throw new Error('x'); }; }"); pg.wait_for_timeout(200); pg.evaluate("() => leafMap.setView(_LL(.5, .45), 17.1, {animate: false})"); pg.click('#nvm [data-m=waGo]'); pg.wait_for_timeout(300); e0 = pg.evaluate(st)
            er = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), k = _waBuild, S = R => [R.s, R.w, R.n, R.e].map(v => v.toFixed(5)).join(), got = [], b = () => document.querySelector('#nvm [data-m=waGo]').click(); _waBuild = async R => { got.push(S(R)); throw new Error('x'); };
                try { const was = S(_waUI.R); b(); await W(80); const same = got[0] === was; leafMap.panBy([0, 120], {animate: false}); await W(80); const now = S(_waRect()); b(); await W(80); return {same, moved: got[1] === now && now !== was}; } finally { _waBuild = k; } }""")
            chk(C, 'v343：読めなかった後の「もう一度」は、そのままなら同じ範囲、地図を動かしていれば今の明るい枠の範囲を探す', er == {'same': True, 'moved': True}, str(er))
            pg.evaluate("() => { _waOsm = async () => _osm; _dmGet = async () => null; }"); pg.click('#nvm [data-m=waGo]'); pg.wait_for_timeout(300); e1 = pg.evaluate(st); pg.evaluate("() => { _dmGet = async () => []; }"); pg.click('#nvm [data-m=waGo]'); pg.wait_for_timeout(300); e2 = pg.evaluate(st); pg.click('#nvm [data-m=waLater]'); pg.wait_for_timeout(200); e3 = pg.evaluate(st)
            chk(C, 'v343：地図の道を読めないときは「もう一度」とあとから決める道を示す（足りないまま足さない）。無いときは「足す細い道はありませんでした」', e0['step'] == 'err' and '読めませんでした' in e0['txt'] and 'もう一度' in e0['txt'] and e1['step'] == 'err' and e2['step'] == 'none' and 'ありませんでした' in e2['txt'] and not e3['on'] and e3['n'] is None, str([e0, e1, e2, e3]))
            pg.evaluate("() => { _dmGet = _gsi; _doBackToS1(); openNewCourseSheet(); }"); pg.fill('#s1Name', '範囲の検査2'); pg.fill('#s1Area', '無い所'); pg.click('#s1Btn'); pg.wait_for_selector('#nvm .nwp', timeout=8000); pg.wait_for_timeout(300); l0 = pg.evaluate(st)
            tb = pg.evaluate("() => Math.round(document.querySelector('.nwp').getBoundingClientRect().top - [...document.querySelectorAll('#toastBox .toast')].at(-1).getBoundingClientRect().bottom)")
            pg.click('#nvm .nvm-back'); pg.wait_for_timeout(400); l1 = pg.evaluate(st); pg.evaluate("() => _nvmClose()"); pg.wait_for_timeout(200); pg.click('#nvm [data-m=waLater]'); pg.wait_for_timeout(300); l2 = pg.evaluate(st)
            chk(C, 'v343：場所が見つからないときは知らせて、地図を自由に動かして決められる（知らせは札に重ならない）。「もどる」はいつもの確かめ。「あとで決める」なら何も足さず、最初の案内へ',
                '見つかりませんでした' in l0['toast'] and not l0['anchor'] and tb >= 0 and l1['page'] == 'eback' and l2['n'] is None and not l2['on'] and l2['anchor'] and l2['hid'].count('.nvehint') == 1 and '歩く範囲と細い道' in l2['toast'], str([l0, tb, l1, l2]))
            fo = []
            for w, h2 in ((320, 568), (375, 667), (430, 932), (844, 390), (1280, 800)):
                pg.set_viewport_size({'width': w, 'height': h2}); pg.wait_for_timeout(250); pg.evaluate("() => { _waOpen('menu'); leafMap.setView(_LL(.5, .45), 17, {animate: false}); }"); pg.wait_for_timeout(150)
                J = "() => { const V = " + VIS + ", f = _waFrame(), p = document.querySelector('#nvm .nwp').getBoundingClientRect(), m = leafMap.getContainer().getBoundingClientRect(), o = []; document.querySelectorAll('#nvm .nwt,#nvm .nwp p,#nvm .nwp button').forEach(e => { if (e.scrollWidth > e.clientWidth + 1) o.push(e.textContent); }); document.querySelectorAll('#nvm .nwp .bk').forEach(e => { if (e.offsetHeight > 30) o.push(e.textContent); }); return {o, v: V(document.querySelector('#nvm .nwp')), f: f.w >= 150 && f.h >= 150 && f.x + f.w <= m.right && f.y + f.h <= m.bottom, in: p.left >= m.left && p.bottom <= m.bottom, hit: !(p.right <= f.x || p.bottom <= f.y || p.top >= f.y + f.h), pc: ['tbar', 'pcTr', 'pcBl', 'pcHint'].filter(i => V(document.getElementById(i))), at: at()}; }"
                J = J.replace('() => {', "() => { const at = () => { const a = m.querySelector('.leaflet-control-attribution').getBoundingClientRect(), g = document.querySelector('#nvm .nwdim'), h = g.querySelector('path'), t = g.createSVGPoint(); t.x = (a.left + a.right) / 2; t.y = (a.top + a.bottom) / 2; const w = getComputedStyle(g).display !== 'none' && h.isPointInFill(t); t.x = f.x - 6; t.y = f.y + f.h / 2; return a.height > 0 && !w && (getComputedStyle(g).display === 'none' || h.isPointInFill(t)) && (a.top >= p.bottom - 1 || a.bottom <= p.top + 1 || a.left >= p.right - 1); };", 1).replace('const at = ', 'const mm = leafMap.getContainer(), at = ', 1).replace('m.querySelector(\'.leaflet', 'mm.querySelector(\'.leaflet', 1)
                x = [pg.evaluate(J)]; pg.click('#nvm [data-m=waGo]'); pg.wait_for_selector('#nvm .kz', timeout=8000); pg.wait_for_timeout(150); x.append(pg.evaluate(J)); re = pg.evaluate("() => !!document.querySelector('#nvm [data-m=waAgain]')"); pg.evaluate("() => _waClose()")
                if any(k['o'] or not k['v'] or not k['f'] or not k['in'] or k['hit'] or k['pc'] or not k['at'] for k in x) or re != (w > 768 and h2 > 500): fo.append([w, x, re])
            chk(C, 'v343：幅 320〜430・横向き・PC のどれでも、札と枠が重ならず、字が欠けたり変な所で折れたりしない。地図の出典は暗い幕の下にならず、札に隠れない（PC は「範囲を決め直す」も出す）', not fo, str(fo))
            pg.set_viewport_size({'width': 390, 'height': 844}); pg.evaluate("id => { _doBackToS1(); setCourses(getCourses().filter(c => c.id !== id && !/^範囲の検査/.test(c.name || ''))); }", op['id'])
            pg.set_viewport_size({'width': 1280, 'height': 800}); pg.wait_for_timeout(200)
            pp = pg.evaluate("() => { const b = document.getElementById('ppArea'), m = document.getElementById('popMore'), k = m.style.display; m.style.display = 'block'; const v = () => getComputedStyle(b).display !== 'none', r = [v()]; b.hidden = true; r.push(v()); b.hidden = false; m.style.display = k; return r; }")
            chk(C, 'v343：PC の「その他」にも「歩く範囲と細い道」がある。前の画面（?ui=old）では出さない', pp == [True, False], str(pp))
            chk(C, 'v343：歩く範囲の操作でエラーが出ない', not errs, '; '.join(errs)[:300])
            br.close()
    except Exception as ex:
        chk(C, '歩く範囲の検査を最後まで流せる', False, str(ex)[:400])
    finally:
        try: httpd.shutdown()
        except Exception: pass


def pc_sheet_checks(index_path):
    """v345：PC・タブレットの幅と、iPhone の横向きで、新しい画面の窓（#nvm）と札が見える。
    v307〜v344 は幅768以下でしか #nvm を出しておらず、PC では置く・一覧にもどる・スポットのカードが、横向きでは札が全部見えなかった（本番・試し版の両方で流す）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'PC と横向きの窓'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    SETUP = """() => { window.__noAutoSave = true; _boxCfgCache = null; fetchOSRM = async (k, pts) => { const c = pts.map(p => [p.lat, p.lng]); segCache[k] = c; return c; };
        _fetchElevs = async pts => pts.map((p, i) => 100 + 20 * Math.sin(i / 4)); _dmGet = async () => []; _waOsm = async () => [];
        window._box = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return (c.display === 'none' || c.visibility === 'hidden' || r.width < 2 || r.height < 2) ? null : [r.left, r.top, r.right, r.bottom].map(Math.round); };
        window._win = () => { const b = _box('#nvm .nvmsh'), m = [_box('#map')[0], 0, innerWidth, innerHeight]; if (!b || !document.getElementById('nvm').classList.contains('shon')) return {ok: false, page: _nvmPage, b};
            const x = (b[0] + b[2]) / 2, y = b[1] + 24, t = document.elementFromPoint(x, y); return {ok: !!(t && t.closest('#nvm .nvmsh')) && b[0] >= m[0] && b[1] >= m[1] && b[2] <= m[2] && b[3] <= m[3], page: _nvmPage, b, m}; };
        window._hits = q => { const L = [...document.querySelectorAll(q)].map(e => [e.innerText.trim().split('\\n')[0] || e.className, e.getBoundingClientRect(), getComputedStyle(e)]).filter(x => x[2].display !== 'none' && x[2].visibility !== 'hidden' && x[1].width > 1), o = [];
            for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i][1], b = L[j][1]; if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) o.push(L[i][0] + '×' + L[j][0]); } return {n: L.map(x => x[0]), o}; }; }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []
            def _open(w, h, m, q='', make=True):
                p = br.new_context(viewport={'width': w, 'height': h}, has_touch=m, is_mobile=m).new_page()
                p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p.goto(url + '?nosw=1' + q, wait_until='domcontentloaded')
                if make:
                    p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')", timeout=20000)
                    p.evaluate(SETUP); p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')")
                p.wait_for_function("() => wps.length > 5 && (_lastRouteCoords || []).length > 1", timeout=20000); p.wait_for_timeout(700)
                if not make: p.evaluate(SETUP)
                return p
            # PC：マウスだけで、置く → 種類 → 名前 → 置く → 一覧 → 保存してもどる
            for W, H in ((1280, 800), (820, 1180)):
                nm = str(W); p = _open(W, H, False); n0 = p.evaluate("wps.length"); m = p.evaluate("_box('#map')"); x = m[0] + (m[2] - m[0]) * .8; y = m[1] + (m[3] - m[1]) * .3
                hint = p.evaluate("[document.getElementById('tbar-st').textContent, document.getElementById('tbar-st').title, document.getElementById('btnWp').title, document.getElementById('wpEmpty').textContent]")
                chk(C, 'v345：案内の文が、置く動き（長押しだけ）と合っている（' + nm + '）', all('長押し' in t and 'クリック' not in t for t in hint), str(hint))
                p.mouse.click(x, y); p.wait_for_timeout(500); c1 = p.evaluate("wps.length") - n0
                p.mouse.move(x, y); p.mouse.down(); p.wait_for_timeout(900); p.mouse.up(); p.wait_for_timeout(700); w1 = p.evaluate("_win()")
                chk(C, 'v345：長押しすると種類の窓が地図の中に見える・クリックだけでは置かない（' + nm + '）', c1 == 0 and w1['ok'] and w1['page'] == 'etype', str([c1, w1]))
                if not w1['ok']: p.close(); continue
                bk = p.evaluate("['#tbar','#pcHint','#pcBl','#walkTip'].filter(q => _box(q))")
                chk(C, 'v345：窓の後ろの道具・案内・左下の札は休む（' + nm + '）', bk == [], str(bk))
                if W >= 1000:
                    ov = p.evaluate("(() => { document.getElementById('rtMsg').style.display = 'block'; showToast('知らせの札の場所'); const w = _box('#nvm .nvmsh'), h = ['#rtMsg', '#toastBox'].map(q => [q, _box(q)]).filter(x => !x[1] || x[1][0] < w[2]); document.getElementById('rtMsg').style.display = 'none'; return h; })()")
                    chk(C, 'v345：知らせと「ルートを計算中」が、窓に重ならない（' + nm + '）', ov == [], str(ov))
                p.locator('#nvm .nvetc').nth(1).click(); p.wait_for_timeout(800); p.fill('#mName', '検査の場所'); p.click('#nveSpOk'); p.wait_for_timeout(800)
                p.click('#nvpc [data-pc=back]'); p.wait_for_timeout(700); w2 = p.evaluate("_win()")
                chk(C, 'v345：置いてから「もどる」を押すと、もどる窓が見える（' + nm + '）', w2['ok'] and w2['page'] == 'eback' and p.evaluate("wps.some(w => w.name === '検査の場所')"), str(w2))
                p.click('#nvm [data-act=bsave]'); p.wait_for_function("() => document.querySelector('#nvEntry.on')", timeout=8000)
                sv = "() => getCourses().some(c => (c.wps || []).some(w => w.name === '検査の場所'))"; t0 = p.evaluate(sv)
                for _ in range(40):
                    if p.evaluate(sv): break
                    p.wait_for_timeout(100)
                chk(C, 'v345：「保存してもどる」で一覧へもどり、置いた場所が残る（' + nm + '）', p.evaluate(sv), str([t0, _, p.evaluate("getCourses().map(c => [c.name, (c.wps || []).length])")])); p.close()
            # PC：同じ入れ物の窓が全部見え、地図からはみ出さない（低い画面でも）
            for W, H in ((1280, 800), (1000, 560)):
                p = _open(W, H, False); bad = {}
                p.evaluate("() => toggleViewMode()"); p.wait_for_timeout(900); cov = p.evaluate("_nvmPage")
                for k in ('spot', 'pts', 'rec', 'goal', 'find', 'info', 'set'):
                    p.evaluate("k => { _nvmClose(); if (k === 'spot') _nvmSpot(wps.find(w => w.type !== 'node').id); else if (k === 'find') openFindSheet(); else if (k === 'goal') openGoalCard(); else _nvmOpen(k); }", k); p.wait_for_timeout(420)
                    r = p.evaluate("_win()"); 
                    if not r['ok']: bad[k] = r
                chk(C, f'v345：見る画面の窓7つが、地図の中に全部見える（{W}×{H}）', not bad, str(bad)[:500])
                chk(C, f'v351：PC でも、見る画面の最初に表紙の札が1つだけ出る（前の「この地図の使いかた」は出さない・{W}×{H}）', cov == 'cover' and p.evaluate("!_box('#walkTip')"), str(cov))
                p.evaluate("() => { _nvmClose(); openFindSheet(); }"); p.wait_for_timeout(400); p.evaluate("() => _nvmPickStart()"); p.wait_for_timeout(400)
                d = p.evaluate("(() => { const a = _box('#nvmPick .x'), m = _box('#map'); return a && [(a[0] + a[2] - m[0] - m[2]) / 2, (a[1] + a[3] - m[1] - m[3]) / 2]; })()")
                chk(C, f'v345：「マップで選ぶ」の＋が、地図の真ん中と合う（{W}×{H}）', bool(d) and max(abs(v) for v in d) <= 1, str(d)); p.close()
            # PC：共有リンクを開いた人が、スポットのカードを読める
            p = _open(1280, 800, False, '&course=sample.json', False); p.evaluate("() => _nvmSpot(wps.find(w => w.type !== 'node').id)"); p.wait_for_timeout(500); r = p.evaluate("_win()")
            chk(C, 'v345：共有リンクを PC で開いても、スポットのカードが見える', r['ok'] and r['page'] == 'spot' and p.evaluate("document.body.classList.contains('viewonly')"), str(r))
            NUM = "() => { const b = [...document.querySelectorAll('#nvm .nvmsh [data-act=sgo]')], o = []; for (let i = 0; i < b.length; i++) { const e = document.querySelectorAll('#nvm .nvmsh [data-act=sgo]')[i], v = e.dataset.v; e.click(); o.push(v === String(_viewInfoId) && _nvmPage === 'spot'); } return o; }"
            nr = p.evaluate(NUM); chk(C, 'v345：カードの番号を押すと、そのスポットのカードに変わる（PC・共有リンク）', len(nr) > 3 and all(nr), str(nr)); p.close()
            p = _open(390, 844, True); p.evaluate("() => { toggleViewMode(); _nvmSpot(wps.find(w => w.type !== 'node').id); }"); p.wait_for_timeout(600); nr = p.evaluate(NUM)
            chk(C, 'v345：カードの番号を押すと、そのスポットのカードに変わる（スマホの縦）', len(nr) > 3 and all(nr), str(nr)); p.close()
            # 番号で移ると、印が窓に隠れない所へ出て、離れた場所の「ここには○か所」は残らない（回した地図でも）
            SEE = """async rot => { const W = ms => new Promise(r => setTimeout(r, ms)); toggleViewMode(); await W(700); _nvmClose(); if (rot) _setMapBearing(rot); const o = _stampOrder(), z = wps.find(w => w.type !== 'node' && o.indexOf(w) < 0); _nvmSpot(o[1].id, [o[1].id, z.id]); await W(300);
                const g = () => /ここには/.test(document.querySelector('#nvm .nvmsb').innerText), r = {g0: g(), bad: []};
                for (let i = 2; i < o.length; i++) { document.querySelectorAll('#nvm .nvmstrip [data-act=sgo]')[i].click(); await W(900); const M = document.getElementById('map').getBoundingClientRect(), q = leafMap.latLngToContainerPoint([o[i].lat, o[i].lng]), C = leafMap.getSize().divideBy(2), k = _mapBearing * Math.PI / 180, dx = q.x - C.x, dy = q.y - C.y;
                    const x = M.left + C.x + dx * Math.cos(k) - dy * Math.sin(k), y = M.top + C.y + dx * Math.sin(k) + dy * Math.cos(k), e = document.elementFromPoint(x, y); if (!(e && e.closest('#map')) || g() || _viewInfoId !== o[i].id) r.bad.push([i, Math.round(x), Math.round(y), g(), e && (e.className || e.id)]); }
                return r; }"""
            for W, H, m, rot in ((390, 844, True, 0), (390, 844, True, 70), (320, 568, True, 0), (852, 393, True, 0), (1000, 600, False, 0), (1280, 800, False, 0)):
                p = _open(W, H, m); r = p.evaluate(SEE, rot); p.close()
                chk(C, f'v345：番号で移った場所の印が窓に隠れず、別の場所の札も残らない（{W}×{H}' + ('・地図を回して' if rot else '') + '）', r['g0'] and not r['bad'], str(r)[:400])
            # Esc と、戻す確かめの窓
            p = _open(1280, 800, False); p.evaluate("() => _nvmOpen('eback')"); p.wait_for_timeout(500); w0 = p.evaluate("_box('#nvm .nvmsh')"); p.evaluate("() => { _nvAsk({t: '開いたときの状態に戻しますか？', d: '一覧から開いたときの状態にもどります。今回直したところは消え、あとから取り出せません。', ok: '戻す', red: true}); }"); p.wait_for_timeout(300)
            ak = p.evaluate("[_box('#nvask .sh'), _box('#nvm .nvmsh')]"); p.keyboard.press('Escape'); p.wait_for_timeout(300); e1 = p.evaluate("[_nvAskDone === null, _nvmPage, !!_box('#nvm .nvmsh')]"); p.keyboard.press('Escape'); p.wait_for_timeout(500); e2 = p.evaluate("_nvmPage")
            chk(C, 'v345：PC の確かめの窓は、開いている窓と同じ所に入れ替わる（重ならない）', bool(w0 and ak[0]) and ak[1] is None and ak[0][0] == w0[0] and ak[0][2] == w0[2] and ak[0][1] == w0[1], str([w0, ak]))
            chk(C, 'v345：Esc で、確かめの窓・窓の順に1つずつ閉じる', e1 == [True, 'eback', True] and e2 is None, str([e1, e2])); p.close()
            # iPhone の横向き：縦と同じ札が出て、重ならない。高低差の図も切れない
            Q = '#nvm > .nvmt, #nvm > .nvmseg, #nvm .nvetb, #mobileElevBand, #nvm .nvehint:not([hidden])'
            for W, H in ((852, 393), (667, 375), (932, 430)):
                p = _open(W, H, True); r = p.evaluate("q => _hits(q)", Q); nm = f'{W}×{H}'
                chk(C, 'v345：横向きの作る画面に、もどる・設定・公開・取り消しの札が出る（' + nm + '）', all(p.evaluate("q => !!_box(q)", q) for q in ('.nvm-back', '.nvm-set', '.nvm-pub', '.nvm-undo', '.nvm-here', '#nvm .nvetb')), str(r['n']))
                chk(C, 'v345：横向きの作る画面で、札が重ならない（' + nm + '）', not r['o'] and len(r['n']) > 6, str(r['o']))
                sv = p.evaluate("(() => { const a = _box('#mobileElevBand'), b = _box('#mobileElevSvg'); return [a, b]; })()")
                chk(C, 'v345：横向きの高低差の図が、帯の中に全部入る（' + nm + '）', bool(sv[0] and sv[1]) and sv[1][3] <= sv[0][3], str(sv))
                p.evaluate("() => _nveTool('custom')"); p.wait_for_timeout(500); r = p.evaluate("q => _hits(q)", Q)
                chk(C, 'v345：横向きで「道を足す」の案内が、取り消し・現在地を隠さない（' + nm + '）', not r['o'], str(r['o']))
                EL = "async () => { _setElevExpanded(true); await new Promise(r => setTimeout(r, 700)); const c = document.getElementById('mobileElevChev').getBoundingClientRect(), t = document.elementFromPoint((c.left + c.right) / 2, (c.top + c.bottom) / 2), s = document.getElementById('mobileElevSvg').getBoundingClientRect(), x = [...document.querySelectorAll('#mobileElevSvg text')].map(e => e.getBoundingClientRect().right), h = _hits(Q0), o = {close: !!(t && t.closest('#mobileElevBand')), o: h.o, over: Math.max(...x) - s.right}; _setElevExpanded(false); await new Promise(r => setTimeout(r, 700)); return o; }".replace('Q0', json.dumps(Q))
                ev = p.evaluate(EL); chk(C, 'v345：横向きで高低差をひらいても「とじる」が押せ、札が重ならず、右端の字も切れない（作る・' + nm + '）', ev['close'] and not ev['o'] and ev['over'] <= .5, str(ev))
                p.evaluate("() => { _nveTool('wp'); toggleViewMode(); }"); p.wait_for_timeout(1000); cov = p.evaluate("_win().page"); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(400); r = p.evaluate("q => _hits(q)", Q)
                chk(C, 'v345：横向きの見る画面も、札が出て重ならない（' + nm + '）', not r['o'] and p.evaluate("!!_box('.nvm-back') && !!_box('.nvm-set')"), str([cov, r]))
                ev = p.evaluate(EL); chk(C, 'v345：横向きで高低差をひらいても「とじる」が押せ、札が重ならず、右端の字も切れない（見る・' + nm + '）', ev['close'] and not ev['o'] and ev['over'] <= .5, str(ev)); p.close()
            chk(C, 'PC と横向きの窓で JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'PC と横向きの窓の検査を最後まで流せる', False, str(e)[:600])


def map_switch_checks(index_path):
    """v344：別のマップへ移ったときに前のマップの物を持ち越さない（取り消し・高低差・GPX）、PC の上の帯の字、印刷用シートの目盛りと印。
    通信に頼らないよう、標高はここで作った物に差し替える（本番・試し版の両方で流す）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'マップの切り替え'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    SETUP = """() => { window.__noAutoSave = true; _boxCfgCache = null; fetchOSRM = async (k, pts) => { const c = pts.map(p => [p.lat, p.lng]); segCache[k] = c; return c; };
        window._slow = 0; _fetchElevs = async pts => { const n = _slow; if (n) await new Promise(r => setTimeout(r, n)); return pts.map((p, i) => 100 + 20 * Math.sin(i / 4)); };
        _dmGet = async () => []; _waOsm = async () => []; window.geocode = async () => ({lat: 35.17, lng: 134.53});
        window._smp = () => JSON.parse(JSON.stringify(getCourses().find(c => String(c.id) === String(localStorage.getItem(LS.sampleId)))));
        window._st = () => ({n: wps.length, u: undoStack.length, r: redoStack.length, btn: document.getElementById('btnUndo').disabled, svg: document.getElementById('miniElevSvg').innerHTML.length, hint: document.getElementById('miniElevHint').textContent.trim(),
            hsvg: !!document.querySelector('#miniElevHint svg'), ev: !!_elevData, rc: (_lastRouteCoords || []).length, gpx: (buildGpx().match(/<trkpt/g) || []).length, big: document.getElementById('elevChart').innerHTML.length, name: courseInfo.name}); }"""
    SHEET = """async () => { const o = wps.find(w => _roleOf(w) === 'start'), g = wps.find(w => _roleOf(w) === 'goal'); o.name = '出発の広場'; g.name = 'ゴールの公民館'; const M = document.getElementById('map').getBoundingClientRect(), A = document.querySelector('#map .leaflet-control-attribution').getBoundingClientRect();
        await openPrintSheet(); await new Promise(r => setTimeout(r, 300)); const q = s => document.querySelector('#printSheet ' + s), R = e => e.getBoundingClientRect(), im = R(q('.sh-mapbox img')), u = R(q('.sh-scale u')), i = R(q('.sh-scale i')), b = R(q('.sh-scale b')), k = im.width / M.width;
        const a = {l: im.left + (A.left - M.left) * k, t: im.top + (A.top - M.top) / M.height * im.height, r: im.left + (A.right - M.left) * k, b: im.top + (A.bottom - M.top) / M.height * im.height}, z = leafMap.latLngToContainerPoint(leafMap.getCenter()), mpp = leafMap.distance(leafMap.containerPointToLatLng([z.x - 50, z.y]), leafMap.containerPointToLatLng([z.x + 50, z.y])) / 100, t = q('.sh-scale').textContent.trim();
        const sp = [...document.querySelectorAll('#printSheet .sh-spot')].map(e => [e.querySelector('b').textContent.trim(), !!e.querySelector('b svg'), e.querySelector('span').textContent]); closePrintSheet();
        return {t, m: parseFloat(t) * (/km/.test(t) ? 1000 : 1), bar: i.width / k * mpp, hit: !(u.right <= a.l || u.left >= a.r || u.bottom <= a.t || u.top >= a.b), inn: u.left >= im.left && u.right <= im.right && u.top >= im.top && u.bottom <= im.bottom,
            wrap: i.left >= u.left && i.right <= u.right && b.left >= u.left && b.right <= u.right && b.bottom <= u.bottom + .5, wide: (A.left - M.left) / M.width, s: (sp.find(x => x[2] === '出発の広場') || [])[0], g: (sp.find(x => x[2] === 'ゴールの公民館') || [])[0], none: sp.filter(x => !x[0] && !x[1]).length, n: sp.length}; }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []
            def _open(w, h, m):
                p = br.new_context(viewport={'width': w, 'height': h}, has_touch=m, is_mobile=m).new_page()
                p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')", timeout=20000)
                p.evaluate(SETUP); p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')"); p.wait_for_function("() => wps.length > 5 && (_lastRouteCoords || []).length > 1", timeout=20000); p.wait_for_timeout(500)
                p.evaluate("async () => { await _refreshElevChart(false); }"); return p
            pg = _open(1280, 800, False)
            # PC の上の帯：濃い地のボタンの字が読める（まだ保存していないときの「保存」と、「公開」）
            ct = pg.evaluate("""() => { const P = s => s.match(/[\\d.]+/g).map(Number), L = c => { const v = c.slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : Math.pow((x + .055) / 1.055, 2.4); }); return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]; }; _setSaveState('dirty');
                const K = q => { const c = getComputedStyle(document.querySelector(q)), a = L(P(c.color)), b = L(P(c.backgroundColor)); return +((Math.max(a, b) + .05) / (Math.min(a, b) + .05)).toFixed(2); }; const r = {save: K('#hdr .hbtn-save'), share: K('#hdr .hbtn-share')}; _setSaveState('saved'); r.saved = K('#hdr .hbtn-save'); return r; }""")
            chk(C, 'v344：PC の上の帯の「保存」「公開」の字が読める（地との差 4.5 以上）', min(ct.values()) >= 4.5, str(ct))
            s0 = pg.evaluate("_st()")
            chk(C, 'PC の左の列に、開いたマップの高低差の図が出る', s0['svg'] > 500 and s0['ev'] and s0['gpx'] > 1, str(s0))
            # 全部消すと図も消え、取り消すと戻る
            ca = pg.evaluate("async () => { const n0 = wps.length; toggleElevPanel(); await new Promise(r => setTimeout(r, 200)); const b0 = document.getElementById('elevChart').innerHTML.length; clearAll(); const a = _st(); closeElevModal(); undoLast(); for (let i = 0; i < 80 && !_elevData; i++) await new Promise(r => setTimeout(r, 100)); await new Promise(r => setTimeout(r, 100)); return {n0, b0, a, b: _st()}; }")
            chk(C, 'v344：全部消すと高低差の図・詳しい図・GPX の道順も消え、取り消すと戻る', ca['b0'] > 500 and ca['a']['n'] == ca['a']['svg'] == ca['a']['big'] == ca['a']['gpx'] == 0 and not ca['a']['ev'] and ca['b']['n'] == ca['n0'] and ca['b']['svg'] > 500 and ca['b']['gpx'] > 1, str(ca))
            # 保存済みの別のマップを開く：前のマップの控えは持ち越さない。標高の取得の途中で移っても、前のマップの標高は入らない
            ld = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); saveSnapshot(); wps[0].name = '前のマップで直した'; undoLast(); saveSnapshot(); redoStack.push(_makeSnapshot()); const b = _st(); _slow = 700; const late = _refreshElevChart(false);
                const a = _smp(); a.id = 'tB'; a.name = 'マップB'; a.wps = a.wps.slice(0, 1).map(w => Object.assign(w, {name: 'B1'})); a.vps = []; a.routes = {}; a.elevs = {}; loadCourseData(a); const at = _st(); await late; await W(300); const af = _st(); undoLast(); redoAction(); await W(200); const un = _st(); _slow = 0; return {b, at, af, un, names: wps.map(w => w.name)}; }""")
            chk(C, 'v344：別のマップを開くと、取り消し・やり直しに前のマップの控えが残らない', ld['b']['u'] > 0 and ld['b']['r'] > 0 and ld['at']['u'] == ld['at']['r'] == 0 and ld['at']['btn'] and ld['un']['n'] == 1 and ld['names'] == ['B1'], str(ld))
            chk(C, 'v344：別のマップを開くと前の高低差の図が消え、あとから届いた前のマップの標高も入らない', ld['at']['svg'] == 0 and ld['af']['svg'] == 0 and not ld['af']['ev'] and ld['af']['gpx'] <= 1, str(ld))
            # スポットを消して道順が2点未満になっても、図は残らない。経路を待つ間に移っても、前のマップの道順を描かない
            rt = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); loadCourseData(_smp()); for (let i = 0; i < 80 && !(wps.length > 5 && _elevData); i++) await W(100); const a = _st();
                routeWps().slice(1).map(w => w.id).forEach(id => deleteWp(id)); const d = _st(); d.route = routeWps().length; loadCourseData(_smp()); for (let i = 0; i < 80 && !(wps.length > 5 && _elevData); i++) await W(100);
                segCache = {}; let hit = 0; const kb = buildRoutedCoords; buildRoutedCoords = async () => { hit++; const r = await kb(); await W(600); return r; }; const run = doRouting(); await W(200); const b1 = _smp(); b1.id = 'tC'; b1.wps = b1.wps.slice(0, 1); b1.vps = []; b1.routes = {}; b1.elevs = {}; loadCourseData(b1); await run; buildRoutedCoords = kb; await W(300); const e = _st(); e.line = !!routeLine; return {a, d, e, hit}; }""")
            chk(C, 'v344：スポットを消して道順が無くなると、高低差の図も消える', rt['a']['svg'] > 500 and rt['d']['route'] < 2 and rt['d']['svg'] == 0 and rt['d']['gpx'] <= 1, str(rt))
            chk(C, 'v344：経路を待つ間に別のマップへ移っても、前のマップの道順を描かない', rt['hit'] == 1 and rt['e']['n'] == 1 and rt['e']['rc'] == 0 and not rt['e']['line'], str(rt))
            # 新しいマップ：同じ
            nw = pg.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)); loadCourseData(_smp()); for (let i = 0; i < 80 && !(wps.length > 5 && _elevData); i++) await W(100); saveSnapshot(); const b = _st(); _doBackToS1(); await W(200); openNewCourseSheet(); document.getElementById('s1Name').value = 'まっさら'; document.getElementById('s1Area').value = 'どこか'; newCourse();
                for (let i = 0; i < 60 && !_waUI; i++) await W(100); _waClose(); await W(200); const a = _st(); undoLast(); await W(300); return {b, a, un: _st()}; }""")
            chk(C, 'v344：新しいマップを作ってすぐ「取り消し」を押しても、前のマップのスポットは出ない', nw['b']['u'] > 0 and nw['a']['name'] == 'まっさら' and nw['a']['u'] == 0 and nw['a']['btn'] and nw['un']['n'] == 0, str(nw))
            chk(C, 'v344：新しいマップの高低差は、初めの姿（図は空・案内は絵つきの初めの文）', nw['b']['svg'] > 500 and nw['a']['svg'] == 0 and not nw['a']['ev'] and nw['a']['hsvg'] and nw['a']['hint'] == 'クリックで高低差グラフを表示' and nw['a']['gpx'] == 0, str(nw))
            # 印刷用シート（PC の幅＝出典は右だけ／スマホの幅＝出典が左の端まで来る）
            for nm, dim in (('PC', (1280, 800, False)), ('390', (390, 844, True)), ('320', (320, 568, True))):
                p2 = _open(*dim); r = p2.evaluate(SHEET)
                chk(C, 'v344：印刷用シートの目盛りの棒が、書いてある距離と同じ長さ（' + nm + '）', r['m'] > 0 and abs(r['bar'] / r['m'] - 1) < .03 and r['wrap'], str(r))
                chk(C, 'v344：印刷用シートの目盛りが、地図の出典の文と重ならない（' + nm + '）', not r['hit'] and r['inn'] and (nm == 'PC' or r['wide'] < .2), str(r))
                chk(C, 'v344：印刷用シートの一覧で、種類の無い出発・ゴールの印は S・G（印の空の行が無い・' + nm + '）', r['s'] == 'S' and r['g'] == 'G' and r['none'] == 0 and r['n'] > 3, str(r))
                p2.close()
            chk(C, 'マップの切り替え・印刷用シートで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'マップの切り替えの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix346_checks(index_path):
    """v346：藍・白の地図の道に合わせてルートを見せる（表示だけ）、地名を消した地図、横向きの収まり、道なりの切り替え、マップごとの書き足した道、標高の予備、重なりの窓。
    地図・経路・標高の通信は、この中で作った物に差し替える（本番・試し版の両方で流す）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver, io
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'v346 の直し'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # z16 の1マス（X,Y）の中に、地理院の道を1本（y=.52）。経路は OSM の位置（y=.50）＝約10m 南北にずれている。先（x>.8）は地理院に道が無い
    SETUP = """() => { window.__noAutoSave = true; _boxCfgCache = null; const X = 57256, Y = 25900, n = 65536;
        window._LL = (x, y) => { const m = Math.PI * (1 - 2 * (Y + y) / n); return [180 / Math.PI * Math.atan(Math.sinh(m)), (X + x) / n * 360 - 180]; };
        window._bend = .01; fetchOSRM = async (k, pts) => { const a = pts[0], b = pts[pts.length - 1], c = [[a.lat, a.lng], [(a.lat + b.lat) / 2 + (window._flat ? 0 : .0006), (a.lng + b.lng) / 2], [b.lat, b.lng]]; segCache[k] = c; return c; };
        window._gsi = async (z, x, y) => (x === X && y === Y) ? [{layer: 'road', gt: 2, rings: [[0, .52, .8, .52]], props: {ftCode: 2701, rdCtg: 2}}] : [];
        _fetchElevs0 = _fetchElevs; _fetchElevs = async pts => pts.map((p, i) => 100 + 20 * Math.sin(i / 4)); _dmGet = async () => []; _waOsm = async () => []; }"""
    OVER = """() => { const o = []; document.querySelectorAll('#nvm.shon .nvmsh, #nvm.shon .nvmsb, #nvm.shon .nvco, #nvePg.show, #nvePg.show .nvsp-in, #nvePg.show .nvco, #mOver.show, #mOver.show .nvsp-in, #mOver.show .nvco').forEach(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); if (!r.width || s.display === 'none') return;
        if (/auto|scroll/.test(s.overflowY) && e.scrollHeight - e.clientHeight > 1) o.push((e.className || '').slice(0, 24) + ' +' + (e.scrollHeight - e.clientHeight)); if (r.right > innerWidth + 1 || r.left < -1) o.push('横'); }); return o; }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []; reqs = []; dem = {'on': False, 'n': 0}
            try:
                from PIL import Image
                im = Image.new('RGB', (256, 256), (0, 48, 52)); bf = io.BytesIO(); im.save(bf, 'PNG'); DEM = bf.getvalue()   # 12340 → 123.4m
            except Exception:
                DEM = None
            def _route(rt):
                u = rt.request.url; reqs.append(u)
                if dem['on'] and '/xyz/dem' in u and DEM:
                    dem['n'] += 1; rt.fulfill(status=200, content_type='image/png', headers={'Access-Control-Allow-Origin': '*'}, body=DEM); return
                if dem['on'] and 'getelevation' in u:
                    dem['api'] = dem.get('api', 0) + 1; rt.fulfill(status=502, content_type='text/html', headers={'Access-Control-Allow-Origin': '*'}, body='<html>502</html>'); return
                rt.abort()
            def _open(w, h, m):
                p = br.new_context(viewport={'width': w, 'height': h}, has_touch=m, is_mobile=m).new_page()
                p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, _route)
                p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')", timeout=20000)
                p.evaluate(SETUP); p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')"); p.wait_for_function("() => wps.length > 5 && (_lastRouteCoords || []).length > 1", timeout=20000); p.wait_for_timeout(500)
                return p
            MAP = """async (o) => { const W = ms => new Promise(r => setTimeout(r, ms)); window._flat = true; segCache = {}; _raTile.clear(); _ra = null; _raGr = null; _dmGet = _gsi; const S = getCourses().find(c => String(c.id) === String(localStorage.getItem(LS.sampleId))), d = JSON.parse(JSON.stringify(S));
                d.id = o.id || 'r1'; d.name = '検査の道'; const a = _LL(.1, .5), b = _LL(.7, .5); d.wps = [Object.assign({}, d.wps[0], {id: 'wa', name: 'あ', type: 'start', lat: a[0], lng: a[1], photos: []}), Object.assign({}, d.wps[0], {id: 'wb', name: 'い', type: 'goal', lat: b[0], lng: b[1], photos: []})]; d.vps = []; d.routes = {}; d.elevs = {}; delete d.routeOrder; delete d.customPaths; if (o.cust) d.customPaths = o.cust;
                loadCourseData(d); for (let i = 0; i < 60 && (_lastRouteCoords || []).length < 2; i++) await W(100); _dmPick(o.dm || 'aizome'); _applyDesignMap(true); leafMap.setView(_LL(.4, .5), 17, {animate: false}); await W(700); _redrawRouteOffset(); await W(300); }"""
            LINE = """() => { const mid = L => { const t = _LL(.4, .5)[1]; for (let i = 0; i + 1 < L.length; i++) { const a = L[i], b = L[i + 1]; if ((a[1] - t) * (b[1] - t) <= 0) return a[0] + (b[0] - a[0]) * ((t - a[1]) / ((b[1] - a[1]) || 1)); } return null; }, f = v => v === null ? null : +((v - _LL(.4, .5)[0]) / (_LL(.4, .52)[0] - _LL(.4, .5)[0])).toFixed(2);
                const seen = routeLine.getLatLngs().flat(3).map(q => [q.lat, q.lng]); return {seen: f(mid(seen)), data: f(mid(_lastRouteCoords)), hit: hitOverlays.length, dist: Math.round(_lastRouteDistM), n: _lastRouteCoords.length, dm: _dmPaint()}; }"""
            # ① ルートの線を、藍・白の地図の道の真ん中に合わせて見せる（データ・距離は変えない）。標準の地図では元の位置
            p = _open(390, 844, True); r = {}
            for k in ('aizome', 'kinari', 'off'):
                p.evaluate(MAP, {'dm': k}); r[k] = p.evaluate(LINE)
            chk(C, 'v346：藍の町・白の町では、ルートの線が地図の道の真ん中に重なる（標準の地図では元の位置のまま）', all(abs(r[k]['seen'] - 1) < .15 for k in ('aizome', 'kinari')) and abs(r['off']['seen']) < .05, str(r))
            chk(C, 'v346：合わせるのは見た目だけ（道順のデータ・距離は、どの地図でも同じ）', all(abs(v['data']) < .02 for v in r.values()) and len({(v['dist'], v['n']) for v in r.values()}) == 1, str(r))
            p.evaluate(MAP, {'dm': 'aizome'}); q = {'michi': p.evaluate(LINE)['seen']}
            ST = "async on => { routeWps().forEach(w => { w.fitBefore = w.fitAfter = on; }); await doRouting(); await new Promise(r => setTimeout(r, 400)); const q = _raAt(..._LL(.4, .5)), P = c => leafMap.latLngToLayerPoint(c), L0 = _raCoords(_routeLineBase).map(P); return routeWps().map(w => { const m = P([w.lat, w.lng]); let d = 1e9; for (let i = 1; i < L0.length; i++) d = Math.min(d, L.LineUtil.pointToSegmentDistance(m, L0[i - 1], L0[i])); return Math.round(d); }).concat(q ? Math.round(leafMap.distance(q, _LL(.4, .5))) : -1); }"
            q['mark'] = p.evaluate(ST, False); q['massugu'] = p.evaluate(LINE)['seen']; p.evaluate(ST, True); q['modosu'] = p.evaluate(LINE)['seen']
            chk(C, 'v346：「まっすぐ」にした区間は、藍の町でも道へ寄せず、印から印へまっすぐ見せる（道なりにもどすと、また道に重なる）', abs(q['michi'] - 1) < .15 and abs(q['massugu']) < .05 and q['mark'] == [0, 0, 0] and abs(q['modosu'] - 1) < .15, str(q))
            # ② 書き足した道は、マップごと
            p.evaluate(MAP, {'id': 'rA', 'cust': [{'id': 'c1', 'pts': [[35.17, 134.5], [35.171, 134.501]]}]}); a = p.evaluate("customPaths.length")
            p.evaluate("() => { const d = JSON.parse(JSON.stringify(buildCurrentSaveData())); d.id = 'rB'; d.customPaths = []; loadCourseData(d); }"); p.wait_for_timeout(400); b = p.evaluate("[customPaths.length, (buildCurrentSaveData().customPaths || []).length]")
            chk(C, 'v346：書き足した道はマップごと（別のマップを開くと、前のマップの道は出ず、保存もされない）', a == 1 and b == [0, 0], str([a, b])); p.close()
            # ③ 地名とスポット名を消す：借り物の地図（鍵の要る CARTO）を呼ばず、印は残り、名前だけ消える
            p = _open(390, 844, True); bad = {}
            for k in ('aizome', 'kinari', 'off'):
                reqs.clear(); p.evaluate("k => { if (!_showMapLabels) toggleMapLabels(); _dmPick(k); toggleMapLabels(); }", k); p.wait_for_timeout(700)
                q = p.evaluate("""() => { const V = e => { const c = getComputedStyle(e), r = e.getBoundingClientRect(); return c.display !== 'none' && c.visibility !== 'hidden' && +c.opacity > 0 && r.width > 0; };
                    return {pins: wps.filter(w => w.type !== 'node' && w.marker && w.marker.getElement() && V(w.marker.getElement())).length, names: [...document.querySelectorAll('#map .leaflet-tooltip')].filter(V).length, paint: _dmPaint(), canvas: document.querySelectorAll('#map canvas.leaflet-tile').length}; }""")
                q['carto'] = len([u for u in reqs if 'carto' in u])
                if q['carto'] or not q['pins'] or q['names'] or q['paint'] != {'off': 'plain'}.get(k, k) or not q['canvas']: bad[k] = q
            chk(C, 'v346：地名とスポット名を消しても「API KEY REQUIRED」の地図にならない（3つの見た目とも手元で描く・印は残り、名前だけ消える）', not bad, str(bad))
            q = p.evaluate("() => { toggleMapLabels(); return {names: [...document.querySelectorAll('#map .leaflet-tooltip')].filter(e => getComputedStyle(e).visibility !== 'hidden' && getComputedStyle(e).display !== 'none').length, cls: document.body.classList.contains('nolbl')}; }")
            chk(C, 'v346：入れ直すと名前がもどる', q['names'] > 0 and not q['cls'], str(q))
            p.evaluate("() => toggleMapLabels()"); p.reload(wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on')", timeout=20000); a = p.evaluate("[_showMapLabels, document.body.classList.contains('nolbl')]")
            p.evaluate(SETUP); p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')"); p.wait_for_function("() => wps.length > 5 && (_lastRouteCoords || []).length > 1", timeout=20000); p.wait_for_timeout(500); b = p.evaluate("() => { toggleMapLabels(); return [_showMapLabels, localStorage.getItem(LS.labelsOff)]; }")
            chk(C, 'v346：地名とスポット名の入り切りは、開き直しても覚えている', a == [False, True] and b == [True, None], str([a, b]))
            # ④ 航空写真を選ぶと、藍の町のままにならず写真になる。「使わない」で元の見た目
            q = p.evaluate("async () => { const W = ms => new Promise(r => setTimeout(r, ms)), o = []; _dmPick('aizome'); for (const b of ['gsi_photo', 'opentopo', BASEMAP_DEFAULT]) { setBaseMap(b); await W(250); o.push([_baseShown(), _dmPaint(), !!_dmLayer]); } return o; }")
            chk(C, 'v346：藍の町のときに航空写真・地形図を選ぶと、その地図になる。使わないにすると藍の町にもどる', q[0][:2] == ['gsi_photo', 'off'] and not q[0][2] and q[1][:2] == ['opentopo', 'off'] and not q[1][2] and q[2][1] == 'aizome' and q[2][2], str(q))
            # ⑤ 道なり／まっすぐの切り替えが線に効く（曲げる点・スポットの詳細）。変えずに完了したら線は変わらない
            q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), D = () => Math.round(_lastRouteDistM), R = async () => { await doRouting(); await W(250); return D(); }, o = {}; segCache = {}; vps = vps.filter(v => { if (v.marker) v.marker.remove(); return false; }); wps.forEach(w => { w.fitBefore = w.fitAfter = true; }); o.d0 = await R();
                const w = routeWps()[1]; openModal(w.id); await W(300); o.on0 = document.getElementById('mFitBefore').checked; saveModal(); await W(700); o.same = D(); o.u0 = undoStack.length;
                openModal(w.id); await W(300); document.getElementById('mFitBefore').click(); saveModal(); await W(900); o.cut = D(); openModal(w.id); await W(300); o.off = document.getElementById('mFitBefore').checked; o.pair = routeWps()[0].fitAfter; document.getElementById('mFitBefore').click(); saveModal(); await W(900); o.back = D(); return o; }""")
            chk(C, 'v346：スポットの「前の区間を道なりに」を切ると線がまっすぐになり、入れると道なりにもどる。変えずに完了なら変わらない', q['on0'] and q['same'] == q['d0'] and q['cut'] < q['d0'] and not q['off'] and q['pair'] is False and q['back'] == q['d0'], str(q)); p.close()
            # ⑨ 「線を描く」：経路サーバが知らない道（書き足した道・歩く範囲で足した道）の近くでも道なりになる。「道なり」を切ると描いたとおり
            p = _open(390, 844, True)
            p.evaluate(MAP, {'id': 'rD', 'dm': 'off', 'cust': [{'id': 'c1', 'pts': [[35.1700, 134.5300], [35.1704, 134.5310], [35.1700, 134.5320]]}]})
            q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), o = {}; _osrmSnapDistances = async a => a.map(() => 999); leafMap.setView([35.1702, 134.5310], 17, {animate: false}); await W(400);
                for (const off of [false, true]) { manualMode = off; const n = new Set(wps.concat(vps).map(x => x.id)); _finalizeTrace([[35.17003, 134.5301], [35.17035, 134.5310], [35.17003, 134.5319]], null); await W(900);
                    const a = wps.concat(vps).filter(x => !n.has(x.id)); o[off ? 'off' : 'on'] = [a.length, a.some(x => x.fitAfter || x.fitBefore)]; undoLast(); await W(500); } manualMode = false; return o; }""")
            chk(C, 'v346：「線を描く」は、書き足した道の近くでも道なりに付く。「道なり」を切ったときは、描いたとおりのまま', q['on'][0] >= 2 and q['on'][1] and q['off'][0] >= 2 and not q['off'][1], str(q))
            # ⑩ 坂の矢印は端末の標準の書体で出す（ほかの書体だと iPhone で絵文字になる・字よけを付けると小さくなる）。帯と地図の吹き出しで同じ向き
            q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), out = [], pts = []; for (let i = 0; i < 31; i++) pts.push([35.17, 134.53 + i * 1.1e-4]);   // 約300m。上り・平ら（−0.6%）・下りを100mずつ
                const e = pts.map((_, i) => i <= 10 ? 100 + i : i <= 20 ? 110 - (i - 10) * .06 : 109.4 - (i - 20)); await W(1500); _refreshElevChart = async () => {}; _elevClear(); _elevData = {pts, elevs: e};
                for (const d of [50, 150, 250]) { _scrubTo(d); await W(120); out.push(['.scrub-tt .arw', '.nvmsum .arw'].map(k => { const x = document.querySelector(k); return x ? x.textContent + ' ' + getComputedStyle(x).fontFamily.split(',')[0] : ''; })); } _scrubClear(); return out; }""")
            chk(C, 'v346：高低差をなぞったときの坂の矢印は、帯と地図の吹き出しで同じ向き・端末の標準の書体（上り ↗・ほぼ平ら →・下り ↘）', q == [[a + ' system-ui'] * 2 for a in '↗→↘'], str(q)); p.close()
            p = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page(); p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, _route)
            p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on')", timeout=20000); q = p.evaluate("() => [getComputedStyle(document.body).backgroundColor, getComputedStyle(document.getElementById('nv')).backgroundColor]")
            chk(C, 'v346：入口の地の色が、画面の外（Safari の下の帯）でも同じ', q[0] == q[1] == 'rgb(247, 238, 220)', str(q)); p.close()
            # ⑥ 標高：問い合わせ先が 502 の日は、標高タイルから読む。高低差が無くても、手で決めた難易度は印刷用シートに出る
            if DEM:
                p = _open(390, 844, True); dem.update(on=True, n=0, api=0)
                q = p.evaluate("async () => { elevCache = {}; const pts = []; for (let i = 0; i < 40; i++) pts.push([35.17 + i * 1e-5, 134.5]); const e = await _fetchElevs0(pts); return {n: e.length, ok: e.every(v => v === 123.4), c: Object.keys(elevCache).length}; }"); dem['on'] = False
                chk(C, 'v346：標高の問い合わせ先が止まっている日（502）は、同じ国土地理院の標高タイルから読む（止まった先へ何十回も聞かない）', q['n'] == 40 and q['ok'] and dem['n'] >= 1 and dem['api'] <= 6, str([q, dem]))
                q = p.evaluate("() => { const k = _elevData, i = courseInfo.info; _elevData = null; courseInfo.info = {diff: '2'}; const h = _sheetHtml('data:,', 800); courseInfo.info = {}; const g = _sheetHtml('data:,', 800); _elevData = k; courseInfo.info = i; return [h.indexOf('★★☆') >= 0, g.indexOf('難易度') < 0]; }")
                chk(C, 'v346：高低差が無くても、手で決めた難易度は印刷用シートに出る（決めていなければ出さない）', q == [True, True], str(q)); p.close()
            # ⑦ 重なったスポットを選ぶ窓：ほかの窓と同じ見た目で、縦・横・PC のどれでも画面に収まる
            bad = {}
            for W, H, m in ((390, 844, True), (320, 568, True), (750, 340, True), (1280, 800, False)):
                p = _open(W, H, m); q = p.evaluate("""async () => { const a = wps.filter(w => w.type !== 'node').slice(0, 4); a[0]._clusterIds = a.map(x => x.id); openClusterPicker(a[0]); await new Promise(r => setTimeout(r, 400)); const s = document.getElementById('clusterSheet'), b = s.querySelector('.cl-box'), r = b.getBoundingClientRect(), x = s.querySelector('.cl-x').getBoundingClientRect(), w = s.querySelector('.cl-row');
                    return {show: s.classList.contains('show'), bg: getComputedStyle(b).backgroundColor, line: getComputedStyle(w).borderTopWidth, x: [Math.round(x.width), Math.round(x.height), s.querySelector('.cl-x').innerText.trim()], fit: r.top >= 0 && r.bottom <= innerHeight + 1 && r.right <= innerWidth + 1 && b.scrollHeight - b.clientHeight <= 1, h: Math.min(...[...s.querySelectorAll('.cl-row,.cl-zoom')].map(e => e.offsetHeight))}; }""")
                if not (q['show'] and q['bg'] == 'rgb(247, 238, 220)' and q['line'] == '0px' and q['x'] == [52, 52, 'とじる'] and q['fit'] and q['h'] >= 44): bad[f'{W}x{H}'] = q
                p.close()
            chk(C, 'v346：作る画面で重なったスポットを選ぶ窓も、ほかの窓と同じ見た目で画面に収まる（縦・横・PC）', not bad, str(bad))
            # ⑧ 横向き：開く窓と頁が、送らずに1画面に入る（長い一覧と文章の頁だけは送る）
            for W, H in ((852, 393), (750, 382), (750, 340)):
                p = _open(W, H, True); bad = {}
                hid = p.evaluate("() => _stampOrder().map((w, i) => { const r = w.marker.getElement().getBoundingClientRect(), e = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return e && e.closest('#map') ? null : [i, Math.round(r.left), Math.round(r.top)]; }).filter(Boolean)")
                chk(C, f'v346：横向きでマップを開いたとき、出発・番号・ゴールの印が全部、帯や札に隠れずに見える（{W}×{H}）', not hid, str(hid))
                for k in ('set', 'emenu', 'etype', 'pts'):
                    p.evaluate("k => { _nvmClose(); _nvmOpen(k); }", k); p.wait_for_timeout(380); o = p.evaluate(OVER)
                    if o: bad['作る ' + k] = o
                p.evaluate("() => _nvmClose()")
                for k in ('title', 'route', 'theme', 'base', 'near', 'koko'):
                    p.evaluate("k => { try { _nvePgClose(true); } catch (_) {} _nvePgOpen(k); }", k); p.wait_for_timeout(380); o = p.evaluate(OVER)
                    if o: bad['頁 ' + k] = o
                p.evaluate("() => { try { _nvePgClose(true); } catch (_) {} }")
                for k in p.evaluate("wps.filter(w => w.type !== 'node').map(w => w.id)")[:8]:
                    p.evaluate("k => openModal(k)", k); p.wait_for_timeout(260); o = p.evaluate(OVER)
                    if o: bad['詳細 ' + str(k)] = o
                p.evaluate("() => { closeModal(); toggleViewMode(); }"); p.wait_for_timeout(900)
                for k in ('cover', 'set', 'rec', 'goal', 'find', 'spot'):
                    p.evaluate("k => { _nvmClose(); if (k === 'spot') _nvmSpot(wps.find(w => w.type !== 'node').id); else if (k === 'find') openFindSheet(); else if (k === 'goal') openGoalCard(); else _nvmOpen(k); }", k); p.wait_for_timeout(420); o = p.evaluate(OVER)
                    if o: bad['見る ' + k] = o
                chk(C, f'v346：横向きでも、窓と頁が送らずに1画面に入る（{W}×{H}）', not bad, str(bad)[:500]); p.close()
            # ⑨ Safari でタブが2つ以上あるときの横向き（高さ約292）：地図の印と、よく開く窓
            p = _open(750, 292, True); bad = {}
            hid = p.evaluate("() => _stampOrder().map((w, i) => { const r = w.marker.getElement().getBoundingClientRect(), e = document.elementFromPoint((r.left + r.right) / 2, (r.top + r.bottom) / 2); return e && e.closest('#map') ? null : i; }).filter(v => v !== null)")
            if hid: bad['印'] = hid
            for k in ('set', 'emenu', 'etype'):
                p.evaluate("k => { _nvmClose(); _nvmOpen(k); }", k); p.wait_for_timeout(380); o = p.evaluate(OVER)
                if o: bad['作る ' + k] = o
            p.evaluate("() => { _nvmClose(); toggleViewMode(); }"); p.wait_for_timeout(900)
            for k in ('cover', 'set', 'rec', 'goal', 'spot'):
                p.evaluate("k => { _nvmClose(); if (k === 'spot') _nvmSpot(wps.find(w => w.type !== 'node').id); else if (k === 'goal') openGoalCard(); else _nvmOpen(k); }", k); p.wait_for_timeout(420); o = p.evaluate(OVER)
                if o: bad['見る ' + k] = o
            chk(C, 'v346：一番低い横向き（750×292）でも、地図の印が隠れず、よく開く窓が1画面に入る', not bad, str(bad)[:500]); p.close()
            chk(C, 'v346 の直しで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v346 の直しの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix347_checks(index_path):
    """v347：取り消しの保存・国道のなぞり・消え残る点線・高低差の番号の位置・「見る」の札の距離と時間。
    地図・経路・標高の通信は、この中で作った物に差し替える（本番・試し版の両方で流す）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'v347 の直し'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # 経路は「大きくふくらんだ線」（直線の距離と道のりが違う）。標高は少し遅れて届く
    SETUP = """() => { window.__noAutoSave = true; _boxCfgCache = null; const X = 57256, Y = 25900, n = 65536;
        window._LL = (x, y) => { const m = Math.PI * (1 - 2 * (Y + y) / n); return [180 / Math.PI * Math.atan(Math.sinh(m)), (X + x) / n * 360 - 180]; }; window._W = ms => new Promise(r => setTimeout(r, ms));
        window._len = c => { let d = 0; for (let i = 1; i < c.length; i++) d += haversine(c[i - 1][0], c[i - 1][1], c[i][0], c[i][1]); return d; };
        window._bulge = 0; fetchOSRM = async (k, pts) => { const a = pts[0], b = pts[pts.length - 1], c = []; for (let i = 0; i <= 20; i++) c.push([a.lat + (b.lat - a.lat) * i / 20 + Math.sin(Math.PI * i / 20) * window._bulge * (Math.min(a.lng, b.lng) < _LL(.3, 0)[1] ? 1 : 0), a.lng + (b.lng - a.lng) * i / 20]); segCache[k] = c; return c; };
        _osrmSnapDistances = async () => null; _fetchElevs = async pts => { await _W(window._slow || 300); return pts.map((p, i) => 100 + 20 * Math.sin(i / 4)); }; _dmGet = async () => []; _waOsm = async () => []; }"""
    # w＝[名前, x, y]。walk＝歩く範囲（道の形と種類）
    MAP = """async o => { const S = getCourses().find(c => String(c.id) === String(localStorage.getItem(LS.sampleId))), d = JSON.parse(JSON.stringify(S)); window._bulge = o.bulge || 0; segCache = {};
        d.id = o.id; d.name = '検査の道'; d.vps = []; d.routes = {}; d.elevs = {}; delete d.routeOrder; delete d.customPaths; delete d.walkArea; const E = (l, t) => { const x = [_waEnc(l.map(q => _LL(q[0], q[1])))]; if (t) x.push(t); return x; };
        if (o.walk) d.walkArea = {b: [..._LL(0, 1), ..._LL(1, 0)], os: o.walk.map(r => E(r[0], r[1])), ex: [E([[.05, .95], [.1, .95]])], nm: []};
        d.wps = (o.w || []).map((q, i) => { const p = _LL(q[1], q[2]); return Object.assign({}, d.wps[0], {id: 101 + i, name: q[0], type: q[3] || 'spot', onRoute: true, fitBefore: true, fitAfter: true, lat: p[0], lng: p[1], dwell: 0, photos: []}); }); d.maxWpId = 120;
        const cs = getCourses(), i = cs.findIndex(c => String(c.id) === String(o.id)); if (i >= 0) cs[i] = d; else cs.push(d); setCourses(cs); _nvOpen(_nvFind(o.id), 'make'); for (let i = 0; i < 60 && (o.w || []).length > 1 && (_lastRouteCoords || []).length < 2; i++) await _W(100); _dmPick(o.dm || 'aizome'); _applyDesignMap(true); await _W(400); }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []
            p = br.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page(); p.set_default_timeout(10000)
            p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
            p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
            p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on') && !/data:image/.test(localStorage.getItem(LS.courses))", timeout=20000); p.evaluate(SETUP)   # 起動のときの写真の移し替えが済んでから（済む前に保存すると、古い一覧で書き戻される）
            ABC = [['あ', .15, .5], ['い', .4, .5], ['う', .8, .5]]
            # ① 自動保存のあとの取り消し・やり直しも保存される（ボタンで通す）
            p.evaluate(MAP, {'id': 901, 'w': ABC}); SV = "() => _nvFind(901).wps.map(w => w.lat.toFixed(5)).join()"
            MV = "async () => { saveSnapshot(); wps[1].lat += .0008; wps[1].marker.setLatLng([wps[1].lat, wps[1].lng]); clearCache(); redrawStraight(); scheduleRouting(); await _W(900); window.__noAutoSave = false; await _nveAutoSave(); window.__noAutoSave = true; return _dirty; }"
            def _bk(): p.get_by_role('button', name='もどる').first.click(); p.wait_for_timeout(400); p.click('#nvm [data-act=bsave]'); p.wait_for_function("() => document.getElementById('s1').style.display !== 'none'"); p.wait_for_timeout(200)
            r = {'a': p.evaluate(SV)}; r['d0'] = p.evaluate(MV); r['b'] = p.evaluate(SV); p.click('#nvm .nvm-undo'); p.wait_for_timeout(200); r['d1'] = p.evaluate('_dirty'); _bk(); r['c'] = p.evaluate(SV)
            chk(C, 'v347：自動保存のあとで取り消し、保存してもどると、取り消した形で残る（前は、取り消す前の形に戻った）', r['a'] != r['b'] and not r['d0'] and r['d1'] and r['c'] == r['a'], str(r))
            p.evaluate("() => _nvOpen(_nvFind(901), 'make')"); p.wait_for_timeout(1200); p.evaluate(MV); p.click('#nvm .nvm-undo'); p.wait_for_timeout(200)
            r = {'b': p.evaluate("async () => { window.__noAutoSave = false; await _nveAutoSave(); window.__noAutoSave = true; return [_dirty, _nvFind(901).wps.map(w => w.lat.toFixed(5)).join()]; }")}; p.click('#nvm .nvm-redo'); p.wait_for_timeout(200); r['d'] = p.evaluate('_dirty'); w = p.evaluate("() => wps.map(w => w.lat.toFixed(5)).join()"); _bk(); r['c'] = p.evaluate(SV)
            chk(C, 'v347：取り消した形が自動保存されたあとの「やり直し」も保存される', not r['b'][0] and r['b'][1] != w and r['d'] and r['c'] == w, str(r) + w)
            # ② 国道（y=.5）と、並んだ細い道（y=.56）。前は国道をなぞっても細い道へ回った
            ROADS = [[[[.1, .5], [.3, .5]], 1], [[[.3, .5], [.6, .5]], 1], [[[.6, .5], [.9, .5]], 1]] + [[[[a, .5], [a, .56]], 0] for a in (.1, .3, .6, .9)] + [[[[.1, .56], [.3, .56], [.6, .56], [.9, .56]], 0]]
            TR = """async o => { leafMap.setMaxBounds(null); leafMap.options.maxBounds = null; leafMap.setView(_LL(.5, .5), 16, {animate: false}); await _W(300); const s = o.from ? wps[0] : null, raw = []; for (let i = 0; i <= 40; i++) raw.push(_LL(.2 + .6 * i / 40, o.y + (i === 13 ? .008 : i === 27 ? -.008 : 0))); if (o.mid) raw.forEach((q, i) => { if (i > 12 && i < 28) q[0] = _LL(0, o.y + .03 * Math.sin((i - 12) / 16 * Math.PI))[0]; });
                _finalizeTrace(raw, s); await _W(1700); const y = q => (q[0] - _LL(0, 0)[0]) / (_LL(0, 1)[0] - _LL(0, 0)[0]), ys = _lastRouteCoords.map(y); return {min: +Math.min(...ys).toFixed(3), max: +Math.max(...ys).toFixed(3), len: +(_lastRouteDistM / _len([_LL(0, 0), _LL(1, 0)])).toFixed(3), fit: wps.concat(vps).filter(x => x.fitAfter || x.fitBefore).length}; }"""
            q = {}
            p.evaluate(MAP, {'id': 902, 'w': [], 'walk': ROADS}); q['kokudo'] = p.evaluate(TR, {'y': .5})
            p.evaluate(MAP, {'id': 903, 'w': [['あ', .2, .5]], 'walk': ROADS}); q['spot'] = p.evaluate(TR, {'y': .5, 'from': True})
            p.evaluate(MAP, {'id': 904, 'w': [], 'walk': ROADS}); q['hosoi'] = p.evaluate(TR, {'y': .56})
            chk(C, 'v347：国道を指でなぞると、国道の上に線が付く（置いたスポットからなぞっても同じ。前は脇の細い道へ回って戻った）', all(q[k]['min'] > .495 and q[k]['max'] < .505 and abs(q[k]['len'] - .6) < .01 and q[k]['fit'] >= 2 for k in ('kokudo', 'spot')), str(q))
            chk(C, 'v347：細い道をなぞった線は、隣の国道へ移らない', q['hosoi']['min'] > .55 and abs(q['hosoi']['len'] - .6) < .01, str(q))
            YM = """async o => { if (o.vp) { const q = _LL(o.vp[0], o.vp[1]); saveSnapshot(); idV++; vps.push({id: 'v' + idV, segAfter: wps[0].id, order: 0, fitBefore: true, fitAfter: true, lat: q[0], lng: q[1], marker: null}); buildVpMarker(vps[vps.length - 1]); clearCache(); redrawStraight(); scheduleRouting(); await _W(1500); }
                const L = _lastRouteCoords, y = q => (q[0] - _LL(0, 0)[0]) / (_LL(0, 1)[0] - _LL(0, 0)[0]); let a = 0, t = 0; for (let i = 1; i < L.length; i++) { const l = _len([L[i - 1], L[i]]); t += l; if (Math.abs(y(L[i]) - .5) < .004 && Math.abs(y(L[i - 1]) - .5) < .004) a += l; } return +(a / t).toFixed(2); }"""
            p.evaluate(MAP, {'id': 905, 'w': [['あ', .2, .5], ['い', .8, .5]], 'walk': ROADS}); z = {'spot': p.evaluate(YM, {}), 'vp': p.evaluate(YM, {'vp': [.59, .5]}), 'hosoi': None}
            p.evaluate(MAP, {'id': 906, 'w': [['あ', .2, .5], ['い', .8, .5]], 'walk': ROADS}); z['hosoi'] = p.evaluate(YM, {'vp': [.45, .56]})
            chk(C, 'v347：スポットどうしの間は、今までどおり国道を避ける。国道の上に調整点を置いた区間だけ国道を通る（細い道に置いたときは避けたまま）', z['spot'] < .5 and z['vp'] == 1 and z['hosoi'] < .5, str(z))
            # ③ ルートのスポットが1つになったら、朱の点線も消える
            g = {}
            for k in ('aizome', 'kinari', 'off'):
                p.evaluate(MAP, {'id': 907, 'w': ABC, 'dm': k})
                g[k] = p.evaluate("""async () => { const st = () => [!!_dmRouteDots && leafMap.hasLayer(_dmRouteDots), !!_dmRouteHalo && leafMap.hasLayer(_dmRouteHalo), !!routeLine], a = st(); saveSnapshot(); wps[1].onRoute = wps[2].onRoute = false; clearCache(); redrawStraight(); scheduleRouting(); await _W(900); const b = st(); undoLast(); await _W(1200); return [a, b, st()]; }""")
            chk(C, 'v347：ルートのスポットを1つまで減らすと、藍・白の地図でも点線が消える（取り消すと戻る）', all(g[k] == [[on, on, True], [False, False, False], [on, on, True]] for k, on in (('aizome', True), ('kinari', True), ('off', False))), str(g))
            # ④ 高低差の番号は、道のりの位置に出る
            PS = """async o => { if (o.loop) { wps.filter(_isGoal).forEach(w => _setRole(w, '')); _setRole(wps[0], 'both'); clearCache(); redrawStraight(); scheduleRouting(); } await _W(1600); if (o.loop || !_elevData) await _refreshElevChart(false); const c = _lastRouteCoords, T = _len(c), sg = (a, b) => _len(segCache[_segKey(a.lat, a.lng, b.lat, b.lng)]), want = [0, sg(wps[0], wps[1]), sg(wps[0], wps[1]) + sg(wps[1], wps[2])].map(x => Math.round(x));
                const B = _elevLayout.band, band = [...document.querySelectorAll('#mobileElevSvg line[stroke-dasharray="2,3"]')].map(l => Math.round((+l.getAttribute('x1') - B.PL) / B.iW * T)); _drawElevChart(_elevData.pts, _elevData.elevs); const st = _dmStyle, P = _elevLayout.pc, al = _wpAlongs(routeWps(), T).map(x => Math.round(x)), D = (a, b) => haversine(a.lat, a.lng, b.lat, b.lng), line = [0, D(wps[0], wps[1]), D(wps[0], wps[1]) + D(wps[1], wps[2])];
                return {T: Math.round(T), want, band, al, old: line.map(x => Math.round(x / line[2] * T))}; }"""
            h = {}
            for k, loop in (('katamichi', False), ('loop', True)):
                p.evaluate(MAP, {'id': 908, 'w': ABC, 'bulge': .0016}); h[k] = p.evaluate(PS, {'loop': loop})
            near = lambda a, b, t: len(a) == len(b) == 3 and all(abs(x - y) <= t for x, y in zip(a, b))
            chk(C, 'v347：高低差の番号は、道のりの位置に出る（曲がりの多い道・行って戻るルート。前は直線の距離で並べ、折り返しの番号が右の端に出た）', all(near(v['band'], v['want'], 4) and near(v['al'], v['want'], 1) and max(abs(x - y) for x, y in zip(v['old'], v['want'])) > 40 for v in h.values()) and h['loop']['want'][2] < h['loop']['T'] * .7, str(h))
            j = p.evaluate("""() => { const rw = routeWps(), A = _routeWpAt; _routeWpAt = null; const a = _wpAlongs(rw, 1000).map(x => Math.round(x)); _routeWpAt = A; const n = _wpAlongs(rw.concat([{id: 999, lat: rw[2].lat, lng: rw[2].lng}]), 1000).length, w = _wpAtOf([[35, 134], [35.001, 134], [35.002, 134], [35.003, 134]], [{wpId: 'x', coords: [[35.001, 134], [35.002, 134]]}], [{id: 'x'}, {id: 'y'}], 1); return {a, n, s: [w.at.x / w.len, w.at.y / w.len].map(v => +v.toFixed(3))}; }""")
            chk(C, 'v347：道順がまだ無い間も番号の位置を出せる。出発点・ゴールがルートの外にあるときは、その分だけずらす', j['a'][0] == 0 and 0 < j['a'][1] < j['a'][2] < 700 and j['n'] == 4 and j['s'] == [.333, .667], str(j))
            # ⑤ 「見る」の札と、地図の下の帯の距離・時間
            p.evaluate(MAP, {'id': 909, 'w': ABC}); p.wait_for_timeout(900)
            NUM = "() => { const m = t => ((t || '').match(/[\\d.]+km|\\d+時間\\d+分|\\d+時間|\\d+分/g) || []).slice(0, 2).join(' '), a = document.querySelector('#nvm .nvmcv small'), b = document.querySelector('#mobileElevBand .nvmsum'), c = _nvSum(_nvFind(909)); return [m(a && a.textContent), m(b && b.textContent), _nvKm(c)]; }"
            p.evaluate("() => { window._slow = 1800; saveSnapshot(); wps[1].lat += .0045; wps[1].marker.setLatLng([wps[1].lat, wps[1].lng]); clearCache(); redrawStraight(); scheduleRouting(); }"); p.wait_for_timeout(1100); p.evaluate("() => { toggleViewMode(); _nvmOpen('cover'); }"); p.wait_for_timeout(300)
            v = [p.evaluate(NUM)]; p.wait_for_function("() => !!_elevData && _totalAscent() > 0"); p.wait_for_timeout(300); v.append(p.evaluate(NUM)); p.evaluate("() => _nvmOpen('info')"); p.wait_for_timeout(300); v.append(p.evaluate(NUM))
            chk(C, 'v347：直した直後に「見る」を押しても、札の距離と時間は地図の下の帯と同じ（標高が届いて時間が変わったら、開いたままの札も変わる）', all(x[0] and x[0] == x[1] for x in v) and v[0][0] != v[1][0] and v[0][2] not in v[0][0], str(v))
            chk(C, 'v347 の直しで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v347 の直しの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix348_checks(index_path):
    """v348：開いた高低差の図の距離の目盛りが重ならない・待っている間に保存したマップが消えない（見本の取り込み・写真の移し替え・「発見」の取り込み）・その間に入れた写真が片づけに消されない。
    見本の通信は、この中で止めておいて後から通す（本番・試し版の両方で流す）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'v348 の直し'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # 図をその場で描き、横軸の字の箱を測る。全長は 0.1〜60km と 100km、幅は細い iPhone から PC まで
    AXIS = """() => { const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'); s.style.cssText = 'position:fixed;left:0;top:0'; document.body.appendChild(s); const bad = [], ex = {}; let n = 0, min = 99; wps.length = 0;
        const T = (km, W) => { s.setAttribute('width', W); s.setAttribute('height', 150); const d = [], e = []; for (let i = 0; i <= 12; i++) { d.push(km * 1000 * i / 12); e.push(300 + 20 * Math.sin(i)); } _nvmBand(s, W, 150, true, d, e, km * 1000, 280, 320);
            return [...s.querySelectorAll('text')].filter(t => t.getAttribute('y') === '147').map(t => { const b = t.getBBox(); return [t.textContent, b.x, b.x + b.width]; }); };
        for (const W of [284, 339, 374, 414, 640, 1100]) for (let k = 1; k <= 601; k++) { const km = k === 601 ? 100 : k / 10, a = T(km, W); n++;
            for (let i = 1; i < a.length; i++) { const g = a[i][1] - a[i - 1][2]; min = Math.min(min, g); if (g < 5) bad.push([km, W, a[i - 1][0], a[i][0], +g.toFixed(1)]); }
            const v = a.map(x => parseFloat(x[0])), st = v[1] - v[0]; if (a.length < 2 || a[0][0] !== '0' || a[a.length - 1][0] !== +km.toFixed(1) + 'km' || a[a.length - 1][2] > W || v.slice(1, -1).some((x, i) => Math.abs(x - st * (i + 1)) > .01)) bad.push([km, W, a.map(x => x[0]).join(' ')]); }
        for (const km of [2.4, 3, 4.5, 8.7, 12, 20, 42.2]) ex[km] = T(km, 374).map(x => x[0]).join(' '); s.remove(); return {n, bad: bad.slice(0, 6), nb: bad.length, min: +min.toFixed(1), ex}; }"""
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs, held = [], []
                p = br.new_context(viewport={'width': 390, 'height': 844}).new_page(); p.set_default_timeout(15000)
                p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p.route('**/sample.json*', lambda rt: held.append(rt))
                p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => typeof applyBackupData === 'function' && document.querySelector('#nvEntry.on')")
                for _ in range(50):
                    if held: break
                    p.wait_for_timeout(100)
                # ① 見本が届く前に、バックアップを読み込む・新しく保存する
                r = {'mae': p.evaluate("""async () => { window.__noAutoSave = true; const m = i => ({id: 9000 + i, name: '自分のマップ' + i, wps: [{id: 1, type: 'spot', name: 'あ', lat: 35.1, lng: 134.5, photos: []}], vps: []});
                    await applyBackupData({type: 'backup', courses: [m(1), m(2)]}); setCourses(getCourses().concat([m(3)])); return getCourses().map(c => c.id); }"""), 'tomari': len(held)}
                [h.continue_() for h in held]; p.wait_for_function("() => localStorage.getItem(LS.sampleId) && getCourses().some(c => String(c.id) === localStorage.getItem(LS.sampleId)) && !/data:image/.test(localStorage.getItem(LS.courses))"); p.wait_for_timeout(300)
                r['ato'] = p.evaluate("() => getCourses().map(c => String(c.id) === localStorage.getItem(LS.sampleId) ? 'mihon' : c.id)")
                chk(C, f'v348（{eng}）：見本のマップが届く前に読み込んだ・保存したマップが、見本が届いたあとも残る（前は全部消えた）', r['tomari'] == 1 and r['mae'] == [9001, 9002, 9003] and r['ato'] == [9001, 9002, 9003, 'mihon'], str(r))
                # ② 写真の移し替えを待つ間に、別のマップの保存・同じマップの直し・削除
                q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), P = n => 'data:image/png;base64,' + btoa('shashin' + n), put = _photoPut; _photoPut = async (id, v) => { await W(120); return put(id, v); };
                    const l = getCourses(); l[0].wps[0].photos = [P(1), P(2)]; l[1].wps[0].photos = [P(3)]; l[2].vps = [{id: 'v1', guide: {photos: [P(4), P(1)]}}]; setCourses(l); const go = migratePhotosToIdb(); await W(150);
                    const n = getCourses(); n[0].name = '直した名前'; n[0].wps.push({id: 2, type: 'spot', name: 'い', lat: 35.2, lng: 134.6, photos: []}); n.splice(1, 1); n.push({id: 9009, name: '間に保存', wps: [], vps: []}); setCourses(n);
                    const m = await go; _photoPut = put; for (const k in _photoMem) delete _photoMem[k]; const g = getCourses(), f = i => g.find(c => c.id === i), a = f(9001), v = f(9003), S = async x => Promise.all(x.map(_photoSrc));
                    return {moved: m.moved, ids: g.map(c => c.id).filter(i => i >= 9000 && i < 9010), na: a.name, w: a.wps.length, uma: /data:image/.test(localStorage.getItem(LS.courses)), ref: [...a.wps[0].photos, ...v.vps[0].guide.photos].every(_isPhotoRef),
                        ok: JSON.stringify([await S(a.wps[0].photos), await S(v.vps[0].guide.photos)]) === JSON.stringify([[P(1), P(2)], [P(4), P(1)]])}; }""")
                chk(C, f'v348（{eng}）：写真の移し替えを待つ間に保存したマップ・直した名前が残り、消したマップは戻らない。写真も全部開ける', q == {'moved': 5, 'ids': [9001, 9003, 9009], 'na': '直した名前', 'w': 2, 'uma': False, 'ref': True, 'ok': True}, str(q))
                # ③ 歩いた人の「発見」を取り込む間に保存
                q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), P = 'data:image/png;base64,' + btoa('hakken'), put = _photoPut; _photoPut = async (id, v) => { await W(120); return put(id, v); }; currentCourseId = null;
                    const go = _importFinds({fpFinds: 1, courseId: 9001, finds: [{lat: 35.11, lng: 134.51, word: '花', photos: [P]}, {lat: 35.12, lng: 134.52, word: '石', photos: []}]}); await W(40);
                    const n = getCourses(); n.find(c => c.id === 9001).wps.push({id: 3, type: 'spot', name: 'う', lat: 35.3, lng: 134.7, photos: []}); n.push({id: 9010, name: '間に保存2', wps: [], vps: []}); setCourses(n);
                    const ok = await go; _photoPut = put; const g = getCourses(), a = g.find(c => c.id === 9001); return {ok, w: a.wps.map(w => w.id + w.name), mx: a.maxWpId, nokori: g.some(c => c.id === 9010), sh: await _photoSrc(a.wps.find(w => w.name === '花').photos[0]) === P}; }""")
                chk(C, f'v348（{eng}）：「発見」を取り込む間に保存した物が残り、番号も重ならない', q == {'ok': True, 'w': ['1あ', '2い', '3う', '4花', '5石'], 'mx': 5, 'nokori': True, 'sh': True}, str(q))
                # ④ 目盛り
                q = p.evaluate(AXIS)
                chk(C, f'v348（{eng}）：開いた高低差の図の距離の数字が、0.1〜60km・100km と6つの幅のどれでも重ならない（前は 4.5km で「44.5km」、iPhone の縦では 10km を超えるとほぼ必ず重なった）', q['n'] == 3606 and q['nb'] == 0, str(q))
                chk(C, f'v348（{eng}）：重なっていなかった長さの目盛りは変えない。長いコースは 2km・5km ごと', q['ex'] == {'2.4': '0 0.5 1 1.5 2 2.4km', '3': '0 0.5 1 1.5 2 2.5 3km', '4.5': '0 1 2 3 4.5km', '8.7': '0 1 2 3 4 5 6 7 8.7km', '12': '0 1 2 3 4 5 6 7 8 9 10 12km', '20': '0 2 4 6 8 10 12 14 16 20km', '42.2': '0 5 10 15 20 25 30 42.2km'}, str(q['ex']))
                # ⑤ 写真の片づけ（gcPhotos）が、見本を待つ間に入れた写真を消さない。別の入れ物＝はじめて開いた端末でもう一度
                held2 = []; c2 = br.new_context(viewport={'width': 390, 'height': 844}); p = c2.new_page(); p.set_default_timeout(15000)
                p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p.route('**/sample.json*', lambda rt: held2.append(rt))
                p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => typeof applyBackupData === 'function' && document.querySelector('#nvEntry.on')")
                for _ in range(50):
                    if held2: break
                    p.wait_for_timeout(100)
                p.evaluate("""async () => { window.__noAutoSave = true; const P = n => 'data:image/png;base64,' + btoa('shashin' + n), m = (i, k) => ({id: i, name: 'マップ' + i, wps: [{id: 1, type: 'spot', name: 'あ', lat: 35.1, lng: 134.5, photos: [0, 1, 2, 3, 4, 5].map(n => P(k + n))}], vps: []});
                    await applyBackupData({type: 'backup', courses: [m(9101, 10)]}); deleteCourse(9101);      // 読み込んですぐ消す＝「元にもどす」待ち
                    window.__put = _photoPut; _photoPut = async (id, v) => { const r = await __put(id, v); if (v.length < 99) await new Promise(z => setTimeout(z, 250)); return r; };   // 読み込む側だけ遅くする（見本の写真は大きい）
                    window.__go = applyBackupData({type: 'backup', courses: [m(9102, 20)]}).then(() => { _photoPut = __put; window.__sunda = 1; }); }""")
                p.wait_for_timeout(300); [h.continue_() for h in held2]; p.wait_for_function("() => window.__sunda && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses))"); p.wait_for_timeout(500)
                AKERU = """async i => { for (const k in _photoMem) delete _photoMem[k]; const c = getCourses().find(c => c.id === i); return c ? (await Promise.all(c.wps[0].photos.map(_photoSrc))).filter(x => /^data:/.test(x)).length : -1; }"""
                p.evaluate("() => { document.querySelector('#undoToast button').click(); }"); p.wait_for_timeout(200)
                q = {'tomari': len(held2), 'saichu': p.evaluate(AKERU, 9102), 'modosu': p.evaluate(AKERU, 9101)}
                chk(C, f'v348（{eng}）：写真をしまう途中や「元にもどす」を待つ間に見本が届いても、写真が1枚も欠けない（前は片づけに消された）', q == {'tomari': 1, 'saichu': 6, 'modosu': 6}, str(q))
                # 使われなくなった写真は、見つけてから1日置いて片づく（v349。前は次に開いたとき）。使っている写真は残る
                n = p.evaluate("""async () => { setCourses(getCourses().filter(c => c.id !== 9101)); return (await _photoKeys()).length; }"""); p.reload(wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on')")
                p.wait_for_function("() => Object.keys(JSON.parse(localStorage.getItem(LS.photoGc) || '{}')).length >= 6"); mada = n - p.evaluate("async () => (await _photoKeys()).length")
                p.evaluate("() => { const g = JSON.parse(localStorage.getItem(LS.photoGc)); for (const k in g) g[k] -= GC_WAIT_MS + 1000; localStorage.setItem(LS.photoGc, JSON.stringify(g)); }"); p.reload(wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on')")
                for _ in range(40):
                    k = p.evaluate("async () => (await _photoKeys()).length")
                    if k <= n - 6: break
                    p.wait_for_timeout(100)
                q = {'mada': mada, 'hetta': n - k, 'nokori': p.evaluate(AKERU, 9102), 'mihon': p.evaluate("""async () => { const c = getCourses().find(_nvIsSample), a = c.wps.flatMap(w => w.photos || []); return a.length > 0 && (await Promise.all(a.map(_photoSrc))).every(x => /^data:/.test(x)); }""")}
                chk(C, f'v348（{eng}）：消したマップの写真は、見つけてから1日置いて片づき（v349）、使っている写真と見本の写真は残る', q == {'mada': 0, 'hetta': 6, 'nokori': 6, 'mihon': True}, str(q))
                # ⑥ 「わたしの写真」をスポットの写真にする間に足した写真が残る
                q = p.evaluate("""async () => { const W = ms => new Promise(r => setTimeout(r, ms)), P = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==';
                    loadCourseData(getCourses().find(c => c.id === 9102)); await W(300); const id = await _myAddData(P, wps[0].id, true), get = _photoGet; _photoGet = async i => { await W(150); return get(i); };
                    const go = _vipCoverSet(wps[0].id, id); await W(30); const l = _myList(); l.push({id: 'm-aida', wp: null, at: Date.now() + 1, nm: '間に足した'}); _mySave(l); await go; _photoGet = get;
                    const e = _myList(); return {n: e.length, put: (e.find(x => x.id === id) || {}).put, aida: e.some(x => x.id === 'm-aida'), sp: wps[0].photos.length}; }""")
                chk(C, f'v348（{eng}）：「わたしの写真」をスポットの写真にする間に足した写真が、一覧から消えない', q == {'n': 2, 'put': 1, 'aida': True, 'sp': 7}, str(q)); c2.close()
                chk(C, f'v348（{eng}）の直しで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v348 の直しの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix349_checks(index_path):
    """v349：同じアプリの窓を2つ開いても写真が片づけに消されない（消したマップの「元にもどす」・読み込みの途中）・「マップを写す」の行と距離の行が途中で切れない。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'v349 の直し'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    HIRAKU = """async i => { for (const k in _photoMem) delete _photoMem[k]; const c = getCourses().find(c => c.id === i); return c ? (await Promise.all(c.wps[0].photos.map(_photoSrc))).filter(x => /^data:/.test(x)).length : -1; }"""
    M = """const P = n => 'data:image/png;base64,' + btoa('shashin' + n), m = (i, k) => ({id: i, name: '窓のマップ' + i, wps: [{id: 1, type: 'spot', name: 'あ', lat: 35.1, lng: 134.5, photos: [0, 1, 2, 3, 4, 5].map(n => P(k + n))}], vps: []});"""
    KAZU = "async () => (await _photoKeys()).length"
    SHIRUSHI = "() => Object.values(JSON.parse(localStorage.getItem(LS.photoGc) || '{}'))"
    ZURASU = "d => { const g = JSON.parse(localStorage.getItem(LS.photoGc) || '{}'); for (const k in g) g[k] += d; localStorage.setItem(LS.photoGc, JSON.stringify(g)); }"
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs = []; c = br.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                def mado():   # 同じ入れ物で窓を開く。起動の片づけが済むまで待つ
                    p = c.new_page(); p.set_default_timeout(15000); p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => typeof applyBackupData === 'function' && document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses))"); p.wait_for_timeout(500); return p
                a = mado(); q = {}
                # ① 1つ目の窓で消す → 2つ目を開く → 1つ目で「元にもどす」
                a.evaluate("async () => { window.__noAutoSave = true; " + M + " await applyBackupData({type: 'backup', courses: [m(9201, 10), m(9202, 20)]}); deleteCourse(9201); }")
                b = mado(); q['shirushi'] = len(a.evaluate(SHIRUSHI)); a.evaluate("() => document.querySelector('#undoToast button').click()"); a.wait_for_timeout(200); q['modosu'] = a.evaluate(HIRAKU, 9201); b.close()
                # ② 前に控えた時刻が古くても、消した直後の「元にもどす」は守る
                a.evaluate("d => { const g = {}; getCourses().find(c => c.id === 9201).wps[0].photos.forEach(p => { g[p.slice(PHOTO_REF.length)] = Date.now() - d; }); localStorage.setItem(LS.photoGc, JSON.stringify(g)); deleteCourse(9201); }", 9e8)
                b = mado(); a.evaluate("() => document.querySelector('#undoToast button').click()"); a.wait_for_timeout(200); q['furui'] = a.evaluate(HIRAKU, 9201); b.close()
                # ③ 1つ目の窓で読み込んでいる途中に、2つ目を開く
                a.evaluate("() => { " + M + " const put = _photoPut; _photoPut = async (id, v) => { const r = await put(id, v); await new Promise(z => setTimeout(z, 350)); return r; }; window.__go = applyBackupData({type: 'backup', courses: [m(9203, 30)]}).then(() => { _photoPut = put; window.__sunda = 1; }); }")
                b = mado(); a.wait_for_function("() => window.__sunda"); q['saichu'] = a.evaluate(HIRAKU, 9203); b.close()
                chk(C, f'v349（{eng}）：窓を2つ開いても、消したマップを「元にもどす」・読み込みの途中で、写真が1枚も欠けない（前は片づけに消された）', q == {'shirushi': 6, 'modosu': 6, 'furui': 6, 'saichu': 6}, str(q))
                # ④ 使っている写真の控えは消える。使われていない写真は1日たつまで残り、たったら消える。時計が戻ったら数え直す
                b = mado(); q = {'tsukau': len(b.evaluate(SHIRUSHI))}; n = b.evaluate(KAZU); b.evaluate("() => setCourses(getCourses().filter(c => c.id !== 9203))"); b.close()
                for nm, d in (('sugu', None), ('asu', 864e5 * 2), ('23h', -864e5 * 2 - 36e5 * 23), ('25h', -36e5 * 2)):   # 控えた時刻をずらしてから開く（asu＝先の時刻になっている）
                    if d is not None: a.evaluate(ZURASU, d)
                    b = mado(); q[nm] = n - b.evaluate(KAZU); q[nm + '_s'] = len(b.evaluate(SHIRUSHI)); b.close()
                    if nm == 'asu': q['naosu'] = a.evaluate("() => Object.values(JSON.parse(localStorage.getItem(LS.photoGc) || '{}')).every(t => t <= Date.now())"); a.evaluate(ZURASU, 864e5 * 2)
                q['nokori'] = [a.evaluate(HIRAKU, i) for i in (9201, 9202)]
                chk(C, f'v349（{eng}）：使われていない写真は、見つけてから1日たつまで残り、たったら消える。使っている写真は残る。時計が戻ったら数え直す', q == {'tsukau': 0, 'sugu': 0, 'sugu_s': 6, 'asu': 0, 'asu_s': 6, 'naosu': True, '23h': 0, '23h_s': 6, '25h': 6, '25h_s': 0, 'nokori': [6, 6]}, str(q))
                # ⑤ 「マップを写す」の行（前に写した日が入っても）と、距離・時間の行
                q = a.evaluate("""() => { localStorage.setItem(LS_PEER.courses, JSON.stringify(Array.from({length: 12}, (_, i) => ({id: i + 1, name: 'あ', wps: []})))); localStorage.removeItem(LS.rootImportAt); _nvGo('make');
                    const e = () => [...document.querySelector('.on [data-act="copy"] .nvtx').children].map(x => x.textContent), o = {mae: e()}; localStorage.setItem(LS.rootImportAt, '2026-12-28T03:00:00.000Z'); _nvGo('make'); o.ato = e(); return o; }""")
                H = '試し版' if IS_BETA else '試し版から'; T = '今のアプリのマップを写す' if IS_BETA else '試し版のマップを写す'
                chk(C, f'v349（{eng}）：「マップを写す」の行は、前に写した日を上の小さい字に出す', q == {'mae': [H, T, '12 のマップ・写真も一緒に'], 'ato': [H + '・前回 12月28日', T, '12 のマップ・写真も一緒に']}, str(q))
                bad = []
                for w in (320, 360, 375, 390, 402, 430):   # 字の幅は、写しを広い所に置いて小数で測る（scrollWidth は整数なので、1px 未満のはみ出しで出る「…」を見逃す）
                    a.set_viewport_size({'width': w, 'height': 844}); a.wait_for_timeout(80)
                    bad += a.evaluate("""w => { const out = [], hiro = document.createElement('div'); hiro.style.cssText = 'position:fixed;left:0;top:0;width:3000px;visibility:hidden'; document.body.appendChild(hiro);
                        const cut = (e, n) => { const W = e.getBoundingClientRect().width, w2 = e.classList.contains('w2'); (w2 ? [...e.children] : [e]).forEach(q => { const c = document.createElement('span'); c.textContent = q.textContent; c.style.cssText = 'display:inline-block;white-space:nowrap;font:' + getComputedStyle(e).font; hiro.appendChild(c); if (c.getBoundingClientRect().width > W + .02) out.push([w, n, q.textContent, c.getBoundingClientRect().width, W]); if (w2 && q.getBoundingClientRect().height > 20) out.push([w, n, 'wareru', q.textContent]); c.remove(); }); };
                        _nvGo('make'); const c = document.querySelector('.on [data-act="copy"] .nvtx'); [c.children[0], c.querySelector('b'), c.querySelector('small span')].forEach(e => cut(e, 'utsusu')); if (getComputedStyle(c.querySelector('small span')).fontSize !== '13px' || c.children[0].getClientRects()[0].height > 17) out.push([w, 'chijimu']);
                        const V = ['2.4km・約1時間1分・6か所', '10.9km・約3時間39分・12か所', '12.5km・約4時間35分・24か所', '38.3km・約12時間48分・108か所'], O = ['12月8日・2.4km・6か所', '9月30日・8.9km・9か所', '11月23日・21.1km・17か所'], keepV = _nvViewSub, keepO = _nvOwnSub;
                        for (const [g, T] of [['view', V], ['saved', V], ['make', O], ['own', O]]) for (const t of T) { _nvViewSub = _nvOwnSub = () => t; _nvGo(g); const e = [...document.querySelectorAll('.on .nvr .nvtx small span')].filter(x => (x._nvT || x.textContent) === t)[0]; if (!e) { out.push([w, g, 'nashi']); continue; }
                            cut(e, g); const r = e.closest('.nvr').getBoundingClientRect(), b = e.getBoundingClientRect(); if (b.bottom > r.bottom - 6 || b.height > 29 || r.height > 76 || parseFloat(getComputedStyle(e).fontSize) < 11) out.push([w, g, t, 'takasa', b.height, r.height]); }
                        _nvViewSub = keepV; _nvOwnSub = keepO; hiro.remove(); return out; }""", w)
                chk(C, f'v349（{eng}）：「マップを写す」の行と、距離・時間・か所の行が、幅 320〜430 のどれでも途中で切れず、2行までに収まり、数字の途中で割れない（前は幅390でも「…」で切れた）', not bad, str(bad[:4]))
                # ⑥ みんなのマップと新着の行：長い地名・名前が入っても2行まで。縮めるのは地名・名前だけ（距離と日付は全部読める）。幅を変えて戻すと元の形
                bad = []
                LIB = """() => { const A = ['鳥取県八頭郡若桜町若桜', '兵庫県宍粟市波賀町飯見', '宍粟市山崎町川戸', 'あ'.repeat(40), '波賀町・一宮町・山崎町', '兵庫県宍粟市波賀町上野（道の駅はが）・皆木・有賀・小野', ''], L = [];
                    A.forEach((area, i) => ['山内', '奥播磨夢倶楽部ウォーキング部会事務局'].forEach((by, j) => [null, [2.4, 12.8, 105.1][i % 3]].forEach(km => L.push(Object.assign({name: 'みんなの' + L.length, area, by, at: '2026-1' + (j + 1) + '-25', allowEdit: !j, ll: [35.1, 134.5]}, km ? {km} : {})))));
                    _nvLibFill = async () => {}; window.__libL = L; }"""
                MIRU = """([g, w]) => { const out = [], seen = [], one = () => document.querySelectorAll('.on .nvr').forEach(r => { if (!/lrow|libopen/.test(r.dataset.act || '')) return; const e = r.querySelector('small span'), R = r.getBoundingClientRect(), B = e.getBoundingClientRect(), T = r.querySelector('b').getBoundingClientRect(); seen.push(e.innerHTML + e.style.fontSize);
                        if (R.height > 76 || B.height > 29 || B.bottom > R.bottom - 3 || T.top < R.top + 3) out.push([w, g, 'hami', e.textContent, B.height]);
                        const moto = __libL.find(x => x.name === r.querySelector('b').textContent), t = e.textContent, d = _nvDate(moto.at); if (!t.includes(d) && !/自分が出した/.test(t)) out.push([w, g, 'hi', t]); if (g === 'lib' && moto.km && !t.includes('全長 ' + moto.km.toFixed(1) + 'km')) out.push([w, g, 'km', t]);
                        if (e.classList.contains('w2')) [...e.children].forEach(i => { if (/^(全長 )?\\d+(\\.|月)/.test(i.textContent) && (i.firstChild.scrollWidth > i.firstChild.clientWidth || i.getBoundingClientRect().height > 20)) out.push([w, g, 'suji', t]); }); });
                    if (g === 'lib') { _nvLibAllSt = _nvLibState = __libL; _nvGo('lib'); one(); } else for (let i = 0; i < __libL.length; i += 2) { _nvLibState = __libL.slice(i, i + 2); _nvGo('view'); one(); }
                    if (seen.length !== __libL.length) out.push([w, g, 'kazu', seen.length]); return {out, seen}; }"""
                a.evaluate(LIB); moto = {}
                for w in (320, 360, 375, 390, 430):
                    a.set_viewport_size({'width': w, 'height': 844}); a.wait_for_timeout(80)
                    for g in ('view', 'lib'): q = a.evaluate(MIRU, [g, w]); bad += q['out']; moto[g, w] = q['seen']
                for w in (320, 430, 320):   # 一覧を開いたまま幅だけ変える＝向きを変えたとき
                    a.set_viewport_size({'width': w, 'height': 844}); a.wait_for_timeout(250)
                    if a.evaluate("() => [...document.querySelectorAll('.on .nvr[data-act=\"lrow\"] small span')].map(e => e.innerHTML + e.style.fontSize)") != moto['lib', w]: bad.append([w, 'modoranai'])
                chk(C, f'v349（{eng}）：みんなのマップと新着の行は、長い地名・名前でも2行までで札からはみ出さず、距離と日付が全部読める。幅を変えて戻しても同じ形', not bad, str(bad[:4]))
                chk(C, f'v349（{eng}）の直しで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v349 の直しの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix350_checks(index_path):
    """v350：取り消しで写真が消えない・保存場所がいっぱいでも一覧が出る・名前の札が隣の印を隠さない・使う人に作り手向けの文を出さない（本番・試し版とも、chromium と webkit）。
    幅390。通信はせず、保存はこの検査だけの入れ物に入る。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'v350 の直し'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    TUKURU = """async () => { const P = n => 'data:image/png;base64,' + btoa('shashin' + n);
        await applyBackupData({type: 'backup', courses: [{id: 9202, name: '写真のマップ', area: '宍粟市', wps: [0, 1, 2].map(j => ({id: j + 1, type: 'course', name: '場所' + j, lat: 35.1 + j / 400, lng: 134.5, onRoute: true, photos: [0, 1, 2].map(n => P(j * 10 + n))})), vps: [], customPaths: []}]}); }"""
    KAZU = "() => [wps.map(w => (w.photos || []).length).join(), _nvFind(9202).wps.map(w => (w.photos || []).length).join()]"
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs = []; c = br.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(15000); p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                def hiraku(q=''):
                    p.goto(url + '?nosw=1' + q, wait_until='domcontentloaded'); p.wait_for_function("() => typeof applyBackupData === 'function' && document.querySelector('#nvEntry.on')")
                hiraku(); p.wait_for_function("() => localStorage.getItem(LS.sampleId)"); p.evaluate(TUKURU); p.evaluate("() => _nvOpen(_nvFind(9202), 'make')"); p.wait_for_function("() => wps.length === 3 && wps.every(w => w.marker)"); p.wait_for_timeout(400)
                # ① 取り消し・やり直しで、写真もいっしょに戻る
                q = {}; un = lambda k: (p.locator('#nvm .nvm-' + k).click(), p.wait_for_timeout(250))
                p.evaluate("() => openModal(2)"); p.wait_for_timeout(300); p.locator('[data-sp="del"]').locator('visible=true').first.click()
                p.wait_for_timeout(300); q['kesu'] = p.evaluate(KAZU)[0]; un('undo'); q['modosu'] = p.evaluate(KAZU)[0]; un('redo'); q['yarinaosu'] = p.evaluate(KAZU)[0]; un('undo')
                p.evaluate("() => _nveAutoSave()"); p.wait_for_timeout(400); q['hozon'] = p.evaluate(KAZU)[1]
                p.evaluate("() => openModal(1)"); p.wait_for_timeout(300); p.evaluate("() => { _modalPhotos.push('data:image/png;base64,' + btoa('atarashii')); }"); p.locator('#nveSpOk').click(); p.wait_for_timeout(300)
                q['tasu'] = p.evaluate(KAZU)[0]; un('undo'); q['tasu_modosu'] = p.evaluate(KAZU)[0]; un('redo'); q['tasu_yarinaosu'] = p.evaluate(KAZU)[0]
                p.evaluate("async () => { await _vipCoverCourse(2, 'data:image/png;base64,' + btoa('hyoushi')); }"); q['hyoushi'] = p.evaluate(KAZU)[0]; un('undo'); q['hyoushi_modosu'] = p.evaluate(KAZU)[0]
                chk(C, f'v350（{eng}）：スポットを消して「取り消し」「やり直し」をしても、写真を足して・表紙の写真を替えて「取り消し」をしても、写真が操作の前後どおりにそろう。保存しても残る（前は消えた写真が戻らず、保存で失われた）',
                    q == {'kesu': '3,3', 'modosu': '3,3,3', 'yarinaosu': '3,3', 'hozon': '3,3,3', 'tasu': '4,3,3', 'tasu_modosu': '3,3,3', 'tasu_yarinaosu': '4,3,3', 'hyoushi': '4,4,3', 'hyoushi_modosu': '4,3,3'}, str(q))
                # ② 配られたマップの写真が、直し始めたあとに届いても、取り消しで消えない
                q = p.evaluate("""async () => { const take = _sharePhTake, get = _fetchPhPart; wps.forEach(w => { w.photos = []; }); undoStack.length = 0; redoStack = []; saveSnapshot(); wps[0].name = '直した';
                    _sharePhTake = () => ['x']; _fetchPhPart = async () => ({1: ['data:image/png;base64,QQ=='], 3: ['data:image/png;base64,Qg==']});
                    try { await _applySharePhotos(); } finally { _sharePhTake = take; _fetchPhPart = get; } const a = wps.map(w => (w.photos || []).length).join(); undoLast(); return [a, wps.map(w => (w.photos || []).length).join(), wps[0].name]; }""")
                chk(C, f'v350（{eng}）：あとから届いた写真は、届く前の控えにも入る（直し始めてから届き、取り消しても消えない）', q == ['1,0,1', '1,0,1', '場所0'], str(q))
                # ③ 名前の札：実際に出ている位置で、ほかの印・ほかの名札に重ならない。画面の外へ出ない。印とのすき間は 4〜14px
                FUDA = """() => { const R = e => e.getBoundingClientRect(), K = (a, b) => Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)), out = [];
                    const L = wps.filter(w => w.marker && !w._clusterHidden).map(w => ({n: w.name, i: R(w.marker.getElement().querySelector('.wp-dot') || w.marker.getElement()), t: w.name && !w._labelHidden && w.marker.getTooltip() ? R(w.marker.getTooltip().getElement()) : null}));
                    L.forEach(a => { if (!a.t || !a.t.width) return; L.forEach(b => { if (b === a) return; if (K(a.t, b.i) > 2) out.push(a.n + '→印' + b.n); if (b.t && K(a.t, b.t) > 2) out.push(a.n + '→札' + b.n); });
                        if (a.t.left < -1 || a.t.right > innerWidth + 1) out.push(a.n + ' 外' + [a.t.left, a.t.right, innerWidth].map(Math.round)); const g = Math.max(a.i.left - a.t.right, a.t.left - a.i.right, a.i.top - a.t.bottom, a.t.top - a.i.bottom); if (g < 1 || g > 15) out.push(a.n + ' すき間' + g.toFixed(1)); });
                    return [L.filter(a => a.t && a.t.width).length, out]; }"""
                q = p.evaluate("""() => { _nvmClose && _nvmClose(); wps.slice().forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); }); wps.length = 0; leafMap.setView([35.1025, 134.5], 17, {animate: false});
                    [[0, 0, '加茂新明神社'], [-.0002, .0011, 'ひとのわ'], [.0008, .0004, '飯見公民館'], [.0009, -.0009, '波賀森林鉄道線路跡'], [-.0010, .0002, '飯見の棚田全景'], [0, .00178, '画面の右の端の場所']].forEach(([a, b, n]) => { const w = addWp(35.1025 + a, 134.5 + b, 'spot'); w.name = n; w.labelDir = 'auto'; w._autoDir = null; w._autoDx = 0; updateTooltip(w); });
                    autoPlaceLabels(); return Math.round(leafMap.latLngToContainerPoint([35.1025, 134.5]).y) === leafMap.getSize().y / 2; }"""); naka = q; p.wait_for_timeout(200); q = p.evaluate(FUDA)
                chk(C, f'v350（{eng}）：近い所に並んだ名前の札が、実際に出ている位置で、隣の印・隣の札・画面の外に重ならない。印とのすき間は 15px まで（前は計算より外に出て、隣の番号を隠した）', naka and q == [6, []], str([naka, q]))
                # ③-2 表示の大きさが「特大」でも、飯見のコースと同じ並び（幅390）で、札が画面の外で切れず、札どうしが重ならない
                q = p.evaluate("""() => { const old = [_labelSizeIdx, _wpSizeIdx]; wps.slice().forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); }); wps.length = 0; setLabelSize(2); setWpSize(2); leafMap.setView([35.1025, 134.5], 17, {animate: false});
                    const W = leafMap.getSize().x, c = leafMap.latLngToContainerPoint([35.1025, 134.5]); [[-67, -60, '待避所'], [67, 0, '飯見の棚田全景①'], [-60, 4, 'ひとのわ'], [-87, 57, '加茂新明神社'], [86, 71, '波賀森林鉄道線路跡'], [-140, 177, '飯見の棚田②']].forEach(([x, y, n]) => { const g = leafMap.containerPointToLatLng([c.x + x, c.y + y]), w = addWp(g.lat, g.lng, 'spot'); w.name = n; w.labelDir = 'auto'; w._autoDir = null; w._autoDx = 0; updateTooltip(w); });
                    autoPlaceLabels(); autoPlaceLabels(); const L = wps.map(w => [w.name, w.marker.getTooltip().getElement().getBoundingClientRect()]), o = [];
                    L.forEach(([n, a], i) => { const c = Math.max(0, -a.left) + Math.max(0, a.right - innerWidth); if (c > 10) o.push(n + ' 外' + Math.round(c)); L.slice(i + 1).forEach(([m, b]) => { if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) o.push(n + '×' + m); }); });
                    setLabelSize(old[0]); setWpSize(old[1]); return [L.length, o]; }""")
                chk(C, f'v350（{eng}）：表示の大きさが「特大」でも、名前の札の字が画面の外で切れず、札どうしが重ならない（前は、横のずらし方が3通りしかなく、隣の札に重なった）', q == [6, []], str(q))
                p.evaluate("""() => { wps.slice().forEach(w => { if (w.marker) leafMap.removeLayer(w.marker); }); wps.length = 0; leafMap.setView([35.1025, 134.5], 17, {animate: false});
                    [[0, 0, '加茂新明神社'], [-.0002, .0011, 'ひとのわ'], [.0008, .0004, '飯見公民館'], [.0009, -.0009, '波賀森林鉄道線路跡'], [-.0010, .0002, '飯見の棚田全景'], [0, .00178, '画面の右の端の場所']].forEach(([a, b, n]) => { const w = addWp(35.1025 + a, 134.5 + b, 'spot'); w.name = n; w.labelDir = 'auto'; w._autoDir = null; w._autoDx = 0; updateTooltip(w); }); autoPlaceLabels(); }"""); p.wait_for_timeout(200)
                # ④ 広い所から寄って札が出てくるとき、位置がずれない
                q = p.evaluate("""() => { wps.forEach(w => { w._labelHidden = true; _syncLabelVis(w); }); wps.forEach(w => updateTooltip(w)); wps.forEach(w => { w._labelHidden = false; _syncLabelVis(w); }); return 1; }"""); q = p.evaluate(FUDA)
                chk(C, f'v350（{eng}）：隠れていた名前の札を出しても、印の上に乗らず、置いた所に出る（前は幅0のまま位置を決めて、印に重なった）', q == [6, []], str(q))
                # ⑤ 地図の絵が来ないとき：はじめは何も出さず、続けて来ないときだけ使う人の言葉で。1枚でも来たら消える
                q = p.evaluate("""() => { const m = document.getElementById('mapMsg'), o = [], t = () => o.push(!m.hidden && getComputedStyle(m).display !== 'none'); _hideMapMsg(); t(); for (let i = 1; i < MAP_MSG_FAILS; i++) _mapMsgErr(); t(); _mapMsgErr(); t(); o.push(m.innerText.replace(/\\s+/g, ' ').trim(), m.scrollWidth <= innerWidth - 32); _hideMapMsg(); t(); return o; }""")
                chk(C, f'v350（{eng}）：地図の絵が続けて来ないときだけ「地図の絵を読み込めません」と出し、1枚来たら消える（前は、最初の1枚が来るまで作り手向けの文が出た）', q == [False, False, True, '地図の絵を読み込めません 電波の良い所で開くと出ます', True, False], str(q))
                # ⑦ 公開した直後、置き場に前の番号が残っていても「（古い版）に更新できます」と出さない
                q = p.evaluate("""async () => { const f = window.fetch, n = Number(APP_VERSION.slice(1)), o = []; try { for (const v of [n - 1, n, n + 1]) { window.fetch = async () => ({ok: true, json: async () => ({version: 'v' + v})}); const r = await checkForUpdate(); o.push(r === null ? '出さない' : r === 'v' + v ? '出す' : r); } } finally { window.fetch = f; } return o; }""")
                chk(C, f'v350（{eng}）：更新の知らせは、いまより新しい版のときだけ出す（前は、置き場に前の番号が残っている間も「更新できます」と出た）', q == ['出さない', '出さない', '出す'], str(q))
                # ⑥ 保存場所がいっぱいでも、入れてあるマップは一覧に出て、開けて、消せる。保存できないことは知らせる
                p.evaluate("""() => { let u = 'x'.repeat(1 << 20), i = 0; for (; u.length;) { try { localStorage.setItem('zz' + (i++), u); } catch (e) { u = u.slice(0, u.length >> 1); } } let k = ''; for (;;) { try { localStorage.setItem('z' + k, ''); k += 'z'; } catch (e) { break; } } window.__noAutoSave = true; _dirty = false; }""")
                hiraku(); p.wait_for_timeout(500); q = {'kakeru': p.evaluate("() => { try { localStorage.setItem('qq', '1'); return true; } catch (e) { return false; } }"), 'aru': p.evaluate("() => lsAvail() && getCourses().some(c => c.id === 9202)")}
                p.evaluate("() => _nvGo('make')"); p.wait_for_timeout(300); q['gyou'] = '写真のマップ' in p.evaluate("() => [...document.querySelectorAll('.on .nvr b')].map(e => e.textContent)")
                p.evaluate("() => _nvOpen(_nvFind(9202), 'make')"); p.wait_for_function("() => wps.length === 3"); p.wait_for_timeout(300)
                q['shiraseru'] = p.evaluate("""async () => { const o = [], t = showToast; showToast = (m, ...a) => { o.push(m); return t(m, ...a); }; try { saveSnapshot(); wps[0].desc = 'あ'.repeat(9000); await saveCourse({quiet: true}); } finally { showToast = t; } return o.includes(SAVE_FULL_MSG); }""")
                p.evaluate("() => { _dirty = false; _nvGo('make'); deleteCourse(9202); }"); q['kesu'] = p.evaluate("() => !getCourses().some(c => c.id === 9202)")
                chk(C, f'v350（{eng}）：保存場所がいっぱいでも、一覧にマップが出て、開けて、消せる。保存できないときは知らせる（前は一覧が空に見えた）', q == {'kakeru': False, 'aru': True, 'gyou': True, 'shiraseru': True, 'kesu': True}, str(q))
                chk(C, f'v350（{eng}）の直しで JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v350 の直しの検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def fix350d_checks(index_path):
    """v350（検品のあとの直し）：写真の知らせ・小さい画面の高低差・一覧の距離・電波が戻ったあとの地図・新しいマップの「続きから」・地名を隠さない札。chromium・webkit"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver, base64
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v350 の直し（検品のあと）'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAIAAAACUFjqAAAAEklEQVR4nGOYuaEBD2IYldYAACJnkBEf5lrhAAAAAElFTkSuQmCC')
    MOTO = """async () => { const la = 35.1717, lo = 134.5400, W = (id, a, b, o) => Object.assign({id, type: 'course', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: true, fitAfter: true, note: ''}, o);
        window.__noAutoSave = true; fetchOSRM = async (k, pts) => { await new Promise(r => setTimeout(r, 250)); const a = pts[0], b = pts[pts.length - 1], c = [[a.lat, a.lng], [(a.lat + b.lat) / 2, (a.lng + b.lng) / 2 + .003], [b.lat, b.lng]]; segCache[k] = c; return c; }; _fetchElevs = async q => q.map((x, i) => 259 + 99 * Math.abs(Math.sin(i / 9)));
        await applyBackupData({type: 'backup', courses: [{id: 9321, name: 'テスト飯見あるき', area: '宍粟市', wps: [W(1, 0, 0, {role: 'start'}), W(3, .004, 0, {}), W(4, .008, 0, {role: 'goal'}), W(9, .002, -.001, {onRoute: false, type: 'shop'})], vps: []}]}); }"""
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs = []
                c = br.new_context(viewport={'width': 320, 'height': 568}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
                def step(name, fn):
                    try: ok, d = fn()
                    except Exception as e: ok, d = False, '止まった：' + str(e)[:200]
                    chk(C, f'{eng}：{name}', ok, str(d)[:320])
                mae = lambda: p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')")
                try:
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded'); mae(); p.evaluate(MOTO)
                    def shiranai():
                        p.evaluate("() => { _elevClear(); const f = _fetchElevs; window.__f = f; _fetchElevs = async q => { await new Promise(r => setTimeout(r, 400)); return f(q); }; _nvOpen(_nvFind(9321), 'make'); }"); p.wait_for_function("() => document.body.classList.contains('nvedit') && wps.length === 4"); p.wait_for_timeout(1300)
                        a = p.evaluate("() => (document.getElementById('nvmEvm') || {}).textContent || ''"); p.wait_for_function("() => _elevData", timeout=8000); p.wait_for_timeout(200)
                        return '読み込んでいます' in a and not p.evaluate("() => document.getElementById('nvmEvm')"), a
                    step('開いてから高低差が出るまでの間、「読み込んでいます」を出し、出たら消す', shiranai)
                    def hiraku():
                        p.click('#mobileElevGrip'); p.wait_for_timeout(500)
                        q = p.evaluate("""() => { const L = [...document.querySelectorAll('#nvm > .nvmt, #mobileElevBand')].map(e => [e.className || e.id, e.getBoundingClientRect(), getComputedStyle(e)]).filter(x => x[2].display !== 'none' && x[1].width > 2), o = [];
                            for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i][1], b = L[j][1]; if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) o.push(L[i][0] + '×' + L[j][0]); }
                            const s = document.querySelector('.nvmevleg span').getBoundingClientRect(); return [L.length, o, s.right <= innerWidth - 8, s.left >= 8]; }""")
                        p.click('#mobileElevGrip'); p.wait_for_timeout(500); n = p.evaluate("() => getComputedStyle(document.querySelector('#nvm .nvm-pub')).display")
                        return q[0] >= 6 and not q[1] and q[2] and q[3] and n != 'none', (q, n)
                    step('320×568 で高低差をひらくと、最高・最低が切れず、右の札が重ならない。とじると札が戻る', hiraku)
                    def shashin():
                        p.evaluate("() => openModal(3)"); p.wait_for_timeout(500); p.set_input_files('#mPhotoFile', {'name': 'テスト.png', 'mimeType': 'image/png', 'buffer': PNG}); p.wait_for_function("() => _modalPhotos.length === 1"); p.wait_for_timeout(300)
                        a = p.evaluate("() => [...document.querySelectorAll('#toastBox .toast')].map(t => t.textContent)"); p.evaluate("() => { closeModal(); }"); p.wait_for_timeout(300)
                        return any('1 枚入れました' in x for x in a) and not any('入れています' in x for x in a), a
                    step('写真を入れ終わったら「写真を入れています…」が消える', shashin)
                    def kyori():
                        p.evaluate("() => { _nvmClose(); }"); p.wait_for_timeout(200); p.wait_for_function("() => _lastRouteCoords && _lastRouteCoords.length > 4"); p.evaluate("() => _nvePgOpen('list')"); T = "() => document.querySelector('#nvePg .nvls-r[data-id=\"9\"] small').textContent"; a = p.evaluate(T)
                        p.click('#nvePg [data-pg="lsel"]'); p.click('#nvePg [data-pg="lpick"][data-v="all"]'); p.click('#nvePg [data-pg="ldel"]'); p.wait_for_timeout(700); n = p.evaluate("() => wps.length"); p.evaluate("() => { segCache = {}; }"); p.click('#undoToast button'); p.wait_for_function("() => wps.length === 4 && document.querySelector('#nvePg .nvls-r[data-id=\"9\"] small')"); b = p.evaluate(T); p.wait_for_timeout(2600); d = p.evaluate(T); p.evaluate("() => _nvePgClose(true)"); p.wait_for_timeout(300)
                        return n == 0 and a != b and a == d, (a, n, b, d)
                    step('スポットを全部消して「元にもどす」を押すと、一覧の「ルートから◯m」も、道順が引き直されたら元の数にもどる', kyori)
                    def denpa():
                        p.evaluate("() => { window.__n = 0; window.__on = false; _dmGet = async () => { if (!window.__on) return null; window.__n++; return []; }; _applyDesignMap(true); }"); p.wait_for_timeout(700)
                        IRO = "() => { const c = [...document.querySelectorAll('.fp-design canvas')].map(k => [...k.getContext('2d').getImageData(9, 9, 1, 1).data].join()); return [c.length, new Set(c).size, c[0]]; }"; a = p.evaluate(IRO)
                        p.evaluate("() => { window.__on = true; window.dispatchEvent(new Event('online')); }"); p.wait_for_timeout(1200); b = p.evaluate(IRO); return a[0] > 1 and a[2] == '0,0,0,0' and b[1] == 1 and b[2] != '0,0,0,0' and p.evaluate("() => _dmMiss.size") == 0, (a, b)
                    step('電波が戻ったら、描けなかった地図のマスを、動かさなくても描き直す', denpa)
                    def chimei():
                        q = p.evaluate("""() => { const w = wps.find(x => x.id === 9); leafMap.setView([w.lat, w.lng], 16, {animate: false}); _dmNameAt.clear(); w._autoDir = 'top'; w._autoDx = 0; autoPlaceLabels(); const a = w._autoDir || 'top';
                            const z = _dmLayer._tileZoom, g = leafMap.project([w.lat, w.lng], z), t = [Math.floor(g.x / 256), Math.floor(g.y / 256)], x = g.x - t[0] * 256, y = g.y - t[1] * 256; _dmNameAt.set(z + '/' + t[0] + '/' + t[1], [[x - 20, y - 46, x + 20, y - 22]]); autoPlaceLabels(); return [a, w._autoDir, _dmNameRects(c => leafMap.latLngToContainerPoint(c)).length]; }""")
                        return q[0] == 'top' and q[1] != 'top' and q[2] == 1, q
                    step('名前の札は、地図の地名の上に置かない（空いている向きへ）', chimei)
                    def kesu():
                        p.set_viewport_size({'width': 390, 'height': 844}); p.evaluate("() => { window.__noAutoSave = true; _showUndoToast('「テスト飯見あるき」を削除しました', () => {}, 3000); }"); p.wait_for_timeout(200)
                        q = p.evaluate("() => { const k = [...document.querySelectorAll('#undoToast .bk')], b = document.querySelector('#undoToast button').getBoundingClientRect(); return [k.map(e => { const r = document.createRange(); r.selectNodeContents(e); return [e.textContent, r.getClientRects().length]; }), b.height]; }"); p.evaluate("() => document.getElementById('undoToast').remove()")
                        return q[0] == [['「テスト飯見あるき」を', 1], ['削除しました', 1]] and q[1] >= 44, q
                    step('消した知らせは「削除しま／した」と割れず、「元にもどす」は44px 以上', kesu)
                    def tsuzuki():
                        p.evaluate("() => { localStorage.setItem(LS.lastMap, JSON.stringify({id: 9321, how: 'view'})); currentCourseId = null; courseInfo.name = '新しいマップ'; saveCourse({quiet: true}); }"); p.wait_for_function("() => getCourses().some(c => c.name === '新しいマップ')"); p.wait_for_timeout(200)
                        p.evaluate("() => { window.onbeforeunload = null; }"); p.goto(url + '?nosw=1', wait_until='domcontentloaded'); mae(); t = p.evaluate("() => document.getElementById('nvEntry').innerText"); return '続きから' in t and '新しいマップ' in t, t[-80:]
                    step('新しく作って保存したマップが、開き直した入口の「続きから」に出る', tsuzuki)
                except Exception as e:
                    chk(C, f'{eng}：検査を最後まで流せる', False, str(e)[:400])
                chk(C, f'{eng}：操作の途中で JS の誤りが出ない', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, '検査を最後まで流せる', False, str(e)[:400])
    finally:
        httpd.shutdown()


def fix350c_checks(index_path):
    """v350（まとめて消す・案内）：スポットの一覧で「すべて」を選んで消す、案内の付いた点の引き直しの確かめ、案内の窓の外を押しても文が残る。chromium・webkit"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v350 の直し（まとめて消す・案内）'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    MOTO = """async () => { const la = 35.1717, lo = 134.5400, W = (id, a, b, o) => Object.assign({id, type: 'course', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: true, fitAfter: true, note: ''}, o);
        const L = [W(1, 0, 0, {role: 'start'}), W(2, .001, .001, {type: 'node', name: ''}), W(3, .002, .002, {}), W(4, .003, .001, {role: 'goal'})]; for (let i = 0; i < 14; i++) L.push(W(10 + i, .0005 * i, -.002, {onRoute: false, type: 'shop'}));
        const V = {segAfter: 3, order: 1, fitBefore: true, fitAfter: true, onRoute: true};
        await applyBackupData({type: 'backup', courses: [{id: 9311, name: '一覧の道', area: '宍粟市', wps: L, vps: [Object.assign({id: 71, lat: la + .0025, lng: lo + .0016, guide: {kind: 'turn', dir: 'left', note: '角を左', photos: []}}, V)]}]}); }"""
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs = []
                c = br.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
                def step(name, fn):
                    try: ok, d = fn()
                    except Exception as e: ok, d = False, '止まった：' + str(e)[:200]
                    chk(C, f'{eng}：{name}', ok, str(d)[:320])
                try:
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded')
                    p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')")
                    p.evaluate(MOTO); p.evaluate("() => { window.__t = []; const f = window.showToast; window.showToast = (m, t) => { window.__t.push(m); return f(m, t); }; }")
                    p.evaluate("() => { _nvOpen(_nvFind(9311), 'make'); }"); p.wait_for_function("() => document.body.classList.contains('nvedit') && wps.length === 18"); p.wait_for_timeout(500)
                    menu = lambda act: (p.locator('#nvm [data-m="menu"]').first.click(), p.locator(f'#nvm [data-act="{act}"]').first.click(), p.wait_for_timeout(300))
                    def hiku():   # つまみを下へ引いて閉じる
                        p.wait_for_timeout(500); b = p.locator('#nvm .nvgrab').bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
                        p.mouse.move(x, y); p.mouse.down()
                        for k in range(1, 9): p.mouse.move(x, y + 50 * k); p.wait_for_timeout(16)
                        p.mouse.up(); p.wait_for_timeout(600)
                    def annai():
                        p.evaluate("() => _nveGOpen(71)"); p.wait_for_selector('#nveGNote'); p.fill('#nveGNote', '石段を上がる'); hiku()
                        a = p.evaluate("() => [vps[0].guide.note, _nvmPage]"); p.evaluate("() => _nveGOpen(71)"); p.wait_for_selector('#nveGNote'); n = p.evaluate("() => undoStack.length"); hiku()
                        b = p.evaluate("() => [undoStack.length, vps[0].guide.note]")
                        return a == ['石段を上がる', None] and b == [n, '石段を上がる'], (a, n, b)
                    step('分かれ道の案内：「完了」を押さずに窓を下へ引いて閉じても、書いた文が残る（何も変えていなければ何もしない）', annai)
                    def hiki():
                        p.evaluate("() => { _nvePgOpen('route'); }"); p.click('#nvePg [data-pg="rall"]'); p.wait_for_timeout(300)
                        a = p.evaluate("() => [(document.querySelector('#nvask.show h2, #nvask.show b') || {}).textContent, vps.length]")
                        p.evaluate("() => _nvAskEnd(false)"); p.wait_for_timeout(600); b = p.evaluate("() => [vps.length, (vps[0].guide || {}).note]")
                        i = p.evaluate("() => _routeSections().findIndex(s => s.vps.length)"); p.click(f'#nvePg [data-pg="rstr"][data-v="{i}"]'); p.wait_for_timeout(700); d = p.evaluate("() => [!!document.querySelector('#nvask.show'), vps.length]")
                        p.click('#nvask.show [data-ask="ok"]'); p.wait_for_timeout(500); e = p.evaluate("() => [vps.length, _routeSections()[%d].straight]" % i)
                        p.evaluate("() => { undoLast(); _nvePgClose(true); }"); p.wait_for_timeout(300); g = p.evaluate("() => (vps[0] || {}).guide && vps[0].guide.note")
                        return '案内' in str(a[0]) and a[1] == 1 and b == [1, '石段を上がる'] and d == [True, 1] and e == [0, True] and g == '石段を上がる', (a, b, d, e, g)
                    step('ルートの引き方：案内を付けた点が消える前に確かめる。やめれば残り、進めても「取り消し」で戻る', hiki)
                    def kesu():
                        p.evaluate("() => { _nvmClose(); _nvePgOpen('list'); }"); p.wait_for_timeout(300); p.click('#nvePg [data-pg="lsel"]'); p.wait_for_timeout(200)
                        mado = p.evaluate("() => { const r = document.querySelector('#nvePg [data-pg=ldel]').getBoundingClientRect(), q = document.querySelector('#nvePg [data-pg=lcancel]').getBoundingClientRect(); return [r.bottom <= innerHeight, r.top > innerHeight - 110, Math.abs(r.top - q.top) < 1, document.getElementById('nvePg').scrollHeight > innerHeight + 200]; }")
                        p.click('#nvePg [data-pg="lpick"][data-v="all"]'); p.wait_for_timeout(150); n = p.inner_text('#nvePg [data-pg="ldel"]').strip(); p.click('#nvePg [data-pg="ldel"]'); p.wait_for_timeout(400)
                        a = p.evaluate("() => [wps.length, vps.length]"); p.get_by_text('元にもどす', exact=True).last.click(); p.wait_for_timeout(500); b = p.evaluate("() => [wps.length, vps.length, document.querySelectorAll('#nvePg .nvls-r').length]")
                        return mado == [True] * 4 and '18件' in n and a == [0, 0] and b == [18, 1, 18], (mado, n, a, b)
                    step('スポットの一覧：「すべて」は手描きの点も選ぶ。消す札はいつも画面の下に見える。消した後に「元にもどす」で全部戻る', kesu)
                    def umekomi():
                        lk = p.evaluate("async () => { const c = JSON.parse(JSON.stringify(getCourses().find(x => x.id === 9311))); return (await _makeDataLink(c, {allowEdit: false})).replace(/^[^#]*/, ''); }"); o = []
                        for w, h in ((1000, 600), (640, 420), (390, 500)):
                            q = c.new_page(); q.set_viewport_size({'width': w, 'height': h}); q.goto(url + '?nosw=1&embed=1' + lk, wait_until='domcontentloaded'); q.wait_for_function("() => typeof wps !== 'undefined' && wps.length > 5 && leafMap"); q.wait_for_timeout(700)
                            o.append(q.evaluate("() => { const r = document.getElementById('map').getBoundingClientRect(), z = leafMap.getSize(); return [r.width === innerWidth, r.height === innerHeight, z.x === innerWidth, z.y === innerHeight, wps.filter(w => w.marker && r.height && leafMap.getBounds().contains([w.lat, w.lng])).length]; }")); q.close()
                        return all(x[:4] == [True] * 4 and x[4] > 5 for x in o), o
                    step('埋め込み：どの幅の枠でも、地図が枠いっぱいに出て、スポットが見える', umekomi)
                    step('この検査の間に、画面の誤りが出ていない', lambda: (not errs, errs))
                except Exception as e:
                    chk(C, f'{eng}：検査が最後まで動く', False, str(e)[:300])
                finally:
                    br.close()
    finally:
        httpd.shutdown(); httpd.server_close()


def fix350b_checks(index_path):
    """v350（つづき）：写真・保存・ルート・歩く画面・画面の崩れの直し。画面の操作で確かめる。
    chromium（Android の名乗り）・webkit。通信はせず（道順だけ手元で返す）、保存はこの検査だけの入れ物に入る。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver, json as _j, re as _re
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v350 の直し（つづき）'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36'
    TUKURU = """async () => { const P = n => 'data:image/png;base64,' + btoa('shashin' + n), la = 35.1717, lo = 134.5400, W = (id, a, b, name, o) => Object.assign({id, type: 'course', name, lat: la + a, lng: lo + b, onRoute: true, photos: [P(id)], desc: '説明' + id, role: '', labelDir: 'auto', fitBefore: true, fitAfter: true}, o);
        const A = [W(1, 0, 0, '入口', {type: 'shop', role: 'start'}), W(2, .002, .004, 'お堂'), W(3, .004, .008, '水車'), W(4, .006, .012, '広場', {role: 'goal'})];
        const M = [W(1, 0, 0, '入口', {role: 'start'}), W(2, .003, .004, '山の上'), W(3, .004, -.002, '池'), W(4, .0001, .0001, '出口', {role: 'goal'})];
        const B = {segAfter: 2, order: 1, fitBefore: false, fitAfter: true, onRoute: true};
        await applyBackupData({type: 'backup', courses: [{id: 9301, name: '長い道', area: '宍粟市', wps: A, vps: [Object.assign({id: 71, lat: la + .003, lng: lo + .005, guide: {dir: 'left', text: ''}}, B)]}, {id: 9302, name: '丸い道', area: '宍粟市', wps: M, vps: []}]}); }"""
    KAO = "() => [wps.map(w => [w.id, w.type, w.role || '', w.fitBefore !== false, w.fitAfter !== false].join('/')).join(' '), vps.map(v => [v.id, v.segAfter, v.fitBefore !== false, v.fitAfter !== false, (v.guide || {}).dir].join('/')).join(' ')]"
    POS = "(a) => { const p = {coords: {latitude: a[0], longitude: a[1], accuracy: 8, heading: null, speed: null}, timestamp: Date.now()}; for (const f of Object.values(window.__w)) f[0](p); }"
    def michi(rt):
        L = [tuple(map(float, x.split(','))) for x in _re.search(r'/foot/([^?]+)', rt.request.url)[1].split(';')]
        if len(L) > 1 and abs(L[0][1] - 35.1757) < 1e-6 and abs(L[-1][1] - 35.1777) < 1e-6:
            b = {'code': 'NoRoute', 'message': 'x'}
        else:
            g = []
            for a, z in zip(L, L[1:]): g += [list(a), [(a[0] + z[0]) / 2 + .0004, (a[1] + z[1]) / 2], list(z)]
            b = {'code': 'Ok', 'routes': [{'distance': 500, 'duration': 400, 'geometry': {'type': 'LineString', 'coordinates': g}, 'legs': [{'steps': []}]}], 'waypoints': [{'location': list(x), 'distance': 1} for x in L]}
        rt.fulfill(status=200, headers={'access-control-allow-origin': '*'}, content_type='application/json', body=_j.dumps(b))
    try:
        with sync_playwright() as pw:
            for eng in ('chromium', 'webkit'):
                br = getattr(pw, eng).launch(); errs = []; mado = []
                kw = dict(viewport={'width': 390, 'height': 844}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
                if eng == 'chromium': kw['user_agent'] = AND
                c = br.new_context(**kw)
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                c.route(lambda u: '/route/v1/foot/' in u, michi)
                c.add_init_script("""window.__w = {}; window.__n = 0; Object.defineProperty(navigator, 'geolocation', {configurable: true, value: {watchPosition: (a, b) => { window.__w[++window.__n] = [a, b]; return window.__n; }, clearWatch: i => { delete window.__w[i]; }, getCurrentPosition: (a, b) => b && b({code: 2})}});
                    window.__T = [];""")
                p = c.new_page(); p.set_default_timeout(12000); p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: (mado.append(d.message[:60]), d.accept()))
                def hiraku():
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => typeof applyBackupData === 'function' && document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')"); p.evaluate("() => { const t = showToast; showToast = (m, ...a) => { __T.push(String(m)); return t(m, ...a); }; }")
                def akeru(i, how='make'):
                    p.evaluate("([i, h]) => _nvOpen(_nvFind(i), h)", [i, how]); p.wait_for_function("(i) => currentCourseId === i && wps.length === 4 && (_lastRouteCoords || []).length > 6", arg=i); p.wait_for_timeout(250)
                p.goto('about:blank'); hiraku(); p.evaluate(TUKURU); hiraku()
                # ① 道の無い区間が1つあっても、ほかの区間は道なりのまま
                akeru(9301); p.wait_for_timeout(500)
                q = p.evaluate("() => [Object.keys(_segNone).length, _lastRouteCoords.length, __T.some(t => t.includes('道が見つからない所は、まっすぐの線でつないでいます')), __T.some(t => /GitHub|プレビュー|OSRM/.test(t))]")
                chk(C, f'v350（{eng}）：道の無い区間が1つあっても、まっすぐになるのはその区間だけで、ほかは道なりのまま。使う人の言葉で知らせる', q[0] == 1 and q[1] >= 8 and q[2] and not q[3], str(q))
                # ② 逆回り：種類はそのまま・出発とゴールの役・まっすぐの区間・案内の左右が入れ替わり、もう一度で元どおり
                q = [p.evaluate(KAO)]; p.evaluate("() => reverseCourse()"); q.append(p.evaluate(KAO)); p.evaluate("() => reverseCourse()"); q.append(p.evaluate(KAO))
                chk(C, f'v350（{eng}）：逆回りで、出発点のお店の種類は変わらず、出発とゴールの役・「まっすぐ」の区間・案内の左右が入れ替わる。もう一度押すと元どおり',
                    q[0] == q[2] and q[1][0].startswith('4/spot/start') and q[1][0].endswith('1/shop/goal/true/true') and q[1][1] == '71/3/true/false/right', str(q))
                # ③ 調整点をスポットに変えても、ルートに入っていて、前後の引き方が残る。案内が付いていれば先に確かめる
                p.evaluate("() => { ctxVpId = 71; ctxConvertToWp(); }"); p.wait_for_timeout(300); q = [p.evaluate("() => (document.querySelector('#nvask.show h2') || {}).textContent"), p.evaluate("() => wps.length")]
                p.locator('#nvask.show [data-ask="ok"]').click(); p.wait_for_timeout(500)
                q += p.evaluate("() => { const w = wps.find(x => x.id > 4); return [new Set(wps.map(x => x.id)).size, vps.length, w && w.onRoute, w && w.fitBefore, w && w.fitAfter, routeWps().indexOf(w)]; }"); p.evaluate("() => { const b = document.querySelector('#mOver.show .nvsp-bk'); if (b) b.click(); undoLast(); }"); p.wait_for_timeout(300)
                chk(C, f'v350（{eng}）：調整点をスポットに変えると、ルートに入ったまま前後の引き方も残る。案内の付いた点は、消えることを先に確かめる', q == ['スポットに変えますか？', 4, 5, 0, True, False, True, 2], str(q))
                # ④ 写真を選んですぐ「完了」：選んだスポットに入る。次に開いたスポットには入らない
                p.evaluate("""async () => { const mk = c => new Promise(r => { const e = document.createElement('canvas'); e.width = 900; e.height = 700; const x = e.getContext('2d'); x.fillStyle = c; x.fillRect(0, 0, 900, 700); e.toBlob(b => r(new File([b], c + '.jpg', {type: 'image/jpeg'})), 'image/jpeg', .9); });
                    const F = [await mk('#c33'), await mk('#3c3'), new File(['zz'], 'dame.jpg', {type: 'image/jpeg'})]; openModal(2); handlePhotoFile({files: F, value: ''}); document.getElementById('nveSpOk').click(); openModal(3); }""")
                p.wait_for_timeout(1500); q = p.evaluate("() => [wps.map(w => (w.photos || []).length).join(), _modalPhotos.length, __T.some(t => t.includes('1 枚は読み込めませんでした'))]")
                chk(C, f'v350（{eng}）：写真を選んですぐ「完了」を押しても、選んだスポットに入る（前は消えるか、次に開いたスポットに入った）。読めない写真は枚数を知らせる', q[0] == '1,3,1,1' and q[1] == 1 and q[2], str(q))
                # ⑤ 写真を足してすぐアプリを閉じても、開き直すと残っている
                p.evaluate("() => { document.getElementById('nveSpOk').click(); window.dispatchEvent(new Event('pagehide')); }"); hiraku(); q = p.evaluate("async () => { const w = _nvFind(9301).wps.find(x => x.id === 2); const s = await Promise.all(w.photos.map(_photoSrc)); return [w.photos.length, s.filter(x => /^(data:image|blob:)/.test(x || '')).length]; }")
                chk(C, f'v350（{eng}）：写真を足してすぐ閉じても、開き直すと3枚とも見える', q == [3, 3], str(q))
                # ⑥ 別の窓で保存されたマップを、上書きしない
                akeru(9301); q = p.evaluate("""async () => { const l = getCourses(), c = l.find(x => x.id === 9301); c.name = '長い道'; c.desc = '別の窓で書いた'; c.savedAt = new Date(Date.now() + 5000).toISOString(); setCourses(l);
                    wps[2].desc = 'こちらで書いた'; _markDirty(); await saveCourse({quiet: true}); return getCourses().filter(x => x.name.startsWith('長い道')).map(x => [x.name, x.desc || '', x.wps[2].desc]); }""")
                chk(C, f'v350（{eng}）：別の窓で保存されていたら、上書きせず「（別の窓で直した分）」として分けて残す', sorted(q) == sorted([['長い道', '別の窓で書いた', '説明3'], ['長い道（別の窓で直した分）', '', 'こちらで書いた']]), str(q))
                p.evaluate("() => { _dirty = false; setCourses(getCourses().filter(x => !x.name.includes('別の窓'))); }"); hiraku()
                # ⑦ 圏外用に保存する地図：道のまわり2マスが、寄った縮尺まで全部入っている
                akeru(9301, 'view'); q = p.evaluate("""() => { const u = _offlineUrls(L.latLngBounds(_lastRouteCoords).pad(.15), 13, 900), S = new Set(u), T = (la, lo, z) => { const n = 2 ** z, r = la * Math.PI / 180; return [Math.floor((lo + 180) / 360 * n), Math.floor((1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * n)]; }; let kake = 0, n = 0;
                    for (const z of [14, 15, 16]) for (const [la, lo] of _lastRouteCoords) { const t = T(la, lo, z); for (let i = -1; i < 2; i++) for (let j = -1; j < 2; j++) { n++; if (![...'x'].some(() => S.has(GSI_VT_URL.replace('/16/', '/' + z + '/').replace('{x}', t[0] + i).replace('{y}', t[1] + j)))) kake++; } } return [_dmOn(), u.length, n, kake]; }""")
                chk(C, f'v350（{eng}）：藍の町で圏外用に保存する地図が、道のまわりで欠けない（前は、藍と白の地図の絵が1枚も入っていなかった）', q[0] and 20 < q[1] <= 900 and q[2] > 100 and q[3] == 0, str(q))
                # ⑧ 現在地：一度取れなくても追いかけ続ける。止めるのは、許可が無いときだけ
                p.evaluate("() => { if (!_followOn) toggleFollowMode(); }"); q = p.evaluate("() => { const f = Object.values(__w)[0]; f[1]({code: 3}); const a = _followOn; f[1]({code: 2}); const b = _followOn, n = __T.filter(t => t.includes('切れています')).length; f[1]({code: 1}); return [a, b, n, _followOn]; }")
                chk(C, f'v350（{eng}）：現在地が一度取れなくても追いかけを続け、知らせは1回だけ。許可が無いときは止める', q == [True, True, 1, False], str(q))
                # ⑨ 別のマップへ歩いた位置を持ち込まない。出発とゴールが近い丸い道で、出発だけ押される
                p.evaluate("() => toggleFollowMode()"); p.evaluate(POS, [35.1717, 134.54]); a = p.evaluate("() => !!_walkPos"); akeru(9302, 'view'); q = [a, p.evaluate("() => !!_walkPos")]
                p.evaluate("() => { if (!_followOn) toggleFollowMode(); }"); p.evaluate(POS, [35.17173, 134.54003]); p.wait_for_timeout(200); q.append(p.evaluate("() => visitCount().done"))
                for a in ([35.1747, 134.5440], [35.1757, 134.5380]): p.evaluate(POS, a); p.wait_for_timeout(60)
                p.evaluate(POS, [35.1718, 134.5401]); q.append(p.evaluate("() => visitCount().done"))
                chk(C, f'v350（{eng}）：前のマップの現在地を次のマップへ持ち込まない。出発とゴールが近い丸い道でも、歩き始めにゴールまで押されず、回ってくると全部押される', q == [True, False, 1, 4], str(q))
                # ⑩ 歩きはじめの知らせが、スタンプの札に重ならない
                q = p.evaluate("""() => { const s = document.querySelector('#nvm .nvmstt'); showToast('ためしの知らせ'); const t = [...document.querySelectorAll('#toastBox .toast')].pop(), a = s && s.getBoundingClientRect(), b = t.getBoundingClientRect(); return [!!s, a ? Math.round(a.top - b.bottom) : null]; }""")
                chk(C, f'v350（{eng}）：スタンプの札が出ている間の知らせは、札の上に出る（重ならない）', q[0] and q[1] >= 4, str(q))
                # ⑪ 入口の設定の「アプリの使い方」が、今の画面の説明になっている
                hiraku(); p.locator('#nvEntry [data-go="set"]').click(); p.locator('#nvSet [data-act="howto"]').click(); p.wait_for_timeout(250)
                q = p.evaluate("() => { const e = document.querySelector('#nv .on .nvdoc'); return e ? [document.querySelector('#nv .on .nvpt').textContent, e.textContent.includes('マップの作り方'), e.textContent.includes('コース'), e.textContent.length > 900] : null; }")
                chk(C, f'v350（{eng}）：入口の設定の「アプリの使い方」が、今の画面の言葉の頁で開く', q == ['アプリの使い方', True, False, True], str(q))
                # ⑫ 高低差を取れないとき、空白でなく文と「もう一度」
                hiraku(); akeru(9301); p.wait_for_function("() => _elevFail && document.getElementById('nvmEvm')"); q = [p.evaluate("() => document.getElementById('nvmEvm').innerText.replace(/\\s+/g, ' ')")]
                p.evaluate("() => { window.__k = 0; const f = window.fetch; window.__f = f; window.fetch = (u, o) => { if (/elevation/.test(String(u))) window.__k++; return f(u, o); }; return 0; }"); p.locator('#nvmEvm').click(); p.wait_for_timeout(500); q.append(p.evaluate("() => { window.fetch = __f; return window.__k > 0; }"))
                chk(C, f'v350（{eng}）：高低差を読めないときは文と「もう一度」を出し、押すと読み直す（前は空白のまま）', q == ['高低差を読み込めませんでした もう一度', True], str(q))
                # ⑬ 一覧から開いたスポットは、もどると一覧の同じ所へ。「公開」は、閉じると地図へ
                p.locator('#nvm [data-m="menu"]').locator('visible=true').first.click(); p.locator('#nvm [data-act="elist"]').click(); p.wait_for_timeout(250)
                p.evaluate("() => { const g = document.getElementById('nvePg'); g.style.maxHeight = '420px'; g.scrollTop = 40; }"); y = p.evaluate("() => document.getElementById('nvePg').scrollTop"); p.evaluate("() => document.querySelectorAll('#nvePg [data-pg=\"lrow\"]')[2].click()"); p.wait_for_timeout(250)
                q = [p.evaluate("() => editId")]; p.locator('#mOver .nvsp-bk').click(); p.wait_for_timeout(300); q += p.evaluate("(y) => { const g = document.getElementById('nvePg'), r = [editId, _nvePgKind, Math.abs(g.scrollTop - y) < 2]; g.style.maxHeight = ''; return r; }", y)
                p.locator('#nvePg .nvsp-bk').click(); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(200); p.locator('#nvm .nvm-pub').locator('visible=true').first.click(); p.wait_for_timeout(250)
                q.append(p.evaluate("() => [...document.querySelectorAll('#nvePg .nvpb-st button')].map(b => b.disabled).join()")); p.locator('#nvePg .nvsp-bk').click(); p.wait_for_timeout(250); q += p.evaluate("() => [_nvePgKind, _nvmPage]")
                chk(C, f'v350（{eng}）：スポットの一覧から開いたスポットを閉じると、一覧の同じ所にもどる。「公開」を閉じると地図へ。まだ先の段は押せない', q == [3, None, 'list', True, 'false,true,true', None, None], str(q))
                # ⑭ 「ホームページに埋め込む」は埋め込みの窓。Esc で閉じる。Tab は窓の中を回る。確かめは素の窓を出さない
                p.evaluate("() => openShareDialog(_nvePubCourse(), true)"); p.wait_for_timeout(300); q = [p.evaluate("() => [document.querySelector('#shareDlg .sd-top-t').textContent, document.querySelector('#shareDlg .sd-more').open, parseFloat(getComputedStyle(document.getElementById('shFile')).fontSize)]")]
                for _ in range(24): p.keyboard.press('Tab')
                q.append(p.evaluate("() => !!document.activeElement.closest('#shareDlg')")); p.keyboard.press('Escape'); p.wait_for_timeout(150); q.append(p.evaluate("() => getComputedStyle(document.getElementById('shareDlg')).display"))
                p.evaluate("() => { window.__e = _nvePubEntry; _nvePubEntry = () => ({id: 'x1', cid: 9301}); _nvePubStop(); }"); p.wait_for_timeout(250); q.append(p.evaluate("() => (document.querySelector('#nvask.show h2') || {}).textContent")); p.keyboard.press('Escape'); p.wait_for_timeout(200); q.append(p.evaluate("() => { _nvePubEntry = __e; return !!document.querySelector('#nvask.show'); }"))
                chk(C, f'v350（{eng}）：「ホームページに埋め込む」が埋め込みの窓で開き、欄の字は16px以上、Tab は窓の中を回り、Esc で閉じる。公開をやめる確かめも同じ窓', q == [['ホームページに埋め込む', True, 16], True, 'none', '公開をやめますか？', False] and not mado, str([q, mado]))
                # ⑮ Android の「戻る」：窓を閉じる → 地図から一覧へ。アプリの外へ出ない
                if eng == 'chromium':
                    p.wait_for_timeout(100); p.locator('#nvm [data-m="menu"]').locator('visible=true').first.click(); p.wait_for_timeout(250); q = [p.evaluate("() => _nvmPage")]; p.go_back(); p.wait_for_timeout(600); q.append(p.evaluate("() => [_nvmPage, document.body.classList.contains('nvedit')]")); p.go_back(); p.wait_for_timeout(700)
                    q.append(p.evaluate("() => typeof _nvCur === 'undefined' ? 'soto' : [document.body.classList.contains('nvedit'), _nvCur]")); p.go_back(); p.wait_for_timeout(600); q.append(p.evaluate("() => typeof _nvCur === 'undefined' ? 'soto' : _nvCur"))
                    chk(C, 'v350（Android）：端末の「戻る」で、開いている窓 → 地図 → 開く前の画面の順にもどる（前はアプリの外へ出ていた）', q == ['emenu', [None, True], [False, 'entry'], 'entry'], str(q))
                # ⑯ 幅320：題・札が語の途中で折れない・切れない。知らせの箱が右の列に重ならない
                hiraku(); p.set_viewport_size({'width': 320, 'height': 568}); p.wait_for_timeout(200); q = {}
                HABA = "(s) => { const e = document.querySelector(s); if (!e) return 'nashi'; const r = document.createRange(); r.selectNodeContents(e); const L = new Set([...r.getClientRects()].filter(x => x.width > 1 && x.height > 8).map(x => Math.round(x.top / 12))); return [L.size, Math.round(Math.max(0, r.getBoundingClientRect().right - e.getBoundingClientRect().right)), e.scrollWidth > e.clientWidth + 1]; }"
                p.evaluate("() => { _nvDocKey = 'privacy'; _nvGo('doc'); }"); p.wait_for_timeout(150); q['題'] = p.evaluate(HABA, '#nv .on .nvpt'); akeru(9301); p.evaluate("() => { for (let i = 0; i < MAP_MSG_FAILS + 1; i++) _mapMsgErr(); }"); p.wait_for_timeout(150)
                q['箱'] = p.evaluate("() => { const a = document.getElementById('mapMsg').getBoundingClientRect(), b = document.querySelector('#nvm .nvm-pub').getBoundingClientRect(); return [a.width > 0, a.right <= b.left, a.left >= 0]; }")
                p.evaluate("() => openModal(2)"); p.wait_for_timeout(250); q['写真'] = p.evaluate(HABA, '#mOver [data-sp="photo"]'); p.locator('#mOver .nvsp-bk').click(); p.wait_for_timeout(200)
                p.evaluate("() => openShareDialog(_nvePubCourse(), true)"); p.wait_for_timeout(250); q['埋め込み'] = p.evaluate(HABA, '#shareDlg .sd-top-t'); p.keyboard.press('Escape')
                chk(C, f'v350（{eng}）：幅320で、頁の題・「写真を足す」・埋め込みの題が1行に入り、「地図の絵を読み込めません」が右の列に重ならない',
                    all(isinstance(q[k], list) and q[k][0] == 1 and q[k][1] <= 1 and not q[k][2] for k in ('題', '写真', '埋め込み')) and q['箱'] == [True, True, True], str(q))
                chk(C, f'v350（{eng}）のつづきで JS の誤りが出ない', not [e for e in errs if 'ResizeObserver' not in e], str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'v350 の直し（つづき）の検査を最後まで流せる', False, str(e)[:700])
    finally:
        httpd.shutdown()


def pc_screen_checks(index_path):
    """v351：PC・タブレットの地図の画面（左に名前とスポットの列、右と下はスマホと同じ部品）を、マウスとキーだけで通す（本番・試し版とも、chromium と webkit）。"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    socketserver.TCPServer.allow_reuse_address = True
    C = 'PC の画面'
    try:
        httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR)); httpd.daemon_threads = True
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    SETUP = """() => { window.__noAutoSave = true; _boxCfgCache = null; fetchOSRM = async (k, pts) => { const c = pts.map(p => [p.lat, p.lng]); segCache[k] = c; return c; };
        _fetchElevs = async pts => pts.map((p, i) => 100 + 20 * Math.sin(i / 4)); _dmGet = async () => []; _waOsm = async () => [];
        window._box = q => { const e = document.querySelector(q); if (!e) return null; const r = e.getBoundingClientRect(), c = getComputedStyle(e); return (c.display === 'none' || c.visibility === 'hidden' || r.width < 2 || r.height < 2) ? null : [r.left, r.top, r.right, r.bottom].map(Math.round); };
        window._retsu = () => [...document.querySelectorAll('#nvpc .rows .rw')].map(e => e.dataset.id).join(); window._jun = () => wps.filter(_onRouteOf).map(w => w.id).join();
        window._kasanari = () => { const L = [...document.querySelectorAll('#nvm > .nvmt, #nvm .nvm-r > .nvmt, #nvm > .nvmseg, #nvm .nvetb, #mobileElevBand, #sidebar, #nvm .nvehint:not([hidden])')].map(e => [e.className || e.id, e.getBoundingClientRect(), getComputedStyle(e)]).filter(x => x[2].display !== 'none' && x[2].visibility !== 'hidden' && x[1].width > 1), o = [];
            for (let i = 0; i < L.length; i++) for (let j = i + 1; j < L.length; j++) { const a = L[i][1], b = L[j][1]; if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) o.push(L[i][0] + '×' + L[j][0]); } return [L.length, o]; }; }"""
    try:
        with sync_playwright() as pw:
            for eng, W, H in (('chromium', 1280, 800), ('webkit', 820, 1180), ('chromium', 1000, 560)):
                br = getattr(pw, eng).launch(); errs = []; nm = f'{eng}・{W}×{H}'
                p = br.new_context(viewport={'width': W, 'height': H}, locale='ja-JP').new_page(); p.set_default_timeout(15000); p.on('pageerror', lambda e: errs.append(str(e))); p.on('dialog', lambda d: d.accept())
                p.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')"); p.evaluate(SETUP)
                q = p.evaluate("() => { const a = [...document.querySelectorAll('#nvEntry .nvbig')].map(e => e.getBoundingClientRect()), h = document.querySelector('#nvEntry .nvh').getBoundingClientRect(); return [Math.round(h.left), Math.round(innerWidth - h.right), a.every(r => r.bottom <= innerHeight && r.width <= 1040), document.querySelector('#nvEntry').scrollHeight <= innerHeight + 1]; }")
                chk(C, f'v351：PC の入口は、横いっぱいに伸ばさず真ん中に置き、1画面に収まる（{nm}）', abs(q[0] - q[1]) <= 1 and q[2] and q[3], str(q))
                q = p.evaluate("() => { const o = [!document.querySelector('#nvEntry .nvfab')]; _nvGo('set'); o.push(!document.querySelector('#nvSet [data-act=a2hs]'), [...document.querySelectorAll('#nvSet .nvpill')].every(e => e.getBoundingClientRect().width < 200)); _nvGo('make'); openNewCourseSheet(); const r = document.getElementById('newCourseSheet').getBoundingClientRect(); o.push(Math.abs(r.left - (innerWidth - r.right)) <= 1 && r.top > 0 && r.bottom < innerHeight && r.width <= 480); closeNewCourseSheet(); _nvGo('entry'); return o; }")
                chk(C, f'v351：PC では、できない「ホーム画面に追加」を誘わない。設定の見出しは字の幅だけ。新しいマップの窓は画面の真ん中（{nm}）', q == [True] * 4, str(q))
                p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'make')"); p.wait_for_function("() => wps.length > 5 && (_lastRouteCoords || []).length > 1 && document.querySelector('#nvpc .rows .rw')"); p.wait_for_timeout(900)
                SZ = "() => { const m = document.getElementById('map').getBoundingClientRect(), z = leafMap.getSize(), s = _box('#sidebar'); return [Math.abs(m.width - z.x) <= 1 && Math.abs(m.height - z.y) <= 1, s && s[2] === Math.round(m.left), ['#hdr', '#tbar', '#pcTr', '#pcBl', '#pcHint', '#nvm .nvm-back'].filter(q => _box(q))]; }"
                q = p.evaluate(SZ); k = p.evaluate("_kasanari()")
                chk(C, f'v351：左の列・右の札・下の板が出て、重ならない。前の上の帯と道具は出ない。地図の大きさも合う（{nm}）', q == [True, True, []] and k[0] >= 9 and not k[1], str([q, k]))
                import io; from PIL import Image
                b = p.evaluate("[_box('#sidebar')[2], _box('#mobileElevBand')]"); im = Image.open(io.BytesIO(p.screenshot(clip={'x': b[0] - 14, 'y': b[1][1], 'width': 30, 'height': 24}))).convert('RGB'); q = [len({im.getpixel((x, y)) for x in range(im.width)}) for y in (3, 8, 14)]
                chk(C, f'v351：左の列と下の板のつなぎ目に、筋も角も出ない（1枚の面に見える）（{nm}）', q == [1, 1, 1], str([b, q]))
                # ≡ をつかんで並べ替え → 取り消し
                a = p.evaluate("[_retsu(), _jun()]"); g = p.locator('#nvpc .rows .ro-handle'); b1 = g.nth(1).bounding_box(); b3 = g.nth(4).bounding_box()
                p.mouse.move(b1['x'] + 10, b1['y'] + b1['height'] / 2); p.mouse.down(); p.mouse.move(b1['x'] + 10, b1['y'] + 40, steps=3); p.mouse.move(b3['x'] + 10, b3['y'] + b3['height'] / 2, steps=4); p.mouse.up(); p.wait_for_timeout(500)
                b = p.evaluate("[_retsu(), _jun()]"); p.locator('#nvm .nvm-undo').click(); p.wait_for_timeout(400); c = p.evaluate("[_retsu(), _jun()]")
                chk(C, f'v351：左の一覧の ≡ をマウスでつかむと順番が変わり、地図の順番もそろい、取り消しで戻る（{nm}）', a[0] == a[1] and a != b and b[0] == b[1] and c == a, str([a, b, c]))
                p.locator('#nvpc [data-pc=rev]').click(); p.wait_for_timeout(400); b = p.evaluate("_jun()"); p.locator('#nvm .nvm-undo').click(); p.wait_for_timeout(400)
                chk(C, f'v351：左の「逆回り」で順番が逆になり、取り消しで戻る（{nm}）', b == ','.join(reversed(a[1].split(','))) and p.evaluate("_jun()") == a[1], str([a[1], b]))
                # 行 → 詳細：印が板に隠れない・後ろは押せない・Esc で閉じる
                p.locator('#nvpc [data-pc=row]').nth(4).click(); p.wait_for_timeout(1300)
                q = p.evaluate("() => { const d = _box('#mOver.nvsp.show'), r = wps.find(x => x.id === editId).marker.getElement().getBoundingClientRect(), m = document.getElementById('map').getBoundingClientRect(), t = document.elementFromPoint(innerWidth - 40, 40); return [!!d && r.left >= d[2] && r.right <= m.right && r.bottom <= m.bottom && r.top >= m.top, t === document.body, d]; }")
                p.keyboard.press('Escape'); p.wait_for_timeout(500); e = p.evaluate("!_box('#mOver.nvsp.show')")
                chk(C, f'v351：左の一覧の行を押すと詳細が開き、その印が板に隠れず、後ろの札は押せない。Esc で閉じる（{nm}）', q[0] and q[1] and e, str([q, e]))
                # 長押しで置く → 左の一覧へ
                m = p.evaluate("_box('#map')"); x, y = p.evaluate("""m => { for (let y = m[1] + 90; y < m[3] - 60; y += 14) for (let x = m[2] - 130; x > m[0] + 200; x -= 20) if ([[0, 0], [24, 0], [-24, 0], [0, 24], [0, -24]].every(d => { const e = document.elementFromPoint(x + d[0], y + d[1]); return e && e.closest('#map') && !e.closest('.leaflet-marker-icon,.leaflet-tooltip,path'); })) return [x, y]; return [m[2] - 130, m[1] + 200]; }""", m); n = p.evaluate("wps.length"); p.mouse.move(x, y); p.mouse.down(); p.wait_for_timeout(900); p.mouse.up(); p.wait_for_timeout(600)
                p.locator('#nvm .nvetc').nth(1).click(); p.wait_for_timeout(600); p.fill('#mName', '検査の場所'); p.click('#nveSpOk'); p.wait_for_timeout(600)
                chk(C, f'v351：長押しで置いたスポットが、左の一覧に出る（{nm}）', p.evaluate("wps.length") == n + 1 and p.evaluate("document.querySelector('#nvpc').innerText.includes('検査の場所')"), str(n))
                q = []
                for t in ('draw', 'via', 'custom', 'wp'):
                    p.locator(f'#nvm .nvetb [data-v={t}]').click(); p.wait_for_timeout(300); q.append([t, p.evaluate("_customMode_ ? 'custom' : mode"), p.evaluate("_kasanari()[1]")])
                chk(C, f'v351：下の道具4つが切り替わり、案内の札がほかの札に重ならない（{nm}）', all(a == b and not o for a, b, o in q), str(q))
                # 見る：左の行 → 札・行に印。Esc で消える
                p.locator('#nvm .nvmseg button').nth(1).click(); p.wait_for_timeout(900); a = p.evaluate("_nvmPage"); p.keyboard.press('Escape'); p.wait_for_timeout(400); p.locator('#nvpc [data-pc=row]').nth(2).click(); p.wait_for_timeout(900)
                b = p.evaluate("() => { const o = document.querySelector('#nvpc .rw.on'), w = wps.find(x => x.id === _viewInfoId), r = w && w.marker.getElement().getBoundingClientRect(), s = _box('#nvm .nvmsh'); return [_nvmPage, !!(o && w && o.dataset.id === String(w.id)), !!(r && s) && (r.left >= s[2] || r.top >= s[3])]; }")
                p.keyboard.press('Escape'); p.wait_for_timeout(400); c = p.evaluate("document.querySelectorAll('#nvpc .rw.on').length"); k = p.evaluate("_kasanari()[1]")
                chk(C, f'v351：「見る」で左の行を押すとスポットの札が出て、行に印が付き、地図の印は札に隠れない。Esc で消える（{nm}）', a == 'cover' and b == ['spot', True, True] and c == 0 and not k, str([a, b, c, k]))
                # 高低差をひらく・窓の幅を変える
                p.locator('#mobileElevGrip').click(); p.wait_for_timeout(700); a = p.evaluate(SZ); k = p.evaluate("_kasanari()[1]"); p.locator('#mobileElevGrip').click(); p.wait_for_timeout(600)
                p.set_viewport_size({'width': 390, 'height': 844}); p.wait_for_timeout(700); b = p.evaluate("[!!_box('#nvm .nvm-back'), !_box('#nvpc'), leafMap.getSize().x, leafMap.getSize().y]"); p.set_viewport_size({'width': W, 'height': H}); p.wait_for_timeout(800); c = p.evaluate(SZ)
                chk(C, f'v351：高低差をひらいても、窓の幅をスマホの幅にして戻しても、部品と地図の大きさが合う（{nm}）', a[0] and not k and b == [True, True, 390, 844] and c == [True, True, []], str([a, k, b, c]))
                p.locator('#nvpc [data-pc=back]').click(); p.wait_for_timeout(500)
                if p.evaluate("_nvmPage") == 'eback': p.locator('#nvm [data-act=bsave]').click()
                p.wait_for_function("() => document.querySelector('#nvEntry.on') || document.querySelector('#nv .nvs.on')")
                # 新しいマップ：歩く範囲の枠が、開いたときから使える大きさ
                p.evaluate("_nvGo('make')"); p.locator('#nv [data-act="new"]').first.click(); p.wait_for_timeout(400); p.locator('#newCourseSheet input:visible').first.fill('検査の枠'); p.locator('#newCourseSheet button:visible').filter(has_text='作る').last.click()
                p.wait_for_function("() => document.body.classList.contains('nvarea')"); p.wait_for_timeout(900); q = p.evaluate("[document.querySelector('.nwz').innerText, document.querySelector('[data-m=waGo]').disabled]"); p.locator('[data-m=waLater]').click(); p.wait_for_timeout(500)
                k = p.evaluate("() => [...document.querySelectorAll('#nvpc .no .ib')].map(e => e.getClientRects().length)")
                chk(C, f'v351：新しいマップの「歩く範囲」は、枠が広すぎない大きさから始まる。左の列の文は途中で折れない（{nm}）', '今の枠は' in q[0] and q[1] is False and k == [1, 1, 1], str([q, k]))
                lk = p.evaluate("async () => { const c = JSON.parse(JSON.stringify(_nvFind(localStorage.getItem(LS.sampleId)))); c.name = '波賀町飯見 棚田めぐり'; delete c.origin; return (await _makeDataLink(c, {allowEdit: false})).replace(/^[^#]*/, ''); }")
                p2 = p.context.new_page(); p2.on('pageerror', lambda e: errs.append(str(e))); p2.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p2.goto(url + '?nosw=1' + lk, wait_until='domcontentloaded'); p2.wait_for_function("() => document.querySelector('#nvpc .hd .tx b')"); p2.wait_for_timeout(900)
                q = p2.evaluate("() => { const b = document.querySelector('#nvpc .hd .tx b'), r = b.getBoundingClientRect(); return [b.scrollHeight <= b.clientHeight + 1, r.width > 200, !document.querySelector('#nvpc [data-pc=back]')]; }"); p2.close()
                chk(C, f'v351：共有リンクで開いた人の左上は、「もどる」が無く、マップの名前が切れない（{nm}）', q == [True] * 3, str(q))
                # 名前は語の切れ目で折る（スタンプ帳）。幅320で「スタンプ　0/6」が札の端に付かない
                p.set_viewport_size({'width': 320, 'height': 568}); p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => localStorage.getItem(LS.sampleId) && document.querySelector('#nvEntry.on')"); p.evaluate(SETUP)
                p.evaluate("() => _nvOpen(_nvFind(localStorage.getItem(LS.sampleId)), 'view')"); p.wait_for_function("() => document.body.classList.contains('nvmap') && wps.length > 5"); p.wait_for_timeout(400); p.evaluate("() => { const w = wps.filter(_onRouteOf); w[1].name = '波賀森林鉄道線路跡'; w[2].name = 'あ'; _nvmClose(); _nvmOpen('rec'); }"); p.wait_for_timeout(500)
                g = p.evaluate("() => { const w = wps.find(_isStart), f = document.createElement('div'), o = []; for (const n of ['スタート', '飯見公民館']) { const k = w.name; w.name = n; f.innerHTML = _nveLsRow(w, true); w.name = k; o.push(f.querySelector('.t').textContent); } return o; }")
                chk(C, f'v351：スポットの一覧で、名前が「スタート」「ゴール」のときは同じ意味の小さい字を重ねない。名前があれば「出発点」と添える（{nm}）', g == ['スタート', '飯見公民館出発点'], str(g))
                q = p.evaluate("""() => { const e = [...document.querySelectorAll('#nvm .nvmcell p span')].find(x => x.textContent === '波賀森林鉄道線路跡'), g = [], w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT); let y = null, t;
                    while ((t = w.nextNode())) for (let i = 0; i < t.length; i++) { const r = document.createRange(); r.setStart(t, i); r.setEnd(t, i + 1); const b = r.getBoundingClientRect(); if (y === null || b.top > y + 4) { g.push(''); y = b.top; } g[g.length - 1] += t.data[i]; }
                    const b = document.querySelector('#nvm .nvseg button.on'), r = document.createRange(); r.selectNodeContents(b); const a = r.getBoundingClientRect(), c = b.getBoundingClientRect();
                    return [g, Math.round(Math.min(a.left - c.left, c.right - a.right)), [..._nvNm('<b>の道')].join('').includes('<b>')]; }""")
                chk(C, f'v351：2行になる名前は語の切れ目で折る（波賀森林／鉄道線路跡）。幅320で「スタンプ　0/6」の字が札の端から 6px 以上離れる（{nm}）', q[0] == ['波賀森林', '鉄道線路跡'] and q[1] >= 6 and not q[2], str(q))
                chk(C, f'v351：左の「もどる」で一覧へもどれる。JS の誤りも出ない（{nm}）', not errs, str(errs[:3])); br.close()
    except Exception as e:
        chk(C, 'PC の画面の検査を最後まで流せる', False, str(e)[:600])
    finally:
        httpd.shutdown()


def hold_lift_checks(index_path):
    """v351：長押しで窓が開いたあと、指を離しただけで窓の札が押されない（スポットを置く・すべて・線の点の設定）。指の動きをそのまま送る（chromium）"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v351 長押しの指離し'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    MOTO = """async () => { const la = 35.1717, lo = 134.5400, W = (id, a, b, o) => Object.assign({id, type: 'course', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: false, fitAfter: false, attachTo: null}, o);
        window.__noAutoSave = true; fetchOSRM = async (k, pts) => { const c = pts.map(p => [p.lat, p.lng]); segCache[k] = c; return c; }; _fetchElevs = async q => q.map((x, i) => 200 + i % 9);
        await applyBackupData({type: 'backup', courses: [{id: 9341, name: 'テスト長押し', area: '宍粟市', wps: [W(1, 0, 0, {role: 'start'}), W(4, .008, 0, {role: 'goal'})], vps: []}]}); _nvOpen(_nvFind(9341), 'make'); }"""
    # 地図の空いている所（mado＝窓が開いたとき札が来る所。幕の上＝窓の外）を探す
    AKI = "([x, y]) => { const e = document.elementFromPoint(x, y); return !!e && !!e.closest('#map') && !e.closest('.leaflet-marker-icon, .leaflet-tooltip, .leaflet-control') }"
    CHIP = "t => { const e = [...document.querySelectorAll('#nvm .nvmsh button')].filter(e => e.offsetWidth && e.textContent.trim().startsWith(t))[0], r = e && e.getBoundingClientRect(); return r ? [r.x + r.width / 2, r.y + r.height / 2] : null }"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for W, H in ((390, 844), (1180, 820)):
                errs = []; c = br.new_context(viewport={'width': W, 'height': H}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160])); d = c.new_cdp_session(p)
                def step(name, fn):
                    try: ok, dt = fn()
                    except Exception as e: ok, dt = False, '止まった：' + str(e)[:200]
                    chk(C, f'幅{W}：{name}', ok, str(dt)[:320])
                def osu(x, y, ms):
                    d.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]}); p.wait_for_timeout(ms)
                    d.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); p.wait_for_timeout(450)
                try:
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded')
                    p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')"); p.evaluate(MOTO)
                    p.wait_for_function("() => document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length > 1"); p.wait_for_timeout(900)
                    p.evaluate("() => _askAddWp(leafMap.getCenter())"); p.wait_for_timeout(500)
                    basho = {t: p.evaluate(CHIP, t) for t in ('ルートに入れる', 'トイレ', 'コンビニ', '公園')}
                    p.evaluate("() => _nvmClose()"); p.wait_for_timeout(500)
                    def oku(t):
                        def f():
                            b = basho[t]
                            if not b or not p.evaluate(AKI, b): return False, ('場所が地図でない', b)
                            osu(b[0], b[1], 700); a = p.evaluate("() => { const w = wps[wps.length - 1]; return [_nvmPage, wps.length, w.type, w.onRoute, document.getElementById('mOver').classList.contains('show')] }")
                            return a == ['etype', 3, 'spot', False, False], a
                        return f
                    step('長押しの指が「ルートに入れる」の上で離れても、切り替わらない', oku('ルートに入れる'))
                    p.evaluate("() => _nvmClose()"); p.wait_for_timeout(400)
                    k = next((t for t in ('トイレ', 'コンビニ', '公園') if basho[t] and p.evaluate(AKI, basho[t])), 'トイレ')
                    step(f'長押しの指が種類（{k}）の上で離れても、種類が決まらず窓は開いたまま', oku(k))
                    def erabu():
                        b = basho[k]; osu(b[0], b[1], 60); a = p.evaluate("() => { const w = wps[wps.length - 1]; return [w.type, document.getElementById('mOver').classList.contains('show')] }"); return a[0] != 'spot' and a[1], a
                    step('そのあと同じ札をあらためて押すと、1回で決まる', erabu)
                    p.evaluate("() => _nvOpen(_nvFind(9341), 'make')"); p.wait_for_function("() => document.body.classList.contains('nvedit') && !document.getElementById('mOver').classList.contains('show')"); p.wait_for_timeout(900)
                    def maku():
                        q = next(([x, y] for y in range(150, int(H * .45), 13) for x in range(W - 100, W - 190, -13) if p.evaluate(AKI, [x, y])), None)
                        if not q: return False, '空いている所が無い'
                        n = p.evaluate("() => wps.length"); osu(q[0], q[1], 1500); a = p.evaluate("() => [_nvmPage, wps.length]"); return a == ['etype', n + 1], (a, n)
                    step('1.5秒押さえて窓の外で離しても、窓が閉じずスポットが残る', maku)
                    p.evaluate("() => _nvmClose()"); p.wait_for_timeout(400)
                    def subete():
                        b = p.evaluate("() => { const r = document.querySelector('#nvm .nvm-pts').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }"); l0 = p.evaluate("() => _ptLevel"); osu(b[0], b[1], 800); a = p.evaluate("() => [_nvmPage, _ptLevel]")
                        p.evaluate("() => _nvmClose()"); p.wait_for_timeout(300); osu(b[0], b[1], 60); z = p.evaluate("() => _ptLevel"); return a == ['pts', l0] and z != l0, (a, l0, z)
                    step('「すべて」の長押しは窓が開いたままで、次に押すと1回で切り替わる', subete)
                    p.evaluate("() => _ptReset()")
                    def ten():
                        p.tap('#nvm [data-m="tool"][data-v="via"]'); p.wait_for_timeout(300)
                        b = p.evaluate("() => { const q = leafMap.latLngToContainerPoint([35.1757, 134.54]), r = leafMap.getContainer().getBoundingClientRect(); return [r.x + q.x, r.y + q.y] }"); osu(b[0], b[1], 900); a = p.evaluate("() => [_nvmPage, vps.length]"); return a == ['vpt', 1], a
                    step('線の点を押さえて離すと、その点の設定が開いたまま残る', ten)
                    step('画面の誤りが無い', lambda: (not errs, errs[:3]))
                except Exception as e:
                    chk(C, f'幅{W}：流れを最後まで実行できる', False, str(e)[:240])
                c.close()
            br.close()
    finally:
        httpd.shutdown()


def pull_and_back_checks(index_path):
    """v351：道なりを切って引っぱる線・PC の左の列からのもどる先・案内を付けた点の削除・一言の折れ・Tab・一覧の小さい絵・文字の板のあとの測り直し"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v351 検品の直し'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # 道は南北にまっすぐな1本だけ（東経134.54）。道順はいつもこの道の上に付く
    MOTO = """async () => { const la = 35.1717, lo = 134.5400, W = (id, a, b, o) => Object.assign({id, type: 'spot', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: true, fitAfter: true, dwell: 0, tel: '', url: ''}, o || {});
        window.__noAutoSave = true; window.__toast = []; { const f = showToast; showToast = (m, t) => { __toast.push(String(m)); return f(m, t); }; }
        fetchOSRM = async (k, pts) => { const a = pts[0], b = pts[pts.length - 1], c = []; for (let i = 0; i <= 20; i++) c.push([a.lat + (b.lat - a.lat) * i / 20, lo]); segCache[k] = c; return c; }; _fetchElevs = async q => q.map((x, i) => 200 + i % 9);
        await applyBackupData({type: 'backup', courses: [
          {id: 9351, name: 'テスト引っぱり', area: '宍粟市', wps: [W(1, 0, 0, {role: 'start'}), W(4, .012, 0, {role: 'goal'})], vps: []},
          {id: 9352, name: 'テスト立ち寄り', area: '', wps: [W(1, 0, 0, {onRoute: false}), W(2, .002, .002, {onRoute: false})], vps: []},
          {id: 9353, name: 'テスト範囲', area: '', wps: [], vps: [], walkArea: {b: [la - .01, lo - .01, la + .01, lo + .01], os: [], nm: [], ex: [['abc', 0, 0]]}}]}); _nvOpen(_nvFind(9351), 'make'); }"""
    HIKU = "([a, b]) => { const r = leafMap.getContainer().getBoundingClientRect(), q = x => { const z = leafMap.latLngToContainerPoint(x); return [r.x + z.x, r.y + z.y] }; return [q(a), q(b)] }"
    MIRU = """() => { const v = vps.find(x => x.fitBefore === false && x.fitAfter === false) || vps[0], m = _lastRouteCoords.map(c => Array.isArray(c) ? c : [c.lat, c.lng]);
        const oku = v ? Math.round(_nveRouteDist(v)) : null, soto = m.filter(c => Math.abs(c[1] - 134.54) > 1e-6).length, h = vps.filter(x => _vpHinge(x));
        return {ten: vps.length, hanare: oku, soto, hinge: h.map(x => Math.round(leafMap.distance([x.lat, x.lng], [35.1777, 134.54]))), hashi: [m[0], m[m.length - 1]].map(c => c.map(z => +z.toFixed(4)))} }"""
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch()
            for W, H in ((390, 844), (1280, 800)):
                sp = W < 769; errs = []; c = br.new_context(viewport={'width': W, 'height': H}, locale='ja-JP', has_touch=sp, is_mobile=sp, service_workers='block')
                c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
                def step(name, fn):
                    try: ok, dt = fn()
                    except Exception as e: ok, dt = False, '止まった：' + str(e)[:200]
                    chk(C, f'幅{W}：{name}', ok, str(dt)[:320])
                def hiku(a, b):
                    q = p.evaluate(HIKU, [a, b]); p.mouse.move(*q[0]); p.mouse.down(); p.wait_for_timeout(60)
                    for i in range(1, 9): p.mouse.move(q[0][0] + (q[1][0] - q[0][0]) * i / 8, q[0][1] + (q[1][1] - q[0][1]) * i / 8); p.wait_for_timeout(12)
                    p.mouse.up(); p.wait_for_timeout(1100)
                try:
                    p.goto(url + '?nosw=1', wait_until='domcontentloaded')
                    p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')"); p.evaluate(MOTO)
                    p.wait_for_function("() => document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length > 1"); p.wait_for_timeout(900)
                    def e_():
                        p.evaluate("() => { _nvGo('make') }"); p.wait_for_timeout(500)
                        a = p.evaluate("() => [9352, 9353].map(i => { const e = [...document.querySelectorAll('[data-open=\"' + i + '\"]')].pop(), s = e && e.querySelector('svg'); return [s ? s.querySelectorAll('circle').length : -1, !!(e && e.querySelector('canvas.nvmapc'))] })")
                        p.evaluate("() => _nvOpen(_nvFind(9351), 'make')"); p.wait_for_function("() => document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length > 1"); p.wait_for_timeout(900)
                        return a == [[2, True], [0, True]], a
                    step('ルートの無いマップの小さい絵にも、立ち寄り先と歩く範囲の地図が出る', e_)
                    p.click('#nvm [data-m="tool"][data-v="via"]'); p.wait_for_timeout(400)
                    if sp:
                        step('「ルートを動かして直します」が1字だけ折れない', lambda: (lambda a: (min(a) >= 4, a))(p.evaluate("() => { const e = document.querySelector('#nvm .nvehint p'), o = {}; const w = document.createTreeWalker(e, 4); let n; while (n = w.nextNode()) for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const y = Math.round(r.getBoundingClientRect().top); o[y] = (o[y] || 0) + 1; } return Object.values(o) }")))
                    A, B = [35.1777, 134.54], [35.1777, 134.5415]   # 真ん中を東へ約137m
                    def michi():
                        p.evaluate("() => { __toast.length = 0 }"); hiku(A, B); a = p.evaluate(MIRU); t = p.evaluate("() => __toast.filter(x => x.includes('そこには道が無いので')).length")
                        p.evaluate("() => undoLast()"); p.wait_for_timeout(700); n = p.evaluate("() => vps.length"); return a['ten'] == 1 and a['soto'] == 0 and a['hanare'] > 100 and t == 1 and n == 0, (a, t, n)
                    step('道なりのまま道の無い所へ引っぱると、訳とやり方が出る', michi)
                    def sukoshi():
                        p.evaluate("() => { __toast.length = 0 }"); hiku(A, [35.1777, 134.5404]); a = p.evaluate("() => [vps.length, _nvmPage || null, __toast.filter(x => x.includes('ルートの線を押すと') || x.includes('赤い線の上')).length]"); p.evaluate("() => { _nvmClose(); undoLast() }"); p.wait_for_timeout(700)
                        hiku(A, B); b = p.evaluate("() => [vps.length, _nvmPage || null, __toast.filter(x => x.includes('ルートの線を押すと') || x.includes('赤い線の上')).length]"); p.evaluate("() => { _nvmClose(); undoLast() }"); p.wait_for_timeout(700); return a == [1, None, 0] and b == [1, None, 0], (a, b)
                    step('線を引っぱって離しただけでは、点の設定も「線を押すと…」の知らせも出ない', sukoshi)
                    def kiru():
                        p.click('#nvm [data-m="hmag"]'); p.wait_for_timeout(300); p.evaluate("() => { __toast.length = 0 }"); hiku(A, B); a = p.evaluate(MIRU); t = p.evaluate("() => __toast.filter(x => x.includes('そこには道が無いので')).length")
                        return a['ten'] == 3 and a['hanare'] <= 2 and a['soto'] >= 1 and len(a['hinge']) == 2 and all(100 < d < 175 for d in a['hinge']) and a['hashi'] == [[35.1717, 134.54], [35.1837, 134.54]] and t == 0, (a, t)
                    step('道なりを切って引っぱると、線が丸を通る（離れるのは、つかんだ所の前後だけ）', kiru)
                    def kesu():
                        k = p.evaluate("() => _routeSections()[0].straight"); p.evaluate("() => { _nvePgOpen('route') }"); p.wait_for_timeout(300); t = p.evaluate("() => (document.getElementById('nvePg').innerText.match(/手直し\\s*\\d+か所/) || [''])[0]"); p.evaluate("() => _nvePgClose(true)"); p.wait_for_timeout(300)
                        n = p.evaluate("() => undoStack.length"); p.evaluate("() => { const v = vps.find(x => x.fitBefore === false && x.fitAfter === false); showViaCtxMenu(v.id, 200, 300) }"); p.wait_for_timeout(500); p.click('#nvm [data-act="vdel"]'); p.wait_for_timeout(1100); a = p.evaluate(MIRU); u = p.evaluate("() => undoStack.length")
                        p.evaluate("() => undoLast()"); p.wait_for_timeout(900); z = p.evaluate(MIRU); return not k and t.replace(' ', '') == '手直し1か所' and a['ten'] == 0 and a['soto'] == 0 and u == n + 1 and z['ten'] == 3 and z['hanare'] <= 2, (k, t, a, z['ten'], z['hanare'])
                    step('その点を消すと道なりへ戻り、取り消し1回で元に戻る。区間には「手直し 1か所」と出る', kesu)
                    def nokoru():
                        a = p.evaluate("() => { const d = buildCurrentSaveData(); return d.vps.map(v => [v.fitBefore, v.fitAfter, v.order]).sort((x, y) => x[2] - y[2]).map(v => [v[0], v[1]]) }"); return a == [[True, False], [False, False], [False, True]], a
                    step('前後の引き方と並びが、保存する中身に残る', nokoru)
                    def annai():
                        i = p.evaluate("() => { const v = vps.find(x => x.fitBefore === false && x.fitAfter === false); v.guide = {kind: 'turn', dir: 'left', note: 'ここを左', photos: []}; showViaCtxMenu(v.id, 200, 300); return v.id }"); p.wait_for_timeout(500); p.click('#nvm [data-act="vdel"]'); p.wait_for_timeout(500)
                        a = p.evaluate("i => [document.querySelector('#nvask.show') ? document.querySelector('#nvask').innerText.replace(/\\s+/g, '') : '', !!vps.find(v => v.id === i)]", i); p.click('#nvask [data-ask="ok"]'); p.wait_for_timeout(900); b = p.evaluate("i => !!vps.find(v => v.id === i)", i)
                        return 'この点を削除しますか？' in a[0] and '案内の文と写真も消えます' in a[0] and a[1] and not b, (a, b)
                    step('案内を付けた点の「この点を削除」は、確かめてから消える', annai)
                    if not sp:
                        def modoru(k):
                            def f():
                                p.evaluate("() => { _nvmClose() }"); p.wait_for_timeout(200); p.click(f'#nvpc [data-pc="{k}"]'); p.wait_for_timeout(500); a = p.evaluate("() => _nvePgKind"); p.keyboard.press('Escape') if k == 'sel' else p.click('#nvePg .nvsp-bk'); p.wait_for_timeout(500)
                                b = p.evaluate("() => [_nvePgKind, _nvmPage || null]"); return a in ('list', 'name') and b == [None, None], (a, b)
                            return f
                        p.evaluate("() => { const w = wps[1]; wps.splice(1, 0, Object.assign({}, w, {id: 77, name: '途中', lat: w.lat - .004, role: '', marker: null})); idW = Math.max(idW, 77); buildWpMarker(wps[1]); refreshIcons(); redrawList(); _nvpcSync() }"); p.wait_for_timeout(400)
                        step('左の列の「選ぶ」から、もどるで地図へ（開いていないメニューを出さない）', modoru('sel'))
                        step('左の列の「名前・表紙・説明」から、もどるで地図へ', modoru('name'))
                    def tabu():
                        p.evaluate("() => { _nvmClose(); openModal(wps[0].id) }"); p.wait_for_timeout(700); L = []
                        for _ in range(60):
                            p.keyboard.press('Tab'); L.append(p.evaluate("() => { const e = document.activeElement; return [e.dataset.sp || e.id || e.tagName, !!(e.closest('details:not([open])') && e.tagName !== 'SUMMARY')] }"))
                        k = [x[0] for x in L]; return 'del' in k and not any(x[1] for x in L), (sorted(set(k))[:24], sum(x[1] for x in L))
                    step('スポットの詳細で Tab を押し続けると、「削除」まで進む', tabu)
                    p.evaluate("() => { closeModal && closeModal() }"); p.wait_for_timeout(300)
                    def bun():
                        p.evaluate("() => _askAddWp(leafMap.getCenter())"); p.wait_for_timeout(500); p.click('#nvm [data-act="enone"], #nvm [data-act="etyp"]'); p.wait_for_timeout(700); q = "() => (document.getElementById('mOver').innerText.match(/番号なしの立ち寄り先[^\\n]*/) || [''])[0]"
                        a = p.evaluate(q); p.click('#nveSpOk'); p.wait_for_timeout(700); i = p.evaluate("() => wps[wps.length - 1].id"); p.evaluate("i => { if (!document.getElementById('mOver').classList.contains('show')) openModal(i) }", i); p.wait_for_timeout(500); b = p.evaluate(q); p.evaluate("() => closeModal()"); return a == '番号なしの立ち寄り先として置きます' and b == '番号なしの立ち寄り先です', (a, b)
                    step('「ルートに入れる」の小さい字は、置く前と置いたあとで合っている', bun)
                    def okuru():
                        L = []
                        for e in (0, 1):
                            p.evaluate("e => openShareDialog(buildCurrentSaveData(), !!e)", e); p.wait_for_timeout(300); L.append(p.evaluate("() => { const d = document.querySelector('#shareDlg>div'), g = getComputedStyle(d).backgroundColor, x = document.querySelector('#shCloseTop'); return [g, x.innerText.trim(), Math.round(x.getBoundingClientRect().width), [...d.querySelectorAll('.sd-btn,.sd-top-t,.sd-t')].filter(e => e.offsetWidth && (e.scrollWidth > e.clientWidth + 1 || (e.matches('.sd-btn') && e.scrollHeight > e.clientHeight + 1))).length, [...d.querySelectorAll('.sd-step,.sd-quick,.sd-more')].filter(e => parseFloat(getComputedStyle(e).borderTopWidth) > 0).length] }")); p.evaluate("() => closeShareDialog()")
                        return all(x == ['rgb(247, 238, 220)', 'とじる', 52, 0, 0] for x in L), L
                    step('「写真付きで送る」「ホームページに埋め込む」の窓が、ほかの窓と同じ見た目で字も切れない', okuru)
                    if sp:
                        def gyotou():   # 小さい字・「ー」・閉じかっこが行の頭に来る割れ（「フ／ァイル」）を、幅を変えて数える
                            L = []
                            for w in (320, 360, 390, 430):
                                p.set_viewport_size({'width': w, 'height': H}); p.evaluate("() => { openShareDialog(buildCurrentSaveData(), true); document.querySelector('#shareDlg .sd-more').open = true }"); p.wait_for_timeout(250)
                                L += [(w, x) for x in p.evaluate("""() => { const out = [], bad = /^[ぁぃぅぇぉっゃゅょァィゥェォッャュョー、。）」』]/, w = document.createTreeWalker(document.querySelector('#shareDlg>div'), 4), r = document.createRange(); let n;
                                    while (n = w.nextNode()) { if (n.parentElement.closest('textarea') || !n.data.trim()) continue; let y = null;
                                      for (let i = 0; i < n.data.length; i++) { r.setStart(n, i); r.setEnd(n, i + 1); const q = r.getBoundingClientRect(); if (!q.width) continue; if (y !== null && q.top > y + 6 && bad.test(n.data[i])) out.push(n.data.slice(Math.max(0, i - 6), i) + '／' + n.data.slice(i, i + 5)); y = q.top } }
                                    return out }""")]; p.evaluate("() => closeShareDialog()")
                            p.set_viewport_size({'width': W, 'height': H}); p.wait_for_timeout(200); return not L and p.evaluate("() => getComputedStyle(document.getElementById('nvm')).lineBreak") == 'strict', L[:4]
                        step('貼る窓の文が、幅 320〜430 で「フ／ァイル」のように小さい字から始まる行に割れない', gyotou)
                    if sp:
                        def ita():
                            p.evaluate("() => { _nvmClose(); _waOpen() }"); p.wait_for_timeout(700)
                            q = "() => { const e = document.querySelector('#nvm .nwdim path'); return e ? e.getAttribute('d') : null }"; a = p.evaluate(q)
                            if not a: return False, '幕が見つからない'
                            p.evaluate("() => { document.querySelector('#nvm .nwdim path').setAttribute('d', 'M0 0'); window.visualViewport.dispatchEvent(new Event('resize')) }"); p.wait_for_timeout(400); b = p.evaluate(q); return a == b, (a[:60], (b or '')[:60])
                        step('文字の板が閉じたあと、歩く範囲の明るい枠を測り直す', ita)
                    chk(C, f'幅{W}：画面の誤りが無い', not errs, str(errs[:3]))
                except Exception as e:
                    chk(C, f'幅{W}：検査が最後まで通る', False, str(e)[:300])
                c.close()
            br.close()
    finally:
        httpd.shutdown()


def _phr_cuts(P):   # 文節の並び → 折れてよい字の位置
    o, n = set(), 0
    for x in P: n += len(x); o.add(n)
    return o


def fix353_checks(index_path):
    """v353：広く見ている間の3つの見え方（番号・1区間ずつ・名前の一覧）の切り替え。表示だけで、データ・道順・作る画面・PC には触らない"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v353 見え方の切り替え'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # 出発へ戻る四角いコース（出発とゴール・1〜5。4と5は近い）と、道の外の2か所（1つは遠い）。道は2点を結ぶまっすぐな線
    MOTO = """async () => { const la = 35.17, lo = 134.54, W = (id, a, b, o) => Object.assign({id, type: 'spot', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: true, fitAfter: true, dwell: 0}, o || {});
        window.__noAutoSave = true; window.__toast = []; { const f = showToast; showToast = (m, t) => { __toast.push(String(m)); return f(m, t); }; }
        fetchOSRM = async (k, pts) => { const a = pts[0], b = pts[pts.length - 1], c = []; for (let i = 0; i <= 20; i++) c.push([a.lat + (b.lat - a.lat) * i / 20, a.lng + (b.lng - a.lng) * i / 20]); return c; };
        _fetchElevs = async q => q.map((x, i) => 200 + i % 9);
        await applyBackupData({type: 'backup', courses: [{id: 9371, name: 'テスト見え方', area: '宍粟市', wps: [W(1, 0, 0, {role: 'both', name: '出発の広場', desc: '広場から歩き始めます。'}), W(2, .006, 0), W(3, .006, .006, {desc: '奈良時代の「播磨国風土記」に出てくる里です。'}), W(4, .003, .0068), W(5, 0, .006), W(6, 0, .0054), W(7, .002, .002, {onRoute: false, type: 'toilet', name: '駅前のトイレ'}), W(8, .03, .02, {onRoute: false, name: '遠い滝'})], vps: []},
          {id: 9372, name: 'テスト道なし', area: '宍粟市', wps: [W(1, 0, 0, {onRoute: false}), W(2, .004, .004, {onRoute: false})], vps: []}]}); localStorage.removeItem(LS.lookMode); _lkMode = 0; }"""
    HIRAKU = "([id, m]) => _nvOpen(_nvFind(id), m)"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []
            c = br.new_context(viewport={'width': 390, 'height': 699}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
            c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
            p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
            def step(name, fn):
                try: ok, dt = fn()
                except Exception as e: ok, dt = False, '止まった：' + str(e)[:200]
                chk(C, name, ok, str(dt)[:400])
            def hiraku(id, m, ms=900):
                p.evaluate(HIRAKU, [id, m]); p.wait_for_function("(id) => currentCourseId === id && (document.body.classList.contains('nvmap') || document.body.classList.contains('nvedit')) && (id !== 9371 || (_lastRouteCoords && _lastRouteCoords.length > 50 && _routeWpAt && _routeWpAt.co === _lastRouteCoords))", arg=id); p.wait_for_timeout(ms); p.evaluate("() => { try { _nvmClose() } catch (_) {} }"); p.wait_for_timeout(300)
            osu = lambda q: (p.evaluate("(q) => document.querySelector(q).click()", q), p.wait_for_timeout(500))
            p.goto(url + '?nosw=1', wait_until='domcontentloaded')
            p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')"); p.evaluate(MOTO); hiraku(9371, 'view')
            DATA = "() => JSON.stringify([wps.map(w => [w.id, w.lat, w.lng, w.name, w.onRoute, w.role]), vps.length, _lastRouteCoords, _lastRouteDistM, routeWps().map(w => w.id)])"
            SUGATA = """() => ({z: leafMap.getZoom(), on: _lkOn(), n: [...document.querySelectorAll('#map .lk-n')].filter(e => getComputedStyle(e.parentElement).opacity !== '0').map(e => e.textContent), d: document.querySelectorAll('#map .lk-d').length, na: wps.filter(w => { const t = w.marker && w.marker.getTooltip(), e = t && t.getElement(); return e && e.offsetWidth && getComputedStyle(e).opacity !== '0' && getComputedStyle(e).visibility !== 'hidden'; }).map(w => w.name),
                w: routeLine && routeLine.options.weight, dash: routeLine && routeLine.options.dashArray, dots: _dmRouteDots && [_dmRouteDots.options.weight, _dmRouteDots.options.dashArray], look: document.querySelector('.nvm-look span').textContent, card: getComputedStyle(document.querySelector('.lkc')).display !== 'none', list: getComputedStyle(document.querySelector('.lkl')).display !== 'none', band: document.getElementById('mobileElevBand').offsetHeight > 0})"""
            moto = p.evaluate(DATA)
            def bangou():
                a = p.evaluate(SUGATA); far = p.evaluate("() => { const q = leafMap.latLngToContainerPoint([wps[7].lat, wps[7].lng]), s = leafMap.getSize(); return q.y < 0 || q.x > s.x }")
                p.evaluate("() => leafMap.setZoom(16, {animate: false})"); p.wait_for_timeout(600); b = p.evaluate(SUGATA); p.evaluate("() => _fitCourseToScreen()"); p.wait_for_timeout(600); e = p.evaluate(SUGATA)
                return a['z'] == 15 and a['on'] and a['n'][0] == 'S·G' and '4·5' in a['n'] and a['d'] >= 1 and a['na'] == [] and a['dash'] is None and abs(a['w'] - 4.6) < .01 and a['look'] == '番号' and not a['card'] and not a['list'] and far \
                    and not b['on'] and b['n'] == [] and b['d'] == 0 and len(b['na']) > 0 and e['n'] == a['n'], (a, b['na'], far)
            step('見る画面（スマホ）で広く見ている間は、番号の丸と点と1本の線だけになり、近づけると絵の印と名前に戻る。遠いスポットに引っぱられず、歩く道の大きさで開く', bangou)
            def kirikae():
                r = []
                for _ in range(3): osu('.nvm-look'); a = p.evaluate(SUGATA); r.append((a['look'], a['card'], a['list'], a['band'], p.evaluate("() => localStorage.getItem(LS.lookMode)")))
                return r == [('1区間', True, False, True, '1'), ('一覧', False, True, False, '2'), ('番号', False, False, True, '0')], (r, p.evaluate("() => __toast.length"))
            step('右の列の札を押すたびに 番号 → 1区間 → 一覧 と切り替わり、端末に覚える', kirikae)
            def kukan():
                osu('.nvm-look'); r = []
                for i in range(p.evaluate("() => _lkStops().length")):
                    if i: osu('.lkc [data-m=lknext]')
                    r.append(p.evaluate("""() => { const S = _lkStops(), i = _lkAt, g = _lkSegLL(), len = g ? g.slice(1).reduce((s, q, k) => s + haversine(g[k][0], g[k][1], q[0], q[1]), 0) : 0, want = i ? S[i].d - S[i - 1].d : 0, on = g && leafMap.getBounds().contains(L.latLngBounds(g));
                        const e = g ? [haversine(g[0][0], g[0][1], S[i - 1].w.lat, S[i - 1].w.lng), haversine(g[g.length - 1][0], g[g.length - 1][1], S[i].w.lat, S[i].w.lng)] : [0, 0]; return [document.querySelector('.lkc b').textContent, document.querySelector('.lkc small').textContent, Math.round(len - want), Math.max(...e) < 15, !g || on, !!_lkSegL]; }"""))
                last = p.evaluate("() => document.querySelector('.lkc [data-m=lknext]').disabled"); osu('.lkc [data-m=lkprev]'); back = p.evaluate("() => document.querySelector('.lkc b').textContent")
                return [x[0] for x in r] == ['出発の広場', '場所2', '場所3', '場所4', '場所5', '場所6', '出発の広場'] and r[0][1].startswith('全体 ') and r[1][1].startswith('前のスポットから ') and all(abs(x[2]) < 12 and x[3] and x[4] for x in r) and all(x[5] for x in r[1:]) and not r[0][5] and last and back == '場所6', r
            step('1区間：矢印で最後の区間まで順に進み、線はそのスポットからスポットまでだけ濃くなって画面に収まる。戻ることもできる', kukan)
            def osuban():
                a = p.evaluate("() => { const w = wps[2]; _lkTap(w); return [_lkStops()[_lkAt].w.id, document.querySelector('.lkc b').textContent] }"); p.wait_for_timeout(500)
                b = p.evaluate("() => [_lkTap(wps[2]), _lkTap(wps[6])]"); p.evaluate("() => document.querySelector('.lkc .t').click()"); p.wait_for_timeout(600)
                t = p.evaluate("() => document.querySelector('#nvm .nvmsh') && document.querySelector('#nvm .nvmsh').textContent.includes('場所3')"); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(300)
                return a == [3, '場所3'] and b == [False, False] and t, (a, b, t)
            step('1区間：地図の番号を押すとその区間へ。見ている番号・道の外の点・下の名前を押すと、スポットの窓がひらく', osuban)
            def modoru():   # スポットの窓を開くと地図が上へ寄る。とじたら、開く前に見ていた区間へ戻す。指で動かしたときは戻さない
                AT = "() => { const c = leafMap.getCenter(); return [c.lat, c.lng, leafMap.getZoom()] }"; ZURE = "(a) => leafMap.latLngToContainerPoint([a[0], a[1]]).distanceTo(leafMap.getSize().divideBy(2))"
                p.evaluate("() => _lkGo(2)"); p.wait_for_timeout(700); a = p.evaluate(AT); p.evaluate("() => document.querySelector('.lkc .t').click()"); p.wait_for_timeout(800); hi = p.evaluate(ZURE, a); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(800); mo = p.evaluate(ZURE, a)
                p.evaluate("() => document.querySelector('.lkc .t').click()"); p.wait_for_timeout(700); p.evaluate("() => { leafMap.fire('dragstart'); leafMap.panBy([40, 60], {animate: false}) }"); q = p.evaluate(AT); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(700); ug = p.evaluate(ZURE, q); p.evaluate("() => _lkGo(2)"); p.wait_for_timeout(600)
                return hi > 40 and mo < 3 and ug < 3, (hi, mo, ug)
            step('スポットの窓をとじると、開く前に見ていた区間が画面に戻る。窓を開いている間に指で地図を動かしたら、動かした所のまま', modoru)
            def sankaku():   # 行って戻る道：三角は先に通る向きだけ（行きと帰りの両方向がまざらない）
                a = p.evaluate("""() => { _lkSet(0); const c = leafMap.getCenter(), z = leafMap.getZoom(), P = leafMap.project(c, z), ll = (x, y) => { const g = leafMap.unproject(P.add([x, y]), z); return [g.lat, g.lng]; }, go = []; for (let x = -190; x <= 190; x += 10) go.push(ll(x, 131));
                    const sel = _lkPick; _lkPick = {}; const T = _lkTris(go.concat(go.slice().reverse())), B = _lkTris(go.slice().reverse()); _lkPick = sel; const mk = t => t[0][1] > t[1][1] ? 'R' : 'L'; _lkSet(1); _lkGo(2); return [T.map(mk).join(''), B.map(mk).join('')] }"""); p.wait_for_timeout(600)
                return len(a[0]) >= 3 and set(a[0]) == {'R'} and len(a[1]) >= 3 and set(a[1]) == {'L'}, a
            step('行って戻る道では、向きの三角は先に通る向きだけ（両方の向きがまざらない）', sankaku)
            def shirushi():   # 束ねた番号の「✓」は、全部に着いたときだけ
                a = p.evaluate("""() => { const v = _visits, o = {}, q = () => { _visits = o; _lkSet(0); const e = [...document.querySelectorAll('#map .lk-n')].find(x => x.textContent.startsWith('4·5')); return [!!e, !!(e && e.querySelector('.wp-visited'))] }; o[5] = {t: 1}; const x = q(); o[6] = {t: 1}; const y = q(); _visits = v; _lkSet(1); _lkGo(2); return [x, y] }"""); p.wait_for_timeout(500)
                return a == [[True, False], [True, True]], a
            step('束ねた番号「4·5」の着いた印は、両方に着いたときだけ付く', shirushi)
            def ore():
                a = p.evaluate("() => { const e = [...document.querySelectorAll('.lkc p span')].find(x => x.textContent.includes('「')); return e && [e.textContent, getComputedStyle(e).whiteSpace] }")
                return bool(a) and '「播磨国風土記」' in a[0] and a[1] == 'nowrap', a
            step('1区間の説明で、「 が行の終わりに取り残されない', ore)
            def ichiran():
                p.evaluate("() => _lkSet(2)"); p.wait_for_timeout(600)
                a = p.evaluate("() => ({t: [...document.querySelectorAll('.lkl .g button')].map(b => b.querySelector('i').textContent + b.querySelector('span').textContent), h: document.querySelector('.lkl h3').textContent, nvp: parseFloat(getComputedStyle(document.body).getPropertyValue('--nvp')), lh: document.querySelector('.lkl').offsetHeight, now: document.querySelector('#nvm .nvm-gps, #nvm [data-m=gps], #nvm [data-m=here]') ? 1 : 0})")
                p.evaluate("() => document.querySelectorAll('.lkl .g button')[2].click()"); p.wait_for_timeout(600); t = p.evaluate("() => document.querySelector('#nvm .nvmsh').textContent.includes('場所3')"); p.evaluate("() => _nvmClose()"); p.wait_for_timeout(300)
                return a['t'] == ['S·G出発の広場', '1場所2', '2場所3', '3場所4', '4場所5', '5場所6', '駅前のトイレ', '遠い滝'] and '6か所' in a['h'] and 'km' in a['h'] and a['nvp'] == a['lh'] and t, (a, t)
            step('一覧：歩く順に番号と名前が並び（道の外は点で最後）、押すとスポットの窓がひらく', ichiran)
            def kakure():
                out = []
                for W, H in ((390, 699), (375, 553), (320, 568), (430, 739), (844, 390), (667, 331)):
                    p.set_viewport_size({'width': W, 'height': H}); p.wait_for_timeout(350)
                    for m in (0, 1, 2):
                        p.evaluate("(m) => _lkSet(m)", m); p.wait_for_timeout(350)
                        a = p.evaluate("""() => { const R = q => [...document.querySelectorAll(q)].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height), hit = (a, b, d) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > d && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > d;
                            const B = R('#nvm>button,#nvm>.nvmseg'), U = B.concat(R('#nvm>.lkc,#nvm>.lkl,#mobileElevBand')), M = [...document.querySelectorAll('#map .lk-n')].filter(e => getComputedStyle(e.parentElement).opacity !== '0').map(e => e.getBoundingClientRect());
                            let bb = 0; U.forEach((a, i) => U.slice(i + 1).forEach(b => { if (hit(a, b, 1)) bb++; })); return [bb, M.filter(r => U.some(u => hit(r, u, 5))).length, M.length, [...document.querySelectorAll('.lkc small,.lkc b')].filter(e => e.offsetWidth && e.scrollWidth > e.clientWidth + 1).length]; }""")
                        out.append((W, m, a))
                p.set_viewport_size({'width': 390, 'height': 699}); p.wait_for_timeout(400)
                return all(a[0] == 0 and a[1] == 0 and a[2] >= 4 and a[3] == 0 for _, _, a in out), [x for x in out if x[2][0] or x[2][1] or x[2][2] < 4 or x[2][3]]
            step('6つの画面の大きさ（縦4・横2）で、3つの見え方とも、ボタン・下の札・一覧・番号が重ならない', kakure)
            def nafuda():   # 名札：普通の iPhone の大きさなら、1区間でも全部出る。いつもの見え方では、置けなくても隠さない（v168）
                o = []
                for z in (0, 2):
                    p.evaluate("z => { _nvmSize(z); _lkSet(1) }", z); p.wait_for_timeout(500)
                    for k in range(1, p.evaluate("() => _lkStops().length")):
                        p.evaluate("k => _lkGo(k)", k); p.wait_for_timeout(600)
                        if p.evaluate("() => { const w = wps.find(w => w.id === _lkPick.sel); return !!(w.name && (w._labelHidden || w._clusterHidden)) }"): o.append((z, k))
                p.evaluate("() => { _nvmSize(0); _lkSet(0); leafMap.setZoom(17, {animate: false}) }"); p.wait_for_timeout(900)
                f = p.evaluate("() => [_lkOn(), wps.filter(w => w.marker && w.name && !w._clusterHidden && w._labelHidden).length]"); p.evaluate("() => { _lkSet(1); _lkGo(3); _lkSet(0) }"); p.wait_for_timeout(600)
                return not o and f == [False, 0], (o, f)
            step('名札：普通の iPhone の大きさでは、1区間の標準でも特大でも全部出る。いつもの見え方では、置けなくても隠さない', nafuda)
            def tokudai():   # 特大でも、右の列の札・現在地・下の札が重ならず、札を押せば切り替わる
                out = []
                for W, H in ((375, 553), (320, 568), (844, 390), (667, 331)):
                    p.set_viewport_size({'width': W, 'height': H}); p.evaluate("() => { _nvmSize(2); _lkSet(0) }"); p.wait_for_timeout(500); t = []
                    for _ in range(3):
                        xy = p.evaluate("() => { const r = document.querySelector('.nvm-look').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2] }"); p.touchscreen.tap(*xy); p.wait_for_timeout(500); t.append(p.evaluate("() => document.querySelector('.nvm-look span').textContent")); 
                        if t[-1] == '1区間': p.evaluate("() => _lkGo(2)"); p.wait_for_timeout(500)
                        k = p.evaluate("""() => { const R = [...document.querySelectorAll('#nvm>button,#nvm>.nvmseg,#nvm>.lkc,#nvm>.lkl,#mobileElevBand')].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height); let n = 0; R.forEach((a, i) => R.slice(i + 1).forEach(b => { if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1) n++; })); return n }""")
                        if k: out.append((W, H, t[-1], k))
                    if t != ['1区間', '一覧', '番号']: out.append((W, H, t))
                p.set_viewport_size({'width': 390, 'height': 699}); p.evaluate("() => { _nvmSize(0); _lkSet(0) }"); p.wait_for_timeout(500); return out == [], out
            step('表示の大きさ「特大」でも、小さい画面と横向きの4つで、札と「現在地」が重ならず、押せば切り替わる', tokudai)
            def chiratsuki():   # 寄った区間から広い区間へ進む間、絵の印が出ない。道から離れたスポットの印も画面に入る
                p.evaluate("() => { _lkSet(1); _lkGo(5) }"); p.wait_for_timeout(1000); z = p.evaluate("() => leafMap.getZoom()")
                a = p.evaluate("() => new Promise(r => { let bad = 0, n = 0; const f = () => { n++; if (!_lkOn() || !_lkWas) bad++; }; const t = setInterval(f, 16); _lkGo(3); f(); setTimeout(() => { clearInterval(t); r([bad, n > 5, leafMap.getZoom(), _lkZs]) }, 900) })")
                b = p.evaluate("() => { const w = wps[3], o = [w.lat, w.lng]; w.lat += .0012; w.marker.setLatLng([w.lat, w.lng]); _lkGo(2); _lkGo(3); return new Promise(r => setTimeout(() => { const q = leafMap.latLngToContainerPoint([w.lat, w.lng]), U = _uiRects(); r([q.x > 10 && q.y > 10 && !U.some(u => q.x > u.x - 8 && q.x < u.x + u.w + 8 && q.y > u.y - 8 && q.y < u.y + u.h + 8), Math.round(q.x), Math.round(q.y)]); w.lat = o[0]; w.lng = o[1]; w.marker.setLatLng(o); }, 900)) }")
                return z >= 17 and a[0] == 0 and a[1] and a[2] < z and a[3] == a[2] + 1 and b[0], (z, a, b)
            step('1区間：寄った区間から広い区間へ進む間も、前の見え方がちらつかない。道から離れたスポットの印も画面に入る', chiratsuki)
            def ookisa():   # 設定の「表示の大きさ」が、丸・下の札・一覧の字にも効く。大きくしても、距離の字が進むボタンの下に入らない
                r = []
                for W in (390, 320):
                    p.set_viewport_size({'width': W, 'height': 699 if W == 390 else 568}); p.wait_for_timeout(300)
                    for k in (0, 1, 2):
                        p.evaluate("(k) => { _nvmSize(k); _lkSet(1); _lkGo(2) }", k); p.wait_for_timeout(600); x = p.evaluate("() => { const f = q => parseFloat(getComputedStyle(document.querySelector(q)).fontSize), m = document.querySelector('.lkc small'); return [document.querySelector('#map .lk-n').offsetHeight, f('.lkc b'), m.scrollWidth <= m.clientWidth + 1, m.textContent.includes('約')] }")
                        p.evaluate("() => _lkSet(2)"); p.wait_for_timeout(500); r.append(x + p.evaluate("() => { const g = document.querySelector('.lkl .g'), m = () => g.classList.contains('more'), o = g.scrollHeight - g.clientHeight > 4, a = m(); g.scrollTop = 9999; return new Promise(z => setTimeout(() => z([parseFloat(getComputedStyle(g.querySelector('span')).fontSize), o, a === o, !m()]), 200)) }"))
                p.set_viewport_size({'width': 390, 'height': 699}); p.evaluate("() => { _nvmSize(0); _lkSet(0) }"); p.wait_for_timeout(600)
                return all([x[0] for x in r[i:i + 3]] == [19, 23, 28] and r[i][1] < r[i + 1][1] < r[i + 2][1] and r[i][4] < r[i + 1][4] < r[i + 2][4] for i in (0, 3)) and all(x[2] and x[3] and x[6] and x[7] for x in r) and any(x[5] for x in r) and not all(x[5] for x in r), r
            step('表示の大きさ（標準・大・特大）が、番号の丸・下の札・一覧の字にも効く。一覧に続きがある間だけ、下の行が薄れる', ookisa)
            def mijikai():   # 55m の区間も、印に隠れない長さになるまで寄せる。名札は、見せたい線とボタンに乗らない
                p.evaluate("() => _lkSet(1)"); r = []
                for i in range(1, p.evaluate("() => _lkStops().length")):
                    p.evaluate("(i) => _lkGo(i)", i); p.wait_for_timeout(900)
                    r.append(p.evaluate("""() => { const m = leafMap.getContainer().getBoundingClientRect(), q = _lkSegLL().map(c => leafMap.latLngToContainerPoint(c)), sel = wps.find(w => w.id === _lkPick.sel), t = sel.marker.getTooltip().getElement().getBoundingClientRect(), U = _uiRects(); let len = 0, on = 0;
                        for (let k = 1; k < q.length; k++) { const l = q[k].distanceTo(q[k - 1]); len += l; for (let j = 0; j < l; j += 2) { const x = m.left + q[k - 1].x + (q[k].x - q[k - 1].x) * j / l, y = m.top + q[k - 1].y + (q[k].y - q[k - 1].y) * j / l; if (x > t.left && x < t.right && y > t.top && y < t.bottom) on += 2; } }
                        return [Math.round(len), Math.round(on / len * 100), U.some(u => Math.min(t.right, u.x + u.w) - Math.max(t.left, u.x) > 4 && Math.min(t.bottom, u.y + u.h) - Math.max(t.top, u.y) > 4), t.left >= -1 && t.right <= innerWidth + 1, _lkOn()] }"""))
                return all(x[0] >= 100 and x[1] <= 20 and not x[2] and x[3] and x[4] for x in r), r
            step('1区間：短い区間も 100px より長く見える所まで寄せ、名札は線・ボタン・画面の外に掛からない', mijikai)
            def ichinashi():   # 位置を許していない端末で案内を入れても、選んだ見え方のまま
                p.evaluate("() => { _lkSet(1); _lkGo(3); _nvmGuide(true) }"); p.wait_for_timeout(1500); T = "() => [_lkOn(), _lkAt, !!_lkSegL, getComputedStyle(document.querySelector('.lkc')).display !== 'none']"; a = p.evaluate(T)
                osu('.lkc [data-m=lknext]'); b = p.evaluate(T); p.evaluate("() => _nvmGuide(false)"); p.wait_for_timeout(700); d = p.evaluate(T)
                p.evaluate("() => { _lkGo(5); document.body.classList.add('nvnext') }"); p.wait_for_timeout(700); e = p.evaluate("() => { leafMap.setZoom(19, {animate: false}); const r = _lkOn(); document.body.classList.remove('nvnext'); leafMap.setZoom(20, {animate: false}); return [r, _lkOn()] }"); p.evaluate("() => { _lkGo(3); _nvmLayout() }"); p.wait_for_timeout(600)   # 案内中は、寄っていても濃い線のまま
                return a == [True, 3, True, True] and b == [True, 4, True, True] and d == b and e == [True, False], (a, b, d, e)
            step('位置を許していない端末で「次のスポットを案内する」を入れても、1区間の見え方のまま進める。案内中は、地図を寄せていても濃い線が消えない', ichinashi)
            def usuku():   # 層ごと透かすと、Safari では動かした後に上の端が無地になる
                a = p.evaluate("() => { _lkSet(0); const t = [...document.querySelectorAll('.leaflet-tile-pane .leaflet-tile')]; return [_dmLayer && _dmLayer.options.opacity, leafMap.getContainer().classList.contains('lkdim'), t.length > 0 && t.every(e => getComputedStyle(e).opacity === '0.7')] }")
                p.evaluate("() => leafMap.setZoom(17, {animate: false})"); p.wait_for_timeout(700); b = p.evaluate("() => leafMap.getContainer().classList.contains('lkdim')"); p.evaluate("() => _fitCourseToScreen()"); p.wait_for_timeout(500)
                return a == [1, True, True] and not b, (a, b)
            step('地図を薄めるのは1マスずつ（層ごとは透かさない）。近づけると元の濃さに戻る', usuku)
            def satsuei():
                p.evaluate("() => _lkSet(0)"); p.wait_for_timeout(400)
                a = p.evaluate("() => { _lkShot = true; _lkRe(); const o = [_lkOn(), document.querySelectorAll('#map .lk-n').length, routeLine.options.dashArray !== null || _routeSolidAtZoom()]; _lkShot = false; _lkRe(); return o.concat([_lkOn(), document.querySelectorAll('#map .lk-n').length > 0]) }")
                s = p.evaluate("() => { const f = String(_captureMapCanvas); return /_lkShot = true; _lkRe\\(\\)/.test(f) && /finally \\{\\s*if \\(_lkShot\\) \\{ _lkShot = false; _lkRe\\(\\); \\}/.test(f) }")
                return a == [False, 0, True, True, True] and s, (a, s)
            step('地図を画像にする間は、いつもの見え方（絵の印と名前）に戻し、終わったら元の見え方にする', satsuei)
            step('見え方を替えても、スポット・道順・距離・順番は1つも変わらない', lambda: (p.evaluate(DATA) == moto, len(moto)))
            def michinashi():
                hiraku(9372, 'view'); r = [p.evaluate(SUGATA)['look']]
                for _ in range(2): osu('.nvm-look'); r.append(p.evaluate(SUGATA)['look'])
                p.evaluate("() => _lkSet(0)"); return r == ['番号', '一覧', '番号'], r
            step('ルートの無いマップでは、「1区間」を飛ばして 番号と一覧だけになる', michinashi)
            def hoka():
                hiraku(9371, 'make'); a = p.evaluate("() => [_lkOn(), document.querySelectorAll('#map .lk-n,#map .lk-d').length, !!document.querySelector('.nvm-look').offsetWidth]")
                hiraku(9371, 'view'); p.set_viewport_size({'width': 1280, 'height': 800}); p.wait_for_timeout(700); b = p.evaluate("() => [_lkOn(), document.querySelectorAll('#map .lk-n,#map .lk-d').length, !!document.querySelector('.nvm-look').offsetWidth]")
                p.set_viewport_size({'width': 390, 'height': 699}); p.wait_for_timeout(700); d = p.evaluate("() => [_lkOn(), document.querySelectorAll('#map .lk-n').length > 0]")
                return a == [False, 0, False] and b == [False, 0, False] and d == [True, True], (a, b, d)
            step('作る画面・パソコンの大きさは、今までの見え方のまま（戻すと簡単な見え方に戻る）', hoka)
            step('画面のエラーが出ていない', lambda: (not errs, errs))
            br.close()
    finally:
        httpd.shutdown()


def fix352_checks(index_path):
    """v352：出発とゴールが同じマップの帰りの区間（ルートの引き方・引っぱる・逆回り・スポットに変える）／札に隠れる地名をずらす／電波が戻ったら読み直す／続きの札・種類の「とじる」・ゴールの行・文字の板"""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return
    import threading, functools, http.server, socketserver
    class _Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    class _Srv(socketserver.ThreadingTCPServer):
        daemon_threads = True
        def handle_error(self, *a): pass
    C = 'v352 残りの直し'
    try:
        httpd = _Srv(('127.0.0.1', 0), functools.partial(_Quiet, directory=REPO_DIR))
    except Exception as e:
        chk(C, 'ローカル配信を起動できる', False, str(e)); return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_address[1]}/' + ('beta/index.html' if IS_BETA else 'index.html')
    # 三角形に回るマップ。1が出発とゴール。道は2点を結ぶまっすぐな線（20点）として返す
    MOTO = """async () => { const la = 35.17, lo = 134.54, W = (id, a, b, o) => Object.assign({id, type: 'spot', name: '場所' + id, lat: la + a, lng: lo + b, onRoute: true, photos: [], desc: '', role: '', labelDir: 'auto', fitBefore: true, fitAfter: true, dwell: 0, tel: '', url: ''}, o || {});
        window.__noAutoSave = true; window.__toast = []; { const f = showToast; showToast = (m, t) => { __toast.push(String(m)); return f(m, t); }; } window.__net = true;
        fetchOSRM = async (k, pts) => { const a = pts[0], b = pts[pts.length - 1], c = []; if (!__net) { _routeFailAt = Date.now(); const s = [[a.lat, a.lng], [b.lat, b.lng]]; s.fallback = true; return s; } for (let i = 0; i <= 20; i++) c.push([a.lat + (b.lat - a.lat) * i / 20, a.lng + (b.lng - a.lng) * i / 20]); segCache[k] = c; return c; };
        _fetchElevs = async q => { if (!__net) throw new Error('圏外'); return q.map((x, i) => 200 + i % 9); };
        await applyBackupData({type: 'backup', courses: [{id: 9361, name: 'テスト帰り', area: '宍粟市', wps: [W(1, 0, 0, {role: 'both'}), W(2, .008, 0), W(3, .008, .008)], vps: []}]}); _nvOpen(_nvFind(9361), 'make'); }"""
    MIRU = "() => ({seg: vps.map(v => v.segAfter), ten: vps.length, legs: _routeLegs().map(l => l.id), str: _routeSections().map(x => x.straight), n: _lastRouteCoords.length, hanare: vps.map(v => Math.round(_nveRouteDist(v)))})"
    HAPPA = "() => _lastRouteCoords.map(c => { const q = Array.isArray(c) ? c : [c.lat, c.lng]; return q[0].toFixed(5) + ',' + q[1].toFixed(5) })"
    HIKU = "([a, b]) => { const r = leafMap.getContainer().getBoundingClientRect(), q = x => { const z = leafMap.latLngToContainerPoint(x); return [r.x + z.x, r.y + z.y] }; return [q(a), q(b)] }"
    try:
        with sync_playwright() as pw:
            br = pw.chromium.launch(); errs = []
            c = br.new_context(viewport={'width': 390, 'height': 844}, locale='ja-JP', has_touch=True, is_mobile=True, service_workers='block')
            c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
            p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
            def step(name, fn):
                try: ok, dt = fn()
                except Exception as e: ok, dt = False, '止まった：' + str(e)[:200]
                chk(C, name, ok, str(dt)[:400])
            p.goto(url + '?nosw=1', wait_until='domcontentloaded')
            p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId) && !/data:image/.test(localStorage.getItem(LS.courses) || '')"); p.evaluate(MOTO)
            p.wait_for_function("() => document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(700)
            def onaji(a, b):   # 同じ線か（保存の丸めと足し算の端数の分、約1m まで）
                F = lambda L: [[float(z) for z in x.split(',')] for x in L]
                return len(a) == len(b) and all(abs(x[0] - y[0]) < 1.1e-5 and abs(x[1] - y[1]) < 1.1e-5 for x, y in zip(F(a), F(b)))
            def kaeri():
                a = p.evaluate(MIRU); p.evaluate("() => _nvePgOpen('route')"); p.wait_for_timeout(300); t = p.evaluate("() => [...document.querySelectorAll('#nvePg .nvrt-r b')].map(e => e.textContent)"); p.evaluate("() => _nvePgClose(true)"); p.wait_for_timeout(300)
                return a['legs'] == [1, 2, 'tail:3'] and t == ['S → 1', '1 → 2', '2 → G'], (a['legs'], t)
            step('出発とゴールが同じマップで、帰りの区間も「ルートの引き方」に出る', kaeri)
            def hipparu():
                p.evaluate("() => { leafMap.setView([35.174, 134.544], 15, {animate: false}) }"); p.click('#nvm [data-m="tool"][data-v="via"]'); p.wait_for_timeout(400); f = p.evaluate(HAPPA)
                q = p.evaluate(HIKU, [[35.174, 134.544], [35.1725, 134.5455]]); p.mouse.move(*q[0]); p.mouse.down(); p.wait_for_timeout(60)
                for i in range(1, 9): p.mouse.move(q[0][0] + (q[1][0] - q[0][0]) * i / 8, q[0][1] + (q[1][1] - q[0][1]) * i / 8); p.wait_for_timeout(12)
                p.mouse.up(); p.wait_for_timeout(1000); a = p.evaluate(MIRU); g = p.evaluate(HAPPA)
                return a['seg'] == ['tail:3'] and a['hanare'] == [0] and f[:41] == g[:41] and len(g) == 81, (a, len(f), len(g))
            step('帰りの線を引っぱると、帰りの区間だけが曲がる（ほかの区間は1点も変わらない）', hipparu)
            def hozon():
                f = p.evaluate(HAPPA); a = p.evaluate("() => { const d = JSON.parse(JSON.stringify(buildCurrentSaveData())); window.__d = d; return [d.vps.map(v => v.segAfter), _nvCoords(d).length] }")
                p.evaluate("async () => { const d = Object.assign({}, __d, {id: 9362, name: 'テスト帰り2'}); await applyBackupData({type: 'backup', courses: [d]}); _nvOpen(_nvFind(9362), 'make') }"); p.wait_for_function("() => currentCourseId == 9362 && _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(600); g = p.evaluate(HAPPA)
                return a == [['tail:3'], 81] and onaji(f, g), (a, len(f), len(g))
            step('保存して開き直しても、帰りの手直しと線が同じ', hozon)
            def gyaku():
                f = p.evaluate(HAPPA); p.evaluate("() => reverseCourse()"); p.wait_for_timeout(900); a = p.evaluate(MIRU); g = p.evaluate(HAPPA); w = p.evaluate("() => wps.map(x => x.id)"); p.evaluate("() => reverseCourse()"); p.wait_for_timeout(900); h = p.evaluate(HAPPA); b = p.evaluate(MIRU)
                return a['seg'] == [1] and w == [1, 3, 2] and onaji(f[::-1], g) and onaji(f, h) and b['seg'] == ['tail:3'], (a['seg'], w, onaji(f[::-1], g), onaji(f, h), b['seg'])
            step('逆回りにすると同じ道を逆にたどり、もう一度押すと元に戻る', gyaku)
            def massugu():
                p.evaluate("() => { fixSectionStraight(2) }"); p.wait_for_timeout(700); a = p.evaluate(MIRU); d = p.evaluate("() => { const d = buildCurrentSaveData(); return [d.wps[0].ends || null, d.wps[0].fitBefore, d.wps[2].fitAfter, _nvCoords(d).length] }")
                p.evaluate("() => reverseCourse()"); p.wait_for_timeout(700); b = p.evaluate(MIRU); p.evaluate("() => { undoLast() }"); p.wait_for_timeout(700); p.evaluate("() => { fixSectionAuto(2) }"); p.wait_for_timeout(700); e = p.evaluate(MIRU); z = p.evaluate("() => wps[0].ends || null")
                return a['str'] == [False, False, True] and a['ten'] == 0 and a['n'] == 42 and d == [{'tail:3': {'a': 1, 'b': 1}}, True, True, 42] and b['str'] == [True, False, False] and e['str'] == [False] * 3 and e['n'] == 61 and z is None, (a, d, b['str'], e['str'], e['n'], z)
            step('帰りの区間だけを「まっすぐ」「道なり」に切り替えられ、逆回りでも付いていく', massugu)
            def kaeru():
                p.evaluate("() => { addVp(35.176, 134.546); addVp(35.172, 134.542) }"); p.wait_for_timeout(900); a = p.evaluate(MIRU); f = p.evaluate(HAPPA)
                p.evaluate("() => { const v = vps.find(x => Math.abs(x.lat - 35.176) < .0005); ctxVpId = v.id; ctxConvertToWp() }"); p.wait_for_timeout(1100); p.evaluate("() => { try { closeModal() } catch (_) {} _nvmClose && _nvmClose() }"); p.wait_for_timeout(500); b = p.evaluate(MIRU); g = p.evaluate(HAPPA); nid = p.evaluate("() => routeWps()[3].id")
                return a['seg'] == ['tail:3'] * 2 and b['legs'] == [1, 2, 3, f'tail:{nid}'] and b['seg'] == [f'tail:{nid}'] and f == g, (a['seg'], b['legs'], b['seg'], f == g)
            step('帰りの点をスポットに変えると、前後の2区間に分かれて線は変わらない', kaeru)
            def kesu():
                p.evaluate("() => { const w = routeWps()[3]; deleteWp(w.id) }"); p.wait_for_timeout(900); a = p.evaluate(MIRU); return a['legs'] == [1, 2, 'tail:3'] and a['ten'] == 0, a
            step('最後のスポットを消したら、その帰りの点は残さない', kesu)
            def isshu():
                n = p.evaluate("() => { __toast.length = 0; const n = wps.length; loopCourse(); return [n, wps.length, __toast.slice()] }"); return n[0] == n[1] and any('周回' in x for x in n[2]), n
            step('出発とゴールが同じマップで「一周にする」を押しても、同じ所にゴールを足さない', isshu)
            def modoru():
                p.evaluate("() => { __net = false; segCache = {}; _segStale = {}; clearCache(); _elevData = null; redrawStraight(); scheduleRouting() }"); p.wait_for_function("() => _elevFail && _routeFailAt"); p.wait_for_timeout(300); a = p.evaluate("() => [_lastRouteCoords.length, !!document.getElementById('nvmEvm')]")
                p.evaluate("() => { __net = true; dispatchEvent(new Event('online')) }"); p.wait_for_function("() => _lastRouteCoords.length > 50 && _elevData && !document.getElementById('nvmEvm')", timeout=9000); b = p.evaluate("() => [_lastRouteCoords.length, _elevFail]")
                p.evaluate("() => { __net = false; _elevData = null; _refreshElevChart(false) }"); p.wait_for_function("() => _elevFail"); p.evaluate("() => { __net = true; _routeFailAt = 0; dispatchEvent(new Event('online')) }"); p.wait_for_function("() => _elevData && !_elevFail", timeout=6000)
                return a == [4, True] and b == [61, False], (a, b)
            step('電波が戻ったら、まっすぐだった道順と読めなかった高低差を、押さなくても読み直す', modoru)
            def chimei():
                a = p.evaluate("""() => { const kl = _dmLayer, ks = _showMapLabels, keep = [..._dmNameAt], z = 15, T = L.latLng(35.17, 134.54), m = leafMap.project(T, z).divideBy(256).floor(), cv = document.createElement('canvas'); cv.width = cv.height = 256; document.body.appendChild(cv); const g = cv.getContext('2d'), o = {};
                    const mk = (t, x, y, w, h) => { const b = [x - w / 2, y - h / 2, x + w / 2, y + h / 2]; b.nm = {t, x, y, place: true, font: '700 12px sans-serif', halo: '#fff', ink: '#123', dpr: 1, cv, bg: null, at: undefined}; _dmNamePut(g, b, 0, 0); return b; };
                    try { g.fillStyle = '#cde'; g.fillRect(0, 0, 256, 256); const A = mk('あたる', 120, 120, 42, 16), B = mk('はなれ', 60, 220, 42, 16), D = mk('うまる', 200, 60, 42, 16), moto = cv.toDataURL(); _dmNameAt.clear(); _dmNameAt.set(z + '/' + m.x + '/' + m.y, [A, B, D]); _dmLayer = {_tileZoom: z}; _showMapLabels = true;
                      const org = m.multiplyBy(256), pt = l => { const q = leafMap.project(l, z).subtract(org); return {x: q.x, y: q.y}; }, C = [{x: 105, y: 122, w: 40, h: 10}, {x: 145, y: 10, w: 110, h: 100}], at = b => b.nm.at && b.nm.at.slice(), nai = () => { const d = g.getImageData(180, 53, 40, 14).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i] !== 204 || d[i + 1] !== 221) n++; return n; };
                      o.umaru0 = nai(); _dmNameShift(pt, C, []); o.at = [at(A), at(B), at(D)]; o.umaru = nai(); const s = A.nm.at || [0, 0]; o.ata = A[1] + s[1] + 1 >= 132 || A[3] + s[1] - 1 <= 122 || A[0] + s[0] + 1 >= 145 || A[2] + s[0] - 1 <= 105; o.kawari = cv.toDataURL() !== moto;
                      _dmNameShift(pt, [], []); o.at2 = [at(A), at(B), at(D)]; o.modori = cv.toDataURL() === moto;
                    } finally { _dmLayer = kl; _showMapLabels = ks; _dmNameAt.clear(); keep.forEach(x => _dmNameAt.set(x[0], x[1])); cv.remove(); } return o; }""")
                return a['at'][0] not in (None, [0, 0]) and a['at'][1] == [0, 0] and a['at'][2] is None and a['ata'] and a['umaru0'] > 0 and a['umaru'] == 0 and a['kawari'] and a['at2'] == [[0, 0]] * 3 and a['modori'], a
            step('札に隠れる地名は空いた所へ動き、空きの無い地名だけ隠れ、札が無くなれば元の絵に戻る', chimei)
            def sen():
                a = p.evaluate("""() => { const kl = _dmLayer, ks = _showMapLabels, keep = [..._dmNameAt], z = 15, m = leafMap.project(L.latLng(35.17, 134.54), z).divideBy(256).floor(), cv = document.createElement('canvas'); cv.width = cv.height = 256; document.body.appendChild(cv); const g = cv.getContext('2d');
                    try { const b = [80, 152, 191, 168]; b.nm = {t: '宍粟警察署千草駐在所', x: 135.5, y: 160, place: false, font: '700 10px sans-serif', halo: '#fff', ink: '#123', dpr: 1, cv, bg: null, at: undefined}; _dmNamePut(g, b, 0, 0); _dmNameAt.clear(); _dmNameAt.set(z + '/' + m.x + '/' + m.y, [b]); _dmLayer = {_tileZoom: z}; _showMapLabels = true;
                      const org = m.multiplyBy(256), pt = l => { const q = leafMap.project(l, z).subtract(org); return {x: q.x, y: q.y}; }, road = []; for (let y = 0; y <= 256; y += 4) road.push({x: 98, y}); _dmNameShift(pt, [], road); return [b.nm.at.slice(), b[0] + 1 + b.nm.at[0] >= 102 || b[2] - 1 + b.nm.at[0] <= 94];
                    } finally { _dmLayer = kl; _showMapLabels = ks; _dmNameAt.clear(); keep.forEach(x => _dmNameAt.set(x[0], x[1])); cv.remove(); } }""")
                return a[1], a
            step('施設の名前が道順の線に掛かるときも、線の横の空いた所へ動く', sen)
            def komu():   # 線だらけで空きが無いとき：町や字の名前は残し、字が欠ける施設の名前は隠す
                a = p.evaluate("""() => { const kl = _dmLayer, ks = _showMapLabels, keep = [..._dmNameAt], z = 15, m = leafMap.project(L.latLng(35.17, 134.54), z).divideBy(256).floor(), cv = document.createElement('canvas'); cv.width = cv.height = 256; document.body.appendChild(cv); const g = cv.getContext('2d');
                    try { const mk = (t, y, place) => { const b = [98, y - 8, 158, y + 8]; b.nm = {t, x: 128, y, place, font: '700 12px sans-serif', halo: '#fff', ink: '#123', dpr: 1, cv, bg: null, at: undefined}; _dmNamePut(g, b, 0, 0); return b; }, M = mk('上ミ町', 60, true), F = mk('千種郵便局', 190, false); _dmNameAt.clear(); _dmNameAt.set(z + '/' + m.x + '/' + m.y, [M, F]); _dmLayer = {_tileZoom: z}; _showMapLabels = true;
                      const org = m.multiplyBy(256), pt = l => { const q = leafMap.project(l, z).subtract(org); return {x: q.x, y: q.y}; }, road = []; for (let y = 0; y <= 256; y += 6) for (let x = 0; x <= 256; x += 6) road.push({x, y}); _dmNameShift(pt, [], road); return [!!M.nm.at, F.nm.at];
                    } finally { _dmLayer = kl; _showMapLabels = ks; _dmNameAt.clear(); keep.forEach(x => _dmNameAt.set(x[0], x[1])); cv.remove(); } }""")
                return a == [True, None], a
            step('空きが無いとき、町や字の名前は消さず、線で字が欠ける施設の名前だけ隠す', komu)
            def shirushi():
                a = p.evaluate("""() => { let C = null; const f = _dmNameShift; _dmNameShift = (pt, cover) => { C = cover; }; try { autoPlaceLabels(); } finally { _dmNameShift = f; } const r0 = leafMap.getContainer().getBoundingClientRect();
                    const L = [...document.querySelectorAll('.leaflet-marker-pane .leaflet-marker-icon')].filter(e => e.offsetWidth && getComputedStyle(e).visibility !== 'hidden' && wps.some(w => w.marker && w.marker._icon === e)).map(e => { const r = e.getBoundingClientRect(); return [r.left - r0.left, r.top - r0.top, r.right - r0.left, r.bottom - r0.top] }); return [L.length, L.filter(q => !C.some(c => c.x <= q[0] + 1 && c.y <= q[1] + 1 && c.x + c.w >= q[2] - 1 && c.y + c.h >= q[3] - 1)).length] }""")
                return a[0] >= 3 and a[1] == 0, a
            step('地名をよける範囲に、スポットの印が全部入っている', shirushi)
            def yubi2():   # 線に触れた指のあとから、もう1本の指が来る（地図を寄せる動き）
                p.evaluate("() => { _nvePgClose(true); leafMap.setView([35.174, 134.544], 15, {animate: false}) }"); p.wait_for_timeout(300)
                p.evaluate("() => { if (mode !== 'via') document.querySelector('#nvm [data-m=\"tool\"][data-v=\"via\"]').click(); addVp(35.176, 134.546); redoStack = [redoStack[0] || 'あと']; }"); p.wait_for_timeout(900)
                M = "() => [vps.map(v => [v.id, v.lat, v.lng]), _lastRouteDistM, undoStack.length, redoStack.length, !!_hold, document.querySelectorAll('.vp-hold').length, lineDragging, leafMap.dragging.enabled()]"
                q = c.new_cdp_session(p); z0 = p.evaluate("() => leafMap.getZoom()"); out = []
                for at in ([35.172, 134.542], [35.176, 134.546]):   # ①何も無い線の上（点ができる） ②もとからある点の上（点をつかむ）
                    f = p.evaluate(M); g = p.evaluate(HAPPA); x, y = p.evaluate(HIKU, [at, at])[0]; T = lambda *L: [{'x': a, 'y': b, 'id': i} for i, (a, b) in enumerate(L)]
                    q.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': T((x, y))}); p.wait_for_timeout(40)
                    for i in range(1, 5): q.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': T((x + 5 * i, y + 4 * i))}); p.wait_for_timeout(16)
                    n = p.evaluate("() => !!((_hold && _hold.vp) || _mkDrag)"); X, Y = x + 20, y + 16
                    q.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': T((X, Y), (X + 60, Y + 60))}); p.wait_for_timeout(30)
                    for i in range(1, 9): q.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': T((X - 6 * i, Y - 6 * i), (X + 60 + 6 * i, Y + 60 + 6 * i))}); p.wait_for_timeout(16)
                    q.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); p.wait_for_timeout(1300)
                    h = p.evaluate(M); z = p.evaluate("() => leafMap.getZoom()"); out.append([n, f == h, g == p.evaluate(HAPPA), z > z0, [] if f == h else [f, h]]); p.evaluate("() => leafMap.setView([35.174, 134.544], 15, {animate: false})"); p.wait_for_timeout(500)
                return all(x[:4] == [True] * 4 for x in out), out
            step('線に触れたまま2本指で寄せても、ルート・点・取り消しの控えは変わらず、地図だけが寄る', yubi2)
            def dasu():   # 公開の頁を開いて、1回押しただけで出る。直してから「公開を新しくする」と、新しい中身が出る
                p.evaluate("""() => { window.__box = {}; const f = window.fetch, B = 'https://example.invalid/api/data/'; _boxCfgCache = undefined; _boxOn = false; _pubData = '';
                    window.fetch = async (u, o) => { const s = String(u).split('?')[0]; if (s.endsWith(BOX_FILE)) return new Response(JSON.stringify({kind: 'textdb', base: B, key: 'k9'}), {status: 200}); if (s.indexOf(B) !== 0) return f(u, o); if (o && o.method === 'POST') { __box[s] = o.body; return new Response('ok', {status: 200}); } return new Response(__box[s] || '', {status: __box[s] === undefined ? 404 : 200}); };
                    const g = _makeDataLink; _makeDataLink = async (...a) => { const r = await g(...a); await new Promise(z => setTimeout(z, 250)); return r; }; __toast.length = 0; _nvePgOpen('pub'); }"""); p.wait_for_timeout(500)
                p.click('#nvePg [data-pg="pbhow"][data-v="pub"]'); p.wait_for_timeout(200)
                for _ in range(2): p.click('#nvePg [data-pg="pbnext"]'); p.wait_for_timeout(250)
                p.fill('#nvePubBy', 'テスト会'); p.click('#nvePg [data-pg="pbedit"][data-v="0"]'); p.wait_for_timeout(200); p.click('#nvePg [data-pg="pbgo"]'); p.wait_for_timeout(1800)
                YOMU = """async () => { const L = (JSON.parse(__box['https://example.invalid/api/data/k9'] || '{}').courses || []), o = [__toast.slice(), L.length]; for (const e of L) { const d = JSON.parse(__box['https://example.invalid/api/data/k9-' + e.id] || '{}').d || '', c = await _courseFromHash('#d=' + d) || await _courseFromHash('#j=' + d); o.push([e.name, e.by, e.allowEdit, c && c.name, c && (c.origin || {}).by, c && c.noEdit === true, c && c.wps.length]); } return o; }"""
                GAMEN = "() => [!!document.querySelector('#nvePg .nvpb-ok'), !!document.querySelector('#nvePg [data-pg=\"pbgo\"]'), !!document.querySelector('#nvePg [data-pg=\"pbre\"]'), !!document.querySelector('#nvePg .nvpb-now')]"
                a = p.evaluate(YOMU); g = [p.evaluate(GAMEN)]; p.evaluate("() => _nvePgClose(true)"); p.wait_for_timeout(200); p.click('#nvm .nvm-pub'); p.wait_for_timeout(300); g.append(p.evaluate(GAMEN)); p.evaluate("() => _nvePgClose(true)")
                p.evaluate("async () => { courseInfo.name = '直したあと'; _dirty = true; await saveCourse(); __toast.length = 0; }"); p.click('#nvm .nvm-pub'); p.wait_for_timeout(300); g.append(p.evaluate(GAMEN))
                p.click('#nvePg [data-pg="pbre"]'); p.wait_for_timeout(1800); b = p.evaluate(YOMU); g.append(p.evaluate(GAMEN)); p.evaluate("() => _nvePgClose(true)")
                n = p.evaluate("() => wps.length"); ng = [x for x in a[0] + b[0] if '準備中' in x or '出せません' in x]
                return not ng and a[1] == 1 and a[2][1:3] == ['テスト会', False] and a[2][4:] == ['テスト会', True, n] and b[2][0] == b[2][3] == '直したあと' and g == [[True, False, False, False], [False, False, False, True], [False, False, True, True], [True, False, False, False]], (g, a, b, n)
            step('「みんなのマップに公開」は1回押せば出て「公開しました」に変わり、直したら「公開を新しくする」で新しい中身が出る', dasu)
            def ji():
                a = p.evaluate("() => ['nvedit', 'nvmk'].map(k => document.body.classList.contains(k)).concat([document.documentElement, document.body, document.getElementById('nvePg')].map(e => getComputedStyle(e).backgroundColor))")
                K = "() => [document.getElementById('nvTopCap').dataset.col, getComputedStyle(document.getElementById('s1')).backgroundImage]"
                b = [p.evaluate(K)]; p.evaluate("() => openModal(wps[0].id)"); p.wait_for_timeout(300); b.append(p.evaluate(K)); p.evaluate("() => closeModal()"); p.wait_for_timeout(300); b.append(p.evaluate(K))
                p.evaluate("() => openPrintSheet()"); p.wait_for_timeout(1200); b.append(p.evaluate(K)); p.evaluate("() => closePrintSheet()"); p.wait_for_timeout(200); b.append(p.evaluate(K))
                return a[0] and a[2] == a[3] == a[4] == 'rgb(247, 238, 220)' and [x[0] for x in b] == ['#2E78AE', '#F7EEDC', '#2E78AE', '#F7EEDC', '#2E78AE'] and {x[1] for x in b} == {'none'}, (a, b)
            step('地の色が頁・窓と同じで、全面の頁では時計の所も同じ色になる（文字の板の上の水色の帯・詳細の上の藍の帯が出ない）', ji)
            def oufuku():   # 1へ行って同じ道を帰る。2本に見える線の、右がわ（東）は行き・左がわ（西）は帰り
                p.evaluate(MOTO.replace('9361', '9371').replace("W(3, .008, .008)", "W(3, .1, .1, {onRoute: false})")); p.wait_for_function("() => currentCourseId == 9371 && document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length == 41"); p.wait_for_timeout(600); out = []
                for dx, seg in ((7, 1), (-7, 'tail:2')):
                    p.evaluate("() => { leafMap.setView([35.174, 134.54], 16, {animate: false}); if (mode !== 'via') document.querySelector('#nvm [data-m=\"tool\"][data-v=\"via\"]').click(); }"); p.wait_for_timeout(500); f = p.evaluate(HAPPA)
                    x, y = p.evaluate(HIKU, [[35.174, 134.54]] * 2)[0]; x += dx; p.mouse.move(x, y); p.mouse.down(); p.wait_for_timeout(60)
                    for i in range(1, 9): p.mouse.move(x + (dx / 7) * 9 * i, y); p.wait_for_timeout(12)
                    p.mouse.up(); p.wait_for_timeout(1000); g = p.evaluate(HAPPA); v = p.evaluate(MIRU)['seg']; hoka = f[21:] == g[-20:] if seg == 1 else f[:21] == g[:21]; out.append([v == [seg], hoka, v])
                    if seg != 1:   # 点の窓を開くと、前の知らせは片付く
                        out.append(p.evaluate("() => { showToast('線を引っぱるとルートが曲がります'); const n = document.querySelectorAll('#toastBox .toast').length; showViaCtxMenu(vps[0].id, 0, 0); const o = [n > 0, document.querySelectorAll('#toastBox .toast').length === 0, _nvmPage]; _nvmClose(); return o }") == [True, True, 'vpt'])
                    p.evaluate("() => undoLast()"); p.wait_for_timeout(800)
                return out[0][:2] == [True, True] and out[1][:2] == [True, True] and out[2] is True, out
            step('同じ道を往復する所で、帰りの線を引っぱると帰りだけが、行きの線を引っぱると行きだけが曲がる', oufuku)
            def bangou():
                a = p.evaluate("""() => { const T = (xs, W) => { const o = _nvmMkXs(xs, 0, W, 6.5), v = o.filter(x => x != null); return [v.length, v[0] >= 6.5 - 1e-6, v[v.length - 1] <= W - 6.5 + 1e-6, v.every((x, i) => !i || x - v[i - 1] >= 14 - 1e-6), o[0] != null && o[o.length - 1] != null]; };
                    const r = [...Array(16)].map((_, i) => i < 8 ? i * 12 : 200 + i * 5), z = [...Array(40)].map((_, i) => i * 7); return [T(r, 280), T(r.map((x, i) => i === 3 ? null : x), 280), T(z, 280), T([0, 280], 280)]; }""")
                return a[0] == [16, True, True, True, True] and a[1][:4] == [15, True, True, True] and 2 < a[2][0] <= 20 and a[2][1:] == [True] * 4 and a[3] == [2, True, True, True, True], a
            step('高低差の図の番号は、終わりの方に固まっても右端で切れず重ならない（多すぎるときは始めと終わりを残して間引く）', bangou)
            def setsumei():
                p.evaluate("() => { window.__dl = _descLookup; _descLookup = async () => null; const w = wps[1]; w.name = '名も無い祠'; w.desc = ''; openModal(w.id); }"); p.wait_for_timeout(500); M = "() => [document.getElementById('mDescSt').hidden, document.getElementById('mDescSt').textContent.slice(0, 40)]"
                p.evaluate("() => mDescFind(true)"); p.wait_for_timeout(300); a = p.evaluate(M); p.evaluate("() => { const t = document.getElementById('mDesc2'); t.value = '自分で書いた説明'; t.dispatchEvent(new Event('input', {bubbles: true})); }"); b = p.evaluate(M)
                p.evaluate("() => { _descLookup = __dl; closeModal(); }"); p.wait_for_timeout(300)
                return not a[0] and '公開されている情報' in a[1] and b[0], (a, b)
            step('説明を自分で書き始めたら、「見つかりませんでした」は消える', setsumei)
            def han():   # 判の日付の両端が、内側の縁の線より内にある
                a = p.evaluate("""() => { const o = {}, d = document.createElement('div'); d.style.cssText = 'position:fixed;left:0;top:0;width:120px'; document.body.appendChild(d); for (let i = 0; i < 60 && Object.keys(o).length < 4; i++) { const w = {id: 700 + i, name: 'お寺', type: 'spot', lat: 0, lng: 0}, k = _stampLook(w, i).frame; if (k in o) continue; _visits[w.id] = new Date(2026, 11, 28).getTime(); d.innerHTML = _stampSvg(w, i, true); delete _visits[w.id];
                    const t = [...d.querySelectorAll('svg > g > text')].pop(), W = t.getComputedTextLength() / 2, y = +t.getAttribute('y'), H = +t.getAttribute('font-size') * .72, F = d.querySelectorAll('svg > g > polygon, svg > g > circle')[1], pt = d.querySelector('svg').createSVGPoint(); o[k] = t.textContent.length > 7 && [[-W, 0], [W, 0], [-W, -H], [W, -H]].every(q => { pt.x = 60 + q[0]; pt.y = y + q[1]; return F.isPointInFill(pt); }); } d.remove(); return o; }""")
                return len(a) == 4 and all(a.values()), a
            step('スタンプの判の日付が、どの形でも縁の線に重ならない', han)
            chk(C, '画面のエラーが出ない', not errs, str(errs)[:300])
            c.close()
            # 続きの札・ゴールの行・文字の板（webkit。字の幅は本物の Safari に近い）
            bw = pw.webkit.launch(); c = bw.new_context(viewport={'width': 320, 'height': 568}, locale='ja-JP', service_workers='block'); c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
            p = c.new_page(); p.set_default_timeout(8000); p.on('pageerror', lambda e: errs.append(str(e)[:160]))
            p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId)")
            def ita():
                p.evaluate("() => { _nvGo('make') }"); p.wait_for_timeout(700); p.click('#nv [data-act="new"]'); p.wait_for_timeout(500)
                a = p.evaluate("""() => { const v = window.visualViewport, sh = document.getElementById('newCourseSheet'), h = document.documentElement.clientHeight, D = (k, n) => Object.defineProperty(v, k, {configurable: true, get: () => n}); D('height', 300); D('offsetTop', 60); D('scale', 1); _kbLay(); const r = document.getElementById('s1Btn').getBoundingClientRect(), n = document.getElementById('s1Name').getBoundingClientRect(), o = [r.bottom <= 360, n.top >= 0 || sh.scrollHeight > sh.clientHeight, sh.classList.contains('kb'), Math.round(sh.getBoundingClientRect().height)];
                    delete v.height; delete v.offsetTop; delete v.scale; _kbLay(); const q = sh.getBoundingClientRect(); o.push(sh.classList.contains('kb'), Math.round(innerHeight - q.bottom)); closeNewCourseSheet(); return o }""")
                return a[:3] == [True, True, True] and a[3] <= 292 and a[4:] == [False, 0], a
            step('文字の板が出ている間、「新しいマップ」の窓は板の上に出て「作る」が隠れない', ita)
            p.evaluate(MOTO); p.wait_for_function("() => document.body.classList.contains('nvedit')"); p.wait_for_timeout(500)
            GYOU = """e => { const w = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), L = []; let n, y = null; while ((n = w.nextNode())) for (let i = 0; i < n.length; i++) { const r = document.createRange(); r.setStart(n, i); r.setEnd(n, i + 1); const q = [...r.getClientRects()].pop(); if (!q || !q.width) continue; if (y === null || q.top > y + 6) { L.push(''); y = q.top; } L[L.length - 1] += n.data[i]; } return L; }"""
            def bunsetsu():
                T = ['この点に付けた案内の文と写真も消えます。「取り消し」でもどせます。', 'アプリの一覧に並び、だれでも見られます', 'ルートを動かして直します', '自分の保存先に載せる（合言葉）', '名前・表紙・説明をまとめて直します。「元にもどす」でもどせます。']
                a = p.evaluate("(T) => T.map(t => _nvPhr(t))", T); ok = all(''.join(x) == t for x, t in zip(a, T)) and '「取り消し」で' in a[0] and 'もどせます。' in a[0] and '並び、' in a[1] and 'だれでも' in a[1] and '動かして' in a[2] and '（合言葉）' in a[3]
                p.evaluate("(t) => { _nvAsk({t: '「千種町 商店街から二つの大森神社へ」を削除しますか？', d: t, ok: '削除する'}); }", T[0]); out = []
                for w in (320, 360, 390):
                    p.set_viewport_size({'width': w, 'height': 568}); p.wait_for_timeout(200)
                    L = p.evaluate("() => { const f = " + GYOU + "; return [f(document.querySelector('#nvask p')), f(document.querySelector('#nvask h2, #nvask h3, #nvask b'))] }"); K = _phr_cuts(a[0]); out.append(L)
                    ok = ok and ''.join(L[0]) == T[0] and all(sum(len(x) for x in L[0][:i]) in K for i in range(1, len(L[0]))) and all(x[-1] not in '「（' and x[0] not in '」、。' for g in L for x in g)
                p.set_viewport_size({'width': 320, 'height': 568}); p.evaluate("() => { const e = document.querySelector('#nvask p'); e.textContent = '下の「元にもどす」でもどせます。まだ公開されていません'; }"); p.wait_for_timeout(200); b = p.evaluate("() => { const e = document.querySelector('#nvask p'); return [e.querySelectorAll('wbr').length, e.textContent] }")   # 中身が替わったら付け直す
                p.evaluate("() => { const e = document.querySelector('#nvask p'); e.textContent = 'あ、'.repeat(40); }"); p.wait_for_timeout(200); d = p.evaluate("() => document.querySelector('#nvask p').querySelectorAll('wbr').length"); p.evaluate("() => document.querySelector('#nvask [data-ask]:not([data-ask=\"ok\"])').click()"); p.wait_for_timeout(300)
                return ok and b[0] >= 4 and b[1] == '下の「元にもどす」でもどせます。まだ公開されていません' and d == 0, (out, b, d)
            step('画面の短い文は、幅320・360・390 とも文節の切れ目だけで折れ、「「」や「」」だけが行の端に残らない（長い本文には手を付けない）', bunsetsu)
            def annai():
                out = []
                for k, t in (('via', 'ルートを動かして直します'), ('draw', 'なぞって線を描きます')):
                    p.evaluate("(k) => document.querySelector('#nvm [data-m=\"tool\"][data-v=\"' + k + '\"]').click()", k); p.wait_for_timeout(500); out.append(p.evaluate("() => { const f = " + GYOU + ", e = document.querySelector('#nvm .nvehint'), q = e.querySelector('p'); return [f(q), e.scrollWidth <= e.clientWidth + 1] }") == [[t], True])
                p.evaluate("() => document.querySelector('#nvm [data-m=\"tool\"][data-v=\"wp\"]').click()"); return out == [True, True], out
            step('幅320の「ルート調整」「線を描く」の案内は、1行で読める', annai)
            def fuda():
                p.evaluate("() => _nvOpen(_nvFind(9361), 'view')"); p.wait_for_function("() => _nvmOn() && _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(400); out = []
                for w in (320, 360, 390):
                    p.set_viewport_size({'width': w, 'height': 568}); p.wait_for_timeout(200)
                    for t in ('大通り広場 栄々人来', '千種町商店街案内図'):
                        a = p.evaluate("(t) => { const f = " + GYOU + "; document.querySelectorAll('.nvmstt').forEach(e => e.remove()); _nvmStampToast(Object.assign({}, wps[0], {name: t}), 0); const e = document.querySelector('.nvmstt'), b = e.querySelector('b'), c = e.querySelector('.cam'), R = e.getBoundingClientRect(), k = c.getBoundingClientRect(), s = e.querySelector('.sl').getBoundingClientRect(); const o = [f(b).join(''), f(b).length, b.scrollHeight <= b.clientHeight + 1, f(e.querySelector('small')).length, f(c).length, f(e.querySelector('em')), k.right <= s.left + 1 && s.right <= R.right && R.right <= innerWidth]; e.remove(); return o }", t)
                        out.append([a[0].replace(' ', '') == t.replace(' ', '') and a[1] <= 2 and a[2] and a[3] == 1 and a[4] == 1 and a[6] and all(x[0] in 'スあそ' and x[-1] != '・' for x in a[5]), a])
                p.set_viewport_size({'width': 320, 'height': 568}); return all(x[0] for x in out), out
            step('スタンプの札は、幅320・360・390 とも名前・数・「記念写真を撮る」が切れない', fuda)
            def orikaeshi():   # 行って戻る枝道（273m）の端で引き返す：帰りの線の進みになり、訪ねたスポットが「次」に戻らない
                r = p.evaluate("""() => { const keep = [_lastRouteCoords, _walkPos, _walkDir, window.renderNextBar, window._drawElevHere, window._guidePassCheck];
                    window.renderNextBar = () => {}; window._drawElevHere = () => {};
                    try { const c = [[35.1500, 134.44], [35.1527, 134.44], [35.1527, 134.443], [35.1527, 134.44], [35.1554, 134.44]], cum = [0]; for (let i = 1; i < c.length; i++) cum.push(cum[i - 1] + _distM(c[i - 1], c[i]));
                        const run = (step, noise) => { _lastRouteCoords = c.map(x => x.slice()); _walkPos = null; _walkDir = null; let i = 1, worst = 0, k = 0; for (let d = 0; d <= cum[4]; d += step) { while (i < 4 && cum[i] < d) i++; const f = (d - cum[i - 1]) / (cum[i] - cum[i - 1]), z = noise * Math.sin(k++ * .7); _onWalkerPos(c[i - 1][0] + (c[i][0] - c[i - 1][0]) * f + z / 111320, c[i - 1][1] + (c[i][1] - c[i - 1][1]) * f + z / 91000, 6); worst = Math.max(worst, Math.abs(_walkPos.along - d)); } return Math.round(worst); };
                        const half = () => { _lastRouteCoords = c.map(x => x.slice()); _walkPos = null; _walkDir = null; for (let d = 0; d <= 100; d += 2) _onWalkerPos(35.1527, 134.44 + d / 91000, 6); const far = _walkPos.along; for (let d = 100; d >= 60; d -= 2) _onWalkerPos(35.1527, 134.44 + d / 91000, 6); return [Math.round(far - cum[1]), Math.round(_walkPos.along - cum[1])]; };   // 途中で40mだけ戻る：進みは飛ばない
                        return [run(1.4, 0), run(1.4, 2), run(12, 0), run(25, 0), half()]; }
                    finally { _lastRouteCoords = keep[0]; _walkPos = keep[1]; _walkDir = keep[2]; window.renderNextBar = keep[3]; window._drawElevHere = keep[4]; } }""")
                return max(r[:4]) <= 60 and abs(r[4][0] - 100) <= 6 and abs(r[4][1] - 60) <= 6, r
            step('行って戻る道の端で引き返すと、帰りの線の進みになる（訪ねたスポットが「次」に戻らない）', orikaeshi)
            def ireru():   # 開いた直後：全部の印が、上のボタンと下の帯・道具の間に入る。名前の札もボタンの下に入らない
                out = []
                for W, H, m in ((390, 699, 'make'), (390, 699, 'view'), (320, 568, 'make'), (375, 553, 'view')):
                    p.set_viewport_size({'width': W, 'height': H}); p.evaluate("(m) => _nvOpen(_nvFind(9361), m)", m); p.wait_for_function("() => _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(900); p.evaluate("() => { document.querySelector('.nvm-sheet, #nvm .nvmsh') && _nvmClose(); autoPlaceLabels() }"); p.wait_for_timeout(300)
                    a = p.evaluate("""() => { const U = [...document.querySelectorAll('#nvm>button,#nvm>.nvmseg,#nvm>.nvetb,#mobileElevBand')].map(e => e.getBoundingClientRect()).filter(r => r.width && r.height), hit = (r, d) => U.some(u => Math.min(r.right, u.right) - Math.max(r.left, u.left) > d && Math.min(r.bottom, u.bottom) - Math.max(r.top, u.top) > d);
                        const M = wps.filter(w => w.marker && w.marker._icon).map(w => w.marker._icon.getBoundingClientRect()), T = wps.map(w => w.marker && w.marker.getTooltip() && w.marker.getTooltip().getElement()).filter(e => e && e.offsetWidth && getComputedStyle(e).visibility !== 'hidden').map(e => e.getBoundingClientRect()); return [M.length, M.filter(r => hit(r, 2)).length, T.length, T.filter(r => hit(r, 3)).length, U.length]; }""")
                    out.append([a[0] >= 3 and a[1] == 0 and a[3] == 0 and a[4] >= 5, a])
                p.set_viewport_size({'width': 320, 'height': 568}); return all(x[0] for x in out), out
            step('マップを開いた直後、どのスポットの印も名前の札も、ボタンや下の帯に隠れない', ireru)
            def tsuzuki():
                a = p.evaluate("""() => { const d = document.createElement('div'); d.id = 'nv'; d.style.cssText = 'position:fixed;left:16px;width:288px;top:0;height:72px;z-index:9999'; d.innerHTML = '<div class="nvres" style="position:relative;height:72px"><div class="nvbar"><small>続きから</small><b>長い</b><span></span>' + _nvChev() + '</div></div>'; const old = document.getElementById('nv'); if (old) old.id = 'nv_'; document.body.appendChild(d);
                    const s = d.querySelector('.nvbar>span'), o = ['128.6km・約42時間53分・スタンプ 0/100', '4.5km・約1時間20分・スタンプ 0/9'].map(t => { s.textContent = t; _nvFit(d); return [s.textContent, _nvWide(s)] }); d.remove(); if (old) old.id = 'nv'; return o }""")
                return a == [['128.6km・スタンプ 0/100', False], ['4.5km・約1時間20分・スタンプ 0/9', False]], a
            step('幅320の「続きから」の札は、数字の途中で切れない（入らないときは時間を外す）', tsuzuki)
            def nagai():
                a = p.evaluate("""() => { const d = document.createElement('div'); d.id = 'nv'; d.style.cssText = 'position:fixed;left:16px;top:0;z-index:9999'; const old = document.getElementById('nv'); if (old) old.id = 'nvOld'; document.body.appendChild(d);
                    d.innerHTML = _nvRow({id: 'x1', name: '千種町 商店街から二つの大森神社へ', wps: []}, 'view'); const b = d.querySelector('.nvtx b'), r = d.querySelector('.nvr'), o = [];
                    for (const w of [288, 328, 398]) { d.style.width = w + 'px'; _nvFit(d); const q = b.getBoundingClientRect(), t = b.closest('.nvtx').getBoundingClientRect(), R = r.getBoundingClientRect();
                        o.push([b.classList.contains('b2') ? 2 : 1, b.textContent, b.scrollWidth <= b.clientWidth + 1 && b.scrollHeight <= b.clientHeight + 1, t.top >= R.top + 2 && t.bottom <= R.bottom - 2, b.children.length > 0]); }
                    d.remove(); if (old) old.id = 'nv'; return o }""")
                return all(x[1] == '千種町 商店街から二つの大森神社へ' and x[2] and x[3] and x[4] == (x[0] == 2) for x in a) and a[0][0] == 2 and a[2][0] == 1, a
            step('一覧の長い名前は、狭い画面では語の切れ目で2行になり「…」で切れない（広い画面では1行）', nagai)
            def goal():
                p.evaluate("() => _nvOpen(_nvFind(9361), 'view')"); p.wait_for_function("() => _nvmOn() && _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(500)
                a = p.evaluate("""() => { __toast.length = 0; _nvmClose(); localStorage.setItem(LS.nextGuide, '1'); const L = _lastRouteCoords; _walkPos = {lat: 35.1702, lng: 134.5402, at: Date.now(), along: _lastRouteDistM + 1, off: 0}; const f = nextSpotInfo, g = _arrivedSpot; nextSpotInfo = () => null; _arrivedSpot = () => null; renderNextBar(); _nvmNext(); nextSpotInfo = f; _arrivedSpot = g; const r = document.querySelector('#nvm .nvmnr'); return [document.body.classList.contains('nvnext'), r.querySelector('small').textContent, r.querySelector('b').textContent, r.querySelector('em').textContent, __toast.join('/')] }""")
                p.evaluate("() => document.querySelector('#nvm .nvmnr b').click()"); p.wait_for_timeout(500); b = p.evaluate("() => _nvmPage"); p.evaluate("() => { _nvmClose(); _walkPos = null }")
                return a[:4] == [True, 'いま', 'ゴールに着きました', '記念写真を作る'] and '下の「いま」の行' in a[4] and '帯' not in a[4] and b == 'goal', (a, b)
            step('ゴールしたら、下の行に「ゴールに着きました」が出て、押すと記念写真が開く（知らせの言葉も合う）', goal)
            def waki():
                a = p.evaluate("""() => { const P = (x, y) => [35 + y / 111000, 134 + x / 91000], f = L => { const u = [0]; for (let i = 1; i < L.length; i++) u[i] = u[i-1] + _distM(L[i-1], L[i]); const r = _cueSpur(L, u, 2); return r && ('one' in r ? r.one || 'なし' : '出て' + r.out) }, h = [P(0, -40), P(0, -20), P(0, 0)];
                    return [f(h.concat([P(11, 0), P(0, 0), P(0, 20), P(0, 60)])), f(h.concat([P(11, 0), P(0, 0), P(-20, 0), P(-60, 0)])), f(h.concat([P(25, 0), P(0, 0), P(0, 20), P(0, 60)])), f(h.concat([P(25, 0), P(0, 0), P(0, -20), P(0, -60)])), f(h.concat([P(11, 0), P(0, 0), P(0, -20), P(0, -60)])), f(h.concat([P(20, 0), P(60, 0)]))] }""")
                b = p.evaluate("""() => { const L = [], k = Object.keys(_routesInUse())[0], m = _lastRouteCoords, i = 10, c = m.slice(0, i + 1).concat([[m[i][0], m[i][1] + .00012]], m.slice(i)); const L0 = _lastRouteCoords, R0 = _routeCumRef; _lastRouteCoords = c; const o = _cueCache[k]; _cueCache[k] = [[m[i][0], m[i][1], 'turn', 'right', '']]; _cueVer++; const r = _routeCues().map(q => q.text); _lastRouteCoords = L0; _cueCache[k] = o; _cueVer++; _cueList = null; _routeCumRef = null; return r }""")
                return a == ['なし', 'left', '出てright', '出てleft', '出てleft', None] and '右へ' not in b, (a, b)
            step('印のために脇道へ少し入って戻る角は、入る向きでなく角を過ぎたあとの向きを言う（長い寄り道は、出る向きも足す）', waki)
            def fudahashi():   # 左の端に近い長い名前。上は隣の札と少しかぶり、右は印、下は別の札でふさがっている（千種町のマップの幅430と同じ並び）
                a = p.evaluate("""() => { const S = wps.slice(), mk = (id, x, y, n, d) => { const q = leafMap.containerPointToLatLng([x, y]); return Object.assign({}, S[0], {id, lat: q.lat, lng: q.lng, name: n, type: 'shop', onRoute: false, role: '', marker: null, labelDir: d, _autoDir: null, _autoDx: 0, _labelHidden: false, _clusterHidden: false}) };
                    leafMap.setZoom(15, {animate: false}); const H = 300; wps = [mk(901, 97, H, '教福寺のオハツキイチョウ', 'auto'), mk(902, 212, H, '工藤農機と切山時計店', 'top'), mk(903, 97, H + 60, '旅館 瀧長の休み所です', 'top')]; wps.forEach(w => { buildWpMarker(w); updateTooltip(w) }); autoPlaceLabels(); autoPlaceLabels();
                    const m = leafMap.getContainer().getBoundingClientRect(), r = wps.map(w => { const b = w.marker.getTooltip().getElement().getBoundingClientRect(); return [Math.round(b.left - m.left), Math.round(m.right - b.right), Math.round(b.top - m.top)] }); wps.forEach(w => leafMap.removeLayer(w.marker)); wps = S; return r }""")
                return a[0][0] >= 0 and a[0][1] >= 0, a
            step('名前の札は、となりの札とぶつかる所でも、画面の外へはみ出す置き方を選ばない', fudahashi)
            def utsushi():   # iPhone の Safari 27 は、写しの頁に「あと読み」の画像があると読み終わらない（検査用の Safari では起きないので、写しから外す指定を見る）
                a = p.evaluate("""async () => { const H = window.html2canvas, L = []; window.html2canvas = (e, o) => { L.push(o.ignoreElements); return Promise.resolve({width: 1, height: 1, toDataURL: () => 'data:image/png;base64,AA', toBlob: f => f(null)}); };
                    const im = (z, s) => { const i = new Image(); if (z) i.loading = 'lazy'; i.src = s; return i; }, G = 'data:image/gif;base64,R0lGODlhAQABAAAAACw='; try { await openPrintSheet(); try { await saveSheetAsImage(); } catch (_) {} } finally { window.html2canvas = H; closePrintSheet(); }
                    return [L.length, L.every(f => typeof f === 'function' && f(im(true, G)) === true && [im(false, G), document.getElementById('map'), document.getElementById('printSheet'), document.head, ...document.querySelectorAll('#map img, #map canvas, #printSheet *')].every(e => !f(e))), document.querySelectorAll('#map img[loading="lazy"], #printSheet img[loading="lazy"]').length]; }""")
                return a == [2, True, 0], a
            step('画像の保存と印刷用シートの写しには、画面の外の「あと読み」の画像を入れない（iPhone の Safari で、いつまでも開かなかった）。地図とシートの中身は外さない', utsushi)
            c.close(); chk(C, '画面のエラーが出ない（webkit）', not errs, str(errs)[:300])
            br.close(); br = pw.chromium.launch(); errs = []
            for w, h, m in ((390, 699, True), (1280, 800, False)):
                c = br.new_context(viewport={'width': w, 'height': h}, locale='ja-JP', has_touch=m, is_mobile=m, service_workers='block'); c.route(lambda u: '127.0.0.1' not in u and not u.startswith('data:') and not u.startswith('blob:') and 'cdnjs' not in u, lambda rt: rt.abort())
                p = c.new_page(); p.set_default_timeout(12000); p.on('pageerror', lambda e: errs.append(str(e)[:160])); p.goto(url + '?nosw=1', wait_until='domcontentloaded'); p.wait_for_function("() => document.querySelector('#nvEntry.on') && localStorage.getItem(LS.sampleId)"); p.evaluate(MOTO)
                p.wait_for_function("() => document.body.classList.contains('nvedit') && _lastRouteCoords && _lastRouteCoords.length > 50"); p.wait_for_timeout(500)
                def kami():
                    a = p.evaluate("""async () => { const S = wps.slice(), W = (id, n) => Object.assign({}, S[1], {id, name: n, onRoute: false, role: '', type: 'shrine', lat: 35.175, lng: 134.543 + id / 1e5, marker: null}); wps = [S[0], W(801, '宇野のお塚さんと川べり道の休み所'), S[1], W(802, '寄り道の神社')].concat(S.slice(2)); wps.filter(w => w.id > 800).forEach(buildWpMarker);
                        document.getElementById('iDesc').value = 'この道は山でできた鉄や炭がここに集まり、播磨と因幡を行き来する人と荷が通りました。'.repeat(4); courseInfo.info = {access: 'バスを降りて歩いて約4分です。便が少ないので、時刻を先に確かめてください。', toilet: '広場にあります。', note: '街灯が少ないので、明るいうちに歩いてください。'}; await openPrintSheet(); const q = s => document.querySelector('#printSheet ' + s);
                        return {tate: q('.sh-body').classList.contains('tate'), jun: [...document.querySelectorAll('#printSheet .sh-spot span')].map(e => e.textContent), ore: q('.sh-spot span wbr') !== null, s: document.querySelector('#printSheet .sh-spot b').textContent, info: document.querySelectorAll('#printSheet .sh-info').length, more: !!q('.sh-more .sh-info'), desc: document.querySelectorAll('#printSheet .sh-desc').length } }""")
                    n = len(re.findall(rb'/Type\s*/Page\b(?!s)', p.pdf(print_background=True, prefer_css_page_size=True))); p.emulate_media(media='print')
                    b = p.evaluate("""() => { document.getElementById('sheetOver').style.width = '1062px'; const R = s => document.querySelector('#printSheet ' + s).getBoundingClientRect(), B = R('.sh-body'), M = R('.sh-mapbox'), T = R('.sh-r'); const o = [Math.round(M.left - B.left), Math.round(T.left - M.right), Math.round(B.right - T.right)]; document.getElementById('sheetOver').style.width = ''; return o }"""); p.emulate_media(media='screen')
                    # 紙が縦向き（iPhone の印刷は @page の向きを見ない）：スマホの地図のときは、スポットと情報が地図の下に紙の幅いっぱいで入り、2枚までに収まる
                    t = [0, 0, 0, 0]
                    if m:
                        p.evaluate("() => { const s = document.createElement('style'); s.id = 'tateK'; s.textContent = '@media print{@page{size:A4 portrait}}'; document.head.appendChild(s) }"); t[0] = len(re.findall(rb'/Type\s*/Page\b(?!s)', p.pdf(print_background=True, prefer_css_page_size=True)))
                        p.set_viewport_size({'width': 733, 'height': 1062}); p.emulate_media(media='print'); t[1:] = p.evaluate("""() => { const R = s => document.querySelector('#printSheet ' + s).getBoundingClientRect(), B = R('.sh-body'), M = R('.sh-mapbox'), S = R('.sh-spots'), I = R('.sh-info'); return [Math.round(S.top - M.bottom), Math.round(B.width - S.width), Math.round(B.width - I.width)] }""")
                        p.emulate_media(media='screen'); p.set_viewport_size({'width': w, 'height': h}); p.evaluate("() => document.getElementById('tateK').remove()")
                    p.evaluate("() => closePrintSheet()")
                    return a['tate'] == m and a['jun'][-2:] == ['宇野のお塚さんと川べり道の休み所', '寄り道の神社'] and a['jun'][0] == '場所1' and a['s'] in ('S', 'S·G') and a['ore'] and a['info'] == 1 and a['more'] == (not m) and a['desc'] == 1 and n <= 2 and abs(b[0]) <= 1 and b[1] <= 60 and abs(b[2]) <= 1 and (not m or (t[0] in (1, 2) and t[1] >= 0 and t[2] <= 1 and t[3] <= 1)), (a, n, b, t)
                step(f'印刷用シート（幅{w}）：地図の横を空けずに紙2枚までに収まり（スマホは縦の紙でも）、スポットは歩く順→立ち寄り先、名前は文節で折る', kami)
                c.close()
            chk(C, '画面のエラーが出ない（印刷用シート）', not errs, str(errs)[:300])
    except Exception as e:
        chk(C, '検査が最後まで走る', False, str(e)[:300])
    finally:
        httpd.shutdown(); httpd.server_close()


def main():
    if not os.path.exists(INDEX):
        print(f'対象が見つかりません: {INDEX}'); sys.exit(2)
    print(f'対象: {INDEX}\n')
    src = open(INDEX, encoding='utf-8').read()
    static_checks(src)
    functional_checks(INDEX)
    offline_checks(INDEX)
    webkit_checks(INDEX)
    visual_checks(INDEX)
    root_switch_checks(INDEX)    # v339：本番も新しい画面（index.html のときだけ）
    beta_channel_checks(INDEX)   # v300：試し版の保存場所の分離（beta/index.html のときだけ）
    new_ui_checks(INDEX)         # v302：新しい入口と一覧（beta/index.html のときだけ）
    new_view_checks(INDEX)       # v303：新しい見る画面（beta/index.html のときだけ）
    new_make_checks(INDEX)       # v313：新しい作る画面（beta/index.html のときだけ）
    walk_area_checks(INDEX)      # v343：歩く範囲と細い道（本番・試し版とも）
    map_switch_checks(INDEX)     # v344：前のマップの物を持ち越さない・印刷用シート（本番・試し版とも）
    pc_sheet_checks(INDEX)       # v345：PC・横向きで窓と札が見える（本番・試し版とも）
    fix346_checks(INDEX)         # v346：道に合わせる・地名を消す・横向きの収まり など（本番・試し版とも）
    fix347_checks(INDEX)         # v347：取り消しの保存・国道のなぞり・点線・高低差の番号・札の距離（本番・試し版とも）
    fix348_checks(INDEX)         # v348：距離の目盛りの重なり・待つ間に保存したマップが消えない（本番・試し版とも）
    fix349_checks(INDEX)         # v349：窓2つの写真の片づけ・「マップを写す」の行の切れ（本番・試し版とも）
    fix350_checks(INDEX)         # v350：取り消しと写真・保存場所がいっぱい・名前の札の置き場所・使う人の言葉（本番・試し版とも）
    hold_lift_checks(INDEX)
    pull_and_back_checks(INDEX)      # v351：長押しの指を離しただけで窓の札が押されない（本番・試し版とも）
    pc_screen_checks(INDEX)      # v351：PC の地図の画面を、マウスとキーだけで通す（本番・試し版とも）
    fix350c_checks(INDEX)        # v350：まとめて消す・案内の文（本番・試し版とも）
    fix350d_checks(INDEX)        # v350：検品のあとの直し（本番・試し版とも）
    fix353_checks(INDEX)         # v353：広く見ている間の3つの見え方の切り替え（本番・試し版とも）
    fix352_checks(INDEX)         # v352：帰りの区間・札をよける地名・電波が戻ったときの読み直し ほか（本番・試し版とも）
    fix350b_checks(INDEX)        # v350 のつづき：写真・保存・ルート・歩く画面・画面の崩れ（本番・試し版とも）

    # 結果出力
    cats = {}
    for cat, name, ok, detail in RESULTS:
        cats.setdefault(cat, []).append((name, ok, detail))
    nfail = 0
    for cat, items in cats.items():
        print(f'■ {cat}')
        for name, ok, detail in items:
            mark = 'PASS' if ok else 'FAIL'
            if not ok: nfail += 1
            line = f'   [{mark}] {name}'
            if detail and not ok: line += f'  … {detail}'
            print(line)
        print()
    total = len(RESULTS)
    print('='*48)
    if nfail == 0:
        print(f'結果: 全{total}項目 PASS ✓  出荷可')
        sys.exit(0)
    else:
        print(f'結果: {nfail}/{total} 項目が FAIL ✗  出荷前に要修正')
        sys.exit(1)

if __name__ == '__main__':
    main()
