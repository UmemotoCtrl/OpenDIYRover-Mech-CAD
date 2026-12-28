# 共通部品

以下のコマンドはリポジトリルートから実行する。寸法の単位は特記がなければ mm。

ボルト、ナット、スペーサ、ワッシャなどの共通部品と、その生成スクリプトをまとめる。スペーサとワッシャのファイル名の寸法は内径 × 外径 × 長さ（mm）。

共通部品のデータは、入手可能なサイズなどを基準に選択肢を絞って作成・登録することを推奨する。設計時には、まずこのフォルダの既存データや生成可能なサイズを確認して選ぶ。

## ワッシャとスペーサ

既製品のワッシャとスペーサは `common/pt_washer_spacer.py` にまとめる。`build_washer_spacer(name)` は中心を原点とする形状を返し、ねじ山を省略する。対応寸法はワッシャが 3.2 × 6 × 0.5、3.3 × 8 × 0.5、スペーサが 3 × 4 × 6.5、3 × 4 × 7.5、2 × 4.5 × 6.5 mm（内径 × 外径 × 長さ）。最後のスペーサはサーボドライバ付属品の仮寸法。`uv run common/pt_washer_spacer.py --part washer_3.2x6x0.5 --output-dir <出力先>` で STEP を生成し、`--part` 省略時は全種類を出力する。同名ファイルは上書きする。`--sample` を指定すると、選択した部品を並べた `common/sample_washer_spacer.step` を生成する。

## 六角穴

