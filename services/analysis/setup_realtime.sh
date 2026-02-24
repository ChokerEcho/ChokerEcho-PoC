#!/bin/bash

# ChokerEcho リアルタイム認識セットアップスクリプト（uv版）
# このスクリプトは自動的にモデルをONNXに変換し、Webアプリに配置します

set -e  # エラーが発生したら停止

echo "=================================="
echo "ChokerEcho リアルタイム認識セットアップ"
echo "=================================="
echo ""

# カラー出力
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 現在のディレクトリを確認
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "📂 作業ディレクトリ: $SCRIPT_DIR"
echo ""

# Step 1: Pythonバージョンの確認
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 1: Pythonバージョンの確認"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

echo "検出されたPythonバージョン: $PYTHON_VERSION"

# Python 3.14以上の場合は警告
if [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -ge 14 ]; then
    echo -e "${RED}❌ エラー: Python $PYTHON_VERSION は ONNXRuntime と互換性がありません${NC}"
    echo ""
    echo "ONNXRuntimeは Python 3.10-3.13 をサポートしています。"
    echo ""
    echo "以下のいずれかの方法で Python 3.13 を使用してください:"
    echo ""
    echo "【方法1】uvを使用（推奨）:"
    echo "  cd $SCRIPT_DIR"
    echo "  uv venv --python 3.13"
    echo "  source .venv/bin/activate"
    echo "  ./setup_realtime.sh"
    echo ""
    echo "【方法2】pyenvを使用:"
    echo "  pyenv install 3.13.1"
    echo "  pyenv local 3.13.1"
    echo "  cd $SCRIPT_DIR"
    echo "  ./setup_realtime.sh"
    echo ""
    echo "詳細は QUICK_FIX.md を参照してください。"
    exit 1
fi

# Python 3.10未満の場合も警告
if [ "$PYTHON_MAJOR" -lt 3 ] || ([ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 10 ]); then
    echo -e "${RED}❌ エラー: Python $PYTHON_VERSION は古すぎます${NC}"
    echo "Python 3.10以上が必要です。"
    exit 1
fi

echo -e "${GREEN}✅ Python $PYTHON_VERSION は互換性があります${NC}"
echo ""

# Step 2: uvの確認
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 2: uv（高速パッケージマネージャ）の確認"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if ! command -v uv &> /dev/null; then
    echo -e "${YELLOW}⚠️  uvが見つかりません。インストールします...${NC}"
    echo "📦 uvをインストール中（Rust製の超高速パッケージマネージャ）..."
    curl -LsSf https://astral.sh/uv/install.sh | sh

    # パスを更新
    export PATH="$HOME/.cargo/bin:$PATH"

    if command -v uv &> /dev/null; then
        echo -e "${GREEN}✅ uvのインストールに成功しました${NC}"
    else
        echo -e "${RED}❌ uvのインストールに失敗しました${NC}"
        echo "手動でインストールしてください: curl -LsSf https://astral.sh/uv/install.sh | sh"
        exit 1
    fi
else
    UV_VERSION=$(uv --version 2>&1 || echo "不明")
    echo -e "${GREEN}✅ uv が利用可能です (${UV_VERSION})${NC}"
fi

echo ""

# Step 3: 仮想環境の確認と作成
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 3: Python仮想環境の確認"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ ! -d ".venv" ]; then
    echo -e "${YELLOW}⚠️  仮想環境が見つかりません。作成します...${NC}"
    echo "🔄 uvで仮想環境を作成中（Python ${PYTHON_VERSION}）..."
    uv venv --python "${PYTHON_MAJOR}.${PYTHON_MINOR}" || uv venv || python3 -m venv .venv
    echo -e "${GREEN}✅ 仮想環境を作成しました${NC}"
else
    echo -e "${GREEN}✅ 仮想環境が存在します${NC}"
fi

# 仮想環境を有効化
echo "🔄 仮想環境を有効化しています..."
source .venv/bin/activate

echo ""

# Step 4: 依存関係のインストール
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 4: 依存関係のインストール（uv高速版）"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "📦 requirements.txtからパッケージを超高速インストール中..."
echo "⚡ uvはpipの10-100倍高速です..."

# uvでインストール（pipの代わり）
uv pip install -r requirements.txt

echo -e "${GREEN}✅ 依存関係のインストール完了（超高速！）${NC}"
echo ""

