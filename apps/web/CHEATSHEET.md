# ChokerEcho チートシート

**超高速リファレンス**

---

## 🎯 基本コマンド

```bash
# サーバー起動
npm run dev

# リモートアクセス
lt --port 3000 --subdomain your-name

# サーバー停止
pkill -f "next dev"
pkill -f "lt --port"
```

---

## 📱 URL一覧

```
PC Dashboard:    http://localhost:3000
                 https://your-name.loca.lt

Sensor (録音):   http://localhost:3000/sensor
                 https://your-name.loca.lt/sensor

Data Analysis:   http://localhost:3000/data
                 https://your-name.loca.lt/data
```

---

## ⚡ プリセット比較

| プリセット | 録音 | 待機 | 回数 | 時間 | 用途 |
|-----------|------|------|------|------|------|
| **Quick**   | 500ms | 100ms | 20x | ~12秒 | 大量収集 |
| **Normal**  | 1000ms | 300ms | 10x | ~13秒 | 標準 |
| **Quality** | 2000ms | 500ms | 5x | ~12秒 | 高品質 |

---

## 🔧 設定パラメータ

### Recording Duration（録音時間）
```
300ms  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  3000ms
      超高速              標準(1000ms)      最高品質
```

### Cooldown（待機時間）
```
0ms   ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  2000ms
     連続            標準(300ms)           ゆっくり
```

### Burst Count（連続回数）
```
1     ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  50
     単発      標準(10)      大量(20)      最大
```

---

## 👄 発音ガイド

```
あ [A]  ▯     大きく開く    顎を下げる
い [I]  ▬     横に引く      歯を見せる  
う [U]  ◯     突き出す      小さく円形
え [E]  ▭     半開き        中間の形
お [O]  ◐     縦に開く      うより大きく
```

### 重要ルール
```
✅ DO
  • 口の形だけ（サイレント）
  • スマホを顎下 5-10cm
  • 録音中は静止

❌ DON'T
  • 声を出す
  • マイクを覆う
  • 動き回る
```

---

## 📊 データ目標

### フェーズ別

```
Phase 1: Proof of Concept
┌─────────────────────────────────┐
│ 各ラベル:  50 samples           │
│ 合計:     250 samples           │
│ 時間:     約5分                 │
└─────────────────────────────────┘

Phase 2: Research Quality
┌─────────────────────────────────┐
│ 各ラベル: 100 samples           │
│ 合計:     500 samples           │
│ 時間:     約10分                │
└─────────────────────────────────┘

Phase 3: Production Ready
┌─────────────────────────────────┐
│ 各ラベル: 500+ samples          │
│ 合計:    2500+ samples          │
│ 時間:     約50分                │
└─────────────────────────────────┘
```

---

## 🎬 ワークフロー例

### パターンA: 超高速（1分で100サンプル）

```
1. ⚙️ → Auto-advance: ON
2. [あ] 選択
3. [Quick] プリセット
4. [START BURST]
5. 🎉 自動で全ラベル完了
```

### パターンB: 高品質（15分で500サンプル）

```
1. [Quality] プリセット
2. 各ラベルを手動選択
3. 一呼吸置いて集中
4. 5セット繰り返し
5. 💯 高品質データ完成
```

---

## 📁 ファイル構造

```
uploads/
├── a/
│   ├── a_1707307200.wav  ← タイムスタンプ
│   ├── a_1707307202.wav
│   └── ...
├── i/
├── u/
├── e/
└── o/
```

---

## 🐛 トラブルシューティング

| 問題 | 解決法 |
|------|--------|
| 接続できない | `npm run dev` が起動中か確認 |
| マイク許可なし | 設定 → アプリ → 権限 → マイク |
| カウント増えない | F5 でリロード |
| 録音が止まる | 画面ON維持、タブを前面に |
| ファイルがない | `ls uploads/a/` で確認 |

---

## 🔍 データ品質チェック

### `/data` ページで確認

```
✅ Well Balanced
   └─ min/max 比率 > 70%

✅ Sufficient Samples
   └─ Total > 250 samples

⚠️ Imbalanced
   └─ 少ないラベルを追加録音

⚠️ Needs More Data
   └─ 目標サンプル数まで継続
```

---

## ⌨️ 便利コマンド

```bash
# サンプル数確認
ls uploads/a/ | wc -l    # 「あ」のサンプル数
ls uploads/*/  | wc -l   # 全サンプル数

# バックアップ
cp -r uploads/ ~/backup_$(date +%Y%m%d)/

# ZIP圧縮
zip -r data.zip uploads/

# ディスク使用量
du -sh uploads/

# 最新5ファイル表示
ls -lt uploads/a/ | head -6
```

---

## 📈 効率化Tips

### 時間短縮テクニック

```
従来: 3.5秒/サンプル × 100 = 350秒 (5分50秒)
     ↓
Quick: 0.6秒/サンプル × 100 = 60秒 (1分)
     ↓
効率: 約 6倍 速い！
```

### バッチ収集戦略

```
朝 (10分):   Quick × 5セット  = 500 samples
昼 (5分):    Normal × 5セット = 250 samples  
夜 (10分):   Quality × 10セット = 250 samples
─────────────────────────────────────────────
合計: 1000 samples / 日
```

---

## 🎓 推奨学習パス

```
1. QUICKSTART.md     (5分)   ← ここから！
   └─ 基本操作を習得

2. 実践データ収集      (10分)
   └─ 100サンプル取得

3. USAGE_GUIDE.md    (30分)
   └─ 詳細機能を理解

4. データ分析          (10分)
   └─ /data で品質確認

5. 信号処理・AI        (継続)
   └─ スペクトログラム → CNN
```

---

## 🔗 リンク集

| ドキュメント | 内容 |
|-------------|------|
| [README.md](./README.md) | プロジェクト概要 |
| [QUICKSTART.md](./QUICKSTART.md) | 5分で始める |
| [USAGE_GUIDE.md](./USAGE_GUIDE.md) | 完全ガイド |
| [CHEATSHEET.md](./CHEATSHEET.md) | このページ |

---

## 💾 バックアップコマンド

```bash
# フルバックアップ
tar -czf chokerecho_backup_$(date +%Y%m%d_%H%M%S).tar.gz uploads/

# クラウド同期（Googleドライブ）
rclone sync uploads/ gdrive:ChokerEcho/data/

# 外部HDD
rsync -av --progress uploads/ /Volumes/Backup/ChokerEcho/
```

---

## 🚨 緊急対応

### サーバーが動かない

```bash
# プロセス確認
ps aux | grep node

# 強制終了
killall node

# ポート確認
lsof -i :3000

# 再起動
npm run dev
```

### データが消えた

```bash
# 最近削除されたファイル確認（Mac）
cd ~/.Trash
ls -lt | head

# Time Machine から復元
# または Git履歴から復元
```

---

## 📞 ヘルプ

```
問題が解決しない場合:

1. GitHub Issues
   └─ バグ報告・質問

2. USAGE_GUIDE.md
   └─ トラブルシューティング章

3. ブラウザコンソール
   └─ F12 → Console タブ

4. サーバーログ
   └─ tail -f ~/.npm/_logs/*.log
```

---

**このチートシートを印刷して手元に置こう！**

ChokerEcho - 声なき声を、世界へ