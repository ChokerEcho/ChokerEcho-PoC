# Python バージョン互換性ガイド

## 問題

Python 3.14 では `onnxruntime` のwheelが提供されていません。
ONNXRuntimeは現在 Python 3.10-3.13 をサポートしています。

## 解決策

### 方法1: Python 3.13を使用する（推奨）

```bash
# pyenvを使用している場合
pyenv install 3.13.1
pyenv local 3.13.1

# 仮想環境を再作成
cd services/analysis
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate

# 依存関係のインストール
pip install --upgrade pip
pip install -r requirements.txt
```

### 方法2: Python 3.12を使用する

```bash
# pyenvを使用している場合
pyenv install 3.12.8
pyenv local 3.12.8

# 仮想環境を再作成
cd services/analysis
rm -rf .venv
python3 -m venv .venv
source .venv/bin/activate

# 依存関係のインストール
pip install --upgrade pip
pip install -r requirements.txt
```

### 方法3: Condaを使用する

```bash
# Conda環境を作成
conda create -n chokerecho python=3.13
conda activate chokerecho

cd services/analysis
pip install -r requirements.txt
```

## 確認方法

```bash
# Pythonバージョンの確認
python --version
# 出力例: Python 3.13.1 または Python 3.12.8

# ONNXRuntimeのインストール確認
python -c "import onnxruntime; print(onnxruntime.__version__)"
# 出力例: 1.16.0
```

## セットアップスクリプトの実行

Python 3.13以下を使用していることを確認した後：

```bash
cd services/analysis
source .venv/bin/activate  # または conda activate chokerecho
./setup_realtime.sh
```

## 対応バージョン一覧

| パッケージ | Python 3.10 | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
|-----------|-------------|-------------|-------------|-------------|-------------|
| onnxruntime | ✅ | ✅ | ✅ | ✅ | ❌ |
| skl2onnx | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| scikit-learn | ✅ | ✅ | ✅ | ✅ | ✅ |
| numpy | ✅ | ✅ | ✅ | ✅ | ✅ |

✅ = 完全サポート  
⚠️ = 一部制限あり  
❌ = 未サポート

## トラブルシューティング

### pyenvがない場合

**macOS:**
```bash
brew install pyenv
echo 'export PYENV_ROOT="$HOME/.pyenv"' >> ~/.zshrc
echo 'export PATH="$PYENV_ROOT/bin:$PATH"' >> ~/.zshrc
echo 'eval "$(pyenv init --path)"' >> ~/.zshrc
source ~/.zshrc
```

**Linux:**
```bash
curl https://pyenv.run | bash
# 表示される指示に従って .bashrc または .zshrc を編集
```

### 仮想環境の問題

```bash
# 既存の仮想環境を削除
cd services/analysis
rm -rf .venv

# 正しいPythonバージョンで再作成
python3.13 -m venv .venv  # Python 3.13を明示的に指定
source .venv/bin/activate

# pipをアップグレード
pip install --upgrade pip setuptools wheel

# 依存関係を再インストール
pip install -r requirements.txt
```

### Macでのビルドエラー

```bash
# Xcode Command Line Toolsのインストール
xcode-select --install

# 環境変数の設定
export CFLAGS="-I$(brew --prefix)/include"
export LDFLAGS="-L$(brew --prefix)/lib"

# 再試行
pip install -r requirements.txt
```

## 推奨構成

最も安定した構成：

```
OS: macOS 14.0+ / Ubuntu 22.04+
Python: 3.12.8 または 3.13.1
pip: 24.0+
```

## 注意事項

- Python 3.14は開発版であり、多くのパッケージがまだ対応していません
- 本番環境では **Python 3.12** の使用を推奨します（最も安定）
- 開発環境では **Python 3.13** も使用可能です

## 参考リンク

- [ONNX Runtime Releases](https://github.com/microsoft/onnxruntime/releases)
- [Python Supported Versions](https://devguide.python.org/versions/)
- [pyenv Documentation](https://github.com/pyenv/pyenv)