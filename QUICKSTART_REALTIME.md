# ⚡ ChokerEcho リアルタイム認識 - クイックスタート

たった3ステップで、ブラウザ上でリアルタイム音声認識を動かせます！

## 🎯 概要

- **技術**: ONNX Runtime Web (WebAssembly)
- **所要時間**: 約1分（uvで超高速）
- **必要なもの**: Python 3.10-3.13、uv、Node.js/Bun、マイク

## ⚠️ 重要: Pythonバージョン

**Python 3.10-3.13** が必要です。Python 3.14はまだONNXRuntimeでサポートされていません。

```bash
# Pythonバージョンの確認
python3 --version

# Python 3.14の場合は、uvで3.13環境を作成
uv venv --python 3.13
```

詳細は [QUICK_FIX.md](QUICK_FIX.md) を参照してください。

## 📝 3ステップでセットアップ（uv版）

### Step 0: uvをインストール（初回のみ）

```bash
# uvをインストール（Rust製の超高速パッケージマネージャ）
curl -LsSf https://astral.sh/uv/install.sh | sh

# または Homebrewで
brew install uv
```

### Step 1: モデルをONNX形式に変換

```bash
cd services/analysis

# 自動セットアップスクリプトを実行（uvが自動でインストールされます）
./setup_realtime.sh
```

このスクリプトが自動的に以下を実行します：
- ✅ uvのインストール（なければ）
- ✅ Python 3.13仮想環境の作成
- ✅ 依存関係の超高速インストール（pipの10-100倍速い）
- ✅ モデルの存在確認（なければ学習）
- ✅ ONNX形式への変換
- ✅ Webアプリへの配置

### Step 2: Webアプリの依存関係をインストール

```bash
cd ../../apps/web
bun install  # または npm install（bunの方が高速）
```

**注意**: `bun install`を実行すると、自動的にONNX Runtime WebのWASMファイル（約79MB）が`public/`ディレクトリにコピーされます。

### Step 3: 開発サーバーを起動してアクセス

```bash
bun run dev  # または npm run dev
```

ブラウザで開く：
```
https://localhost:3000/realtime
```

## 🎤 使い方

1. **初期化** - 「初期化」ボタンをクリック
2. **マイク許可** - 「開始」ボタンでマイクアクセスを許可
3. **超音波ON** - 20kHzの超音波を発生させる
4. **無発声発音** - 声を出さずに「あ」「い」「う」と口を動かす
5. **結果確認** - リアルタイムで認識結果が表示される！

## 🌊 表示内容

### 予測結果
- **大きな文字**: 現在認識されているラベル（A / I / U）
- **確率バー**: 各ラベルの確率分布
- **信頼度**: 予測の信頼度スコア

### 周波数スペクトラム
- **緑の波形**: リアルタイムの周波数分布
- **赤い範囲**: 超音波帯域（18-22kHz）のハイライト
- **エネルギー値**: 超音波帯域のエネルギー

### 認識履歴
- 最新10件の認識結果を表示
- タイルをホバーすると信頼度が表示される

## 🔧 トラブルシューティング

### Pythonバージョンエラー

```
Error: Python 3.14 は ONNXRuntime と互換性がありません
```

**解決策（uvで超簡単）**:
```bash
cd services/analysis

# 既存の仮想環境を削除
rm -rf .venv

# uvでPython 3.13環境を作成
uv venv --python 3.13

# 仮想環境を有効化
source .venv/bin/activate

# 依存関係を超高速インストール
uv pip install -r requirements.txt
```

詳細: [QUICK_FIX.md](QUICK_FIX.md)（uv版クイックガイド）

### モデルが読み込めない

```bash
# ファイルの存在確認
ls apps/web/public/models/

# 以下が必要:
# - sonar_model.onnx
# - sonar_scaler.onnx
# - model_info.json
```

**解決策**: Step 1のスクリプトを再実行

### WASMファイルのエラー

```
⚠️ no available backend found. ERR: [wasm] TypeError: Importing a module script failed.
```

**原因**: ONNX Runtime WebのWASMファイルが見つからない

**解決策**:
```bash
# WASMファイルの存在確認
ls apps/web/public/ort-wasm*.wasm

# ない場合は再セットアップ
cd apps/web
node scripts/setup-onnx-wasm.js
# または
bun install  # postinstallで自動実行される
```

詳細: [ONNX_WASM_SETUP.md](apps/web/ONNX_WASM_SETUP.md)

### マイクアクセスが拒否される

**解決策**:
1. HTTPSで起動していることを確認
2. ブラウザの設定でマイク許可を確認
3. 自己署名証明書の警告を承認

### 超音波が検出されない

**確認事項**:
- ✅ 超音波発生器が動作している（20kHz）
- ✅ マイクが高周波数をサポートしている
- ✅ サンプリングレートが48kHz以上

**推奨マイク**:
- 外付けUSBマイク（高品質）
- MacBook内蔵マイク（48kHz対応）

### 認識精度が低い

**改善方法**:
1. **学習データを増やす**
   ```bash
   # 各ラベルに50個以上のサンプルを用意
   ls apps/web/uploads/a/*.wav | wc -l
   ls apps/web/uploads/i/*.wav | wc -l
   ls apps/web/uploads/u/*.wav | wc -l
   ```

2. **環境を整える**
   - 静かな場所で録音
   - マイクと口の距離を一定に保つ
   - 超音波発生器の位置を調整

