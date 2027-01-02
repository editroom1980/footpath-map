# ARCHITECTURE — フットパスマップメーカー 設計書

対象：**v100**（`index.html` / `sw.js`）
読む人：このアプリを直す人（人間・AI どちらも）

`CLAUDE.md`（作業規約）→ 本書 → `HANDOFF_開発引き継ぎ書.md`（経緯と変更履歴）の順で読む。
**本書の 4章「絶対に守ること」だけは、作業前に必ず目を通すこと。**

---

## 1. 全体像

| | |
|---|---|
| 実体 | **単一ファイル `index.html`**（HTML + CSS + インラインJS、約5,900行）＋ `sw.js`（オフライン用・約120行） |
| 外部依存 | CDN(cdnjs)の **Leaflet 1.9.4** / **html2canvas 1.4.1** / **qrcodejs 1.0.0** の3本だけ |
| 外部サービス | 地図タイル（OSM・地理院・OpenTopoMap。CARTO は鍵が要るようになり v346 でやめた）／経路 **OSRM公開デモ**／標高 **地理院API**（止まっているときは地理院の標高タイル。v346）／住所検索 Nominatim |
| 配信 | GitHub Pages（`editroom1980/footpath-map`）。push で自動公開 |
| 保存 | コース＝**localStorage**（約5MB）／写真＝**IndexedDB**／どちらも端末内のみ。サーバに何も送らない |
| 認証 | 無し。アカウント不要 |

同じ場所に置くファイル：`index.html` / `sw.js` / `manifest.json` / `version.json` / `sample.json` / アイコン4種。
配布用コースJSON（`?course=` で読む）も同じ場所に置く。

---

## 2. 画面と主要な状態

画面は2つだけ。DOMの表示切替で行き来する（ページ遷移はしない）。

- **S1 = 起動画面**（`#s1`）… 保存済みコース一覧・読み込み・バックアップ・新規作成
- **S2 = 地図画面**（`#s2`）… 作成/編集・表示切替・書き出し

主要なグローバル状態（`STATE` 区画にまとめる。新設時も必ずここへ）：

| 変数 | 中身 |
|---|---|
| `wps` | スポット（ウェイポイント）配列。`{id,type,name,desc,tel,url,dwell,lat,lng,photos[],labelDir,onRoute,marker}`（tel＝電話番号・url＝サイトのアドレス。http(s) だけ・v262） |
| `vps` | 調整点（Via Point）配列。ルートの通り道を手で決めるための点 |
| `routeLine` / `_routeLineBase` | 画面上のルート線（**v117以降は切れ端の集まり**）/ **その素の座標**（データ準拠） |
| `routeCasing` | ルート線の下に敷く白い実線（v103）。**表示専用** |
| `routeDirs` | 進行方向の三角。**表示専用** |
| `_lastRouteCoords` | 実際に採用されたルート座標。**GPX・距離・高低差の出どころ**。マップを移る・道順が無くなるときは `_elevClear()` で空にする（v344） |
| `_routeWpAt` | スポットが道のりの何m目に来るか（v347。道順を作ったときに `_wpAtOf` で出す）。**高低差の番号は `_wpAlongs()` から出す。スポットどうしの直線の距離で並べない** |
| `hitOverlays` | 区間ごとの当たり判定用の透明な線 |
| `courseInfo` / `currentCourseId` | 開いているコースの名称等 / そのID |
| `viewMode` | 閲覧モード（タップで写真・解説を出す） |
| `_dirty` | **保存していない変更があるか**（編集の共通入口 `saveSnapshot()` で立つ） |
| `_labelSizeIdx` / `_wpSizeIdx` / `_walkSpeedIdx` | 文字サイズ・○サイズ・歩く速さの段階（定数配列の添字） |

---

## 3. データの形

### コース1本（保存・書き出しの単位）
```
{ id, name, area, desc, center, zoom,
  wps:[{id,type,name,desc,tel,url,dwell,fitBefore,fitAfter,onRoute,lat,lng,labelDir,photos[]}],
  vps:[{id,segAfter,fitBefore,fitAfter,lat,lng,order}],
  customPaths:[{id,pts:[[lat,lng],…]}],      // 手描きの道
  walkArea:{ b:[南,西,北,東], os:[[形,種類,名前の番号]], nm:[名前], ex:[[形,1＝外した,端の印]] }, // 歩く範囲と細い道（v343）。os＝範囲の中の OSM の道、ex＝OSM に無い細い道。端の印：1・2＝始め・終わりを隣の道につながない、4・8＝始め・終わりは足した道にもつなぐ。形は _waEnc の短い文字。決めていなければ書かない。配るリンクには入れない
  routes:{ "lng,lat;lng,lat": [[lat,lng],…] }, // 区間ごとの道順（v119）。読み込み時に segCache へ戻す
  elevs: { "lat,lng": m },                     // 点ごとの標高（v127）。読み込み時に elevCache へ戻す。routes と共に計算後に静かに書き足される
  kokoroe: "この地域からのお願い",              // 歩く人の心得の地域の追記（v137）。標準の文は KOKOROE 定数
  info: { access, car, toilet, rest, season, notes, contact, diff }, // コースの情報（v139）。空欄は入れない。diff は手で選んだ★（1〜3）だけ
  vps[].guide: { kind:"turn"|"caution", dir, ctype, note, photos[] }, // 分岐・注意の案内（v141）。写真は idb: 参照
  stickers: true,                      // 写真のある印をシールで見せる（v142）。OFF のときは書かない
  theme: { preset, route, dash, width }, // 地図の色（v145）。標準のときは書かない。印の色は WT[].c を書き換えて一本化
  check: { walked:true, private:true },  // 配る前の確認の手の✓（v146）。無ければ書かない
  noEdit: true,                        // 他の人による改変を断る（v147）。配布ファイル（shared:true）にだけ効く。無ければ書かない
  shared: true,                        // 「リンクを作る」で書き出した配布ファイルの印（v147）。保存データには入れない
  // まわりの施設（v144）の出どころは OpenStreetMap・国土数値情報・地理院地図Vector・Wikidata・Wikipedia（v238）。Google Places/Maps の情報は規約で使えない（載せない・取りに行かない）
  // 発見（v143）はコースの保存データには入らない。端末の LS.finds = { [courseId]: [{id, lat, lng, word, by, at, photos[]}] }。送るファイルは {fpFinds:1, courseId, courseName, finds:[…写真は実体]}
  maxWpId, maxVpNum, savedAt, version }
```

### 消える前に知らせるための記録（コースとは別・端末ごと、v121）
`LS.backupAt`（最後に「すべて書き出す」をした日時）／`LS.saveCount`（その後の保存回数）／`LS.firstSaveAt`（最初の保存）。
`renderCourseList()` のたびに `backupStatus()` で 30日＝黄・60日＝赤 を判定して一覧に出す。
**保存の入口を足したら `_noteSaved()`、書き出しの入口を足したら `_noteBackup()` を呼ぶこと。**

### 写真の持ち方（v89以降）
- ブラウザ内の保存では `photos:['idb:p123abc', …]` の**参照**だけを持つ。実体は IndexedDB。
- **書き出し（JSON・共有リンク・バックアップ）では実体（data URI）を埋め込み直す**。
  → 配ったファイルは**1つで完結**する。この性質は絶対に壊さない。
- 表示は `_photoAttr()` で `data-photo` 属性にし、`_fillPhotoImgs()` が後から実体を流し込む。

### 保存先の分担
| 保存先 | 何を | 備考 |
|---|---|---|
| localStorage | コース本体・各種設定 | 上限約5MB。キーは **`LS` オブジェクトに集約**（ハードコード禁止） |
| IndexedDB (`footpath/photos`) | 写真の実体 | 使えない環境では自動的に「本体に埋め込む」従来動作に落ちる |
| Cache Storage | アプリ本体・地図タイル・CDN部品 | `sw.js` が管理（9章） |

---

## 4. 絶対に守ること（ここを壊すと過去の不具合が再発する）

1. **`_buildDisplayCoords()` は表示専用**。
   往復する区間だけを右へずらして「行き」と「帰り」を見分けられるようにする処理。
   **`_lastRouteCoords`・`hitOverlays`・高低差・保存データを一切変えてはならない。**
   往復が無ければ**素の座標をそのまま返す**（単線に余計なずれを掛けない）。
   ずらす向きは常に進行方向の**右法線**（行きと帰りが必ず反対側になり交差しない）。折返しは半円キャップ。
   間隔調整は **`OFF_GEO_M` 1か所**（上限 `OFF_MAX_PX`）。ズーム変更時は `_redrawRouteOffset`（zoomend）で再計算。

2. **書き出したファイルは自己完結**（写真の実体を含む）。参照 `idb:` を書き出してはならない。

3. **localStorage のキーは `LS` に集約**。増減・改名はそこだけ。

4. **ラベル（`bindTooltip`）をインラインで変えたら `tooltip.update()` を呼ぶ**。呼ばないと位置が古いままずれる。

5. **保存画像の○内文字は `line-height` で中央寄せ**（flex中央寄せは html2canvas がずらす）。
   html2canvas を呼ぶときは `ignoreElements: _h2cSkip` を必ず渡す（v352。あと読みの画像が写しにあると、iPhone の Safari 27 で終わらない）。

6. **撮影用に変えた見た目は、必ず作り直して戻す**。
   `_captureMapCanvas()` の `finally` は `updateTooltip()` / `refreshIcons()` を呼んで**状態を作り直す**方式。
   保存値の巻き戻しはしない（v84でこの取り違えにより「調整点が消えたまま」になる不具合が出た）。

7. **`?course=` で読めるのは同じ場所の `.json` だけ**（`_safeCourseFile` が `../`・外部URL・`/`・`:` を拒否）。
   外部のデータを読み込ませない。

8. **版数は3か所そろえる**（10章）。

16. **画面の語と内部名は別**（v130）。画面は「スポット／調整点／手描きの道／手描き／道なりに引く／
    手描きの道に合わせる／閲覧モード」、コードと保存データは `wps/vps/customRoads/draw/manualMode/_snapOn_/viewMode` のまま。
    文言を足すときは画面の語を使い、内部名・キーは変えない（対応表は HANDOFF 2章）。
15. **種別の選び方は select（隠す）＋チップ**（v128）。`saveModal` は `#mType.value` を読むだけ、`_buildTypeOptions(wp)` が
    選べる種類を select に入れ、`_renderTypeChips()` はそれを読んで描く。種類の制限（スタート／ゴールは両端だけ）を
    足すときは `_buildTypeOptions` だけ直す。地図タップは `addWp(…,'course')` で即置く（選択画面を戻さない）。
14. **PCの道具は3群で、id は据え置き**（v126）。左の縦の道具＝`#tbar`（`btnWp/btnVia/btnUndo/btnRedo`）、右上＝`#pcTr`
    （`btnBaseMap`→`#popMap`、`btnLegend`→`#popLegend`）、下＝`#pcBl`（`btnElev`）、上バー＝`#hdr`（`btnView/btnMore`→`#popMore`）。
    どれも `#mapWrap` の上に浮かせているだけで、`#map` の外なので保存画像には写らない。状態の反映は `_syncPcPops()`
    が変数から描き直す（ボタンの見た目を直接いじらない）。閲覧中・共有リンク・埋め込み・スマホで隠す規則は `#tbar/#pcHint/#pcTr/#pcBl` を見る。
13. **「配る」の出口は `shareExit()` の呼び分けだけ**（v123）。画像・印刷用シート・リンク・GPX の中身を `#shareSheet` 側に
    複製しない。出口を足すときは `.ss-card` を1枚増やして `shareExit` に1行足す。「この地図に載る情報」は `renderShareInfo()`
    が開くたびに実データから数える（保存しない）。
12. **文字の無いボタンには必ず `aria-label`**（v122）。読み上げで「ボタン」としか聞こえないのを防ぐ。JSで作る雛形も同じ。
    検査が HTML・雛形・実画面の3か所で数えるので、付け忘れると落ちる。**ページ全体の拡大は止める**（v135・`user-scalable=no`
    ＋ `touch-action:manipulation`）。v122 で一度許したが、iPhone のホーム画面アプリで地図の外を二本指で触るとページごと拡大され、
    固定の帯やボタンが画面の外へ出た（オーナー報告）。文字の大きさはアプリ内の設定で変える。地図は `#map{touch-action:none}` で
    ピンチを Leaflet に渡す。
11. **閲覧中（`viewMode`）は編集の操作を一切受け付けない**（v120）。見た目は `body.viewing`（共有リンクは `body.viewonly` も）で
    隠し、動きは `onMapClick`／`openModal`／`undoLast`／`redoAction`／`clearAll`／一覧のドラッグの `if (viewMode) return;` と
    `_applyViewLock()`（印の `dragging.disable()`）で止める。**編集の入口を足したら、この門も足すこと。**
10. **共有リンク・保存データを開くとき、経路サーバも標高サーバも呼ばない**（v119・v127）。`routes` を `segCache` に、`elevs` を `elevCache` に戻してから
    道なり計算に入るので、計算はすべてキャッシュに当たる。**直線に逃げた結果（`fallback`）は覚えない・保存しない**
    （保存すると、サーバ復旧後も直線のまま固まる）。区間のキーは `_segKey()` の1か所で作る。
9. **スポットの色は `WT` の1か所だけ**。`.wp-tt-<種別>` のCSSは起動時に `_injectWpStyles()` が
   WTから作り、画像保存の色も WT から引く。**CSSや画像保存側に色を直書きしない**
   （v98以前は3か所に同じ色が書かれ、ビュースポットと駐車場が同色になっていた）。

---

## 5. 描画パイプライン（最重要）

```
スポット/調整点
   ↓ buildRoutedCoords()            区間ごとに 手描きの道→OSRM→直線 の順で座標を作る
   ↓ _despikeSeg()                  ほぼ180°の極小な折返し（ひげ）だけ除去。角は残す
_lastRouteCoords / _routeLineBase   ← ★これが「実データ」。GPX・距離・高低差はここから
   ↓ _raCoords()                    ★表示専用（v346）：藍・白の地図のとき、地図の道（地理院）の真ん中へ寄せる。道の無い所と「まっすぐ」にした区間（`_raStraight`）は元のまま
   ↓ _buildDisplayCoords()          ★表示専用：往復区間だけ右へずらす
routeLine.setLatLngs(...)           ← 画面に出る赤い破線
   ├ routeCasing                    ★表示専用：同じ座標の白い実線を「下」に敷く（v103）
   └ routeDirs                      ★表示専用：切れ端のあいだに進行方向の三角（v117）
```

