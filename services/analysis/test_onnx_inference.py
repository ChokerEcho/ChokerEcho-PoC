import os
import glob
import numpy as np
import onnxruntime as rt
from scipy.io import wavfile
from scipy import signal
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# --- 設定 ---
DATASET_PATH = "../../apps/web/uploads"
MODEL_PATH = "sonar_model.onnx"
SCALER_PATH = "sonar_scaler.onnx"
TARGET_FREQ = 20000
BANDWIDTH = 2500

print("="*80)
print(" 🧪 ONNX モデル推論テスト")
print("="*80)

# --- ONNXモデル読み込み ---
print("\n📂 ONNXモデル読み込み中...")
try:
    sess_scaler = rt.InferenceSession(SCALER_PATH)
    sess_model = rt.InferenceSession(MODEL_PATH)
    print("✅ モデル読み込み完了")
    print(f"   Scaler inputs: {sess_scaler.get_inputs()[0].name}")
    print(f"   Scaler outputs: {sess_scaler.get_outputs()[0].name}")
    print(f"   Model inputs: {sess_model.get_inputs()[0].name}")
    print(f"   Model outputs: {[out.name for out in sess_model.get_outputs()]}")
except Exception as e:
    print(f"❌ モデル読み込みエラー: {e}")
    exit(1)

# --- 特徴量抽出関数 ---
def extract_features_mel_stats(file_path):
    """メルスペクトログラム統計量を抽出（学習時と同じロジック）"""
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0: return None
        if len(data.shape) > 1: data = data.mean(axis=1)

        # 超音波帯域フィルタリング
        nyquist = sr / 2
        low_freq = max(0, TARGET_FREQ - BANDWIDTH)
        high_freq = min(nyquist, TARGET_FREQ + BANDWIDTH)
        sos = signal.butter(4, [low_freq, high_freq], btype='band', fs=sr, output='sos')
        data_filtered = signal.sosfilt(sos, data)

        # スペクトログラム
        f, t, Sxx = signal.spectrogram(data_filtered, fs=sr, nperseg=512, noverlap=256)
        Sxx_db = 10 * np.log10(Sxx + 1e-10)

        features = []

        # 基本統計量 (7次元)
        features.extend([
            np.mean(Sxx_db),
            np.std(Sxx_db),
            np.max(Sxx_db),
            np.min(Sxx_db),
            np.median(Sxx_db),
            np.percentile(Sxx_db, 25),
            np.percentile(Sxx_db, 75)
        ])

        # 周波数方向の統計 (4次元)
        freq_profile = np.mean(Sxx_db, axis=1)
        features.extend([
            np.mean(freq_profile),
            np.std(freq_profile),
            np.max(freq_profile),
            np.min(freq_profile)
        ])

        # 時間方向の統計 (4次元)
        time_profile = np.mean(Sxx_db, axis=0)
        features.extend([
            np.mean(time_profile),
            np.std(time_profile),
            np.max(time_profile),
            np.min(time_profile)
        ])

        # スペクトル重心 (3次元)
        spectral_centroid = np.sum(f[:, None] * Sxx, axis=0) / (np.sum(Sxx, axis=0) + 1e-10)
        features.extend([
            np.mean(spectral_centroid),
            np.std(spectral_centroid),
            np.max(spectral_centroid)
        ])

        # スペクトルロールオフ (2次元)
        cumsum = np.cumsum(Sxx, axis=0)
        rolloff_threshold = 0.85 * cumsum[-1, :]
        rolloff_idx = np.argmax(cumsum >= rolloff_threshold, axis=0)
        rolloff_freq = f[rolloff_idx]
        features.extend([
            np.mean(rolloff_freq),
            np.std(rolloff_freq)
        ])

        # ゼロ交差率 (1次元)
        zero_crossings = np.sum(np.abs(np.diff(np.sign(data_filtered)))) / 2
        features.append(zero_crossings / len(data_filtered))

        # スペクトルフラックス (2次元)
        if Sxx_db.shape[1] > 1:
            flux = np.sum(np.diff(Sxx_db, axis=1)**2, axis=0)
            features.extend([np.mean(flux), np.std(flux)])
        else:
            features.extend([0, 0])

        return np.array(features, dtype=np.float32).reshape(1, -1)
    except Exception as e:
        print(f"⚠️  特徴量抽出エラー ({file_path}): {e}")
        return None

