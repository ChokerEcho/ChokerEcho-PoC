# ChokerEcho 使用ガイド

**頸部装着型アクティブ音響センシング研究用データ収集システム**

---

## 📚 目次

1. [セットアップ](#セットアップ)
2. [基本的な使い方](#基本的な使い方)
3. [データ収集のベストプラクティス](#データ収集のベストプラクティス)
4. [トラブルシューティング](#トラブルシューティング)
5. [データの活用](#データの活用)

---

## セットアップ

### 必要なもの

- **PC/Mac**: データ監視用（MacBook推奨）
- **スマートフォン**: Android/iPhone（録音デバイス）
- **インターネット接続**: Wi-Fi または モバイルデータ
- **静かな環境**: ノイズの少ない場所（推奨）

### インストール手順

#### 1. システムのインストール

```bash
# リポジトリをクローン
git clone https://github.com/your-username/ChokerEcho.git
cd ChokerEcho

# 依存関係をインストール
npm install

# 開発サーバーを起動
npm run dev
```

サーバーが http://localhost:3000 で起動します。

#### 2. スマートフォンからアクセスする設定

**方法A: 同じWi-Fiネットワーク内**

1. PCとスマホを同じWi-Fiに接続
2. PCのローカルIPアドレスを確認：
   ```bash
   # macOS
   ifconfig | grep "inet "
   
   # Windows
   ipconfig
   ```
3. スマホのブラウザで `http://[PCのIP]:3000/sensor` にアクセス

**方法B: localtunnel（推奨）**

```bash
# localtunnelをインストール
npm install -g localtunnel

# トンネルを作成
lt --port 3000 --subdomain your-project-name
```

表示されたURL（例: `https://your-project-name.loca.lt`）をスマホでアクセス。

初回アクセス時に「Click to Continue」ボタンが表示されたらクリックしてください。

---

## 基本的な使い方

### 画面の役割

| URL | 画面名 | 役割 | デバイス |
|-----|--------|------|---------|
| `/` | PCダッシュボード | リアルタイム監視 | PC |
| `/sensor` | センサー録音 | データ収集 | スマホ |
| `/data` | データ分析 | 統計・品質確認 | PC |

---

### ステップ1: PCでダッシュボードを開く

1. ブラウザで `http://localhost:3000` を開く
2. 以下の情報がリアルタイムで表示されます：
   - **接続状態**: CONNECTED / RECORDING / DATA RECEIVED
   - **現在のステータス**: 録音中のラベル、待機中など
   - **Total Count**: アップロード済みサンプル数
   - **Current Label**: 現在録音中のラベル

**画面の見方**

- **緑色の背景**: データ受信成功
- **赤色の背景**: 録音中
- **波形アニメーション**: 録音進行中を表示

---

### ステップ2: スマホでセンサーページを開く

1. スマホのブラウザで `/sensor` にアクセス
2. マイク許可を求められたら **「許可」** をタップ

#### 画面構成

```
┌─────────────────────────┐
│  ChokerEcho       ⚙️    │ ← 設定ボタン
├─────────────────────────┤
│ [Quick] [Normal] [Quality] │ ← プリセット
├─────────────────────────┤
│  Target Label           │
│ [あ] [い] [う] [え] [お] │ ← ラベル選択
├─────────────────────────┤
│         あ              │ ← 現在のラベル表示
│                         │
│    ● Recording...       │ ← ステータス
│    Total: 0 samples     │
├─────────────────────────┤
│  [START BURST (10x)]    │ ← 録音開始ボタン
└─────────────────────────┘
```

---

### ステップ3: データ収集を開始

#### クイックスタート（初めての方）

1. **プリセット選択**: 「Quick」をタップ
2. **ラベル選択**: 「あ」をタップ
3. **スマホの配置**:
   - スマホを顎の下、喉の前に配置
   - マイクが口に向くように
   - 手で持つか、首掛けストラップで固定
4. **録音開始**: 「START BURST (20x)」をタップ
5. **発音**:
   - 声は出さない（喉を震わせない）
   - 口の形だけで「あ」を作る
   - 明瞭に、大きく口を開ける
6. **自動連続録音**: 20回自動で録音されます
7. **次のラベル**: 終わったら「い」を選択して繰り返し

#### 詳細設定（上級者向け）

⚙️ボタンをタップして設定パネルを開く：

**Recording Duration（録音時間）**
- **300ms**: 超高速（テスト用）
- **500ms**: 高速収集モード
- **1000ms**: 標準（推奨）
- **2000ms**: 高品質モード
- **3000ms**: 最高品質

**Cooldown（待機時間）**
- **0ms**: 連続録音（疲れる）
- **100ms**: 最速
- **300ms**: 標準（推奨）
- **500ms**: ゆっくり
- **1000-2000ms**: 高品質向け

**Burst Count（連続録音回数）**
- **5回**: テスト用
- **10回**: 標準
- **20回**: 高速収集
- **50回**: フルバッチ

**Auto-advance Label（自動ラベル切替）**
- **ON**: バースト終了後に次のラベルへ自動移動
- **OFF**: 手動でラベル変更

---

### ステップ4: データの確認

PCで `/data` にアクセス

#### 表示される情報

**サマリーカード**
- Total Samples: 収集したサンプル総数
- Labels: 対応ラベル数（5種）
- Avg File Size: 平均ファイルサイズ

**Label Distribution（ラベル分布）**
- 各ラベルのサンプル数
- パーセンテージ
- 視覚的なバーグラフ

**Data Quality Assessment（品質評価）**
- **Dataset Balance**: データのバランス
  - ✅ Well Balanced: 最小/最大の比率が70%以上
  - ⚠️ Imbalanced: 偏りあり → 少ないラベルを追加録音
  
- **Sample Size**: サンプル数の充足度
  - ✅ Sufficient: 250サンプル以上（各ラベル50以上）
  - ⚠️ Needs More Data: さらにデータが必要

**CSV Export**
- 統計データをCSVファイルとしてダウンロード可能

---

## データ収集のベストプラクティス

### 効率的な収集方法

#### パターン1: 超高速収集（約1分で100サンプル）

```
設定:
- Recording Duration: 500ms
- Cooldown: 100ms
- Burst Count: 20
- Auto-advance Label: ON

手順:
1. 「Quick」プリセット選択
2. Auto-advance を ON
3. 「あ」を選択
4. START BURST → 自動で「あ」を20回録音
5. 自動で「い」に切り替わる → 20回録音
6. 以降、「う」「え」「お」も自動
```

**所要時間**: 約60秒で100サンプル完了

#### パターン2: 高品質収集（約5分で250サンプル）

```
設定:
- Recording Duration: 2000ms
- Cooldown: 500ms
- Burst Count: 10
- Auto-advance Label: ON

手順:
1. 「Quality」プリセット選択
2. 各バーストの間に深呼吸して準備
3. より明瞭に、ゆっくり口形を作る
```

**所要時間**: 約5分で250サンプル（50サンプル×5ラベル）

#### パターン3: 混合戦略（推奨）

```
フェーズ1: 大量収集（Quick × 5セット）
  → 500サンプル取得（各ラベル100）

フェーズ2: 品質向上（Quality × 2セット）
  → 100サンプル追加（各ラベル20）

合計: 600サンプル、所要時間15分
```

---

### 発音のコツ

#### 基本姿勢

1. **スマホの位置**: 顎下5-10cm、喉の前
2. **頭の角度**: やや下向き（自然な姿勢）
3. **固定方法**: 
   - 手で持つ場合: 肘をテーブルに固定
   - ストラップ: 首掛け or チェストマウント

#### 各ラベルの口形

| ラベル | 口の形 | ポイント |
|--------|--------|---------|
| **あ** | 大きく開く | 顎を下げる、舌は平ら |
| **い** | 横に引く | 歯を見せる、舌は前方 |
| **う** | 唇を突き出す | 円を作る、小さく前へ |
| **え** | 半開き | 「い」と「あ」の中間 |
| **お** | 縦に開く | 「う」より大きく開く |

#### 重要な注意点

✅ **DO（すべきこと）**
- 口の形だけで発音（サイレント）
- 各サンプルで同じ口形を維持
- リラックスして自然に
- 超音波が出ている間は動かない

❌ **DON'T（避けること）**
- 実際に声を出す
- 録音中に頭を動かす
- 手でマイクを覆う
- 急いで雑に口形を作る

---

### 環境条件

#### 推奨環境

- **静音度**: 図書館レベル（40dB以下）
- **室温**: 常温（20-25℃）
- **照明**: 関係なし（音響センシングのため）
- **服装**: 特に制限なし

#### 避けるべき環境

- 騒音の多い場所（工事現場、駅構内）
- 風が強い屋外
- エアコンの吹き出し口の近く
- 電車やバスの中（振動）

#### 環境バリエーション（研究用）

異なる環境でデータを取ることで、ロバスト性を向上：

1. **静音室**: ベースラインデータ（50サンプル/ラベル）
2. **オフィス**: キーボード音、話し声あり（30サンプル/ラベル）
3. **カフェ**: BGM、雑談（20サンプル/ラベル）
4. **屋外**: 自然音（20サンプル/ラベル）

---

### データ品質チェック

#### 録音後の確認事項

1. **PCダッシュボードで確認**:
   - 緑色フラッシュが表示された → 成功
   - カウントが増えた → アップロード完了

2. **データ分析ページで確認** (`/data`):
   - Label Distribution が均等か
   - Sample Size が目標に達しているか

3. **ファイルシステムで確認**:
   ```bash
   ls -lh uploads/a/  # 「あ」のサンプル一覧
   ```

#### 問題のあるサンプルの特徴

- **ファイルサイズが極端に小さい** (< 10KB)
  → 録音失敗、再収集推奨
  
- **ファイルサイズが極端に大きい** (> 1MB)
  → ノイズ混入の可能性

- **同じタイムスタンプ**
  → 重複、片方削除

---

## トラブルシューティング

### よくある問題と解決法

#### 1. スマホで `/sensor` にアクセスできない

**症状**: 「接続できません」エラー

**解決法**:
- PCで `npm run dev` が実行中か確認
- localtunnelが起動しているか確認:
  ```bash
  ps aux | grep "lt --port"
  ```
- URLが正しいか確認（https://）
- 初回アクセス時の「Click to Continue」をクリック

#### 2. マイク許可が出ない

**症状**: 録音開始時にエラー

**解決法**:
- **iPhone**: 設定 → Safari → カメラとマイク → 許可
- **Android**: 設定 → アプリ → Chrome → 権限 → マイク → 許可
- ブラウザをリロードしてやり直す

#### 3. 録音が途中で止まる

**症状**: バースト録音が完了しない

**解決法**:
- スマホの画面をONのまま維持
- バッテリー節約モードをOFF
- 他のアプリを閉じる
- ブラウザのタブを前面に表示

#### 4. PCダッシュボードが更新されない

**症状**: 録音してもカウントが増えない

**解決法**:
- ブラウザをリロード（F5）
- SSE接続状態を確認（画面上部の●が青色か）
- サーバーログを確認:
  ```bash
  tail -f ~/.npm/_logs/*.log
  ```

#### 5. 音が出ている

**症状**: 超音波が可聴域に漏れている

**解決法**:
- 正常な挙動（一部の人には微かに聞こえる）
- 18-22kHzは可聴域外だが、個人差あり
- 若年層ほど聞こえやすい
- 気になる場合: イヤホンで音楽を流す

#### 6. ファイルがアップロードされない

**症状**: カウントは増えるが `uploads/` にファイルがない

**解決法**:
- ディレクトリのパーミッション確認:
  ```bash
  ls -ld uploads/
  chmod 755 uploads/
  ```
- ディスク容量確認:
  ```bash
  df -h
  ```

#### 7. データ分析ページが表示されない

**症状**: `/data` にアクセスすると真っ白

**解決法**:
- ブラウザのコンソールでエラー確認（F12 → Console）
- サーバーを再起動:
  ```bash
  pkill -f "next dev"
  npm run dev
  ```

---

## データの活用

### ファイル構造

```
uploads/
├── a/
│   ├── a_1707307200.wav    # タイムスタンプ付き
│   ├── a_1707307201.wav
│   └── ...
├── i/
├── u/
├── e/
└── o/
```

### データの取り出し

#### ローカルでのコピー

```bash
# 全データをバックアップ
cp -r uploads/ ~/Desktop/chokerecho_data_$(date +%Y%m%d)/

# ZIPで圧縮
zip -r chokerecho_data.zip uploads/
```

#### リモートサーバーへ転送

```bash
# SCP
scp -r uploads/ user@server:/path/to/destination/

# rsync
rsync -avz uploads/ user@server:/path/to/destination/
```

---

### 次のステップ: 信号処理とAI

データ収集が完了したら、以下の処理を実施：

#### 1. データの前処理

```python
import librosa
import numpy as np
from scipy.io import wavfile

# WAVファイル読み込み
sr, audio = wavfile.read('uploads/a/a_1707307200.wav')

# 正規化
audio_normalized = audio / np.max(np.abs(audio))

# 超音波帯域抽出（18-22kHz）
from scipy.signal import butter, filtfilt

def bandpass_filter(data, lowcut, highcut, fs, order=5):
    nyq = 0.5 * fs
    low = lowcut / nyq
    high = highcut / nyq
    b, a = butter(order, [low, high], btype='band')
    return filtfilt(b, a, data)

audio_ultrasound = bandpass_filter(audio_normalized, 18000, 22000, sr)
```

#### 2. 特徴量抽出

```python
# スペクトログラム生成
spectrogram = librosa.feature.melspectrogram(
    y=audio_ultrasound,
    sr=sr,
    n_fft=2048,
    hop_length=512,
    n_mels=128
)

# dB変換
spectrogram_db = librosa.power_to_db(spectrogram, ref=np.max)

# 画像として保存（CNNの入力用）
import matplotlib.pyplot as plt
plt.figure(figsize=(10, 4))
librosa.display.specshow(spectrogram_db, sr=sr, x_axis='time', y_axis='mel')
plt.savefig('spectrogram.png')
```

#### 3. データセット作成

```python
import os
import pandas as pd

data = []
labels_map = {'a': 0, 'i': 1, 'u': 2, 'e': 3, 'o': 4}

for label, label_idx in labels_map.items():
    folder = f'uploads/{label}/'
    files = [f for f in os.listdir(folder) if f.endswith('.wav')]
    
    for file in files:
        filepath = os.path.join(folder, file)
        # 特徴量抽出
        features = extract_features(filepath)  # 前述の処理
        data.append({
            'filepath': filepath,
            'label': label_idx,
            'features': features
        })

df = pd.DataFrame(data)
df.to_csv('dataset.csv', index=False)
```

#### 4. 機械学習モデルの訓練

```python
from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split

# データ分割
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# CNNモデル構築
model = models.Sequential([
    layers.Conv2D(32, (3, 3), activation='relu', input_shape=(128, 128, 1)),
    layers.MaxPooling2D((2, 2)),
    layers.Conv2D(64, (3, 3), activation='relu'),
    layers.MaxPooling2D((2, 2)),
    layers.Conv2D(64, (3, 3), activation='relu'),
    layers.Flatten(),
    layers.Dense(64, activation='relu'),
    layers.Dropout(0.5),
    layers.Dense(5, activation='softmax')  # 5クラス分類
])

# コンパイル
model.compile(
    optimizer='adam',
    loss='sparse_categorical_crossentropy',
    metrics=['accuracy']
)

# 訓練
history = model.fit(
    X_train, y_train,
    epochs=50,
    batch_size=32,
    validation_data=(X_test, y_test)
)

# 評価
test_loss, test_acc = model.evaluate(X_test, y_test)
print(f'Test accuracy: {test_acc:.2%}')
```

---

## 研究Tips

### データ収集の目標

| フェーズ | 各ラベル | 合計 | 用途 |
|---------|---------|------|------|
| **Minimum Viable** | 30 | 150 | 初期実験 |
| **Research Quality** | 100 | 500 | 論文用 |
| **Production Ready** | 500+ | 2500+ | 実用化 |

### 被験者の多様性

理想的なデータセット構成：

- **年齢**: 20代×2名、30代×2名、40代以上×1名
- **性別**: 男性×3名、女性×2名
- **特性**: 標準的な発音×4名、発音障害×1名

### データの保管

**バックアップ戦略**:
1. ローカルストレージ（SSD）
2. クラウドストレージ（Google Drive, Dropbox）
3. 外部HDD（物理バックアップ）

**命名規則**:
```
chokerecho_data_YYYYMMDD_subject{id}_env{type}.zip
例: chokerecho_data_20240215_subject01_quiet.zip
```

---

## 付録

### 推奨機材（将来的な改善）

- **専用マイク**: Rode VideoMicro（指向性マイク）
- **スマホマウント**: Joby GorillaPod（固定用）
- **チョーカー**: ベルクロ式ネックバンド

### 参考文献

- Denby, B., et al. (2010). "Silent speech interfaces." Speech Communication.
- Toda, T., et al. (2012). "Acoustic-to-articulatory inversion mapping."
- Ultrasonic Doppler sensing for speech recognition (IEEE Sensors)

### コミュニティ

- GitHub Issues: バグ報告・機能要望
- Discussions: 使用方法の質問・研究相談

---

## まとめ

ChokerEchoは、Active Acoustic Sensingによる非接触音声認識研究のための高効率データ収集ツールです。

**クイックスタートのおさらい**:
1. PC で `npm run dev` → Dashboard表示
2. `lt --port 3000` → スマホでアクセス
3. `/sensor` で「Quick」選択 → 「START BURST」
4. `/data` でデータ確認 → 目標達成まで繰り返し

**効率的な収集**: 約1分で100サンプル、15分で600サンプル収集可能

**次のステップ**: 収集したデータから超音波スペクトログラムを生成し、CNNで分類モデルを訓練

---

**ChokerEcho** - 声なき声を、世界へ