**表示専用（`routeCasing`）の約束**
- すべて `interactive:false`。当たり判定（`hitOverlays`）には**絶対に使わない**。
- 座標は必ず `_dispCoords()`（＝`_raCoords()` → `_buildDisplayCoords()`）の結果を共有する（別々に作るとずれる）。
- `removeLines()` で必ず消す。消し忘れると古い線が残る。
- **進行方向は「30pxごとの小さな三角」で示す**（v112、`routeDirs`／`_buildDirMarks`）。
  置き方は3つのきまり：①破線 `DIR_EVERY_DASHES` 本ごと ②スポットの手前に必ず1つ
  ③スポット手前の三角とその前の三角の間の破線が `DIR_MIN_DASHES` 本以下なら手前の「ふつうの三角」を飛ばす。
  **線そのものを「破線ちょうど n 本ぶん」の切れ端に分けて描く**（`routeLine` は複数の線の集まり）。
  切れ端ごとに破線が引き直されるので破線の長さがそろい、切れ端のあいだに三角が入る。
  1本の線に引いて上から消すやり方（v116）は、消した所の前後で破線が中途半端に切れるので使わない。
  スポットの位置は**線に下ろした足**で測る（往復ずらし表示では線がスポットから少しずれるため、頂点だけ見ると外す）。
  保存先と向きは**線に沿った距離**で決める（隣り合う点の角度で決めると、点が細かい
  OSRMのルートでは判定できない）。**スポットの○に近い位置は飛ばす**（○の下に入ると見えない）。
  表示専用の約束は `routeCasing` と同じ。
  経緯：v108 まばらな矢印 → v109 矢印の連なり → v110 取り下げ → v111 曲がり角だけ → v112 一定間隔。
  線に重ねる印は**塗りつぶした三角**が細い線の「>」より読みやすい。

- 当たり判定（`hitOverlays`）は**素の座標**で作る。ずらした線で作ると区間の取り違えが起きる。
- ズームを変えると見かけの間隔が変わるため、`zoomend` で表示座標だけ作り直す。

---

## 6. ルーティング

区間（スポット→スポット、間に調整点があればその区切り）ごとに、次の順で座標を決める：

1. **手描きの道**（手描きの道）が有効で、その区間に沿えるなら手描きの道を使う
2. 歩く範囲（`walkArea`・v343）を決めていて、両端がその中なら、端末の中の道の網（`_waRoute`。OSM の道＋足した細い道＋手描きの道）で引く。遠回りのときだけ 3 と比べて短い方
3. それ以外は **`ROUTERS` の経路サーバ**（OSRM形式）へ問い合わせる
4. どれも失敗したら**直線**にし、`_warnRouteFallback()` で知らせる（30秒に1回まで）
5. 手動モード（両端の fit が false）は最初から直線

同じ区間の結果は `segCache` に貯めて再利用する。

### 経路サーバの待避（v93）
`ROUTERS` に**同じ形式(OSRM API)のサーバを並べて**おき、順に試す。

| 仕掛け | 定数 | 目的 |
|---|---|---|
| 予備サーバ | `ROUTERS`（公式デモ → FOSSGIS） | 1台止まっても道なりを維持する |
| 同時数の上限 | `ROUTER_MAX_PARALLEL=4` | 一斉に投げない。提供元への配慮と、**止まったサーバを1巡目で見切る**ため |
| サーバごとの休止 | `_routerDead[i]`（`ROUTER_COOLDOWN_MS`） | 止まっているサーバを区間ごとに試して待たされない |
| 全滅時の休止 | `_routerDeadUntil` | つながらない場所で操作が止まらない |

- 切り替わったときは利用者に伝える（黙って別サーバに変えない）。
- **サーバによってルート形状は少し変わる**（データ更新時期や設定の違い）。距離も数%変わりうる。
- 経路URLの直書きは **`ROUTERS` の1か所だけ**（なぞりのスナップも同じサーバを使う）。

> 公開デモは「1秒1回まで・非商用・予告なく停止しうる」と明記されている。
> v93 以前は**20区間を一斉に投げていた**（方針違反かつ、止まったサーバを毎区間試す原因）。

---

## 7. 保存と容量

- `setCourses(list)` は **保存できたら true / 書けなければ false**。
  `saveCourse()` はそれを見て、容量超過なら**警告を出して false を返す**（v81以前は黙って失敗していた）。
- `saveCourse()` は保存前に `_stashLivePhotos()` で写真を IndexedDB へ移す（**非同期**）。
- 起動時に `migratePhotosToIdb()` が既存コースを移行し、`gcPhotos()` が孤児写真を掃除する。**`gcPhotos()` は起動の頭で、見本の到着を待たずに始める**（v348）。使われていない写真は、見つけた時刻を `LS.photoGc` に控えるだけにし、1日（`GC_WAIT_MS`）たった後の起動でもまだ使われていなければ消す（v349）。同じアプリの別の窓が、写真をしまう途中や「元にもどす」を待つ途中かもしれないので、**見つけてすぐ消さない**。
- **一覧に書くときは、待つ処理（通信・写真をしまう）が全部済んでから `getCourses()` を読み、すぐ `setCourses()` する**（v348）。待つ前に読んだ一覧で書くと、待つ間に保存されたマップが消える。
- **取り消しの控え（`_makeSnapshot`）には写真の参照も入る**（v350）。写真を変える所は、必ず先に `saveSnapshot()`。あとから届く写真（共有リンク）は `undoStack`・`redoStack` にも入れる。
- **別の窓の保存は `_openedAt` で見分ける**（v350）。開いたときの `savedAt` と一覧の `savedAt` が違えば、上書きせず分けて残す。`_persistDerivedQuietly()` も書かない。
- 番号（`idW`・`idV`）は、`maxWpId` だけに頼らず実際の番号の最大から決める（v350）。
- **いちばん上の窓は `_nvTop()`**（v350）。Esc・Tab・Android の「戻る」が使う。新しい窓を足したら、ここに入れる。
- 一覧画面に使用量を表示（`renderStorageInfo()`／3.5MB超で警告）。

### スタンプラリー（v100）
共有リンクで歩く人の記録。**閲覧モードのときだけ**働く（作る人の画面を汚さない）。
- `VISIT_RADIUS_M`(50m)以内に近づいたスポットに記録が付く（`_checkVisits`。現在地追従から呼ばれる）。
- 記録は `LS.visits` に **コースIDごと・その端末だけ**に保存。**コースの中身は変えない／どこにも送らない**。
- 訪問済みの○には右上にチェックが付き、画面右下に「スタンプ n / m」を表示（押すと全消去）。

### ラベルの自動配置（v99）
`autoPlaceLabels()` が密集したラベルを空いている向き（上→右→下→左）へ逃がす。
- **利用者が「上」以外を選んだラベルは動かさない**。既定(上)のものだけが自動配置の対象。
- 自動で決めた向きは `wp._autoDir`（**保存データには入れない**。`labelDir` は触らない）。
- スポットの○も障害物として扱い、ラベルで他のスポットを隠さない。
- 呼び出しは `scheduleAutoLabels()`（180msでまとめる）。ルート更新・ズーム・サイズ変更のあと。

### 現在地追従（v97）
`toggleFollowMode()` が `watchPosition` を始める。**電池を使うので、使うときだけON。**
- 一覧に戻る／ページを離れるときは必ず止める（`stopFollowMode`）。
- `FOLLOW_MIN_MOVE_M`(4m)以上動いたときだけ地図を寄せる（小刻みな揺れで暴れない）。
- **最初の1回だけ倍率を合わせ、以後は `panTo` だけ**。毎回 `setView` すると、
  利用者が全体を見ようと縮小しても引き戻してしまう。
- コース範囲外（`_inAllowedArea`）では地図を動かさない。

### 難易度（v95）
`DIFFICULTY`（距離と登りの上限）で3段階に分ける。**高低差が取れていないときは出さない**
（`_totalAscent()` が null なら `courseDifficulty()` も null）。サイドバーと印刷用シートに表示。
`_elevData` は**ルートを計算し直すたびに消える**ので、難易度も自然に出たり消えたりする。

---

## 8. 配布のしくみ

| 手段 | 実装 | 備考 |
|---|---|---|
| 共有リンク | `?course=ファイル名.json` | 同じ場所に置いたJSONを読み、**閲覧専用**で表示。見る人の端末には保存しない |
| 確認用リンク | `?view=<コースID>` | 自分の端末のみ（localStorage 参照） |
| 埋め込み | `?course=…&embed=1` | `body.embed` でヘッダ・サイドバー・編集UIを全部隠し、地図＋帯だけにする。帯には コース名・距離・「大きな地図で開く」（`embed` を外したURL） |
| 配る | `openShareSheet()` | 4つの出口（画像・印刷用シート・リンク・GPX）と「載る情報」を1枚に。出口は `shareExit()` が既存関数を呼ぶだけ（v123） |
| 印刷用シート | `openPrintSheet()` | 地図画像＋凡例・縮尺・方位・見どころ・スポット一覧・QR。`@media print` で **A4横**に印刷。v352：地図が縦長なら `.sh-body.tate`（横に2段）、入らない文は `_sheetHtml` が高さを見積もって `.sh-more` へ回す。スポットの並びは `_spotOrder`（スタンプの札と共通）。iPhone は紙が縦で段組みも効かないので、`@media print and (orientation:portrait)` に別の組み方がある |
| QRコード | `LS.shareLinks` に覚えた共有リンクを描画 | ライブラリが無ければQR欄ごと出さない |
| GPX 書き出し | `buildGpx()` | GPX1.1。`<trk>` は**実データ** `_lastRouteCoords`。なぞり端点(node)は除外 |
| GPX 読み込み | `parseGpx()` | `<wpt>`→スポット（`<type>` から種別も復元）。**`<wpt>` があるときは軌跡を取り込まない**（スポットからのルートと二重になり距離が約3倍に狂うため）。`<wpt>` が無い（歩いた記録）ときだけ、始点/終点をスタート・ゴールにし軌跡を手描きの道にする |
| バックアップ | `buildBackupData()` / `applyBackupData()` | 復元は同IDを上書き・無いものを追加（二重に増えない） |

閲覧専用のときは `body.viewonly` で編集UIを隠す（ツールバー・保存ボタン・並替ヒント・モバイルの編集シェルフ）。

> **GPXの限界**：GPXには**調整点(VP)を表す仕組みが無い**ため、書き出して読み戻すと**道順は引き直しになる**
> （実測：調整点17個のコースが 2.36km → 7.43km）。取り込み時にその旨を明示している。
> 道順をそのまま残す用途では **JSON** を使う。

> **手描きの道(customPaths)はコースごと**（v346。保存データの `customPaths`。`LS.custompaths` は今開いているコースの分）。
> `loadCourseData()` は開いたコースの道に入れ替える（`_custOf`・`_custSet`）。保存に `customPaths` の無い古いコースだけ、近くの物を引き継ぐ。

---

## 9. オフライン（`sw.js`）

共有リンクを開いた端末では、`_autoOfflineForLink()`（v135）がコース範囲のタイルを自動で持ち歩く（回線の種類・節約モード・埋め込みで見送り、コースごとに1回、`?offauto=0` で無効）。手動の「圏外用に保存」（`saveMapOffline`）はそのまま。

**方針は「古い版のまま固まらないこと」を最優先。**

| 対象 | 方式 | 理由 |
|---|---|---|
| アプリ本体（HTML/JSON/アイコン） | **ネット優先**。取れたら保存、取れないときだけ保存済みを返す | つながる限り必ず最新になる |
| 地図タイル | **キャッシュ優先**（上限1200枚・超過分は古い順に削除） | 同じ場所を何度も見るため。圏外対策 |
| CDNライブラリ | **キャッシュ優先** | URLに版が入っており中身が変わらない |
| 経路・標高 | 素通し | オフラインでは普通に失敗させる |

- インストール時に本体を先に確保する（初回表示の直後から圏外に耐える）。
- 画面の読み込みが圏外で失敗したら、保存済みの本体で開く（`?course=` 付きでも可）。
- `saveMapOffline()` がコース範囲のタイルを先読みする（現在の縮尺から2段階・最大600枚・6件ずつ）。
- **困ったときは `?nosw=1`** で登録とキャッシュを全消去できる。

---

## 10. 版の管理（出荷時に必ず）

**3か所を同じ値にそろえる。**

| 場所 | 例 |
|---|---|
| `index.html` の `APP_VERSION` | `'v100'` |
| `version.json` | `{"version":"v100"}` |
| `package.json` の `version` | `1.0.0` |

利用者側は `?v=` を手で書き換えなくてよい。アプリが `version.json` と自分の版を比べ、
違えば**一覧画面のときだけ**「新しい版があります／更新する」を出す
（地図画面で出すと操作ボタンに重なり、編集中の更新は未保存を失うため）。

---

## 11. 非同期の約束（呼ぶときは `await` すること）

`saveCourse` / `exportCourse` / `exportCourseData` / `exportAllCourses` / `applyBackupData` /
`loadCourseFromFile` / `openPrintSheet` / `saveMapAsImage` / `saveMapNoText` / `_captureMapCanvas` /
`_stashPhotos` / `_embedPhotos` / `_photoSrc` / `migratePhotosToIdb` / `gcPhotos` /
`checkForUpdate` / `setupOffline` / `saveMapOffline` / `runSelfCheck`

> 特に `saveCourse()` は **true/false を返す Promise**。`if (saveCourse() === false)` と書くと必ず素通りする。

---

## 12. セクション地図（`index.html`・行番号は目安）

CONSTANTS(904) → STATE(968) → STORAGE(1015) → 版のお知らせ(1021) → オフライン(1077) → 写真ストア(1166)
→ SCREEN 1(1368) → GEOCODING(1493) → 背景地図(1505) → MAP INIT(1560) → 表示範囲の制限(1600)
→ 手描きの道(1667) → WAYPOINTS(2161) → タイプピッカー(2277) → VIA POINTS(2464) → VPメニュー(2584)
→ モバイルメニュー(2822) → GPS(2856) → なぞり描き(2897) → LONG PRESS(3242) → LINE DRAG(3259)
→ GEOMETRY(3333) → **POLYLINE(3501)** → OSRM(3651) → DISTANCE+TIME(3896) → WAYPOINT LIST(3967)
→ MODAL(4031) → HELP(4145) → IMAGE SAVE(4151) → 動作確認(4292) → 印刷用シート(4453)
→ MODE/UNDO/CLEAR(4591) → UNDO/REDO(4618) → VP→WP変換(4689) → 写真圧縮(4740) → 閲覧モード(4801)
→ 高低差(4921) → HELPERS

---

## 13. 不変条件とテストの対応

`footpath_regression.py`（**238項目**）が本書の条件を機械で見張っている。

