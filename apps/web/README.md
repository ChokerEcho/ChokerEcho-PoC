# ChokerEcho

**頸部装着型アクティブ音響センシングによる非接触・無発声音声認識デバイス**

声帯を震わせず、口の動き（アーティキュレーション）だけでデジタル空間への入力を可能にする「サイレントスピーチ」インターフェースの研究開発プロジェクト。

---

## 🚀 クイックスタート

### 5分で始める

```bash
# 1. インストール
git clone https://github.com/your-username/ChokerEcho.git
cd ChokerEcho
npm install

# 2. サーバー起動
npm run dev

# 3. リモートアクセス（別ターミナル）
npm install -g localtunnel
lt --port 3000 --subdomain your-project-name
```

### アクセス

- **PC**: http://localhost:3000 （監視用）
- **スマホ**: https://[PCのIPアドレス]/sensor （録音用）

### データ収集

1. スマホで `/sensor` にアクセス
2. 「Quick」プリセット選択
3. 「あ」を選択 → 「START BURST」
4. 口の形だけで発音（声は出さない）
5. 1分で100サンプル完了！

📖 **詳細は**: [クイックスタートガイド](./QUICKSTART.md) | [完全ガイド](./USAGE_GUIDE.md)

---

## 📋 プロジェクト概要

ChokerEchoは、超音波ソナーによる「アクティブ音響センシング」を用いて、非接触・高プライバシー・ファッション性を兼ね備えた次世代ウェアラブルデバイスの実現可能性を評価するための研究プロジェクトです。

### 解決する課題

- **発声の制約**: 喉頭摘出者や発声障害者の自然なコミュニケーション支援
- **場所の制約**: 電車内、図書館など音声入力が困難な環境でのハンズフリー入力
- **既存デバイスの限界**: 筋電位センサー（接触型・不快感）、カメラ（プライバシー懸念）の課題を解決

## 🔬 技術原理: Active Acoustic Sensing

### 仕組み

1. **送信 (Ping)**: チョーカーから可聴域外の超音波（18kHz〜22kHz）を口腔内に照射
2. **変調 (Modulation)**: 舌・喉・顎の形状変化により反射波にドップラー効果や位相変化が発生
3. **受信 (Echo)**: 変調されたエコーをマイクで取得し、スペクトログラム（周波数画像）に変換
4. **推論**: AIで解析して口の形（発音内容）を推定

## 🛠️ 技術スタック

### ハードウェア構成

- **センサー**: スマートフォン（Android）のMEMSマイク
- **出力**: 超音波スイープ信号 (18kHz-22kHz)
- **デバイス形状**: 顎下固定チョーカー型筐体（将来）

### ソフトウェアスタック

#### データ収集アプリ（本リポジトリ）

- **フレームワーク**: Next.js 14 (App Router)
- **言語**: TypeScript
- **UI**: Tailwind CSS + Glassmorphism Design
- **リアルタイム通信**: Server-Sent Events (SSE)
- **データ形式**: WAV (非圧縮、16bit PCM)

#### 信号処理・AI（今後実装予定）

- **信号処理**: FFT、スペクトログラム生成、ノイズリダクション
- **機械学習**: CNN (畳み込みニューラルネットワーク) / SVM

## 🚀 セットアップ

### 必要環境

- Node.js 18以上
- npm または yarn

### インストール

```bash
# リポジトリをクローン
git clone https://github.com/your-username/ChokerEcho.git
cd ChokerEcho

# 依存関係をインストール
npm install

# 開発サーバーを起動
npm run dev
```

開発サーバーは http://localhost:3000 で起動します。

### リモートアクセス（スマートフォンからアクセス）

```bash
# localtunnelをインストール（グローバル）
npm install -g localtunnel

# トンネルを作成
lt --port 3000 --subdomain your-project-name
```

出力されたURLをスマートフォンでアクセスしてください。

## 📱 使い方

### 1. PCでダッシュボードを開く

http://localhost:3000（または localtunnel URL）にアクセス

- リアルタイムで録音状況を監視
- アップロードされたデータ数を確認
- 録音進捗をライブ表示

### 2. スマートフォンでセンサーページを開く

http://localhost:3000/sensor にアクセス

#### 基本操作

