# ChokerEcho リアルタイム認識 - ファイル構成ドキュメント

このドキュメントでは、リアルタイム認識機能に関連する全ファイルの構成と役割を説明します。

## 📂 ファイル構成

```
ChokerEcho-PoC/
├── services/analysis/                    # Python モデル学習・変換
│   ├── convert_to_onnx.py               # ★ ONNX変換スクリプト
│   ├── setup_realtime.sh                # ★ 自動セットアップスクリプト
│   ├── save_model.py                    # モデル学習スクリプト
│   ├── analyze.py                       # 特徴量抽出・モデル評価
│   ├── requirements.txt                 # Python依存関係 (ONNX対応版)
│   ├── sonar_model.pkl                  # 学習済みSVMモデル
│   ├── sonar_scaler.pkl                 # 正規化スケーラー
│   ├── sonar_model.onnx                 # ★ ONNX変換後のモデル
│   ├── sonar_scaler.onnx                # ★ ONNX変換後のスケーラー
│   └── model_info.json                  # ★ モデルメタ情報
│
├── apps/web/                            # Next.js Webアプリケーション
│   ├── lib/
│   │   └── audioProcessor.ts            # ★ リアルタイム音声処理クラス
│   ├── app/
│   │   ├── layout.tsx                   # ★ ナビゲーション追加
│   │   └── realtime/
│   │       └── page.tsx                 # ★ リアルタイム認識UI
│   ├── public/
│   │   └── models/                      # ★ 公開モデルディレクトリ
│   │       ├── sonar_model.onnx         # ブラウザ読み込み用
│   │       ├── sonar_scaler.onnx        # ブラウザ読み込み用
│   │       └── model_info.json          # ブラウザ読み込み用
│   └── package.json                     # ★ onnxruntime-web追加
│
└── ドキュメント/
    ├── QUICKSTART_REALTIME.md           # ★ 5分クイックスタート
    ├── REALTIME_SETUP.md                # ★ 詳細セットアップガイド
    ├── REALTIME_FILES.md                # ★ このファイル
    └── README.md                        # ★ リアルタイム機能追加

★ = 今回新規作成/更新されたファイル
```

---

## 🔧 各ファイルの詳細

### Python側 (モデル学習・変換)

#### `services/analysis/convert_to_onnx.py`

**役割**: scikit-learn モデルを ONNX 形式に変換

**処理内容**:
1. `sonar_model.pkl` と `sonar_scaler.pkl` を読み込み
2. `skl2onnx` を使って ONNX 形式に変換
3. `sonar_model.onnx`, `sonar_scaler.onnx`, `model_info.json` を生成
4. ONNX Runtime で検証テスト

**依存関係**:
```python
import joblib
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType
import onnxruntime as rt
```

**生成ファイル**:
- `sonar_model.onnx` (~100KB) - 分類モデル
- `sonar_scaler.onnx` (~10KB) - 正規化スケーラー
- `model_info.json` - メタ情報 (ラベル、入力次元など)

**使い方**:
```bash
cd services/analysis
source .venv/bin/activate
python convert_to_onnx.py
```

---

#### `services/analysis/setup_realtime.sh`

**役割**: リアルタイム認識の自動セットアップ

**処理内容**:
1. Python仮想環境の確認・作成
2. 依存関係のインストール
3. 学習済みモデルの確認（なければ学習）
4. ONNX形式への変換
5. `apps/web/public/models/` への配置

**特徴**:
- ✅ フルオートメーション
- ✅ カラー出力で進捗表示
- ✅ エラーハンドリング
- ✅ ファイルサイズ確認

**使い方**:
```bash
cd services/analysis
./setup_realtime.sh
```

---

#### `services/analysis/requirements.txt` (更新)

**追加された依存関係**:
```txt
joblib              # モデルの保存・読み込み
skl2onnx>=1.16.0    # scikit-learn → ONNX変換
onnx>=1.15.0        # ONNX形式の定義
onnxruntime>=1.16.0 # ONNX推論エンジン (検証用)
```

---

#### `model_info.json` (生成ファイル)

**内容例**:
```json
{
  "labels": ["a", "i", "u"],
  "input_dim": 1024,
  "img_size": [32, 32],
  "target_freq": 20000,
  "bandwidth": 2500
}
```

**用途**: ブラウザ側で特徴量抽出パラメータを再現

---

### TypeScript/React側 (ブラウザ推論)

#### `apps/web/lib/audioProcessor.ts` (新規作成)

**役割**: リアルタイム音声処理とONNX推論