| 本書の条件 | 対応する検査 |
|---|---|
| 4-1 表示専用のずらし | 実コース249点で自己交差≤1／往復なしは無変更／間隔が狭くならない／高ズームで地理基準が効く |
| 4-2 書き出しは自己完結 | 「保存後の本体に写真の実体が残らない」「参照から復元できる」 |
| 4-3 LSキー集約 | 「保存キーは LS に集約」「生キーの直書きが無い」 |
| 4-4 tooltip.update | 「ラベル位置再計算 tooltip.update を呼ぶ」 |
| 4-6 撮影後の後片付け | 「画像保存の後片付けが実行される」 |
| 4-7 共有リンクの安全 | 「同じ場所の.jsonだけ受け付ける」 |
| 4-8 版数の一致 | 「version.json と APP_VERSION が一致」 |
| 6章 経路サーバの待避 | 「止まったら予備へ切り替わる」「同時に投げすぎない」 |
| 9章 オフライン | ローカルHTTPを立て、実際に圏外にして「起動する」ことを確認（5項目） |
| 保存画像・印刷用シートの見た目 | 固定コースを描画し、基準画像と画素で比較（3項目・14章も参照） |

**新しい不変条件を作ったら、必ず検査も足す。** 足せない（＝機械で確かめられない）ものは、
そう明記して実機確認を促す。推測で「動きます」と言わない。

---

## 14. 見た目の比較検査（`tests/baseline/`）

固定コース（同じ座標・名前・種別・縮尺・**区間はすべて直線**）を描き、基準画像と画素で比べる。

- **地図タイルは比較しない**（提供元の絵が変わるため、検査時はタイル層を外す）。
- **経路サーバも使わない**（応答でルート形状が変わらないよう `fitBefore/fitAfter=false` で直線に固定）。
- 表示範囲は `_resetBounds()`→`_setAnchor()` で固定（地域名の検索結果に左右されない）。
- 撮る前に「**印が地図の中に入っているか**」を必ず確認する（空の基準画像を作らないため）。
- 文字の描かれ方はOSごとに違うので、**基準を作った環境（`tests/baseline/PLATFORM.txt`）でのみ比較**する。
- 意図して見た目を変えたときは、**基準画像を作り直し、内容を目視で確認してからコミットする**
  （`rm tests/baseline/*.png && npm test` で作り直せる）。

## 15. それでも機械で確かめられないこと

- 印刷した紙面の最終的な見え方（ブラウザの印刷）
- 実機のタッチ操作の感触、GPSの実挙動
- 印刷したQRの読み取りやすさ
- 地図タイル提供元の絵柄そのもの

これらは**実機確認が必要**。作業報告では必ずその旨を書く。

## 保存（v148→v170）
- 未保存フラグ `_dirty` を立てるのは `_markDirty()` だけ（`saveSnapshot()` と、スナップショットを取らない設定変更）。立てると `AUTOSAVE_MS` 後に `saveCourse({quiet:true})`。
- 保存できないとき（容量いっぱい）は `_saveState='error'` でボタンが赤くなり、`_dirty` は残る。閲覧中・コース名なし・`window.__noAutoSave`（検査）では予約しない。
- `_persistDerivedQuietly()`（道順・標高の静かな書き戻し）は `_dirty` が消えたあとにだけ働くので、自動保存と競合しない。

## 番号と種類（v155）
- `wp.type` は種類だけ（`spot`＝種類なし）。歩く順の番号は `_isNumbered(wp)`＝start/goal/node 以外で道順に入っている（`_onRouteOf`）もの。`courseNum` はその並び順。
- 印の中身は `_markInner(wp, px)`（S／G／数字／種類の絵 `TYPE_ICON`）。文字だけの場面は `_markTxt(wp)`。凡例・種類の選択は `_typeMarkHtml(type)`。
- 旧データの `type:'course'` は `_normType()` で `spot` に読み替える（`LEGACY_TYPE`）。保存は新しい名前で書く。

## 広域のすっきり表示（v159）
- `_declutter()`（zoomend・refreshIcons・表示切替から）：印を優先順に束ね（`_clusterN`／`_clusterHidden`）、調整点の表示を `_vpVisibleAt` で決める。`_clusterStickers` は同じ関数の旧名。
- `autoPlaceLabels()`：束ねて隠した印の名札は対象外。`_labelAllowedAt(wp, z)` は v168 から **`z >= DECL_LABEL_ALL_Z`（15）だけ**（種類・番号で分けない）。4方向に置けなくても隠さない（v168・一律）。表示の反映は `_syncLabelVis`。
- v362：進みは `_routeProgress()` が候補の列 `_walkH.L`（道のりと点）を持ち続けて決める。`_walkPos.along` を外から書き換えたときは `_walkPos = null` にしてから始める。名札の段は `autoPlaceLabels()` が `_autoPlace(true)`（置かずに数える）で比べ、マップ・縮尺・大きさが変わったときだけ決め直す。収まらない縮尺は `_lkBig` で番号だけの見え方に（歩いている間は `_labelBusy()` が、込み合うスポットに立ったときの画面で数える）
- v361：`_autoPlace()` が候補（`LABEL_SPOTS`）と2行（`_labelFold`）から `_labelSolve()` で全体を組む。外側の `autoPlaceLabels()` は、大・特大で重なりが残るときだけ `_labelFit` を進め、全部の名札の字を同じ大きさに下げる。縮尺・大きさ・マップが変わると戻る。ほかの印のほうが近い置き方は `LABEL_AMBIG` で避ける。
- `_wpSize()` は `ZOOM_SCALE` の倍率を含む（v168：z17=1／z16=.8／z15=.65／z14=.55／.45）。番号の小丸・「+n」・シール（`_stickerSize`）・調整点（`_vpIcon`）・手描きの道の点も同じ `_zoomK()`。ズームの段が変わったら `refreshIcons()`（調整点も含む）＋全 `updateTooltip()`。

## まわりの施設の出どころ（v162）
- OpenStreetMap（Overpass）：`nwr["name"]` に除外条件を付けた1本の問い合わせ＋名前の無い実用物。種類分けは `_nbKindOf(tags)`。
- 国土数値情報：`data/ksj/index.json`（県コード・範囲・入っているデータ）→ `data/ksj/<pref>/<code>.json`（`items:[[lat,lng,name,sub],…]`）。`KSJ_KIND` で種類へ。変換は `tools/ksj_convert.py`。
- Wikipedia geosearch、名前検索時は Nominatim（bounded）。Google は使わない。
- **地理院地図Vector（国土地理院・v238）**：`GSI_VT_URL` の z16 タイル（Mapbox Vector Tile＝protobuf）を `_mvtParse` で自前解読（**外部ライブラリを増やさない**。点の記号と注記だけ・`symbol`／`label` レイヤのみ）。
  - `GSI_FT`＝地図記号（`ftCode 3231 神社` / `3232 寺院`。実地で OSM の shinto/buddhist と 30m 以内で一致することを確認済み）。名前は無いが**位置が正確**で、OSM に寺が 0 件の地域でも拾える。
  - `GSI_ANNO`＝注記の種類（`annoCtg`。661 神社／662・681 寺院／531・532 史跡／511 塔／534・870・820 公園／673 文化施設／880・881 役所／882 保健所／883 警察／884 消防／885 学校／886 病院／887 郵便局／888 会社／889 博物館／890 福祉／422 駅）。**地名（210・220・800）は施設ではないので採らない**。
  - 記号は `GSI_VT_LABEL_M`（150m）以内の**種類の合う注記**から名前をもらう。社と寺の取りちがえは `_nbSubNg` で止める。
  - タイルは 1 回 `GSI_VT_MAX_TILES`（12枚）まで。**出典「国土地理院『地理院地図Vector』」を説明に必ず入れる**（利用規約の条件）。z17 は空なので上げない。
- **Wikidata（CC0・v238）**：`WIKIDATA_SPARQL` に `wikibase:around`＋`VALUES ?type`（`WIKIDATA_TYPES`）。名前つきの社寺・城・博物館・公園・灯台。出典「Wikidata・CC0」。
- 候補の手直しは `_nbRefine`（v236→v238）：①祭り・行事を外す（`NEARBY_EVENT_RE`）②**出どころがあやふやなものだけ**種類を決め直す（`NEARBY_WEAK_TYPES`。国土数値情報の郵便局や地理院地図の注記は触らない）③名前の無い社寺は `NEARBY_NAME_M`（150m）以内の名前つきと**同じ場所とみなして 1 件にまとめる**。
- 種類の対応（v163）：`NEARBY_KINDS[].t` がこのアプリの種類。まわりの施設で拾える種類（飲食店・コンビニ・お店・神社・史跡・展望・公園・学校・公民館・病院・施設・トイレ・駐車場・バス停・地名・Wikipedia）は全部 `WT` に対応する種類がある。**取り込んだものを `other` に落とさない**（オーナー指示）。
- 名前から種類を見分ける `_guessType`／`NAME_TYPE_HINTS` は **v238 から「いちばん長く当てはまった言葉」が勝つ**（同じ長さなら表の上が勝つ）。「道の駅」＞「駅」、「ショッピングセンター」＞「センター」。**名前の途中で拾うと危ない語（山・川・岳）は `/山$/` のように終わりで見る**（山崎町・山崎インターチェンジが公園にならないように）。語を足すときはこの2点を守る。

## 画面を移るときの後片づけ（v239）
- **`_closeAllSheets()`**：画面を移るときに開いていた窓を全部閉じる。窓は増え続けるので**名前を並べない**——`close〜`／`hide〜` の引数なし関数を全部呼び、それでも残る `position:fixed` の `.show` を外す。`SHEET_KEEP` は閉じてはいけないもの（toast・更新バー・案内・圏外バッジ・`#s1`／`#s2`）。
  - **閉じる以外のこともする関数は `SHEET_CLOSE_SKIP` に入れる**（`closeA2hs`＝ホーム画面追加の案内を「見た」ことにする、`closeStartChooser`＝はじめかたを二度と出さなくする）。`close〜` を新しく作るときに副作用があるなら、必ずここに足すこと。
  - 呼ぶ場所：`_doBackToS1()`（一覧に戻る）・`newCourse()`・`loadCourseData()`（コースを開く）。
- **`_resetTools()`**：コースを開くたび、道具を「スポット」に戻し、閲覧モードを解除する（**共有リンクで開いたときだけ**`_viewParams().on` を見てそのまま）。
- 入力欄も持ち越さない：`openNewCourseSheet()` は名前・エリアを空に、`openNearbySheet()` は検索語を空にする。
- シートは `#s2` の中にあるので、一覧画面では「見えないだけ」で開いたまま残る。**閉じないとコースを開き直したときに出てくる**（v239 で直した不具合）。

## 閲覧モード（共有リンク）の後片づけ（v240）
- `initViewMode()` は `viewMode = true` に加えて **`body.viewonly`／`viewing`（埋め込みは `embed`）** を付ける。この class は編集の道具・保存・配る・**「✎ 編集モード」ボタン（`#mobileEditBack`）まで消す**。
- **付けたら外す場所が要る**。`_leaveShareView()`（`_doBackToS1()` の先頭で呼ぶ）が class を外し、`history.replaceState` で `#d=`／`#j=`／`?course=`／`?view=`／`?embed=` を URL から消す。
  - URL を消さないと `_viewParams().on` が真のままで、`_resetTools()` が「共有リンクで開いている最中」と誤判定し、**自分のコースを開いても閲覧モードから出られなくなる**（v240 で直した不具合）。
  - 共有リンクで開いている最中（`initViewMode()` → `loadCourseData()`）は `_viewParams().on` が真なので、閲覧モードのまま保たれる。

## 案内（チュートリアル）の段の進み方（v240）
- 画面が変わったときだけ切り替える（v235）。移り先は **その画面の「まだ通っていない次の段」**（`_gdNextFor(scr, _gdI + 1)`）。
  - **その画面の最初の段へ戻してはいけない**。地図→一覧で①まで巻き戻る（v240 で直した不具合）。
  - **うしろ方向へは自動で動かさない**＝行ったり来たりしない（v235 の不具合の再発防止）。
  - 例外は**窓**（`GD_BASE_SCR = ['list','map']` 以外＝ユーザーが自分で開いた窓）。窓は順番に関係なくその説明を出す。

## 案内（チュートリアル）の文は画面から読む（v239）
- GUIDE の `t`／`d`／`must` に**ボタン名を書き写さない**。`《b》` と書くと `_gdText()` がそのときの画面から実物の文字を読む。
  - `《b》`＝その段の `sel` が指すボタン／`《b:#id》`＝別のボタン／`《b|←》`＝文字が無い（絵だけの）ボタンや、まだ作られていない窓のボタンの言い方。
  - トーストは `_gdPlain()`（タグを外す）。
- **ボタンの文字を書き換えるコードを書かない**。`newCourse()` が `btn.textContent` で別名に変えていたため、案内と画面が食い違った（v239 で修正：`innerHTML` を控えて戻す）。読み込み中の表示など一時的に変えるときは、**必ず元の `innerHTML` を控えて戻す**こと。

## 印は勝手に動かない（v164）
- スポットの Leaflet マーカーは `draggable: wp.type === 'node'`。**node 以外を draggable にしない**（`_applyViewLock`／`_unlockAllMarkers` も node だけ戻す）。
- 動かす流れは `startMoveSpot()`（編集画面から）→ `_moveWp` にスポットを入れ、`#moveBar`・`#movePin`（画面の真ん中に固定した同じ印）を出し、元の印を薄くする → `onMapClick` の先頭で `_moveCommit(latlng)`、または「ここに置く」で `_moveHere()`（地図の中心）。置くときは `_snapCustom` → `saveSnapshot` → 座標更新 → `clearCache(); scheduleRouting()`。
- 途中でやめる入口：`_closeAllPopups`・`setMode`・`toggleViewMode`・Esc。新しい画面や道具を足すときは `_closeAllPopups()` を通せば自動的にやめる。

## はじめかた（v165）
- `#firstTip` は「3つの入口」。表示条件は `_syncStartChooser()` 1か所（スポット0・編集中・なぞり中でない・共有リンクでない・×で閉じていない）。`redrawList()` の先頭で呼ぶので、増減のたびに自動で出入りする。`_scDismissed` は `loadCourseData`／`newCourse` で戻す。
- まわりの施設はスポットが無いときも動く（`_nbAnchorBounds` と `_nbDistToCourse` が地図の中心へ落ちる）。

