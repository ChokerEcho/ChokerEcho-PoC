# ChokerEcho

Active Acoustic Sensingを用いた無発声音声認識プロジェクト。
超音波（18-22kHz）を口腔内に照射し、その反射パターンの変化から口の形（「あ・い・う・え・お」）を識別します。

## 📁 ディレクトリ構成

- **`apps/web`**: Next.js によるデータ収集・管理プラットフォーム。
- **`services/analysis`**: Python による信号処理・機械学習分析スクリプト。
- **`packages`**: 共有ライブラリ（将来用）。

---

## 🚀 クイックスタート

### 1. 全体の準備 (Node.js/Bun)

このプロジェクトは [Bun](https://bun.sh) ワークスペースを使用しています。

```bash
# 依存関係のインストール
bun install

# Webアプリの起動
bun run dev:web
```

### 2. 分析環境の準備 (Python)

```bash
cd services/analysis
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 📱 各サービスの使い方

### Webアプリ (`apps/web`)

スマートフォンをセンサーとして使い、大量の学習データを効率的に収集します。

*   **データ収集**: スマホで `/sensor` にアクセス。
*   **リアルタイム監視**: PCで `/` を開き、収集状況を確認。
*   **データ統計**: PCで `/data` を開き、収集済みデータの品質をチェック。

詳細な手順は [apps/web/QUICKSTART.md](apps/web/QUICKSTART.md) をご覧ください。

### 分析サービス (`services/analysis`)

収集した `.wav` ファイルから特徴量を抽出し、機械学習モデルを構築します。

*   **超音波分析**: `python analyze_ultrasonic.py`
*   **モデル保存**: `python save_model.py`

詳細な解説は [services/analysis/README.md](services/analysis/README.md) をご覧ください。

---

## 🛠 開発者向けコマンド

ルートディレクトリから実行可能です。

| コマンド | 内容 |
| :--- | :--- |
| `bun run dev:web` | Webアプリの開発サーバー起動 |
| `bun run build:web` | Webアプリのビルド |
| `bun install` | 全ワークスペースの依存関係インストール |

---

## 🎓 ドキュメント一覧

*   [クイックスタート (Web)](apps/web/QUICKSTART.md) - 5分でデータ収集を始める方法
*   [使用ガイド (Web)](apps/web/USAGE_GUIDE.md) - 詳細な設定とベストプラクティス
*   [分析ガイド (Analysis)](services/analysis/README.md) - 信号処理と機械学習の解説