# Step 5: モデルの存在確認
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 5: 学習済みモデルの確認"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ ! -f "sonar_model.pkl" ] || [ ! -f "sonar_scaler.pkl" ]; then
    echo -e "${YELLOW}⚠️  学習済みモデルが見つかりません${NC}"
    echo "🔄 モデルを学習します..."

    # データの存在確認
    DATA_DIR="../../apps/web/uploads"
    if [ ! -d "$DATA_DIR/a" ] || [ ! -d "$DATA_DIR/i" ] || [ ! -d "$DATA_DIR/u" ]; then
        echo -e "${RED}❌ エラー: 学習データが見つかりません${NC}"
        echo "   以下のディレクトリにWAVファイルを配置してください:"
        echo "   - $DATA_DIR/a/*.wav"
        echo "   - $DATA_DIR/i/*.wav"
        echo "   - $DATA_DIR/u/*.wav"
        exit 1
    fi

    python save_model.py

    if [ ! -f "sonar_model.pkl" ] || [ ! -f "sonar_scaler.pkl" ]; then
        echo -e "${RED}❌ モデルの学習に失敗しました${NC}"
        exit 1
    fi

    echo -e "${GREEN}✅ モデルの学習完了${NC}"
else
    echo -e "${GREEN}✅ 学習済みモデルが存在します${NC}"
    echo "   - sonar_model.pkl"
    echo "   - sonar_scaler.pkl"
fi

echo ""

# Step 6: ONNX変換
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 6: ONNX形式への変換"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

echo "🔄 モデルをONNX形式に変換中..."
python convert_to_onnx.py

if [ ! -f "sonar_model.onnx" ] || [ ! -f "sonar_scaler.onnx" ] || [ ! -f "model_info.json" ]; then
    echo -e "${RED}❌ ONNX変換に失敗しました${NC}"
    exit 1
fi

echo -e "${GREEN}✅ ONNX変換完了${NC}"
echo "   - sonar_model.onnx"
echo "   - sonar_scaler.onnx"
echo "   - model_info.json"
echo ""

# Step 7: ファイルサイズの表示
echo "📊 ファイルサイズ:"
ls -lh sonar_model.onnx sonar_scaler.onnx model_info.json | awk '{print "   " $9 ": " $5}'
echo ""

# Step 8: Webアプリへの配置
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 7: Webアプリへの配置"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

WEB_MODELS_DIR="../../apps/web/public/models"

# ディレクトリが存在しない場合は作成
if [ ! -d "$WEB_MODELS_DIR" ]; then
    echo "📁 モデルディレクトリを作成: $WEB_MODELS_DIR"
    mkdir -p "$WEB_MODELS_DIR"
fi

echo "📦 ONNXファイルをコピー中..."
cp sonar_model.onnx "$WEB_MODELS_DIR/"
cp sonar_scaler.onnx "$WEB_MODELS_DIR/"
cp model_info.json "$WEB_MODELS_DIR/"

echo -e "${GREEN}✅ ファイルの配置完了${NC}"
echo "   配置先: $WEB_MODELS_DIR"
echo ""

# Step 9: Webアプリの依存関係確認
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "Step 8: Webアプリの依存関係"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

WEB_DIR="../../apps/web"
cd "$WEB_DIR"

echo "📂 Webアプリディレクトリ: $(pwd)"

# package.jsonにonnxruntime-webがあるか確認
if grep -q "onnxruntime-web" package.json; then
    echo -e "${GREEN}✅ onnxruntime-webが既に追加されています${NC}"
else
    echo -e "${YELLOW}⚠️  onnxruntime-webが見つかりません${NC}"
    echo "   package.jsonに手動で追加してください"
fi

# node_modulesの確認
if [ ! -d "node_modules" ]; then
    echo -e "${YELLOW}⚠️  node_modulesが見つかりません${NC}"
    echo "   以下のコマンドで依存関係をインストールしてください:"
    echo "   cd $WEB_DIR && bun install"
else
    echo -e "${GREEN}✅ node_modulesが存在します${NC}"
fi

echo ""

# 完了メッセージ
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo -e "${GREEN}🎉 セットアップ完了！${NC}"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "次のステップ:"
echo ""
echo "1. Webアプリの依存関係をインストール（まだの場合）:"
echo "   cd $WEB_DIR"
echo "   bun install"
echo ""
echo "2. 開発サーバーを起動:"
echo "   bun run dev"
echo ""
echo "3. ブラウザでアクセス:"
echo "   https://localhost:3000/realtime"
echo ""
echo "4. リアルタイム認識を開始:"
echo "   - 「初期化」ボタンでモデルを読み込み"
echo "   - 「開始」ボタンでマイクアクセスを許可"
echo "   - 超音波を発生させながら口を動かす"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📚 詳細なドキュメント:"
echo "   REALTIME_SETUP.md を参照してください"
echo ""
echo "⚡ uvによる超高速セットアップが完了しました！"
echo "   （従来のpipより10-100倍高速）"
echo ""
echo -e "${GREEN}✨ ChokerEcho - 声なき声を、世界へ 🎤${NC}"
echo ""