## 高低差のなぞりと勾配の色（v166）
- 標高の補間 `_elevAtD(dists, elevs, x)`、勾配 `_gradeAtD(dists, elevs, x)`（前後 `SCRUB_WIN_M` の平均）、位置つき `_elevPointAt(d)`（`_elevData._dists` にキャッシュ）。
- 帯と PC のグラフは描くたびに `_elevLayout.band/pc` に余白と幅を覚え、`_scrubAttach` の pointer イベントが x → 距離に直して `_scrubTo(d)`。描画関数の最後に `_scrubSvg` を足す（「いまここ」より上）。
- 面の色は `_gradeFills`（同じ色が続く区間は1つの path）。しきい値は `GRADE_MID`／`GRADE_STEEP`、色は `GRADE_COL` の1か所。

## 曲がり角（v167）
- `_tryRouter` が `steps=true` で取り、`co.cues = _cuesFromLegs(legs)` を座標配列に付けて返す。`getCachedRoute` のキャッシュ・ミス時だけ `_cueCache[key]` に入る（ヒット時は経路サーバを呼ばない＝v119 の不変条件）。
- 道順に沿った一覧は `_routeCues()`：今の道順の区間キー（`_routesInUse`）の曲がり角を `_lastRouteCoords` の最寄り頂点（`CUE_SNAP_M` 以内）に寄せ、`_routeCum` の累積距離で並べる。`_cueList` に（座標参照＋`_cueVer`）でキャッシュ。
- v352：線が脇道へ入って同じ所へ戻る角は `_cueSpur` が見分ける。往復 `CUE_SPUR_M`(30m) までは、角を過ぎたあとの向きを1回だけ（まっすぐなら出さない）。`CUE_SPUR_MAX_M`(80m) までは、出る向きを1件足す。経路サーバの向きをそのまま使うと、印の置き場所しだいで逆の向きを言う。
- 出口は3つ：印刷用シート `_sheetCuesHtml`、歩く人の帯 `_nextCueInfo`（`renderNextBar` 内・分岐の案内が無いときだけ）、古いコース用 `fetchCuesNow`（編集画面のシートからだけ）。

## ルート調整（v169→v178）
- 調整点（`vps`）は**見えない・引きずれない**。案内（`vp.guide`）を付けた点だけ `_vpVisibleAt` が true。表示の反映は `_applyVpVis`。`viaVisible` は常に true のまま（手描きの道の点＝node の表示に使う）。
- 「ルート調整」（`mode==='via'`）では `_syncMapDrag()` が地図のドラッグを止める。地図の容器の `pointerdown` を `_initLineHold` が受け、`_nearRoute`（線から `LINE_HIT_PX` 以内）なら `_hold` を作る → 動いたら `_holdGrab` で点を作り（既にある点は `LINE_GRAB_PX` でつかむ）`_holdMove` で動かし、`_holdEnd` で `_snapCustom`→順序の取り直し→`clearCache(); scheduleRouting()`。動かさず `LINE_HOLD_MS` 押さえて離すと `showViaCtxMenu`。
- 当たり判定の線（`hitOverlays`）は `interactive:false`。旧 `onSegmentHitDown` は使っていない（残してある）。
- **順番（`order`）はつかんだ場所で決めて、引っぱった先で決め直さない**（v177）。`_vpPosAlong` は「今の道順」への射影なので、遠くへ動かした点で計算すると前後が入れ替わり、道順が行ったり来たりする。
- 引っぱり終わりに `_sweepOldVps(vp, grab)` が、つかんだ場所から引っぱった距離ぶん（`LINE_SWEEP_MIN_M`〜`LINE_SWEEP_MAX_M`）の中にある同じ区間の古い点を外す（案内付きは残す）。
- 広域（`z < ROUTE_SOLID_Z`）は `_routeDash()` が null、`_drawRouteBody` が切れ端と三角を作らない＝実線。

## 保存のきまり（v170）
- **自動保存はしない**。`_markDirty()` は `_dirty` を立てて保存ボタンの表示を変えるだけ。保存の入口は「保存」ボタン（`saveCourse()`）と `_askSaveBack()`（一覧に戻るとき）の2つだけ。
- `_persistDerivedQuietly()`（道順・標高のキャッシュ）は今までどおり `_dirty` が false のときだけ書く＝利用者の編集を勝手に保存はしない。

## 地図の描き直し（v173）
- `zoomend`／`moveend` は `_scheduleViewUpdate(zoomed)` だけを呼ぶ。実際の処理は `_applyViewUpdate` で 1 フレームに 1 回。**ここに処理を足すときは、拡大縮小のときだけ要るものか、動かしたときも要るものかを分けて入れる**。
- `_buildDisplayCoords` は `_dispMemo`（道順の配列・ズーム・線の太さ）で結果を使い回す。往復ずらしの中身を変えたら `_dispMemo = null;` を忘れない。

## 調整点の出し入れ（v178）
- `_vpEditing()`（`mode==='via'` かつ編集中）が true の間だけ、調整点が見えて `dragging` が有効になる。切り替えは `_syncVpEdit()`（`setMode` から呼ぶ）→ 各点の `_syncVpIcon` と `_applyVpVis`。
- 点を1つ作る道は `_makeVpOnRoute(lat, lng, snap)` の1本だけ（線のタップ `_viaTapAdd` と、線の引っぱり `_holdGrab` の両方がここを通る）。順番（`order`）はここで決めたものを後から変えない。

## 配るリンク（v184）
- 2通り：**リンクの中に入れる**（`#d=`／`#j=`・`_makeDataLink`／`_courseFromHash`・写真なし・保存先不要）と、**ファイルを置く**（`?course=ファイル名.json`・写真つき・QRコードはこちら）。
- `_viewParams()` が `location.hash` を見て `data` を返し、`initViewMode()` が最初に処理する。ハッシュはサーバに送られないので、静的配信でもそのまま動く。
- リンクに入れる中身は `_courseForLink()`（写真と stickers を外し `shared:true` を付ける）。長さの上限の目安は `LINK_DATA_MAX`。

## みんなのマップ（v185）
- サーバ無し。アプリと同じ場所の `library.json`（`LIBRARY_URL`）を `fetch` して並べるだけ。1件は `{name, area, by, at, d}` で、`d` は v184 のリンクの中身（写真なし・deflate＋base64url）。
- 開くときは `location.href = _shareBaseUrl() + '#d=' + d`＝配るリンクと同じ入口を通す（読み込みの道を1本にする）。
- 出すときは `_libHowTo()` が1行を組み立ててクリップボードへ入れ、`_ghEditUrl(LIBRARY_URL)`（GitHub の編集画面）を開く。人手で貼り付けて保存する運用。

## みんなの箱（v199→v200）＝ 誰でも・ボタンひとつ・すぐ反映
- **箱**＝合言葉のいらない共同の置き場。設定は `box.json`（`kind:'textdb'` 既定／`'firebase'`／`'off'`）。無ければ `BOX_DEFAULT`。
- 置き方は**中身と一覧を分ける**：中身＝`<箱の名前>-<ID>`（`{d:"配るリンクの中身"}`）、一覧＝`<箱の名前>`（`{courses:[{id,name,area,by,at,allowEdit}]}`）。一覧が小さいままなので毎回読める。
- 出す＝`_pubOut()` → `_boxPublish()`：**先に中身、あとで一覧**（一覧に載っている＝必ず開ける）。textdb は「読んで足して書き戻す」、firebase は行ごとに `PUT`（追記のみのルールが書ける）。
- 書き込みは `Content-Type: text/plain`（ブラウザの事前問い合わせを起こさない）。読み書きとも 12 秒で打ち切り。
- **箱は誰でも上書きできる**前提で作る（v369 からは署名で確かめる。下の「公開したマップの持ち主」）：`_boxNorm()` が名前・長さ・重複を必ず通し、`LS.boxMine` に自分の投稿を控えて一覧から消えていたら戻す（自己修復）。
- **永久保存**：`.github/workflows/box_mirror.yml`（10分ごと）が `tools/box_mirror.py` を回し、箱→`library/box-<ID>.json` に写して箱から外す。写したあとはアプリが `boxId` で気づき、**保存先のぶんだけ**を出す（`_libLoad` の `moved`）。
- 不変条件：箱に出すのは**写真を外した配るリンクの中身**だけ（`_courseForLink`）。箱が落ちても `library/` に写ったぶんは残る。

## 公開したマップの持ち主（v369）＝ 公開した端末だけが直せる・取り下げられる
箱は今もだれでも書ける。**書けないようにするのではなく、署名の合わない物を見せない・写さない・消さない**。確かめは2か所で同じことをする：見る側（アプリの `_boxVet`・`_boxOpen`・`_boxGone`・`_libOwner`）と、写す側（`tools/box_mirror.py` の `_signed`・`_bound`・`_clash`・`_sweep_deleted`）。**片方だけ直さない。**
- **鍵**：端末ごとに ECDSA P-256 を、最初の公開のときに作る（`_pubKeyGet`）。`LS.pubKey`＝`{pk,h,jwk}`。`jwk` は秘密の鍵で、端末の外へ出さない（バックアップにも入れない）。本番と試し版は同じ鍵（`LS_PEER`）。`h`＝鍵の印（`pk` の SHA-256 を base32 にした頭12字）。画面の確認番号は `h` を4字ずつ区切った物
- **番号**：`YYYYMMDD-k<鍵の印><4字>`（`_boxNewId`、`BOX_KID`／`KID`）。番号に鍵の印が入っているので、署名を外して中身を替えることも、ほかの人の番号で出すこともできない
- **署名の文**：箱の中身の所に `{d, k, pk, sm, sg}` を置く。`sm` は JSON の文で、`t` が `pub`（名前・作者・日付・中身の指紋 `h`・写真の入れ物ごとの指紋 `ph`）、`del`（取り下げ）、`own`（前からのマップの申し出）。一覧の行の名前や作者は信じず、`sm` の値を使う
- **持ち主**：`library/box-*.json` の `pk`。同じ番号（`cid`）・同じコース（指紋 `fp`）を持つ、鍵の違うマップがすでにあれば写さない。ただし、同じ鍵の前の版がもう載っていれば、本人の更新として通す（横から同じ番号を出されても更新が止まらない。`_clash`＝アプリの `_boxOthers`）。一覧のまとめも、持ち主が同じものどうしだけ。署名の無い投稿（v368 までのアプリから）は `ns:1` を付け、だれのマップも置き換えない
- **取り下げ**：署名が合うときだけ、同じ鍵・同じ `cid` の前の版もまとめて消す。`keys/gone.json` に残し、前の署名の使い回しで戻されるのを防ぐ
- **鍵ができる前のマップ**（`pk` の無い物）：だれからも動かせない。公開した端末が「公開」の頁を開くと申し出が箱に入り、`keys/waiting.json` に控えられる。管理者が画面の確認番号を本人から聞き、`python3 tools/box_mirror.py --approve <確認番号>` で認めると、その端末の物になる（一覧は `--waiting`）。**申し出はだれでも送れる。番号を本人から聞かずに認めない**。`ns` の付いた物には、申し出に番号が入っているときだけ鍵を渡す（名前も端末の印もだれでも名乗れる）
- 守れないこと：箱そのものを荒らして、写す前の投稿や取り下げの印を消されること（中身の差し替えはできない）／ほかの人が同じ名前・同じ作者名の**別の**マップを新しく出すこと／v368 までのアプリの画面（確かめをしない）
- **壊れた投稿で止めない**：写す道具は1件ずつ失敗を受け止めて、その行を箱から外す（`main` の try、`_safe`）。一覧が読めない文字になっていたら、もう一度読んで同じなら空として書き直す（`_boxIdx`）。**通信の失敗と取り違えない**
- 公開した端末でないとき（端末を替えた・データを消した）は、公開の前に `_boxTaken` が断る
- 作者の端末の `_boxMirror` が写すのは、自分の鍵のマップだけ。ほかの人のぶんは GitHub の自動の仕事が写す

## みんなのマップ（v185→v197）
- 一覧：`_libLoad()` が ① 保存先が GitHub Pages なら `_libScanDir()` で **`library/` と一番上の両方**を GitHub の一覧 API で読み、中身は同じ場所（`library/<名>.json` / `<名>.json`）から取る ② だめなら `library.json`（`{courses:[…]}`）。
  - v365：GitHub の一覧 API は、同じ回線から1時間60回まで。断られたときは `_libFiles()` が控え `library/index.json`（`LIB_INDEX_URL`。`{files:[{path, sha}]}`）から同じ形の一覧を作る。控えも読めなければ `_libLoad()` は失敗を投げる（**空の一覧を返さない**）。一部だけ読めた一覧には `part` が付き、`_libCache` には入れない（`_libKeep`）。
  - 控えは `box_mirror.yml` が、写したマップを送り終えたあとの**別の段**で作り直す（`tools/box_mirror.py --index`）。写す段と一緒にしない＝控えの失敗でマップを失わない。
  - 1 件の形は 2 通り：アプリが作った `{name, area, by, at, allowEdit, d}`（`d`＝配るリンクの中身）と、**「書き出す」で作ったコースのファイルそのもの**（`{name, wps:[…]}`。`file:'<保存先での道>'` を持ち、`?course=<道>` で開く＝写真も出る）。
  - `LIB_SKIP`＝一番上にある**コースでない `.json`**（`version.json`・`package.json` など）。読みにいかない。
  - `_safeCourseFile()` が受けるのは**同じ場所の `.json` だけ**：`library/` の 1 階層だけ許し、`..`・`/`・`\`・`: ? # % < > " | *`・先頭の `.` を弾く。ファイル名の日本語は可（v197）。
- 出す：`openPublishSheet()` →（名前・見た人にできること）→ `_pubGo()` が `_ghPutFile(path, text, message)` で **GitHub の contents API に PUT**（v193）。合言葉は `LS.ghToken`（この端末のみ）。GitHub の `/new/main?value=…` 方式は中身が大きいと GitHub 側がエラーになるので**使わない**。合言葉を使わない道は `_pubByFile()`（ファイル保存＋アップロード画面）とコピー。
- 「見るだけ」は `_courseForLink(course, {allowEdit:false})` が `noEdit:true` を入れる＝受け取った側の `_isLockedShare` が効く。