**主要クラス**: `AudioProcessor`

**主要メソッド**:

| メソッド | 説明 |
|---------|------|
| `initialize()` | ONNXモデルとメタ情報を読み込み |
| `startAudio()` | マイク入力を開始 (48kHz) |
| `startProcessing()` | リアルタイム処理を開始 |
| `stopProcessing()` | リアルタイム処理を停止 |
| `extractFeatures()` | 超音波帯域から特徴量抽出 |
| `predict()` | ONNX Runtimeで推論実行 |
| `getFrequencySpectrum()` | 可視化用スペクトラム取得 |
| `getUltrasonicEnergy()` | 超音波エネルギー計算 |

**技術スタック**:
- Web Audio API (マイク入力、FFT解析)
- ONNX Runtime Web (WebAssembly推論)
- TypeScript (型安全性)

**特徴量抽出の流れ**:
```
1. FFT解析 (2048サンプル)
   ↓
2. 超音波帯域抽出 (18-22kHz)
   ↓
3. デシベル→線形変換
   ↓
4. エネルギー計算・ピーク検出
   ↓
5. ピーク中心に切り出し (±40フレーム)
   ↓
6. 32x32画像にリサイズ
   ↓
7. 正規化 (mean=0, std=1)
   ↓
8. 1024次元ベクトルとして出力
```

**推論の流れ**:
```
特徴量 (1024次元)
   ↓
Scaler (ONNX) で正規化
   ↓
SVM Model (ONNX) で分類
   ↓
{ label: "a", confidence: 0.95, probabilities: {...} }
```

---

#### `apps/web/app/realtime/page.tsx` (新規作成)

**役割**: リアルタイム認識のUIコンポーネント

**主要機能**:

1. **初期化ボタン**
   - ONNXモデルの読み込み
   - `AudioProcessor` のインスタンス化

2. **録音コントロール**
   - マイクアクセスの許可
   - リアルタイム処理の開始/停止

3. **予測結果表示**
   - 現在のラベル (大きな文字)
   - 確率分布 (プログレスバー)
   - 信頼度スコア

4. **周波数スペクトラム可視化**
   - Canvas APIで描画
   - 超音波帯域のハイライト (赤)
   - エネルギー値の表示

5. **認識履歴**
   - 最新10件をタイル表示
   - 信頼度をツールチップで表示

**状態管理**:
```typescript
const [isInitialized, setIsInitialized] = useState(false);
const [isRecording, setIsRecording] = useState(false);
const [prediction, setPrediction] = useState<PredictionResult | null>(null);
const [ultrasonicEnergy, setUltrasonicEnergy] = useState(0);
const [history, setHistory] = useState<PredictionResult[]>([]);
```

**デザイン**:
- Tailwind CSS
- グラデーション背景
- アニメーション (pulse, transition)
- レスポンシブデザイン

---

#### `apps/web/app/layout.tsx` (更新)

**追加内容**: グローバルナビゲーション

```tsx
<nav className="fixed top-4 left-4 z-50 flex gap-2">
  <Link href="/">📊 ダッシュボード</Link>
  <Link href="/realtime">🎤 リアルタイム認識</Link>
</nav>
```

**スタイリング**:
- `fixed` で画面上部に固定
- `backdrop-blur` でガラスモーフィズム
- ホバーエフェクト

---

#### `apps/web/package.json` (更新)

**追加された依存関係**:
```json
{
  "dependencies": {
    "onnxruntime-web": "^1.16.0"
  }
}
```

**ONNX Runtime Web の特徴**:
- WebAssembly バックエンド (デフォルト)
- WebGL バックエンド (GPU加速)
- ~3MB の WASM ファイル (CDN経由)
- CPUで5-10msの推論速度

---

### ドキュメント

#### `QUICKSTART_REALTIME.md` (新規作成)

**対象読者**: すぐに動かしたい人

**内容**:
- 3ステップセットアップ
- 使い方 (5つのステップ)
- トラブルシューティング
- カスタマイズ例

**想定時間**: 5分

---

#### `REALTIME_SETUP.md` (新規作成)

**対象読者**: 詳細を理解したい開発者

**内容**:
- 技術スタックの詳細
- システム構成図
- ONNX変換の仕組み
- パフォーマンスベンチマーク
- 高度なカスタマイズ
- トラブルシューティング詳細

**ページ数**: 約10ページ相当

---

#### `README.md` (更新)

**追加セクション**:
- 🎉 新機能: リアルタイム認識
- リアルタイム認識へのリンク
- ドキュメント一覧の整理

