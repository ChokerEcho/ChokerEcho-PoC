# ChokerEcho PoC

> **Active Acoustic Sensing** を用いた無発声音声認識のプロトタイプ

スマートフォンから超音波（18–22 kHz）を口腔内に照射し、その反射パターンの変化から**口の形（あいうえお）を識別**します。発声不要・テキスト入力の新しい方法を目指す研究 PoC です。

## 🔬 概要

```
スマートフォン
  └─ スピーカー → 超音波 (20kHz) → 口腔内反射
                ← マイク    ← 反射エコー
                                  │
                      特徴量抽出 (MFCC / メルスペクトログラム)
                                  │
                        機械学習モデル → あいうえお判定
```

## 📁 構成

```
ChokerEcho-PoC/
├── apps/web/          # Next.js データ収集 Web アプリ
│   ├── app/sensor/    # スマホ録音インターフェース (Sequential Mode)
│   ├── app/data/      # 収集データ確認
│   └── uploads/       # 録音データ保存先 (.gitignore)
└── services/analysis/ # Python 分析・学習スクリプト
    ├── save_model.py   # モデル学習 (メルスペクトログラム統計)
    ├── train_mfcc.py   # モデル学習 v2 (MFCC + K-Fold CV)
    └── analyze.py      # 実験的な特徴量比較
```

## 🚀 クイックスタート

### Web アプリ（録音）

```bash
# 依存関係インストール
bun install

# 開発サーバー起動
bun run dev:web
```

スマートフォンから `http://<PC-IP>:3000/sensor` にアクセして録音。

**Sequential Mode** でラベル（あ/い/う/え/お）を自動で切り替えながら連続録音できます。

### 分析・学習（Python）

```bash
cd services/analysis

# uv で環境構築
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements.txt

# MFCC 特徴量 + K-Fold 交差検証でモデル学習
uv run train_mfcc.py

# 既存モデル (メルスペクトログラム統計) で学習
uv run save_model.py
```

## 📊 現状の精度

| 特徴量                            | クラス数 | CV 精度 |
| --------------------------------- | -------- | ------- |
| メルスペクトログラム統計 (23 dim) | 2–3      | ~70–89% |
| MFCC + Δ + ΔΔ (85 dim)            | 3        | ~50–58% |

> **課題**: 録音セッション間の位置ずれにより精度が不安定。1 セッションで全クラスを録音することで改善します。

## 🗺️ ロードマップ

- [x] データ収集 Web アプリ
- [x] Sequential Mode（連続ラベル録音）
- [x] 基本的な機械学習パイプライン (RF / SVM / GBT)
- [x] MFCC 特徴量 + K-Fold 交差検証
- [ ] BiLSTM による時系列モデル（Google Colab ノートブック準備済み）
- [ ] 位置ロバスト性（複数ポジション学習）
- [ ] リアルタイム認識（ONNX Runtime Web）
- [ ] チョーカー型デバイス化

## 🛠 開発コマンド

| コマンド               | 内容                       |
| ---------------------- | -------------------------- |
| `bun run dev:web`      | Web アプリ開発サーバー起動 |
| `bun run build:web`    | Web アプリビルド           |
| `uv run train_mfcc.py` | MFCC モデル学習            |
| `uv run save_model.py` | スペクトログラムモデル学習 |

## ⚙️ 技術スタック

- **Frontend**: Next.js 14 / TypeScript / Tailwind CSS
- **Backend**: Next.js API Routes
- **ML**: scikit-learn / scipy / numpy
- **Packaging**: Bun (JS) / uv (Python)

## 📝 ライセンス

MIT