## ポイントの表示（v241）
- ボタンは2つで中身は同じ：スマホ `#mobilePtsBtn`（右の列）／PC `#btnPts`（右上）。どちらも `data-pts` を持ち、`_ptInit()`（`initMap` から）が `_ptBindHold` を付ける。**タップ＝`ptCycle()`、長押し（`PT_HOLD_MS`）・右クリック＝`openPtSheet()`**。長押しのあとに来る click は切り替えにしない（`held`）。
- 状態は2つ：`_ptLevel`（0=すべて／1=コースに入っているもの＝`_onRouteOf`／2=線だけ。**保存しない・コースを開くと `_resetTools` → `_ptReset` で 0**）と `_ptHideTypes`（種類ごとに隠す。**`LS.ptHideTypes` に端末ごと**）。見えるかどうかは `_ptShown(w)` の1か所で決める。
- **隠すのは2か所だけ**：`_declutter()` が束ねる前に `_ptShown` で外す（`show(w,false)`＝opacity 0・押せない・名札も隠す。隠した印は「+n」に数えない）／`_applyVpVis()` が「線だけ」のとき分岐・注意の案内の印を隠す（ルート調整中の点は道具なので出す）。反映は `_ptApply()`（`_declutter`＋名札の置き直し＋ボタンの見た目＋開いている画面）。
- **表示だけの約束**：この区画から `_markDirty`／`saveSnapshot`／`clearCache`／`scheduleRouting` を呼ばない（静的検査で見張る）。データ・道順・番号・当たり判定は変わらない。画像保存・印刷用シートの地図は画面と同じ見え方になる（`_captureMapCanvas` がトーストで知らせる）。
- 新しい印が見せ方のせいで見えないときは `_ptRevealNew(list)`（スポットを置く・まわりの施設の取り込み・調整点をスポットに・周回にする）。レベルのせいなら「すべて」に戻し、種類の設定のせいならそう言うだけ（設定は勝手に変えない）。**印を作る入口を足したら、ここも呼ぶこと。**
- 長押しで開いた直後は、指を離したときの「タップ」が開いたばかりの画面の外側に当たる。`_ptGuardUntil`（指を離すまで＋0.45秒）の間は外側を押しても閉じない。
- 印の `pointer-events` を戻すコード（`_setMarkersClickable(true)` など）は、`_clusterHidden` の印を押せる状態にしないこと（隠した印が見えないまま押せてしまう）。

## 並べ替えの画面（v241）
- 並べるのは `_roTargets()`＝**コースに入っているものだけ**（立ち寄り先・取り込んだ施設は道順に関係しない）。戻すのは `_roApplyOrder(from, to)`：**コース外の印の席はそのまま**、コースの印の席だけを新しい順で埋める。
- 見出し（題名＋「閉じる」）は `position:sticky; top:-8px`（窓の上の余白ぶん）で貼り付け、下まで流しても右上の隅に残る。ポイントの表示の画面は見出しを流れない側に置き、中身（`.pt-body`）だけが流れる。

## みんなのマップの写真（v242）
- 出す：`_sharePhotos()` が写真を 640px・画質0.6 に作り直す（1スポット最大 `PHOTO_MAX_PER_SPOT`・全部で `SHARE_PH_TOTAL` 字まで。入りきらない枚数は `over` で知らせる）→ `_phChunks()` で `SHARE_PH_CHUNK`（約70万字）ずつに分け → `_boxPublish()` が `<箱>-<ID>-ph`、`-ph1`、`-ph2`…に置く（1つずつ1回やり直す）。一覧の行の `ph` は**置けた数**（v202〜241 の 1/true は「1つ」）。`_boxNorm` はこの数を消さない。
- 見る：`_libOpenBox()` が `_boxPhUrls()` で全部の在りかを `_sharePhSet()` に渡し、開き直したあと `_applySharePhotos()` が同時に取って `_phMerge()` でつなぐ。保存先に写したコースは `ph` が `library/box-<ID>-photos.json`（1つにまとめたファイル）。
- 写す：アプリ（`_boxMirror`・作者の端末）も道具（`tools/box_mirror.py`・GitHub の定期実行）も、**分けて置いた全部を読めたときだけ**写す（1つでも欠けたら今回は写さない＝写真を落とさない）。写したら箱の写真は全部空にする。道具の `_url()` とアプリの `_boxUrl()` は**同じ場所を作ること**（v241 まで道具だけ写真の場所を作れず、写真が一度も写っていなかった）。
- 補う：`_backfill_photos()` が、`library/` にあって写真の無い `box-<ID>.json` に、箱に残っている写真を写す（調べたら `phChecked`）。
- 作者の端末（合言葉あり）から出したときも `_boxMirror([entry])` を通す（写真なしの写しを別に作らない）。
- 配るリンクの `icon` は実物（data URI）を入れる（`_makeDataLink`）。`idb:` のままだと他の端末では出ない。

## 重くしないための約束（v243）
- **`window.innerWidth` などの配置に関わる値をループの中で読まない**。読むとブラウザは画面の配置を計算し直す（直前に見た目を書き換えていると毎回）。`isMobile()` は1回の処理の間だけ答えを使い回す（`_isMobC`。`setTimeout(0)` と `resize` で捨てる）。新しく画面の大きさを使う関数を作るときも、ループの外で1回だけ求めること。
- **写真（data URI・数万〜数十万字）に `indexOf` を使わない**。先頭を見るなら `startsWith`。`_isPhotoRef` は印を描くたびに呼ばれる。
- **印1つの出来上がりごとに全部をやり直さない**。シールの出来上がりは `_declutterSoon()`（まとめて1回）。
- 測り方：`scratchpad` の `perf_local.py` のように、CPU を4倍遅くして（`Emulation.setCPUThrottlingRate`）コースを開き、50ms を超える処理（longtask）の最長と合計を見る。WebKit は longtask が無いので setInterval の止まりで測る。

## 閉じられない画面を作らない約束（v244）
- **新しい窓（`window.open`）で同じアプリの画面や写真を開かない**。ホーム画面から開いたアプリには「戻る」も「タブを閉じる」も無く、出られなくなる。写真は `openFullPhoto`（アプリの中の `#photoView`）、同じアプリの画面は `_openInApp(url)`（ホーム画面のアプリではその場で開く）。外のサイトはアプリ内ブラウザに「完了」があるので `window.open` でよい。
- **閉じるボタンはいつも見える所に置く**。中身が長い窓は、下のボタンの段を貼り付ける（`.fsh > .ds-row` などの sticky）か、上の右隅に「閉じる」を貼り付ける（並べ替え・ポイントの表示・リンクを作る・動作確認・新しいコース）。上端はノッチ（`--sat`）より下。
- **閉じる関数には名前を付ける**（`close〜`・引数なし）。画面を移るとき `_closeAllSheets()` が全部呼ぶので、名前が無い窓は残る（v244 のリンクを作る窓）。
- 新しい窓を足したら、`scratchpad/app/audit_close.py` の一覧に加えて点検する（回帰テストにも主な窓の押して閉じる検査がある）。

## 上の帯と右の列（v245）
- スマホの上の段は「戻る」だけ。保存・公開・現在地（追いかける）は右の列のアイコン（v247）。右の列は「戻る」と同じ高さ（`max(8px, var(--sat))`）から1列に並べる。ボタンを足すときは、横向きの低い画面（667×375・812×375：ホームバー21px）で下の棚に重ならないかを回帰テストの WebKit の検査で確かめる（足りなければ `max-height:380px` の決まりで見た目を小さくする。押せる範囲は .tap::after で 44px）。
- 保存の状態は `_setSaveState` が PC の上バー（文字）と右の列（名前＝aria-label・色）の両方に出す。右の列の保存の絵は書き換えない。
- 現在地はスマホでは「追いかける」（`toggleFollowMode`）だけ。PC は「現在地」（`gotoCurrentLocation`）。範囲外の知らせはどちらも出す。
- 閲覧モードの「次のスポット」の帯（`#nextBar`）は「戻る」と右の列の間に、左右同じすきまで真ん中に出す（v248。横向きは幅 440px まで `margin:0 auto`）。右の列は帯の下へ下げず、「戻る」と同じ高さから。スタンプはスマホでは右の列のアイコン（`#mobileStampBtn`・v249）で、札 `#stampBar` は PC だけ（右下）。
- 横向き（`orientation: landscape and max-height: 500px`）も帯は「戻る」と右の列の間の真ん中。幅の広い横向きでは PC 向けの `#nextBar`（左上・幅 380px）が効くので、横向きの区画で必ず上書きする。
- 上に固定する部品を足したら、帯と重ならないか回帰テストの WebKit の検査（縦・狭い横向き・広い横向き）で確かめる。

## ノッチ（ステータスバー）の下（v161・v245・v246・v257〜v261）
- **地図はノッチの下まで出す。ノッチの部分を無地の帯にして隠さない**（オーナー指示。v161・v245・v261 で3回言われている）。`viewport-fit=cover`＋`black-translucent`。
- iOS 26 以降のホーム画面のアプリは、ノッチの下に描いた物に上から約 95pt のぼかしを重ねる。**ページから止める方法は無い**（v261 に試した：上の端の透明・不透明の箱、地の色、theme-color、color-scheme、iframe、スクロール。どれも残った）。押す部品は `--sat`（ノッチ＋36pt・少なくとも 98pt）でぼかしの下に置く。上に固定する部品を足すときは必ず `--sat` を使う。
- ステータスバーの形は「ホーム画面に追加したとき」のものが使われ続ける。普通の形（`default`）で追加したアイコン（v257〜v260 のあいだ）は、ページがステータスバーの下から始まり `--sat0`＝0。
- `--sab` は `max(env(safe-area-inset-bottom), var(--sab-min))`。`<head>` の script がホームバーのある iPhone に 34pt・iPad に 20pt を入れる（v260）。下に固定する部品は必ず `--sab` を使う。
- 一覧 `#s1` と地図 `#s2` は固定（`position:fixed`）で `background-color` のある箱（v258）。

## 絵地図（v370）＝ はじめの見た目。藍の町・白の町は設定で選べる（標準＝OSM の絵は v375 で外した。`_dmStyle === 'off'` は `?ui=old` だけ）
- **見た目の選び**：`_dmStyle`（`fp_dm_style`）＝ `ehon`／`aizome`／`kinari`／`off`。`_ehOn()` が真のときだけ絵地図の作りになる。前から使っている端末も、`LS.ehFirst`（`fp_eh_first`）が無ければ1回だけ絵地図へ移り、そのあと選んだ物は残る。`?ui=old` と埋め込みには出さない（`_loadDmStyle` は2回呼ばれるので、選択肢から外す処理は「あれば外す」で書く）
- **地図（切り紙）**：`DM_STYLES.ehon` と `EHON`。陰影起伏図は読まず、標高の絵（`dem_png`）だけから描く。`_dmDrawTile` は絵地図のとき `_ehDraw` を描いて終わる（藍・白の描き方とは別）
  - `_ehRelief`：1マス分の H（谷の底から紙何枚分の高さか）・F（森か＝傾きが `slope` より急）・S（日なたの度合い）。まわりまで読むので継ぎ目に段が出ない。届かなければ null＝緑の地に道と川だけ
  - 谷の底の高さ `_ehLow`：z10 の標高で、まわりの低い所を探してならした値。場所だけで決まるので、どの土地でも歩く谷は明るく、どのマスから見ても同じ値になる。コースの標高などで決めると、マップごと・入口と見る画面で色が食い違う
  - 紙の形 `_ehShape`：升目の値が段より高い所の輪郭を1周ずつ閉じて結ぶ。升目の外周は `_ehUp` が低い値にしておく（輪郭が必ず閉じる）。影は `shadowBlur` を使わない（1マスに3倍の時間がかかった）。薄い面を5回ずらして重ねる
  - 木立 `_ehWoods`：世界の升目の番号（`_ehHs`）で場所が決まる。数本ずつに間を空ける（依頼者 2027-01-01「木が多すぎて逆に不自然」）。木立は丸いまとまり（`mura`。升目に沿った帯で決めると、木が縦一列に並んで見えた）。実際の木の位置ではない。**木の場所は拡大・縮小で変わらない**（依頼者 2027-01-02「同じ場所に直す」）：`_ehTrees` が、木ごとに生まれる段階（z14〜18）を決め、それより拡大しても同じ地点に立てる。拡大すると次の段階で生まれる木が間に増える。あとから生まれる木は、先の木を隠す所には立てない（`kasa`）。川・道・家のある升目（`_ehBusy`）には掛けない。z13 には木を立てない（z13 のデータには細い道が無く、z14 で道が現れた所の木が平均 37% 消えた）。マスの端にまたがる木は両方のマスが半分ずつ描くので、となりのマスのデータも読む。`EHON.waitMs` までに届かなければ端の木を省いて描き、届いたら描き直す（`D.late`）
  - 速さ（chromium・4倍遅い環境・768px のマス）：前の描き方 57〜73ms、切り紙 z14 121・z15 113・z16 71・z17 41ms