---

## 🔄 データフロー全体図

```
┌─────────────────────────────────────────────────────────────────┐
│ STEP 1: データ収集 (apps/web/sensor)                            │
│                                                                  │
│  スマホで口を動かす → 超音波反射 → WAVファイル保存              │
│  uploads/a/*.wav, uploads/i/*.wav, uploads/u/*.wav              │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│ STEP 2: モデル学習 (services/analysis)                          │
│                                                                  │
│  python save_model.py                                            │
│  ├─ 特徴量抽出 (スペクトログラム画像化)                         │
│  ├─ データ増強 (x5倍)                                           │
│  ├─ SVM学習 (RBF Kernel)                                        │
│  └─ 保存: sonar_model.pkl, sonar_scaler.pkl                     │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│ STEP 3: ONNX変換 (services/analysis)                            │
│                                                                  │
│  python convert_to_onnx.py                                       │
│  ├─ scikit-learn → ONNX 変換                                    │
│  ├─ 検証テスト                                                   │
│  └─ 生成: sonar_model.onnx, sonar_scaler.onnx, model_info.json │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│ STEP 4: Webアプリへ配置 (setup_realtime.sh)                     │
│                                                                  │
│  cp *.onnx apps/web/public/models/                               │
│  cp model_info.json apps/web/public/models/                      │
└───────────────────────────┬─────────────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────────────┐
│ STEP 5: ブラウザで推論 (apps/web/realtime)                      │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │ 1. マイク入力 (Web Audio API)                            │  │
│  │    - サンプリング: 48kHz                                 │  │
│  │    - FFT: 2048サンプル                                   │  │
│  └────────────────┬─────────────────────────────────────────┘  │
│                   │                                              │
│  ┌────────────────▼─────────────────────────────────────────┐  │
│  │ 2. 特徴量抽出 (audioProcessor.ts)                        │  │
│  │    - 超音波帯域抽出 (18-22kHz)                           │  │
│  │    - スペクトログラム生成                                │  │
│  │    - ピーク検出＆切り出し                                │  │
│  │    - 32x32リサイズ → 1024次元ベクトル                   │  │
│  └────────────────┬─────────────────────────────────────────┘  │
│                   │                                              │
│  ┌────────────────▼─────────────────────────────────────────┐  │
│  │ 3. 正規化 (ONNX Runtime Web)                            │  │
│  │    - sonar_scaler.onnx で正規化                          │  │
│  └────────────────┬─────────────────────────────────────────┘  │
│                   │                                              │
│  ┌────────────────▼─────────────────────────────────────────┐  │
│  │ 4. 分類 (ONNX Runtime Web)                              │  │
│  │    - sonar_model.onnx で推論                             │  │
│  │    - 出力: { label: "a", confidence: 0.95 }             │  │
│  └────────────────┬─────────────────────────────────────────┘  │
│                   │                                              │
│  ┌────────────────▼─────────────────────────────────────────┐  │
│  │ 5. UI更新 (React)                                        │  │
│  │    - 予測結果表示                                        │  │
│  │    - スペクトラム可視化                                  │  │
│  │    - 履歴更新                                            │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘

すべてブラウザ内で完結！（サーバー通信なし）
```

---

## 🚀 セットアップコマンド早見表

### 初回セットアップ

```bash
# 1. モデル学習とONNX変換（自動）
cd services/analysis
./setup_realtime.sh

# 2. Webアプリの依存関係インストール
cd ../../apps/web
bun install

# 3. 開発サーバー起動
bun run dev

# 4. ブラウザでアクセス
open https://localhost:3000/realtime
```

### モデル再学習時

```bash
cd services/analysis
source .venv/bin/activate

# 学習
python save_model.py

# ONNX変換＆配置
python convert_to_onnx.py
cp *.onnx ../../apps/web/public/models/
cp model_info.json ../../apps/web/public/models/
```

### トラブルシューティング

```bash
# モデルファイルの確認
ls -lh services/analysis/*.onnx
ls -lh apps/web/public/models/*.onnx

# 依存関係の再インストール
cd services/analysis
pip install -r requirements.txt

cd ../../apps/web
bun install

# キャッシュクリア
cd apps/web
rm -rf .next node_modules
bun install
```

---

## 📊 ファイルサイズ一覧