1. **ラベルを選択**: 「あ・い・う・え・お」から対象の音素を選択
2. **設定を調整**: 歯車アイコンから録音パラメータを変更
3. **バースト録音開始**: 「START BURST」をタップで連続録音開始

#### 録音設定

| パラメータ | 範囲 | 推奨値 | 説明 |
|-----------|------|--------|------|
| Recording Duration | 300ms〜3000ms | 1000ms | 1サンプルあたりの録音時間 |
| Cooldown | 0ms〜2000ms | 300ms | 次の録音までの待機時間 |
| Burst Count | 1〜50回 | 10回 | 一度に録音する連続サンプル数 |
| Auto-advance Label | ON/OFF | OFF | バースト完了後に自動で次のラベルへ移動 |

#### クイックプリセット

- **Quick**: 500ms録音 × 20回（約12秒で完了）
- **Normal**: 1000ms録音 × 10回（約13秒で完了）
- **Quality**: 2000ms録音 × 5回（約12.5秒で完了）

### 3. データ収集の効率化

#### 推奨ワークフロー

1. **Quickモード** + **Auto-advance ON**
2. 5ラベル × 20サンプル = 100サンプルを約1分で収集
3. 設定を保存（ローカルストレージに自動保存）

#### 従来との比較

- **従来**: 1サンプル3.5秒 → 10サンプルで35秒
- **Quickモード**: 10サンプル約6秒（**約5倍高速**）

## 📂 プロジェクト構成

```
ChokerEcho/
├── app/
│   ├── api/
│   │   ├── recording/route.ts    # 録音状態のブロードキャスト
│   │   ├── status/route.ts       # 状態取得API
│   │   ├── stream/route.ts       # SSEストリーミング
│   │   └── upload/route.ts       # WAVファイルアップロード
│   ├── sensor/page.tsx           # センサー録音ページ
│   ├── globals.css               # グローバルスタイル
│   ├── layout.tsx                # ルートレイアウト
│   └── page.tsx                  # PCダッシュボード
├── lib/
│   └── store.ts                  # 状態管理（EventEmitter）
├── uploads/                      # アップロードされたWAVファイル
│   ├── a/                        # ラベルごとにディレクトリ分割
│   ├── i/
│   ├── u/
│   ├── e/
│   └── o/
├── package.json
├── tsconfig.json
├── tailwind.config.js
└── README.md
```

## 🎯 データ収集の目標

### フェーズ1: 基礎データ収集

- [ ] 各音素（あ・い・う・え・お）× 100サンプル
- [ ] 複数の被験者（3名以上）
- [ ] 異なる環境（静音室、オフィス、屋外）

### フェーズ2: 拡張データセット

- [ ] 子音を含む音節（か・さ・た・な...）
- [ ] 単語レベルのデータ
- [ ] 継続的な発話データ

## 📊 データフォーマット

### ファイル命名規則

```
{label}_{timestamp}.wav
例: a_1707307200.wav
```

### WAV仕様

- **サンプリングレート**: デバイス依存（通常48kHz）
- **ビット深度**: 16bit
- **チャンネル**: モノラル
- **エンコーディング**: PCM（非圧縮）

## 🔬 今後の研究開発

### 信号処理パイプライン

1. **前処理**
   - ノイズリダクション（人間の話し声 < 8kHzをフィルタリング）
   - 超音波帯域（18-22kHz）の抽出

2. **特徴量抽出**
   - FFT → スペクトログラム生成
   - ドップラーシフトパターンの抽出

3. **機械学習モデル**
   - CNN / RNN による分類
   - リアルタイム推論の最適化

### ハードウェア開発

- 専用チョーカー型デバイスの設計
- 超音波トランスデューサーの選定
- バッテリー駆動時間の最適化
- Bluetooth通信の実装

## 🤝 コントリビューション

研究協力者を募集しています：

- データ提供（異なる声質・年齢・性別のサンプル）
- 信号処理アルゴリズムの改善
- UIデザインの改良
- ハードウェア設計

## 📄 ライセンス

MIT License

## 📚 参考文献

- Active Acoustic Sensing for Speech Recognition
- Doppler Effect in Ultrasonic Speech Interfaces
- Silent Speech Interfaces: A Review

## 📧 連絡先

プロジェクトに関するお問い合わせ:
- GitHub Issues: [Create an issue](https://github.com/your-username/ChokerEcho/issues)

---

**ChokerEcho** - 声なき声を、世界へ