- **印**：道の上には番号だけ（`_ehDot`）。絵（`EH_ART`・`_ehKind`＝種類と名前で決める。名前は、いちばん後ろで終わる言葉を採る＝「若桜橋」は橋、「神社の駐車場」は駐車場。表は `EH_NAME`。直したら `library/` の全部の名前で前後を比べる）と名札は別の層（pane `eh`、`_ehPlace` → `_ehFit`）。**絵は、そのスポットの番号の真上にだけ立てる**（依頼者 2027-01-01「実際にそこにはない棚田の絵があると紛らわしい」）。空いた所へずらさない。名札は絵の下・横か、番号のまわり16の向き。番号・ほかの絵と名札・ルートの線・地名・画面の端・ボタンへの重なりを費用にして一番安い所に置き、狭ければ 小さい絵 → 番号と名札だけ → 番号だけ の順に省く。名札から見てほかの番号の方が近い所は避ける（`far`）。置く順を変えて4通り試す。数値は `EH_PUT`
- **地名をよける**：絵と名札を置いたあと `_ehNames()` が、札・番号・ルートの線に掛かる地名を `_dmNameShift` で描き直す（藍・白と同じ仕組み。絵地図では札の四角を `_ehCov` から渡す）。だから `EH_PUT.name` は軽くし、ほかのスポットの丸に重なる罰 `dot` を別に置いた
- **名前の正規表現に後ろ読み `(?<!…)` を書かない**：古い iPhone でアプリ全体が動かなくなる。`(^|[^若])桜` のように書く
- **絵の層は長押しを通す**：`_initWpAddHold` は `.ehi` の上でも受ける。線を描く・ルート調整・道を追加の間は `body.ehthru` で指を受けない
- **写真のシール**：`_ehPlace` が `_ensureSticker` を頼む（番号の印は写真を使わないので、ここで頼まないとずっと出ない）
- **色と書体**：手書きの `#ehCss` と、ほかの CSS の色を読み替えて作る `#ehAuto`（`_ehBuild`・`EH_COL`）。JS の中の色は `_ehc()` に通す。藍・白の CSS は触っていない
- **画面**：入口 `_ehEntry`／歩く画面 `_ehWalk`・`_ehTrail`（`body.ehwk`）／線の道具の間は絵が指を受けない `_ehThru`（`body.ehthru`。種類を先に選ぶ絵の並びは v374 で外した）
- **描く順と、届かないとき**：家 → 道の順（逆だと、町なかで家の四角が道を隠す）。標高が届かないマスは緑の地に道と川だけを描き、`EHON.retryMs` ごとに `EHON.retry` 回まで描き直す。届かなかったことは3回まで控えに入れない（`_nvThNo`）
- **名札の場所を決め直す時**：`_ehPlace` は中身が同じなら何もしない（鍵 `_ehK`）。地図がずれている間に決めた場所は、戻ったときに `_ehK = ''` にして決め直す。①窓を閉じて `EH_PUT.back` 後（`_ehUn`）②画面の幅が変わって `EH_PUT.turn` 後（ボタンと帯が並び直ってから）。鍵には、シールができる前の写真も入れる（入れないと `_ensureSticker` まで進まない）
- **Safari の下の帯**：`#nvBotCap` に、画面の左下の端に見えている面の色を写す（`_nvBotSync`）。`body.ehc`（いちどでも絵地図を出した印）の間は、ほかの見た目でも写す。`eh` だけで出し入れすると、最後に写したクリーム色が残る
- **場所を動かす・歩く範囲の間**：絵・名札・番号の印は指を受けない。iPhone の Safari は、指の近くの押せる物を拾う（Playwright の click では出ない）
- **外から来るマップ**：共有リンク（`_courseFromHash`）とファイル（`loadCourseFromFile`）は `_courseOk` を通す。id・種類・印は決まった形だけ。中身を HTML に入れる所を増やすときは `escHtml`
- **検査**：前からの検査は「藍の町を選んだ端末」で回し（`_ai_de_mawasu`）、絵地図は `fix370_checks`、重ね紙と山は `fix370b_checks`（chromium）・`fix370c_checks`（webkit）
- **重ね紙**：`#ehCss` の「v370：重ね紙」。`::before` が表の紙（色 `--p`）、`::after` が下の紙（`--q`）、形は `--c1`〜`--c6`、影は `--ps`。形は `clip-path`、影は親の `filter` で付ける（同じ要素に両方を付けると影が切れる）。波のふち・ざらつきは `_ehPaper` が作る。`overflow` のある箱に入れると、上にはみ出す紙のふちが切れる
- **高低差の山**：`_ehYama` が SVG を描く。入口 `_ehHill`（開いていないマップは `_evOf` が保存の標高から）・表紙 `_ehCvSync`・見ると作るの下の窓 `_ehEvSync`・PC と情報の図 `_ehBand`。坂の区間 `_evRuns` は前からの図 `_nvmBand` と共用。定数は `EH_EV`（起伏 `min` より小さいコースは低く描く）。画面全体の印は `ehyama`（山がある）・`ehbig`（開いている）・`ehst1`（右の1枚の紙）。部品の名前 `.ehev` と同じ印を body に付けない
- **道が隠れないように地図をずらす**：`_ehSee` が、表紙の札と開いた図の上に道が見える所まで地図を動かし、閉じると元の中心へ戻す。地図の合わせ直しや標高の到着が札より後に来るので、そのつど呼び直す。開いた図をなぞった地点が隠れるときは `_ehScrubSee` が動かす（戻す先は `_ehSh.o`）

## 地図を裏の流れで描く（v373）
- `_dmDrawTile`（層・縮図・入口・印刷・保存画像の全部がここを通る）は、使えるときは **Web Worker** に描かせる（`_dwUse` → `_dwDraw`）。描き方は1つだけ：`DW_F` に並べた関数を `toString()` で、`DW_C` の定数を JSON で裏へ渡す。**描く関数から新しい関数・定数を使ったら、`DW_F`・`DW_C` に足す**（足し忘れると裏で失敗し、画面の側で描く。`_dw.err` に理由、`_dw.n.main` に数が出る。`fix373_checks` が0件を見る）
- 通信は画面の側（`_dmRaw`）。サービスワーカーの控え・圏外の知らせ・ほかの機能（道に寄せるなど）と同じ物を使う。裏へは生のデータだけを渡す
- 描き終えたマスは `DW_BOX`（Cache API。`fp-dm-v1`、試し版は `fpb-dm-v1`）に JPEG で残す（`DW.keep` 枚・`DW.days` 日）。鍵の頭は裏へ渡す文の印なので、描き方・色・定数を変えると自動で描き直しになる。端末の空きが少ない（`DW.full`）ときは残さない。`?nosw=1` の解除で一緒に消える（その回は残さない。残すと、消した直後に作り直してしまう）
- 地名は画面の側で書く（札をよけて動かすため）。前は、地名を1つ書くたびに1マス全部を読み戻していて、これが一番重かった。今は届いた絵から下の控えを切り出す
- 前の描き方に戻る条件：Worker・OffscreenCanvas・createImageBitmap が無い／裏が止まった（`_dwStop`、または返事が無いまま時間切れ）／`_dmGet`・`_dmShadeGet`・`_ehDemGet` が差し替えられている（検査）
- 画面から外れたマスは `_dwDrop` でやめる。標高やとなりのマスが遅れたときは、先に描いた絵を出し、届いたら描き直した絵を送る（`coords.again`）。描き直し待ちの絵は控えに残さない
- 遅い端末：手の空いたときに同じマスをもう3回描き、いちばん速い回を記録する（`LS.dmSlow`）。`DW.slow` を超えたら、次に地図を出すときから細かさを3→2にする（`_dmPx`）。**測る間に通信が混ざった回は使わない**（混ざると、電波が悪いだけの端末まで粗くなる。v373 の検品で見つかった）。遅いと出た端末は開くたびに測り直すので、たまたま忙しかっただけなら元に戻る
- **下に敷く地図（v374。`_un…`）**：上の地図が出そろって `DW.idle` ms 手が止まったら、①1段引いた地図 ②次に拡大した先のマス（描いて `DW_BOX` に残すだけ。`warm`）③コース全体より広い地図、の順に、`DW.tanomu` 枚ずつ描く。層のクラスは `fp-shita`、1マス `DW.low` 画素。指が動いている間・圏外・画面が隠れている間は頼まない。拡大中は伸び縮みだけで、マスの入れ替えはしない。裏の流れが使えない端末では敷かない。**広いほうは z13 まで**（z14 だと、z13 まで引いたとき最大40%空いた）。開いた直後・見た目を替えた直後だけは手が止まるのを待たず、広いほうのうち画面のまわりの数枚を、上の地図が3分の2まで出た所で頼む（`_unHaya`。弱い電波では `DW.saki` ms で頼む。最初から一緒に頼むと上の地図が0.9秒遅れる）
- **描くときの長さと色は、画面の px で決めない（v374）**：`_ehIe` は `e`（z16 の1px）を基準にする。px で決めると、拡大が1段変わるたびに建物の色と形が変わる。地理院のマスは外へ 80/4096 はみ出して切れているので、継ぎ目の建物は切り口の座標でなく、z16 の境目の線との交点で色を決める
- **となりのマスのデータを先取りしない**：試したが、弱い電波では先に要るデータと回線を取り合い、地図が出るのが前の版より遅くなった。通信の順は `fetch` の `priority` で決める（道と家＝high、標高＝low）
- 「地図を読み込めません」の札：裏の流れで描くと、下地の失敗が道のデータの失敗より先に届くことがある。先に来た分は `_mapMsgW` に数え、`_mapMsgChk()` が「見えているマスが1枚も描けていない（`cv._dmNo`）」ときだけ札を出す。失敗の届く順番に頼らない

## 新しいデザインの地図と札（v263）
- 画面に映ったマスを、その都度、地理院ベクトルタイルから canvas で描く（`_applyDesignMap`・`_dmDrawTile`・`_mvtShapes`・`_dmGet`）。z12〜z16 はその段階のタイル、z17 より先は z16 を引き伸ばす（v264）。データが無いマスは透明。付け外しは `_applyViewLock` と `cycleDesignMap` から。
- 色は `DM_STYLES`（aizome・kinari）。`DM_STYLE_ORDER` の off は いつもの地図。閲覧モードは `LS.dmStyle`（`_dmStyle`）、編集モードは `LS.dmEditStyle`（`_dmEditStyle`・最初は off）。今のモードの色は `_dmCur()`。
- 札と名前の帯は `_dmMarks()`（off でなければ、編集・閲覧とも）。`wpIcon` の先で `_dmBadgeIcon`、`updateTooltip` で帯の色、`_wpIconSize` で札の大きさ。写真のシールを選んでいればシールが優先。
- 道順の点線は閲覧モードだけ `_dmRouteSync`（表示用の座標を使う。`routeLine` などは透明にするだけ。当たり判定 `hitOverlays` は触らない）。
- 画像の保存（html2canvas）の前の色の塗り直しは、札（`.fd-bd`）と帯では行わない。
- 画面全体の色（v265）：`_fdApply()` が `body.fd` を付け外しする（`_dmMarks()` と同じ条件）。上書きの CSS は `_fdBuild()` が起動時に1回、自分の CSS から作る（暖かい色 → 藍系・`_fdMap`）。CSS に新しい色を足しても自動で藍系になる。JS で直接書く色は `_fdc(色)` を通す。
- 高低差のグラフの色は `_evC()`、上の印は `_evMark()`、勾配の色は `_gradeCol()`。
- 距離・時間：地図の帯と「見る」の札は今の道順から（`_nvmSumNow()`）、一覧は保存した控えから（`_nvSum()`）。どちらも式は同じ（v347）。
- 道の太さ（v267）：`rw(f)` は道幅の区分（rnkWidth）と道の種類（rdCtg → `DM_ROAD_W`）の太いほう。種類のある太い道は倍率 `KM`（`DM_ROAD_SHRINK`）で、縮めても細くなりすぎない。
- 地名（v266）：`_dmDrawNames` が z14 の label を各マスに描く。マスの外へはみ出す字は描かない。色は `DM_STYLES` の name・halo。

## スタンプラリー（v100→v250）
- 押す仕組み：閲覧モードで位置が入ったとき（➤ 追いかける）、`VISIT_RADIUS_M`（10m・v251）以内の**コースに含まれるスポット**（`_courseSpots()`＝S・番号・G）に記録（`_visits`・この端末の `LS.visits` だけ）。次のスポット・到着・カードのフリックも `_courseSpots()`。作る人の画面で全部のスポットが要るところは `_allSpots()`。
- v364：印のすぐ前の道（ルートの上で印にいちばん近い所。`_stampFoot`）に 10m まで近づいたときも押す。印がルートから `STAMP_OFF_M`（40m）より離れていれば、印のそばだけ。出発とゴールが隣り合うルートでは、途中のスタンプが半分になるか、ルートの中ほどを通って（`_walkMid`）終わりのほうに来るまで、ゴールを押さない。
- v366：「着きました」「ゴールに着きました」も、印と `_stampFoot` の近い方まで `ARRIVE_M`（25m）で決める（`_spotDist`）。「次」は道のりで決めるので、印までの直線だけで見ると、着く手前で1つ先のスポットに変わる。「ここへ案内する」（`_guideArrive`・`_nvmGoTo`）は印までの距離のまま。
- 見せ方（v250）：スタンプの絵は `_stampSvg`（枠 `STAMP_FRAMES`×色 `STAMP_INKS` を歩く順で回す・真ん中は `_stampKanji`）。押した瞬間 `_stampFx`（順番待ち `_stampFxQ`）、全部そろったら最後のあとに `_stampDoneFx`（完歩之印 `_stampSealSvg`・紙吹雪）。スタンプ帳 `openStampSheet`。記念の1枚は `_goalSeal`。
- 演出は `.st-fx`／`.st-done` を body に足して出す（`close〜` 関数があるので画面を移ると消える）。検査で `_checkVisits` を呼んだら、後の検査の画面を覆わないよう `closeStampFx()`・`closeStampDone()` で片づける。

## わたしの写真（v253）
- 歩いた人の写真は `LS.myPhotos`（{コースのキー: [{id, wp, at, nm, cv?, put?}]}。キーは `_myKey()`＝コースID、無ければ 'n:'+コース名）に一覧、写真そのものは IndexedDB（`id`＝長辺1600、`'mt:'+id`＝小さい見本360）。`gcPhotos` は両方を残す。
- 入れる：`myCam(wpId, pick)` → 隠した input（`#myCam` は capture／`#myPick` は multiple）→ `_myAdd` → `compressImageTo` → `_myAddData(full, wpId, quiet)`。検査は `_myAddData` を直接呼ぶ。input の `click()` は押したその場で呼ぶ（あとから呼ぶと iPhone は開かない）。
- 見る：カード `_myCardHtml`、スタンプ帳の枠 `.sb-myph`、アルバム `openMyAlbum`、全画面 `openMyStory(i)`（`_myStoryShow`・`_myStoryTick`（rAF）・`_myStoryPause`・`_myStoryGo`）。保存 `_myStorySave`（`navigator.share({files})`、できなければダウンロード）、消す `_myStoryDel`。
- カードの写真の入れ替え：`_vipCoverPick` → `#myCover` → `_vipCoverAdd`／全画面の `_myStoryCover`。歩く人（`body.viewonly`）は印 `cv`（`_myCoverOf`）でカードに出すだけ（コースのデータは変えない）。自分のコースは `_vipCoverCourse` で `wp.photos` の先頭に入れる（前の写真は残す。写真は `restoreSnapshot` の対象外＝取り消しで戻らないので、消さない）。
- `compressImage(file)` は引数1つのまま（`toAdd.map(compressImage)` から呼ばれる。引数を足すと map の番号が大きさになる）。大きさを選ぶのは `compressImageTo(file, px, q)`。
- `.tap{position:relative}` は CSS の後ろの方にある。`.tap` を付けた部品を `position:absolute` にするときは選び方を強くする（例 `.vip-photos .vip-more`）。