`common/hex_socket.py` の `build_hex_socket(wrench_size, depth, clearance=0.0)` は、呼び寸法 1.5、2.0、2.5、3.0、4.0 mm のレンチに対応する穴の切削形状を返す。既定の穴の対辺距離は [ISO 4762:2004 表1](https://standards.theiteh.com/catalog/standards/iso/491e2f65-2018-40a8-b442-a6b8d113334d/iso-4762-2004) の許容範囲の中央値で、それぞれ 1.55、2.05、2.55、3.05、4.0575 mm。例えば `part - Pos(0, 0, z) * build_hex_socket(2.5, 3.0)` のように部品から差し引く。穴は指定位置から Z の正方向に伸び、`clearance` は対辺距離への追加値（mm）。深さは用途に応じて指定する。追加値によっては規格の許容範囲外になる。

`uv run common/hex_socket.py --sample` で、5種類の貫通穴を小さい順に並べた 60 × 15 × 3 mm のサンプル板を `common/sample_hex_socket.step` に出力する。`--sample` は省略してもよく、`--output <パス>` で出力先を変更できる。

## ボルト穴と座ぐり

`common/bolt_clearance_hole.py` の `build_bolt_clearance_hole(size, depth, fit="medium", clearance=0.0)` は、M2、M2.5、M3、M4 ボルト用の貫通穴の切削形状を返す。[ISO 273:1979](https://cdn.standards.iteh.ai/samples/4183/1a8db2e6de054d2e9bed7d40be64d6e1/ISO-273-1979.pdf) の細目（`fine`）、中目（`medium`、既定）、粗目（`coarse`）を選べ、中目の穴径は順に 2.4、2.9、3.4、4.5 mm。例えば `part - Pos(0, 0, z) * build_bolt_clearance_hole(3, thickness)` のように差し引く。穴は指定位置から Z の正方向に伸び、`clearance` は穴径への追加値（mm）。造形に合わせた追加値により規格寸法から変わる。

`build_teardrop_bolt_clearance_hole(size, depth, angle=45, fit="medium", clearance=0.0)` は、同じ円径を持つ涙滴形の穴を返す。`angle` は断面の対称軸（Y 軸）に対する傾斜角で、45、50、55、60 度から選べる。角度が大きいほど円に近づく。穴軸は +Z、尖った側は +Y なので、横穴に使うときは尖った側が上になるように回転する。

`common/pt_socket_head_bolt.py` の `build_socket_head_recess(size, depth, fit="medium", clearance=0.0, head_clearance=0.5, recess_extra=0.0)` は六角穴付きボルトの座ぐり付き貫通穴の切削形状を返す。上面を Z=0 とし、`depth` は板厚、`head_clearance` は頭径への追加値、`recess_extra` は頭高さへの追加深さ（mm）。既定では頭頂が面と一致する。

`uv run common/bolt_clearance_hole.py --sample` で、円形穴と M3 涙滴形穴を並べた 60 × 30 × 3 mm のサンプル板を `common/sample_bolt_clearance_hole.step` に出力する。円形穴は -Y 側、涙滴形穴は +Y 側にあり、それぞれ左から呼び径順、角度順に並ぶ。`--sample` は省略してもよく、`--output <パス>` で出力先を変更できる。

`uv run common/pt_socket_head_bolt.py --sample` は、座ぐりに頭を埋めたボルトのサンプルを `common/sample_pt_socket_head_bolt.step` に出力する。

## ボルトと皿頭タッピングビス

`uv run common/pt_socket_head_bolt.py --size 3 --length 18 --output-dir <出力先>` で六角穴付きボルトの STEP を生成する。対応する首下長さは M2 が 4・6・25 mm、M2.5 が 10 mm、M3 が 7・18 mm、M4 が 10 mm。頭径・頭高さは ISO 4762 の呼び寸法、穴深さは最小値で、ねじ山や面取りは省略する。

`uv run common/pt_countersunk_bolt.py --size 3 --length 15 --output-dir <出力先>` で六角穴付き皿ねじを生成する。対応する全長は M2・M2.5・M4 が 10 mm、M3 が 10・15・20・30 mm。

`uv run common/pt_countersunk_tapping_screw.py --size 3 --length 10 --output-dir <出力先>` で十字穴付き皿頭タッピングビスを生成する。M2・M3・M4 の全長 6・10・16・20 mm に対応する。ねじ山と十字穴のテーパを省略した簡略形状で、頭頂を Z=0、先端を Z=-全長とする。`--sample` は単体と M3 皿穴の単体・装着例を出力する。

皿ねじと皿頭タッピングビスは、どちらも `--size` 省略時は全径、`--length` 省略時は選択した各径の対応長さをすべて出力する。`--sample` を指定すると対応する組み合わせを並べたサンプル STEP を出力する。同名ファイルは上書きされる。

## 六角ナット

`common/pt_hex_nut.py` の `build_hex_nut(size)` は M2、M2.5、M3、M4 の六角ナットを生成する。対辺距離 × 高さはそれぞれ 4 × 1.6、5 × 2、5.5 × 2.4、7 × 3.2 mm。ねじ山と面取りは省略し、穴径は呼び径とする。`uv run common/pt_hex_nut.py --size 3 --output-dir <出力先>` で STEP を生成できる。サイズを省略すると全サイズを生成し、同名ファイルは上書きする。

`common/pt_hex_nut.py` の `build_nut_recess(size, depth=None, clearance=0.2)` は、M2、M2.5、M3、M4 から選んだナットを軸方向から挿入する六角穴の切削形状を返す。穴は Z=0 から正の Z 方向に伸び、深さの既定値はナット高さ、`clearance` は対辺距離への追加値（mm、3Dプリント試作用の既定値は 0.2）。例えば `part - Pos(0, 0, z) * build_nut_recess(3, clearance=0.3)` のように差し引く。ボルト穴と深さ方向の余裕は別途設ける。造形後のはめ合いに応じてクリアランスを調整する。

ナット、穴の試し板、ナットを穴にはめた状態を含むサンプルは `uv run common/pt_hex_nut.py --sample` で `common/sample_hex_nut.step` に出力する。`--size 2 2.5 3 4` でサイズ、`--clearance 0.3` で穴のクリアランス、`--output-dir <出力先>` で出力先を変更できる。試し板の穴は左からサイズ順の止まり穴で、深さは各ナットの高さ。

## その他の共通部品

板ナット（`pt_m3_plate_nut_6x1.6.py`）と SB-304550Z・SB-406060ZCD（`pt_sb_304550z.py`、`pt_sb_406060zcd.py`）の生成スクリプト、および既存のタッピングビスなどの STEP もこのフォルダにある。`pt_pa2_tapping_screw.py` は既存形状を再現した PA2 × 5 なべ頭タッピングビスを生成する。ねじ山は省略する。
