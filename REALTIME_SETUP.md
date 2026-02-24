# ChokerEcho リアルタイム認識セットアップガイド

このガイドでは、WASMとONNX Runtime Webを使用したリアルタイム音声認識機能のセットアップ方法を説明します。

## 🎯 概要

- **技術スタック**: ONNX Runtime Web (WebAssembly)
- **モデル**: scikit-learn SVM → ONNX形式に変換
- **推論**: ブラウザ上でリアルタイム実行
- **対象**: 超音波帯域（18-22kHz）での「あ・い・う」認識

## 📋 前提条件

- Python 3.8以上
- Node.js 18以上（またはBun）
- 学習済みモデル（`sonar_model.pkl`, `sonar_scaler.pkl`）

## 🚀 セットアップ手順

### Step 1: Python環境のセットアップ

```bash
cd services/analysis

# 仮想環境の作成（初回のみ）
python3 -m venv .venv

# 仮想環境の有効化
source .venv/bin/activate  # macOS/Linux
# または
.venv\Scripts\activate     # Windows

# 依存関係のインストール
pip install -r requirements.txt
```

### Step 2: モデルの学習（まだの場合）

```bash
# データが apps/web/uploads/{a,i,u}/*.wav にあることを確認
python save_model.py
```

これにより以下のファイルが生成されます：
- `sonar_model.pkl` - 学習済みSVMモデル
- `sonar_scaler.pkl` - 正規化用スケーラー

### Step 3: モデルをONNX形式に変換

```bash
python convert_to_onnx.py
```

生成されるファイル：
- `sonar_model.onnx` - ONNX形式の分類モデル
- `sonar_scaler.onnx` - ONNX形式のスケーラー
- `model_info.json` - モデルのメタ情報

### Step 4: モデルをWebアプリに配置

```bash
# ONNXモデルを公開ディレクトリにコピー
cp sonar_model.onnx ../../apps/web/public/models/
cp sonar_scaler.onnx ../../apps/web/public/models/
cp model_info.json ../../apps/web/public/models/
```

### Step 5: Webアプリの依存関係インストール

```bash
cd ../../apps/web

# Bunの場合
bun install

# またはnpm
npm install
```

### Step 6: 開発サーバーの起動

```bash
# HTTPSで起動（マイクアクセスに必要）
bun run dev

# または
npm run dev
```

### Step 7: リアルタイム認識ページにアクセス

ブラウザで以下にアクセス：
```
https://localhost:3000/realtime
```

## 🎤 使い方

1. **初期化**: 「初期化」ボタンをクリックしてONNXモデルを読み込む
2. **マイク許可**: 「開始」ボタンでマイクアクセスを許可
3. **超音波発生**: 超音波発生器（20kHz）をオンにする
4. **無発声発音**: 声を出さずに「あ」「い」「う」と口を動かす
5. **結果確認**: リアルタイムで認識結果が表示される

## 📊 システム構成

```
┌─────────────────────────────────────────────────────────────┐
│  ブラウザ (WebAssembly)                                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  Web Audio API                                       │  │
│  │  - マイク入力 (48kHz)                                │  │
│  │  - FFT解析 (2048)                                    │  │
│  │  - 超音波帯域抽出 (18-22kHz)                         │  │
│  └────────────────┬─────────────────────────────────────┘  │
│                   │                                          │
│  ┌────────────────▼─────────────────────────────────────┐  │
│  │  特徴量抽出 (TypeScript)                            │  │
│  │  - スペクトログラム生成                              │  │
│  │  - ピーク検出＆切り出し                              │  │
│  │  - 32x32画像にリサイズ                               │  │
│  └────────────────┬─────────────────────────────────────┘  │
│                   │                                          │
│  ┌────────────────▼─────────────────────────────────────┐  │
│  │  ONNX Runtime Web (WASM)                            │  │
│  │  ┌──────────────┐    ┌──────────────┐              │  │
│  │  │  Scaler      │ -> │  SVM Model   │              │  │
│  │  │  (正規化)    │    │  (分類)      │              │  │
│  │  └──────────────┘    └──────────────┘              │  │
│  └────────────────┬─────────────────────────────────────┘  │
│                   │                                          │
│  ┌────────────────▼─────────────────────────────────────┐  │
│  │  予測結果                                            │  │
│  │  - ラベル: "a", "i", "u"                            │  │
│  │  - 確率分布                                          │  │
│  │  - 信頼度                                            │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

## 🔧 技術詳細

### ONNX変換の仕組み

1. **scikit-learn → ONNX**:
   - `skl2onnx`ライブラリを使用
   - SVMとStandardScalerを個別に変換
   - OpenSetバージョン12で互換性確保

2. **ブラウザでの実行**:
   - ONNX Runtime Webが自動的にWASMを使用
   - CPUまたはWebGLバックエンドで推論
   - ネイティブに近いパフォーマンス

### 特徴量抽出の最適化

Pythonコード（学習時）と同じロジックをTypeScriptで実装：

```typescript
// 1. 超音波帯域抽出 (18-22kHz)
const ultrasonicBand = frequencyData.slice(startBin, endBin);