## スポットの解説を名前から探す（v252）
- `_descLookup(名前, 緯度, 経度, force)` → `_descFind`：ウィキペディアの地理検索（`_descGeoList`・約5km四方ごとに1回）で名前が同じ近くの記事 → 名前で検索（同じ名前で、座標が `DESC_NEAR_M` 以内か本文に `_descAreaWords()` の市町村名）→ ウィキデータ（座標が近いもの）。ネットは `_descGet` の1か所（検査で差し替える）。
- 説明の扱いは `_descKind`（empty／note＝取り込みのメモ「（情報：…）」／own＝書いてある説明）と `_descMerge`。own は上書きしない。
- まとめて入れるのは `descFillAll(manual)`。自動は `_descDoneGet/_descDoneSet`（コース・スポット・名前ごとに1回）。結果は `LS.descCache` に覚える。
- v254：`_descFind` の順は ①地理検索の近い同じ名前の記事 ②同じ名前の記事（近い／本文に市町村名）③文化遺産オンライン（`DESC_JPS`＝ジャパンサーチ・`database === 'bunka'`・3km 以内・`DESC_MAIN_RE` で主屋などを先に・解説文は CC BY）④ウィキデータ ⑤ウィキペディアの本文の文（`_descSentences`・`_descSentenceOk`＝一覧の1行は使わない）。
- `_descAreaWords` は都道府県を除く（県の名前だけでは確かめない）。`_descFreshNote` は名前を付けた地理院の記号の古いメモを直す。`DESC_VER` を覚えた結果の鍵と「自動で探した」印に入れる（探し方を変えたら上げる）。
- v255：説明の種類に `found`（名前から探して入れた解説＝出典の行 `DESC_SRC_RE` がある）を足した。まとめて探す `descFillAll` は empty／note だけを探し、found と own は飛ばす。重なった解説は `_descDedupe`、探し直すときは `_descStripFound` で外してから入れる。`descFillAll` は `DESC_WORKERS`（2）並べて、コースのスポット（`_stampOrder`）から先に探し、`_descProg` で「n / m」を出す（`#toastBox` の `.toast.sticky`＝数えず消さない）。閲覧モードでは止めない（コースを替えたら止める）。
- v256：地域の解説集 `data/desc/`（`DESC_LOCAL_INDEX`＝県ごとの範囲 → 県のファイル）。`_descFind` の最初（⓪）に `_descLocal` で読み、名前（`aka` も）が同じで `DESC_LOCAL_M`（300m）以内のものを使う。出典の行は「（出典：地域の解説集（src））」で `DESC_SRC_RE` に含める。地理院の記号のメモ（`DESC_GSI_NOTE_RE`）に解説を入れるときは種類の1行を外す。項目を足すときは、確かめた事実だけを自分の言葉で書き、src・u・at を必ず付ける（静的検査が見る）。
- 新しい版の確認 `watchVersion` は起動時に加えて、`visibilitychange`（表に戻った）・`pageshow`（persisted）でも `_watchVersionSoon` から呼ぶ（`UPD_RECHECK_MS`＝5分に1回まで）。
- 正規表現の後ろ読み（`(?<=`・`(?<!`）は使わない。古い iPhone（iOS 16.3 まで）ではインラインの JS 全体が読み込めず、アプリが動かなくなる（静的検査あり）。

## 地図の回転（v278・閲覧モードだけ）
- Leaflet の中は北が上のまま。`mapPane` だけを CSS の `rotate` で画面の中心を軸に回し、印の中身と名前の帯は逆に回して立てる（`body.fp-rot`・`--fp-nr`）。
- 回しているとき（`_rotOn`）だけ効く直し：`leafMap.mouseEventToContainerPoint`（画面→Leaflet の座標に戻す）、`L.Draggable._onMove`（地図の箱だけ）、`L.GridLayer._getTiledPixelBounds` と `L.Renderer._update`（対角線まで広く）、`L.Tooltip._setPosition`（帯の軸）。北が上・編集モードでは元の処理そのまま。
- アプリが自分で計算する画面の位置（`latLngToContainerPoint` など）は Leaflet の座標のまま。タップの位置も同じ座標に戻して比べるので、当たり判定はそのまま正しい。画面に直接重ねる物を新しく作るときは、`_rotPt(p, 画面の中心, _mapBearing)` で画面の位置に直すこと。
- 画像の保存・印刷の前は北が上に戻す（html2canvas は回した地図を正しく写せない前提）。

## PC・タブレットの地図の画面（v351）
- 分かれ目は `_nvpcOn()`＝`NVM_PHONE_MQ` に当たらない幅（769px 以上・高さ501px 以上）。CSS は `(min-width:769px) and (min-height:501px)` の中だけに書く。両方をいつも同じ条件にする。
- 左の列は `#nvpc`（`#sidebar` の中）。作り直しは `_nvpcSync()`、数字だけは `_nvpcSum()`、押したときは `_nvpcClick()`。行は `_nvpcRow()`、並びはスマホの一覧と同じ `_nveLsSpots()` を使う（別に数えない）。
- 列の幅は CSS の `--nvmx`（300px）。地図の枠・札・窓・板はどれもこの変数で位置を決める。
- 左の列（z-index 1090）は下の板（1100）より下に置き、板の影は `clip-path` で上だけに出す。2つを1枚の面に見せるため（つなぎ目の色は検査が画素で見る）。
- `#nvpc .bk` は「もどる」のクラス。折りの印は、この中では `.ib` を使う。

## 広く見ている間の見え方（v353）
スマホの見る画面だけ。入口は `_lkOn()`（`_lkCan()`＝見る画面・スマホの大きさ、`_lkShot`＝画像にする間は使わない、`_lkZ`＝境の倍率）。表示だけを変え、`wps`/`vps`・`_lastRouteCoords`・当たり判定・保存データには触らない。
- 状態：`_lkMode`（0コース・1順に見る・2一覧、`LS.lookMode`。v371 までの呼び名は 番号・1区間・名前の一覧）、`_lkAt`（1区間の何番目か）、`_lkPick`（濃く見せる区間）。定数は `LOOK`
- 印は `wpIcon` の中で `_lkIcon` に替わる。束ねるのは今までの `_declutter`、そのあと `_lkArrange` が近い番号を `LOOK.push` px まで離す（iconAnchor だけを動かす）
- 線は `_dispCoords` が往復ずらしを外し、藍・白の道へ寄せた線（`_raCoords`）をそのまま使う。見ている区間は `_raMatch` の `K`（元の道のり→寄せた線の道のり）で切り出す（`_lkSegLL`）
- 境をまたぐと `_lkFlip` が地図の濃さと印の重なり順を替え、`_lkRe` が印・名前・線を描き直す。中身を差し替えるのは `_lkBar`（`_nvmSync`・`_nvmLayout`・`_nvmElevHead`・`_nvmNext` から呼ぶ）。下の札と一覧の高さは `--nvp` に足す
- `_captureMapCanvas` は始めに `_lkShot = true` にして今までの見え方へ戻し、finally で元に戻す
- Safari は `word-break: keep-all` でも「 のすぐ後ろで折る。説明の「…」は1つに束ねる（nowrap）
- 大きさは全部 `_lkK()`（設定の「表示の大きさ」）を掛ける。CSS 側は `--lkk`。丸・札・一覧の寸法を足すときも、px の決め打ちにしない
- 「1区間」の寄り方は `_lkGo`：線が `LOOK.segMin` px に届くまで寄せ、その間も簡単な見え方のままにする境を `_lkZs` に入れる。名札の置き場所は `autoPlaceLabels` の `seg`（見ている線）で避ける
- 地図を薄めるのは `.lkdim .leaflet-tile`（1マスずつ）。**層（`_dmLayer`・`_baseTileLayer`）の opacity を 1 と 0 の間にしない**。Safari は、透かした層を transform で動かすと上や左の端を切る
- 案内中（`nvnext`）は `nextSpotInfo()` の次までの区間を `_lkAt` に入れる。位置が分からず null のときは、下の札を出したまま手で進める。案内中は境の倍率を `LOOK.segMax + 1` にして、寄せても前の見え方に戻さない
- `_lkGo` は両端のスポットの場所も範囲に入れる。広い区間へ動く間は `_lkZs` を今の倍率より上に保ち、`moveend` で決めた値に下げる（先に下げると、動く間だけ絵の印が出る）
- 名札は `autoPlaceLabels` の `bad`（見ている線・ボタン・画面の外に掛かる）のときだけ隠す。`seg` があるとき＝1区間だけの扱いで、いつもの見え方で隠してはいけない（v168）。下の札の説明を省くのは `_lkShort`（`body.lkshort`）

## 区間の作り・地名・公開・地の色（v352）
- **区間は `_legsOf(W, V)` でだけ作る**。1つの区間＝`{a, b, vps, own, pairs}`。地図の線・一覧の小さい絵と距離・ルート調整・道なりの切り替えは、全部これを使う。前は所ごとに `routeWps()` を回していて、出発点へ戻る帰りの区間だけが抜けていた。
- 帰りの区間の点は、`segAfter` に `'head:<スポットの id>'`（出発点から最初のスポットまで）・`'tail:<スポットの id>'`（最後のスポットから出発・ゴールまで）を入れる。数の id と決め打ちして比べない。
- 地名はマスの絵を描くときに元の所へ描き（`_dmDrawNames`）、札と印の置き場所が決まるたびに `_dmNameShift(pt, cover, road)` がよけ直す。札・印の下になる名前は空いた所へ動かす。空いた所が無いとき、町や字の名前は元の所に残し、施設の名前は字が欠けるなら隠す。道順の線の下になるだけの名前は、空いた所があれば動かす。動かす幅は `DM_NAME_SHIFT`、マス（256px）の外へは出さない。動かす前の絵は `nm.bg` に控え、`_dmNameWipe` で戻す。
- 往復で2本に見せている線をつかむときの区間は `_vpSide(ll, lat, lng)` が選ぶ（`_buildDisplayCoords` が進む向きの右へずらしているので、指が触れた側＝その向きの区間）。表示のずらし方を変えたら、ここも合わせる。
- 歩いている進みは `_routeProgress`。同じ場所に行きと帰りの線があるときは、`_walkDir`（`ROUTE_DIR_M` 動くごとに決め直す向き）と線の向きを比べ、逆向きの線を `ROUTE_TURN_M` だけ遠い物として扱う。`_routeCandidates(lat, lng, true)` は逆向きの線を別の候補に分ける。スポットの並び（`_spotsAlongRoute`）は分けない。
- 開いた直後の広さは `_fitCourseToScreen`。スマホの縦では、上のボタン 72px と、下の帯＋道具の高さ（CSS の `--nvp`）を空ける。名前の札は `_uiRects()` の箱（ボタンと帯）を避ける。
- 短い文の折れは `_nvPh`（文節の塊に `<wbr>`、かっこは `.nvkb` でまとめる）。Safari は `word-break:keep-all` でも「「」の後ろと「」」の後ろで折るので、`nowrap` の塊が要る。
- 地図の指の受け口に、2本目の指（`e.isPrimary === false`）が来たら、`_holdAbort()` と `_mkDragAbort()` で必ず元へ戻す。新しく引きずる物を足すときは、dragstart で `_mkDragFrom()` を呼ぶ。
- 文字の板が出ている間の窓の位置は `_kbLay()`。画面の高さが `KB_MIN_H` より縮んだら、板が出たとみなす。
- **公開は、`_pubPrepare()` を待ってから `_pubOut()`**。用意には番号（`_pubSeq`）を付け、後から終わった古い用意が、新しい中身を上書きしない。「出せた」は、端末の控え（`LS.boxOwn`）のいちばん新しい公開の番号が変わったことで見分ける。控えには必ず時刻 `ts` を入れる（「公開を新しくする」が出る条件）。
- **iPhone の Safari は、時計の所・下の帯・文字の板の後ろの色を、html／body の地の色と、画面の端に付いた `position:fixed` の箱から取る。しかも、開いた瞬間の色を覚えて、あとから塗り替えても直らないことがある**。`html`・`body.nv`・`#s1`（元の決まりの `background-color` も）・頁の地は、全部 `#F7EEDC` にそろえる。時計の所は `_nvCapSync()` が塗る。全面に開く窓を足したら、この関数の `page` の条件にも足す。

## 指とマウスの受け方・まっすぐの区間（v351）
- **長押しで窓を開く所は、開く前に必ず `_eatLift()` を呼ぶ**（指を離したあとに開くときは `_eatLift(true)`）。離した指の click が、開いた窓の札を押してしまうため。捨てるのは、指を離してから `LIFT_EAT_MS` の間の本物の click 1回だけで、次に指を置けば効く。
- 「まっすぐ」になるのは、隣どうしの2点の `fitAfter` と `fitBefore` が**両方とも切**のときだけ（v346 の決まり）。1つの点だけ切っても線は変わらない。
- 道なりを切って線を引っぱると、点は3つできる：控え（前だけ道なり）→ 引っぱった点（両方切）→ 控え（後ろだけ道なり）。控えかどうかは `_vpHinge(v)`。引っぱった点を消すと、控えも一緒に消す（`deleteVp`）。区間の「手直し ◯か所」に控えは数えない。片側でも切の点は、読み込み時の並べ替え（`_healVpOrders`）に掛けない。
- 画面の大きさから計算して置く物（窓の高さ・歩く範囲の枠）は、文字の板が閉じたあとに `_vvLay()` が測り直す。新しく作るときは、ここから呼ぶ。
- 左の列や頁から別の頁を開くときは、先に `_nvePgRet = 'map'` を入れる。入れないと、もどるで開いていないメニューが出る。

## 作る画面の下の窓と、スポットを置く窓（v358）
- スマホの作る画面は `.nvm-pub`（公開）・`.nvm-menu`・`.nvewin.eo`（数字・取り消し・やり直し・道具 `.nvetb`）。中身は `_nveWin()` が書く。高低差は `_elevExpanded` のときだけ帯 `#mobileElevBand` が出る（PC は出したまま）。取り直している間（`_elevData` が無い）に箱の大きさが変わったら、`_drawElevHere()` が前の図を消して文を出す
- 番号だけの見え方は `_lkOn()` が決める（`_lkZ` より広いとき）。`_lkZ` は `_resetBounds()` で既定にもどす。画面を替えたら必ず `_lkRe()`
- 置く窓は `etype`。ルートへの入れ方は `_nveRoute`・`_nveWhere`、途中へは `_legNear`（いちばん近い区間）→ `_legInsert`（調整点を前と後ろに分け、まっすぐの区間はまっすぐのまま）。`#nvm [data-act=…]` は `eroute`・`ewh`・`etyp`・`emore`・`eput`・`epquit`
- 地図を動かせる範囲の基準は、スポットが1つも無い間は決めない（`_anchorNow`）