# --- ONNX推論関数 ---
def predict_onnx(features):
    """ONNXモデルで推論"""
    try:
        # スケーラーで正規化
        input_name_scaler = sess_scaler.get_inputs()[0].name
        output_name_scaler = sess_scaler.get_outputs()[0].name
        scaled = sess_scaler.run([output_name_scaler], {input_name_scaler: features})[0]

        # モデルで予測
        input_name_model = sess_model.get_inputs()[0].name
        outputs = sess_model.get_outputs()

        label_output = outputs[0].name
        prob_output = outputs[1].name if len(outputs) > 1 else None

        prediction = sess_model.run([label_output], {input_name_model: scaled})[0]

        probabilities = None
        if prob_output:
            probabilities = sess_model.run([prob_output], {input_name_model: scaled})[0]

        return prediction[0], probabilities[0] if probabilities is not None else None
    except Exception as e:
        print(f"⚠️  推論エラー: {e}")
        return None, None

# --- データ読み込みとテスト ---
print("\n📂 テストデータ読み込み中...")
labels = ["a", "i", "u", "e", "o"]

X_test = []
y_test = []
y_pred = []

file_count = {}
correct_count = {}
for label in labels:
    file_count[label] = 0
    correct_count[label] = 0

for label in labels:
    path = os.path.join(DATASET_PATH, label, "*.wav")
    files = glob.glob(path)

    print(f"\n🔊 '{label}' を処理中... ({len(files)}件)")

    for i, fname in enumerate(files):
        # 特徴量抽出
        features = extract_features_mel_stats(fname)

        if features is None:
            print(f"  ❌ スキップ: {os.path.basename(fname)}")
            continue

        # ONNX推論
        pred, probs = predict_onnx(features)

        if pred is None:
            print(f"  ❌ 推論失敗: {os.path.basename(fname)}")
            continue

        X_test.append(features[0])
        y_test.append(label)
        y_pred.append(pred)

        file_count[label] += 1
        if pred == label:
            correct_count[label] += 1
            status = "✅"
        else:
            status = "❌"

        # 確率表示（上位3つ）
        if probs is not None:
            prob_dict = dict(zip(labels, probs))
            sorted_probs = sorted(prob_dict.items(), key=lambda x: x[1], reverse=True)[:3]
            prob_str = ", ".join([f"{k}:{v*100:.1f}%" for k, v in sorted_probs])
        else:
            prob_str = "N/A"

        # 最初の5件と間違えた件のみ表示
        if i < 5 or pred != label:
            print(f"  {status} {os.path.basename(fname)}: 予測={pred} (正解={label}) [{prob_str}]")

# --- 結果サマリー ---
print("\n" + "="*80)
print(" 📊 テスト結果")
print("="*80)

if len(y_test) == 0:
    print("❌ テストデータがありません")
    exit(1)

# 全体精度
overall_acc = accuracy_score(y_test, y_pred)
print(f"\n🎯 全体精度: {overall_acc*100:.2f}%")
print(f"   正解: {sum([1 for i in range(len(y_test)) if y_test[i] == y_pred[i]])}/{len(y_test)}")

# 母音別精度
print("\n📈 母音別精度:")
for label in labels:
    if file_count[label] > 0:
        acc = (correct_count[label] / file_count[label]) * 100
        bar_length = int(acc / 100 * 30)
        bar = "█" * bar_length + "░" * (30 - bar_length)
        print(f"  '{label}': {bar} {correct_count[label]}/{file_count[label]} ({acc:.1f}%)")
    else:
        print(f"  '{label}': データなし")

# 詳細レポート
print("\n📋 詳細レポート:")
print(classification_report(y_test, y_pred))

# 混同行列
print("\n🔢 混同行列:")
cm = confusion_matrix(y_test, y_pred, labels=labels)
print("     ", "  ".join([f"{l:>3}" for l in labels]))
for i, row in enumerate(cm):
    print(f"{labels[i]:>5}", "  ".join([f"{val:>3}" for val in row]))

# クラス別の詳細
print("\n🔍 クラス別詳細:")
for i, label in enumerate(labels):
    row = cm[i]
    total = sum(row)
    if total > 0:
        correct = row[i]
        recall = correct / total * 100

        # 誤分類の内訳
        errors = []
        for j, count in enumerate(row):
            if i != j and count > 0:
                errors.append(f"{labels[j]}:{count}")

        error_str = ", ".join(errors) if errors else "なし"
        print(f"  '{label}': Recall={recall:.1f}% | 誤分類→ {error_str}")

print("\n" + "="*80)
print(" ✨ テスト完了")
print("="*80)

# 比較
print("\n💡 参考:")
print(f"  PKLモデルの精度: 89.47%")
print(f"  ONNXモデルの精度: {overall_acc*100:.2f}%")
if abs(overall_acc - 0.8947) < 0.01:
    print("  ✅ PKLモデルと同等の精度が出ています！")
elif overall_acc < 0.80:
    print("  ⚠️  精度が低下しています。特徴量抽出を確認してください。")
else:
    print("  ✅ 良好な精度が出ています！")