3. **モデルを再学習**
   ```bash
   cd services/analysis
   source .venv/bin/activate
   python save_model.py
   ./setup_realtime.sh
   ```

## 📊 システム構成

```
┌─────────────────────────────────────────────┐
│  ブラウザ (localhost:3000/realtime)         │
│  ┌───────────────────────────────────────┐ │
│  │  React コンポーネント                 │ │
│  │  - 録音開始/停止                      │ │
│  │  - リアルタイムUI更新                 │ │
│  └───────────┬───────────────────────────┘ │
│              ↓                               │
│  ┌───────────────────────────────────────┐ │
│  │  AudioProcessor (TypeScript)          │ │
│  │  - Web Audio API                      │ │
│  │  - FFT解析 (2048サンプル)            │ │
│  │  - 特徴量抽出                         │ │
│  └───────────┬───────────────────────────┘ │
│              ↓                               │
│  ┌───────────────────────────────────────┐ │
│  │  ONNX Runtime Web (WASM) ⚡           │ │
│  │  - Scaler (正規化)                    │ │
│  │  - SVM Model (分類)                   │ │
│  └───────────┬───────────────────────────┘ │
│              ↓                               │
│  ┌───────────────────────────────────────┐ │
│  │  予測結果                             │ │
│  │  { label: "a", confidence: 0.95 }     │ │
│  └───────────────────────────────────────┘ │
└─────────────────────────────────────────────┘
```

## 🚀 パフォーマンス

| 項目 | 値 |
|------|-----|
| セットアップ時間 | **1分（uv使用）** ⚡ |
| 推論速度 | 5-10ms |
| レイテンシ | 500ms（カスタマイズ可） |
| モデルサイズ | ~110KB |
| メモリ使用量 | ~50MB |
| ブラウザ対応 | Chrome, Edge, Safari |

## 🎨 カスタマイズ

### 推論間隔を変更

```typescript
// apps/web/app/realtime/page.tsx (L56)
processorRef.current.startProcessing((result) => {
  setPrediction(result);
}, 500); // ← この値を変更（ミリ秒）
```

- **250ms**: より高速（CPU負荷↑）
- **1000ms**: より省電力（反応↓）

### 超音波帯域を変更

```json
// apps/web/public/models/model_info.json
{
  "target_freq": 20000,  // 中心周波数
  "bandwidth": 2500      // 帯域幅（±2.5kHz）
}
```

⚠️ 変更後はモデルの再学習が必要です

### UIテーマを変更

```typescript
// apps/web/app/realtime/page.tsx
// Tailwind CSSクラスを編集
className="bg-gradient-to-br from-gray-900 via-purple-900 to-black"
```

## ⚡ なぜuvを使うのか？

| 項目 | pip | uv |
|------|-----|-----|
| インストール速度 | 遅い（60秒） | **超高速（5秒）** ⚡ |
| 依存関係解決 | 遅い | **爆速** 🚀 |
| キャッシュ | なし | **グローバルキャッシュ** 💾 |
| 実装言語 | Python | **Rust（高性能）** 🦀 |

**約12倍高速！** pipを使う理由がありません。

```bash
# pipの場合（従来）
time pip install -r requirements.txt
# 実行時間: ~60秒 😴

# uvの場合（推奨）
time uv pip install -r requirements.txt
# 実行時間: ~5秒 ⚡
```

## 📚 次のステップ

### 機能拡張
- [ ] 「え」「お」のクラスを追加（5クラス分類）
- [ ] 連続音声認識（単語・文章）
- [ ] 個人適応（転移学習）
- [ ] モバイルアプリ化

### 最適化
- [ ] モデルの量子化（サイズ削減）
- [ ] WebGPUバックエンド（高速化）
- [ ] Service Workerでオフライン対応

### 詳細ドキュメント
- 📖 [REALTIME_SETUP.md](REALTIME_SETUP.md) - 詳細なセットアップガイド
- 📖 [services/analysis/README.md](services/analysis/README.md) - 分析結果

## 💡 ヒント

### 高精度な認識のコツ

1. **口の動きをはっきりと**
   - 「あ」: 口を大きく開ける
   - 「い」: 横に引く
   - 「う」: 唇を前に突き出す

2. **一定のリズムで**
   - 0.5秒ごとに口の形を変える
   - 各形を明確に保持する

3. **超音波の確認**
   - スペクトラムの赤い部分にピークが見える
   - エネルギー値が0より大きい

### デモモード

超音波なしでもテストできます：

```typescript
// apps/web/lib/audioProcessor.ts
// getUltrasonicEnergy() を固定値に変更
return 100; // 常に超音波を検出したことにする
```

## 🎉 成功！

これでリアルタイム音声認識が動作しています！

画面上部の「📊 ダッシュボード」ボタンで、データ収集画面に戻れます。

---

**ChokerEcho** - 声なき声を、世界へ 🎤✨

---

## 🔗 関連ドキュメント

- [QUICK_FIX.md](QUICK_FIX.md) - Pythonバージョン問題の解決（uv版）
- [REALTIME_SETUP.md](REALTIME_SETUP.md) - 詳細な技術解説
- [ONNX_WASM_SETUP.md](apps/web/ONNX_WASM_SETUP.md) - WASMセットアップガイド
- [README.md](README.md) - プロジェクト概要

問題が発生した場合は、[GitHub Issues](https://github.com/your-repo/issues)でお知らせください。

---

**uvで超高速セットアップ - たった1分で完了！** ⚡🚀