## 案内中の画面と圏外用の控え（v357）
- 歩いた所は `_gd`（端末の `LS.walkDone`。マップごとに、道のりの区間の並び）。足すのは `_gdStep()` だけで、道のりが `GD.jump` を超えて飛んだら塗らない。描くときは `_gdCut(disp)` が線を「済んだ・これから」に分け、`_gdDraw`（薄い線）・`_gdTris`（三角）・`_gdPieces`（破線の切れ端）・`_lkSegDraw`（1区間）がそれぞれ使う。**`_lastRouteCoords`・当たり判定・高低差は変えない**
- 案内中の下の窓は `_nvmWinGd(el, g)`。`g` は `_gdInfo(to)`（次の番号・名前・残り・ゴールまでの残り・着いたか）の1つで、細い行 `.nvmnr` も同じ物を使う。`nvwin` と `nvnext` が両方付いているのがスマホの案内中。`.nvmwin.gd` のときは高低差の帯をひらかない
- 道のある向きは `_routeBack()`（歩いていた所の前後 `ROUTE_STAY_M`）、体の向きは `_meHead()`（コンパス → 歩いた向き → 無し）。言い方は `NVM_SIDES`
- 向きの扇は `_gpsCone`（段 `mecone`、番号の印の下）、丸は `me`（上）。2つに分けてあるので、位置を動かすときは `_nvmCone()` を通す
- 圏外用の控えは `_offRecent(on)` が `_nvmSync` から動き、`OFFLINE_RECENT_MS` 見ていたら `_autoOfflineForLink` で取る。鍵は「マップ|見た目」、範囲の印は `_offRecentSig()`。`sw.js` の `TILE_MAX` は、手で取った分と最近の5つが両方残る数にする

## 見る・歩く・作る画面の下の窓（v372。スマホだけ。v356〜v358 の下の窓の説明より、ここが正しい）
- 決まり（依頼者 2027-01-02）：**見方・歩く・道具のどれを押しても、ボタンの場所と大きさを1px も動かさない**。高低差はいつも窓のすぐ上に出す。押すたびに中身が変わる札を作らない（3つあるなら3つとも見せる）。検査は `fix372_checks`・`fix353_checks`
- 見る・歩くの窓は `.nvmwin`（`_nvmWin()`）。中身は、上から 絵地図でないときの小さい高低差 `.tp`・一覧の見出し `.lh`・一覧 `.ls .li`・名前の行 `.rw`（`_nvmRow()` が言葉を決める）・4つのボタン `.b4`（`[data-m=vm][data-v]` と `.go`）。一覧のときだけ窓が上へ伸び、`.b4` は動かない
- 一覧の高さは `_lkListFit()` が `--lkh` に入れる。地図を `WIN4.map` px は残し、少し低くすれば地図を1段大きく見せられるときは低くする
- 見方を替えるのは `_lkSet(m)`、順に見るの場所は `_lkGo(i)`、地図の番号を押したときは `_lkTap(wp)`。並びは `_lkList()`（ルートが無いマップでは置いた順）
- 歩いている間の「コース」は `_lkHold` にして全体を合わせ、もどるときは押す前の大きさ（`_lkWz`）にする。「歩く」が押せるのは、ルートにスポットが2か所以上のときだけ（`_nvmCanWalk`）
- 歩いている間に ‹ › で別の場所を見ているあいだは `_lkHold`。このときだけ追いかけの地図の動きを止め、`_lkSee(w)` でその場所を見せる。`_lkMe()` が自分の居る所へ戻す（現在地・順に見る・コース・次のスポットが変わったとき）
- 番号がボタンや窓の下に入るときは `_lkNudge()` が上下、足りなければ左右に少しずらす
- 右の「表示」は `pts` の窓を開くだけ。すべて以外を選んでいる間は `.lim`（朱い点）
- 作る画面は、上の2段目が `.nvetop`（`_nveTop()`。スポットのときは何も出さない。線の道具＝`.nveseg` の2択）、下の窓が `.nvewin`（`_nveWin()`。1行目は `_nveSay()` の使い方、2行目は数）。**道具で変わるのは上の2段目と1行目の言葉だけ**
- 開いた高低差のために地図をずらした分は `_ehSh` の `x`・`y` に px で足し、閉じるときに同じ px だけ戻す（中心の緯度経度で戻すと 1px ずれて、次に開いたときに積もる）
- スタンプの数の札は下の窓に無い（「記録」で見る）。歩いている間の「スタンプを押しました」は画面の上の方に出す

## 見る画面のスポットの窓・記録（v356。スマホだけ。下の窓の分は v372 で置き換えた）
- 下の窓は `.nvmwin`（`_nvmWin()`）。出すかどうかは `_nvmWinOn()` の1か所（案内中・1区間・一覧・作る画面・PC では出さない）。出ている間は body に `nvwin`（高低差の帯を隠す）、「歩きはじめる」があれば `nvwgo`（現在地の札を窓の中の右端へ）。**帯と窓が両方出ることは無い**ので、帯の高さを読む所は両方を見る（`_nvmLayout` の `--nvp`・`_uiRects`・`_fitCourseToScreen`）
- 中身は鍵 `_nvmWinK` が変わったときだけ描く。名前は `_nvmWinFit()` が 1行に縮める → 下限なら2行。1行のとき `<wbr>` を消すのは、Chromium が nowrap でも `<wbr>` で折るため
- 引き上げる動きは `_nvmWinDrag()`。6px 動いた所で「情報」を開き、指に付いて動かす。離した場所と速さで、閉じる・半分・全部を決める
- 高低差の描き方は `_nvmBand()` の1つ。帯（`band`）と情報の図（`info`）は `_elevLayout` の鍵が違うだけ。下の窓の線は `_nvmWinEv()`（番号なし・1色）
- 行き先は `_guideTo`（スポットの id。無ければ null＝いつもの「次」）。道のりは `_farTo(w)` だけで計算する：道の上なら道のり、道から外れているときと立ち寄り先は直線（`straight`）。着いたら `_guideArrive()` が消す。歩くのをやめると `_walkReset()`・`_nvmGuide(false)` が消す
- 現在地の印は専用の段 `me`（`_mePane()`）。重なりの順は CSS の `.leaflet-me-pane` で決める（作る画面 590＝印の下、見る画面 660＝名札の上・指を受けない）。向きの扇 `.me-cone` は北からの角度なので、地図を回しても逆回しを掛けない
- 横向きの記録は、数の札 `.nvmrc` を負の余白で題の行に入れている。題の行の高さ（44／44／40）を変えたら `margin-top` も変える

## 静かな地図と一覧の行（v355）
- 藍・白の町の線の濃さと太さは `DM_CALM` だけで決める。`wide`（z15 まで）と `close`（z16 から）。検査で大きい canvas に描くときは `_dmDrawTile` に `px` を渡す（渡さないと 256×画面の倍率の広さしか塗らない）
- 一覧の行は `_nvRow()`。絵の幅と行の高さは `_nvRowSz()` が決め、`_nvRender()` が `--rw`・`--rh`・`--nb` にして渡す。幅が変わって絵の幅が変わるときは `resize` で描き直す（`_nvFit` だけでは、前の幅の形が残る）
- 名前は `_nvFit()` が、下限（`NV_FIT_MIN`）まで縮めて入らなければ `_nvB2()` で2行にする。語の切れ目は `_nvNm()`。終わりのかっこは `.nvnw` で割らない。`inline-block` にすると WebKit の行数の制限で「…」が付く
- 地図の絵 `_nvArt()` は入口と一覧で同じ。場所が無いマップには絵を出さない（関係の無い土地を見せない）
- 行の「…」は `_nvMore()` → `_nvDel(id, null, true)`。`.nvdel`・`.nvxb` は無くなった

## 最初の画面（入口。v354）
- 作りは `_nvEntryHtml()`＝`.nven`（藍。白の町は `.shiro`）の中に、地図 `.nvenm`・題と設定 `.nvh`・出典 `.nvensrc`・窓 `.nvens`。出すマップは `_nvEntryPick()` の1か所で決める（続きから → 自分・保存した物 → 見本 → 無し）
- 地図は `_nvEntryMap()` が、窓と題の場所を測ってから敷く。コースは「題の下〜窓の上（横向きと PC は窓の左）」に収める。窓の高さが変わる物（お知らせ・ホーム画面の札）を足しても、`#nvEntry` の `ResizeObserver` で敷き直す
- 絵は `_nvEntryArt()`（SVG のルートと canvas）。canvas は一覧の縮図と同じ `_nvThFill`→`_nvThTile`→`_dmDrawTile` で、`data-lt`（置く倍率）が付いたときだけ静かな描き方（影・水面・道だけ。`ENTRY_MAP` の太さと濃さ）になる。マスは `ENTRY_MAP.tiles` 枚まで。取れないマスがあった絵は覚えない
- 題の後ろのぼかしは `.nvmp::after`（z-index 1）、ルートの線はその上（2）。逆にすると、題の近くでルートが薄くなる
- 色を取る箱：`#nvTopCap`（時計の所）と `#nvLeftCap`（横向きの Safari の左の余白）。塗るのは `_nvCapSync()` だけ。Safari は箱の色が変わっても取り直さないので、箱ごと差し替える。`theme-color`（Android）も同じ所でそろえる
- 横向きの窓は、上と下の余白を `margin-top:auto`／`margin-bottom:auto` で取る。`::before`・`::after` の箱を伸ばして真ん中に寄せると、Chromium は奇数の高さで1px送れるようになる。`.nvgo b` の行の高さは `round()` で整数にする
- 下から出る窓（`#nva2`・`#nvask`）の中身は `flex:none`。縮む決まりのままだと、低い画面でボタンだけがつぶれる
- 続きからの札と地図は `data-open`＋`data-how` で開く。札を足すときも同じ形にする

## みんなのマップの日本地図（v378）
- **入口**：`case 'lib'` が `_nvLibV = 'map'` にして `_nvGo('lib')`。`_nvRender` は、地図のとき `_jpRender(el)` だけを呼び、中身を作り直さない（作り直すと地図が消える）。ほかの画面を描くときは必ず `_jpShut()` で地図を片付ける
- **部品**：`_jpMap`（`leafMap` とは別の Leaflet。`#nvLib .jpm`）／`_jpInfo`（`japan/map.json`＝絵のある所の一覧と市の名前）／`_jpG`（今立っている旗のまとまり）／`_jpSel`（選んだまとまり。下の窓に並べる）
- **流れ**：`_jpUpd()`＝段か件数が変わったら `_jpGroups(z)` で旗を立て直す → `_jpWin()` 下の窓 → `_jpTags()` 名札の置き場所（右・左・下・上、だめなら斜め。上の札・窓・出典・ほかの旗・名札を避ける。入らない旗があれば、それを先に置いてやり直す）→ `_jpCity()` 町の名前
- **まとまりの名前** `_jpName`：同じ町 → 町、同じ市 → 市、ちがえば県（`_jpPref`。地名に県が無ければ、いちばん近い市の県）。市の名前は一覧から見分ける（東村山市・大和郡山市など、途中に「村」「郡」がある）
- **名札は2段がまえ**：`g.T[0]`＝地名（1本ならコース名）、`g.T[1]`＝コース名を1行ずつ並べた札（`.jpt.ls`。`JPM.names` 本まで・`JPM.nameZ` の段から）。まず全部の旗に `T[0]` を置き、空いている所だけ `T[1]` に替える。1行を押すとその1本だけを選ぶ（`_jpSel.a` が1件）。同じ名前の旗が並ぶときは `_jpName(a, 1)` で1つ下の地名に替える
- **押した名札は動かさない**：`_jpTap` が押した時の置き場所を `_jpSel.k`（段は `z`、どちらの札かは `t`）に控え、地図が動いている間（`hold`）は調べずにそこへ置く。動かす量は `_jpShift`（旗と名札を合わせた枠が、上の札・下の窓・現在地の札に隠れない分だけ）。旗は押しても焦点を受け取らない（画面の端の旗で、ブラウザが地図をずらして押し先が外れるため）
- **絵のマス**：`japan/{段}/{x}/{y}.webp?v=JPM.v`。海だけのマスは置かず、`map.json` の一覧で頼まないようにする（404 を出さない）。描き直したら `JPM.v` を上げる（`sw.js` は中身を確かめずに端末の控えを返す。入れ物は `fp-japan-v1`・試し版 `fpb-japan-v1`）
- 海の色：描く色は `#5FA9CB` だが、WebP にすると `#60AACC` になる。地の色 `JPM.sea` は**絵に出た後の色**に合わせてある（1段ずれるとマスの四角が見える）
- 絵の継ぎ目：半端な倍率で細い線が出るので、マスを0.7px 重ねる。Leaflet の `mix-blend-mode: plus-lighter` が付いたままだと重なりが光るので `normal` にもどしてある
- **一覧の控え** `library/index.json`：`{path, sha, m}`。`m`＝ファイルから `d`（コースの中身）を除いた物に `ll`（コースの真ん中）を足した物。コースでないファイルは `null`。アプリでは `e.lz`（あとで読む場所）が付き、`_libGet(e)` が `d` を読む
- もどる先：`_jpKeep()` が sessionStorage（`JP_VIEW_KEY`）に控え、次に開いたとき `_jpTook()` が受け取り、`_doBackToS1` の終わりの `_jpBack()` がそこへもどす。別のマップを開いたら（`_nvOpen`）忘れる

## 歩いて線を引く（v376）
- **状態**：`_rec`＝いま記録しているもの `{k: マップ, t0, at, pts: [[緯度, 経度, 秒, 飛んだ印, 誤差m]], cut: [[スポットの id, そこまでの点の番号]], fo}`。`_recRT`＝画面の側だけの物（watch の番号・最後の位置・線・画面を消さない印）。保存は `LS.walkRec`（マップごと。`REC.saveMs` ごとと、画面が隠れる時・閉じる時）。定数は `REC`
- **点の取り方**（`_recAdd`）：誤差 `acc` より悪い物は捨て、`step` 以上動いた時だけ残す。`gapS` 秒・`gapM` m を超えて飛んだ点には飛んだ印を付ける。歩ける速さを超えた1〜4回の飛びは捨てる
- **つなぎ方**（`_recJoin` → `_recPut` → `_recFix`）：前のルートのスポットから今のスポットまでを、調整点（`vps`、`fitBefore/fitAfter` が false）として入れる。飛んだ所と、`near` より離れた端だけ道なり。まず歩いたままの線を入れ、`_gvGraph`・`_gvMatch` が読めたら道の上に寄せた線へ差し替える（待つ間に取り消し・直しがあれば何もしない）。`_gvMatch` は「行って戻る」をひげとして消すので、`_recTurn` で折り返しごとに分けてから渡す。立ち止まりは `_recStay` で1点に、誤差の大きい区間は `_recSmooth` でならす
- **取り消し**：置く1回分の控え（`addWp`）でもどる。点は消さないので、次に置くと歩いた線がつながる。取り消した番号がまた付くので、`_recJoin` の頭で同じ番号の `cut` を外す
- **始まりと終わり**：`_recStart`・`_recStop`（記録を消す）・`_recPause`（記録は残す。`away` の印があると起動時に自動で開かない）・`_recBoot`（起動時）・`_recSync`（`_nveSync` から。続きの記録があれば始める）・`_recDrop`（「開いたときの状態にもどす」）

