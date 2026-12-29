# OpenDIYRover

オープンなラジコンローバーの機械 CAD を開発するプロジェクト。ファームウェアは [OpenDIYRover-Code](https://github.com/UmemotoCtrl/OpenDIYRover-Code) で公開している。

![OpenDIYRover の全体イメージ](rover_overview.png)
![OpenDIYRover の制作例](rover_photo.JPG)

## はじめに

全体の形状は [全体組立 STEP](as_rover_layout.step)、三面図は [SVG](rover_layout.svg) または [DXF](rover_layout.dxf) で確認できる。各 STEP は対応する Python スクリプトから生成する。

製作に必要な部品と数量は、1台分を対象にした次の部品表を参照する。

- [足回り部品表](crawler/BOM.md)：左右クローラ、駆動部、締結部品
- [車体部品表](body/BOM.md)：車体フレーム、バッテリーホルダー、締結部品
- [上部マウント部品表](top_mount/BOM.md)：H フレーム、電装品、締結部品

市販部品の一部は配置検討用の簡略モデルであり、寸法や締結方法に実物確認が必要な箇所がある。各部品表の確認事項も参照する。

## ライセンス

このプロジェクトの自作部分は [MIT License](LICENSE) の下で公開する。第三者のデータや製品には、それぞれの権利者が定める条件が適用される。

### 市販部品のモデルについて

市販部品のモデルは、公開されている寸法仕様や製品資料を参考に、Python の CAD スクリプト（build123d）で独自に作成している。メーカー提供の CAD ファイルや第三者の STEP ファイルは、このリポジトリで再配布していない。

これらは機械的な配置や組立の確認を目的とした簡略モデルであり、実際の製品を厳密に再現したものではない。

## 構成
* DFRobot DFR1154, ESP32-S3 with Camera/Mic/Spk, スピーカは外付け
  * 代替候補: Seeed Studio XIAO ESP32 S3 Sense
* FEETECH STS3215-C018 (12V)
  * 代替候補: JGA25-37 エンコーダ・ギア付きモータ、2000円
* Waveshare シリアルバスサーボドライバーボード
* OptoSupply OSW16F13-T スイッチ
* タミヤ トラック＆ホイールセット70229
  * 30+10x2+8x2, 66コマ履帯を使う (テンション高めのためアイドラ小径化検討)
  * 代替候補 70237、70100 (微妙にスプロケット形状が違うかも)
* Makita CXT 10.8 V系スライド式バッテリー BL1015 A-59841
  * Makita 644813-5 バッテリーターミナル

## 開発ツール
* uv
* build123d

### 環境構築

[uv のインストール手順](https://docs.astral.sh/uv/getting-started/installation/)に従って uv をインストールし、clone したリポジトリのルートで次を実行する。

```sh
uv sync --locked
```

`.python-version` で指定された Python と依存パッケージが必要に応じて用意される。以降、CAD スクリプトは以下の例のように `uv run` で実行できる。初回のセットアップにはインターネット接続が必要。

AI エージェント向けの Python 実行方法、寸法・座標の扱い、変更後の確認方法は [Python・CAD 作業ガイド](PYTHON_AGENT_GUIDE.md) を参照。build123d で生成した STEP は直接編集せず、生成スクリプトを変更して再生成する。部品や穴の設計には、まず [common の共通仕様](common/README.md) を確認し、適用できるものを使う。

### 3Dプリンタの最大造形サイズ（X × Y × Z）

* Creality K1C：220 × 220 × 250 mm
* Creality K1 Max：300 × 300 × 300 mm

[Creality公式仕様](https://www.creality.com/resources/k1c-is-coming-soon)

## ファイル名ルール
* スケッチファイルはsk_・・・.py
* パーツファイルはpt_・・・.py
* 3Dプリント用のパーツとその生成スクリプトはpt_pr_・・・とする。
* アセンブリファイルはas_・・・.py
* 共通の形状生成関数は接頭辞を付けず、単語をアンダーバーで区切る。
* 一体造形ならパーツの組み合わせでもパーツ扱い。接着・ボルト固定等はアセンブリ扱い。
* 全体で共有する配置情報はルートに、各サブアセンブリ内で共有する情報は `crawler/`、`body/`、`top_mount/` の該当フォルダにまとめて参照する。部品には組立時の配置や他部品の組立処理を持たせない。

## CAD データと生成

生成元のある STEP を一括再生成するには、リポジトリルートで `uv run regenerate_steps.py` を実行する。生成済みファイルは上書きされる。組立には Python の形状生成関数を使う。`common` はサンプル STEP と PA2 ねじを再生成し、参照用の外部 STEP は上書きしない。全体配置の SVG・DXF も再生成する。途中で失敗した場合はそこで停止する。

以下のコマンドはリポジトリルートから実行する。出力先を指定しない場合を含め、実行前に既存ファイルの上書きに注意する。

### 共通部品

共通部品の CAD、生成方法、穴形状の使い方は [common/README.md](common/README.md) を参照。

### クローラ

クローラのCAD、生成スクリプト、参照資料は [crawler/](crawler/) にまとめる。左右1台分の数量と使用箇所は [足回り部品表](crawler/BOM.md) を参照。

`uv run crawler/pt_pr_wheel_frame.py` で内外共通フレームの STEP を、`uv run crawler/pt_pr_wheel.py --all` で下側転輪・アイドラホイールの STEP を生成する。各コマンドは `--output-dir` で出力先を変更できる。

駆動輪の皿頭タッピングビスとブラケットの PA2 × 5 なべ頭タッピングビスは、共通部品のスクリプトで生成する。`uv run crawler/as_sts3215_70229.py crawler/as_sts3215_70229.step` で駆動部を、`uv run crawler/as_road_wheel_row.py crawler/as_road_wheel_row.step` で片側組立を生成できる。片側組立は駆動部を Python から生成するため、事前の駆動部 STEP の再生成は不要。

### 車体と上部搭載部

車体フレーム、クローラ連結部、バッテリーとホルダーの CAD は [body/](body/) に、H フレーム、カメラ、スピーカー、スイッチ、サーボドライバの CAD・参照データは [top_mount/](top_mount/) にまとめる。車体フレームの水平・傾斜フレームの単体 STEP は `uv run body/pt_pr_four_point_frame.py --output-dir <出力先>` で生成する。

クローラ連結ブリッジの単体 STEP は `uv run body/as_body.py --bridge-only --output-dir <出力先>` で生成する。H フレーム単体は `uv run top_mount/pt_pr_h_frame.py` で生成し、単体座標を使用する。

バッテリーホルダーの左右の `pt_pr_makita_holder_*.stp` は自作の加工前の元形状。車体フレーム固定用の穴は `body/pt_makita_bl1015_parts.py` で追加し、組立生成時に使用する。

### 組立

車体組立は `uv run body/as_body.py`、上部搭載部の組立は `uv run top_mount/as_top_mount.py`、左右クローラ組立は `uv run crawler/as_crawlers.py` でそれぞれ STEP を生成する。全体組立は `uv run as_rover_layout.py` で3つの組立から生成する。全体組立では `as_rover_layout.step` と配置図 `rover_layout.svg`・`rover_layout.dxf` を出力する。各組立は全体配置と同じ車体座標を用いる。車体組立にはバッテリーとホルダーを含み、クローラ本体は含まない。サーボドライバは上部マウントに固定する。配線は本プロジェクトでは無考慮状態。バッテリーの極性はターミナルの「＋」表示で確認し、逆接続に注意する。