// 2. エネルギー計算
const energy = calculateEnergy(ultrasonicBand);

// 3. ピーク検出
const peakIdx = findPeak(energy);

// 4. ピーク中心に切り出し (±40フレーム)
const cropped = ultrasonicBand.slice(peakIdx - 40, peakIdx + 40);

// 5. 32x32画像にリサイズ
const resized = resize2D(cropped, [32, 32]);

// 6. 正規化
const normalized = (resized - mean) / std;
```

## 📈 パフォーマンス

- **推論速度**: ~5-10ms (ブラウザによる)
- **レイテンシ**: 500ms (設定可能)
- **メモリ使用量**: ~50MB
- **モデルサイズ**: 
  - `sonar_model.onnx`: ~100KB
  - `sonar_scaler.onnx`: ~10KB

## 🐛 トラブルシューティング

### モデルが読み込めない

```
Failed to load models: 404 Not Found
```

**解決策**:
- `public/models/`にONNXファイルがあるか確認
- ブラウザのコンソールでパスを確認
- 開発サーバーを再起動

### マイクアクセスが拒否される

```
NotAllowedError: Permission denied
```

**解決策**:
- HTTPSで起動していることを確認
- ブラウザの設定でマイク許可を確認
- シークレットモードでは初回アクセス時に許可が必要

### 超音波が検出されない

```
Ultrasonic energy: 0.00
```

**解決策**:
- 超音波発生器が動作しているか確認
- マイクが20kHz以上をサポートしているか確認
- サンプリングレートが48kHzになっているか確認

### 認識精度が低い

**解決策**:
- 学習データを増やす（各ラベル50+サンプル）
- 環境ノイズを減らす
- 超音波発生器とマイクの距離を調整
- モデルを再学習

## 🔬 カスタマイズ

### 推論間隔の変更

```typescript
// realtime/page.tsx
processorRef.current.startProcessing((result) => {
  setPrediction(result);
}, 500); // 500ms → 変更可能
```

### 対象周波数の変更

```json
// model_info.json
{
  "target_freq": 20000,  // 変更
  "bandwidth": 2500      // 変更
}
```

### モデルの再学習

```python
# save_model.py
clf = SVC(
    kernel='rbf',
    C=10,              # ハイパーパラメータ調整
    gamma='scale',
    probability=True
)
```

## 📚 参考資料

- [ONNX Runtime Web](https://onnxruntime.ai/docs/tutorials/web/)
- [skl2onnx Documentation](https://onnx.ai/sklearn-onnx/)
- [Web Audio API](https://developer.mozilla.org/en-US/docs/Web/API/Web_Audio_API)

## 🎉 完了

これでリアルタイム音声認識システムが動作します！

次のステップ:
- [ ] 「え」「お」のクラスを追加
- [ ] モバイル対応
- [ ] モデルの軽量化
- [ ] 連続音声認識

---

**ChokerEcho** - 声なき声を、世界へ 🎤✨