| ファイル | サイズ | 説明 |
|---------|--------|------|
| `sonar_model.onnx` | ~100KB | 分類モデル (SVM) |
| `sonar_scaler.onnx` | ~10KB | 正規化スケーラー |
| `model_info.json` | ~1KB | メタ情報 |
| `audioProcessor.ts` | ~12KB | 音声処理ロジック |
| `realtime/page.tsx` | ~10KB | UI コンポーネント |
| **合計** | **~133KB** | **非常に軽量！** |

---

## 🎯 依存関係マトリクス

### Python (services/analysis)

| パッケージ | バージョン | 用途 |
|-----------|-----------|------|
| numpy | ≥1.24.0 | 数値計算 |
| scipy | ≥1.10.0 | 信号処理 |
| scikit-learn | 最新 | 機械学習 |
| scikit-image | 最新 | 画像処理 |
| joblib | 最新 | モデル保存 |
| **skl2onnx** | **≥1.16.0** | **ONNX変換** |
| **onnx** | **≥1.15.0** | **ONNX定義** |
| **onnxruntime** | **≥1.16.0** | **ONNX推論** |

### TypeScript/React (apps/web)

| パッケージ | バージョン | 用途 |
|-----------|-----------|------|
| next | ^14.2.0 | Reactフレームワーク |
| react | ^18.3.0 | UIライブラリ |
| typescript | ^5.4.0 | 型システム |
| tailwindcss | ^3.4.0 | スタイリング |
| **onnxruntime-web** | **^1.16.0** | **ブラウザ推論** |

---

## 🔐 セキュリティとプライバシー

### ブラウザ内完結のメリット

✅ **完全オフライン動作**
- すべての処理がクライアント側
- サーバーへの音声データ送信なし
- プライバシー保護

✅ **低レイテンシ**
- ネットワーク通信不要
- ~10msの推論速度

✅ **スケーラビリティ**
- サーバー負荷ゼロ
- 同時接続数の制限なし

### マイクアクセス

⚠️ **HTTPS必須**
- Web Audio APIはHTTPSまたはlocalhostのみ
- 本番環境では証明書必須

⚠️ **ユーザー許可**
- 初回アクセス時にブラウザがプロンプト表示
- 許可後は記憶される

---

## 📈 パフォーマンス最適化のポイント

### 1. ONNX モデル最適化

```bash
# 量子化（INT8）でサイズ削減
python -m onnxruntime.quantization.preprocess --input sonar_model.onnx --output sonar_model_quant.onnx
```

### 2. 推論間隔の調整

```typescript
// 500ms → 250ms でより高速に
startProcessing(callback, 250);
```

### 3. WebGL バックエンド

```typescript
// audioProcessor.ts
ort.env.wasm.numThreads = 4;
ort.env.wasm.simd = true;
```

### 4. Service Worker でキャッシュ

```typescript
// public/sw.js
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open('onnx-models-v1').then((cache) => {
      return cache.addAll([
        '/models/sonar_model.onnx',
        '/models/sonar_scaler.onnx',
        '/models/model_info.json'
      ]);
    })
  );
});
```

---

## 🎓 次のステップ

### 機能拡張

- [ ] 5クラス分類（「え」「お」追加）
- [ ] 連続音声認識
- [ ] モバイルアプリ化（React Native）
- [ ] Chrome Extension化

### 最適化

- [ ] モデル量子化（INT8）
- [ ] WebGPU対応
- [ ] 特徴量抽出の高速化
- [ ] バッチ推論

### UI/UX改善

- [ ] ダークモード切替
- [ ] 多言語対応
- [ ] アクセシビリティ向上
- [ ] チュートリアルモード

---

## 🐛 既知の問題

### ブラウザ互換性

| ブラウザ | 対応状況 | 備考 |
|---------|---------|------|
| Chrome | ✅ 完全対応 | 推奨 |
| Edge | ✅ 完全対応 | Chrome同等 |
| Safari | ⚠️ 一部制限 | 48kHz非対応の場合あり |
| Firefox | ⚠️ 動作確認中 | WASM性能がやや低い |

### マイク対応

- 一部の内蔵マイクは20kHz非対応
- 推奨: 外付けUSBマイク（48kHz対応）

---

## 📞 サポート

問題が発生した場合:

1. **ドキュメント確認**
   - [QUICKSTART_REALTIME.md](QUICKSTART_REALTIME.md)
   - [REALTIME_SETUP.md](REALTIME_SETUP.md)

2. **ログ確認**
   - ブラウザのコンソール (F12)
   - ネットワークタブでモデル読み込みを確認

3. **GitHub Issues**
   - バグ報告
   - 機能リクエスト

---

**ChokerEcho** - 声なき声を、世界へ 🎤✨

最終更新: 2024