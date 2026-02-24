# 🔧 Python 3.14 エラーの解決方法（uv版）

## 問題

```
onnxruntime>=1.16.0 cannot be used with Python 3.14
```

このエラーが出た場合、Pythonのバージョンが新しすぎます。

---

## ✅ 解決方法（1分・uvで超高速）

### Option 1: uvを使う（最速・推奨）

```bash
# uvがない場合はインストール
curl -LsSf https://astral.sh/uv/install.sh | sh

# Python 3.13で仮想環境を作成
cd services/analysis
uv venv --python 3.13

# 仮想環境を有効化
source .venv/bin/activate  # macOS/Linux
# または
.venv\Scripts\activate     # Windows

# 依存関係を超高速インストール
uv pip install -r requirements.txt

# セットアップ実行
./setup_realtime.sh
```

### Option 2: uvでPython 3.12を使う（最も安定）

```bash
# Python 3.12で仮想環境を作成
cd services/analysis
uv venv --python 3.12

# 仮想環境を有効化
source .venv/bin/activate

# 依存関係をインストール
uv pip install -r requirements.txt

# セットアップ実行
./setup_realtime.sh
```

### Option 3: 既存の仮想環境をuvで再構築

```bash
cd services/analysis

# 既存の仮想環境を削除
rm -rf .venv

# Python 3.13で再作成
uv venv --python 3.13
source .venv/bin/activate

# uvで超高速インストール（pipの10-100倍速い）
uv pip install -r requirements.txt

# セットアップ実行
./setup_realtime.sh
```

---

## 🚀 uvの利点

| 項目 | pip | uv |
|------|-----|-----|
| インストール速度 | 遅い | **10-100倍速い** ⚡ |
| 依存関係解決 | 遅い | **超高速** 🚀 |
| ディスクキャッシュ | なし | **あり（再利用）** 💾 |
| Rust製 | ❌ | ✅ |

---

## 🎯 対応バージョン

| Python | 対応状況 |
|--------|---------|
| 3.10   | ✅ OK   |
| 3.11   | ✅ OK   |
| 3.12   | ✅ OK（推奨） |
| 3.13   | ✅ OK   |
| 3.14   | ❌ NG   |

---

## 📦 uvのインストール

### macOS / Linux
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Windows（PowerShell）
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### Homebrew（macOS）
```bash
brew install uv
```

### Cargo（Rustユーザー）
```bash
cargo install --git https://github.com/astral-sh/uv uv
```

---

## 🔄 完全なセットアップフロー

```bash
# 1. uvをインストール（初回のみ）
curl -LsSf https://astral.sh/uv/install.sh | sh

# 2. プロジェクトディレクトリに移動
cd services/analysis

# 3. 既存の仮想環境を削除（ある場合）
rm -rf .venv

# 4. Python 3.13で仮想環境を作成
uv venv --python 3.13

# 5. 仮想環境を有効化
source .venv/bin/activate

# 6. 依存関係をインストール（超高速）
uv pip install -r requirements.txt

# 7. 自動セットアップを実行
./setup_realtime.sh
```

---

## 確認コマンド

```bash
# Pythonバージョン
python --version
# 出力例: Python 3.13.1

# uvバージョン
uv --version
# 出力例: uv 0.x.x

# ONNXRuntimeがインストールされているか
python -c "import onnxruntime; print(f'ONNXRuntime {onnxruntime.__version__} OK')"
# 出力例: ONNXRuntime 1.16.0 OK
```

---

## ⚡ パフォーマンス比較

```bash
# pip（従来）
time pip install -r requirements.txt
# 実行時間: ~60秒

# uv（推奨）
time uv pip install -r requirements.txt
# 実行時間: ~5秒 🚀
```

**約12倍高速！**

---

## 🐛 トラブルシューティング

### uvが見つからない

```bash
# シェル設定を再読み込み
source ~/.zshrc  # または source ~/.bashrc

# パスを確認
echo $PATH | grep cargo

# 手動でパスを追加（必要な場合）
export PATH="$HOME/.cargo/bin:$PATH"
```

### Python 3.13が見つからない

```bash
# uvはシステムのPythonを自動検出
# なければpyenvなどで事前にインストール
pyenv install 3.13.1
pyenv global 3.13.1

# または、uvに直接バージョンを指定
uv venv --python 3.13.1
```

### 仮想環境の再作成

```bash
cd services/analysis
rm -rf .venv
uv venv --python 3.13
source .venv/bin/activate
uv pip install -r requirements.txt
```

---

## 📚 参考資料

- [uv公式サイト](https://github.com/astral-sh/uv)
- [uvドキュメント](https://docs.astral.sh/uv/)
- [PYTHON_VERSION_FIX.md](PYTHON_VERSION_FIX.md) - 詳細な互換性ガイド

---

## まとめ

1. **uvをインストール**（初回のみ）
2. `uv venv --python 3.13` で仮想環境作成
3. `uv pip install -r requirements.txt` で超高速インストール
4. `./setup_realtime.sh` を実行

**これで1分で完了！** 🎉

---

## 💡 なぜuvが良いのか？

- ✅ **Rust製で超高速**（pipの10-100倍）
- ✅ **依存関係の競合を自動解決**
- ✅ **グローバルキャッシュで再インストールが爆速**
- ✅ **pip完全互換**（既存のrequirements.txt使える）
- ✅ **Pythonバージョン管理も可能**
- ✅ **クロスプラットフォーム**（macOS/Linux/Windows）

**pipの代わりにuvを使わない理由がない！**