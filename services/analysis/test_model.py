import os
import glob
import numpy as np
import joblib
from scipy.io import wavfile
from scipy import signal
import sys

# --- 設定 ---
MODEL_PATH = "sonar_model.pkl"
SCALER_PATH = "sonar_scaler.pkl"
TARGET_FREQ = 20000
BANDWIDTH = 2500

# --- モデルとスケーラーの読み込み ---
print("🤖 モデル読み込み中...")
try:
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    print("✅ モデル読み込み完了")
    print(f"   認識可能な母音: {model.classes_}")
except FileNotFoundError:
    print("❌ エラー: モデルファイルが見つかりません")
    print("   まず `uv run save_model.py` を実行してモデルを生成してください")
    sys.exit(1)

# --- 特徴量抽出（学習時と同じロジック） ---
def extract_features_mel_stats(file_path):
    """メルスペクトログラム + 統計量"""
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

        # 基本統計量
        features.extend([
            np.mean(Sxx_db),
            np.std(Sxx_db),
            np.max(Sxx_db),
            np.min(Sxx_db),
            np.median(Sxx_db),
            np.percentile(Sxx_db, 25),
            np.percentile(Sxx_db, 75)
        ])

        # 周波数方向の統計
        freq_profile = np.mean(Sxx_db, axis=1)
        features.extend([
            np.mean(freq_profile),
            np.std(freq_profile),
            np.max(freq_profile),
            np.min(freq_profile)
        ])

        # 時間方向の統計
        time_profile = np.mean(Sxx_db, axis=0)
        features.extend([
            np.mean(time_profile),
            np.std(time_profile),
            np.max(time_profile),
            np.min(time_profile)
        ])

        # スペクトル重心
        spectral_centroid = np.sum(f[:, None] * Sxx, axis=0) / (np.sum(Sxx, axis=0) + 1e-10)
        features.extend([
            np.mean(spectral_centroid),
            np.std(spectral_centroid),
            np.max(spectral_centroid)
        ])

        # スペクトルロールオフ
        cumsum = np.cumsum(Sxx, axis=0)
        rolloff_threshold = 0.85 * cumsum[-1, :]
        rolloff_idx = np.argmax(cumsum >= rolloff_threshold, axis=0)
        rolloff_freq = f[rolloff_idx]
        features.extend([
            np.mean(rolloff_freq),
            np.std(rolloff_freq)
        ])

        # ゼロ交差率
        zero_crossings = np.sum(np.abs(np.diff(np.sign(data_filtered)))) / 2
        features.append(zero_crossings / len(data_filtered))

        # スペクトルフラックス
        if Sxx_db.shape[1] > 1:
            flux = np.sum(np.diff(Sxx_db, axis=1)**2, axis=0)
            features.extend([np.mean(flux), np.std(flux)])
        else:
            features.extend([0, 0])

        return np.array(features).reshape(1, -1)
    except Exception as e:
        print(f"⚠️  エラー: {e}")
        return None

# --- 単一ファイルのテスト ---
def test_single_file(file_path):
    """単一の音声ファイルをテスト"""
    print(f"\n📂 ファイル: {file_path}")

    # 特徴量抽出
    features = extract_features_mel_stats(file_path)

    if features is None:
        print("❌ 特徴量抽出に失敗しました")
        return None

    # 正規化
    features_scaled = scaler.transform(features)

    # 予測
    prediction = model.predict(features_scaled)[0]
    probabilities = model.predict_proba(features_scaled)[0]

    # 結果表示
    print(f"🎯 予測結果: '{prediction}'")
    print(f"   確信度: {np.max(probabilities)*100:.2f}%")
    print(f"   全確率:")

    class_probs = dict(zip(model.classes_, probabilities))
    sorted_probs = sorted(class_probs.items(), key=lambda x: x[1], reverse=True)

    for vowel, prob in sorted_probs:
        bar_length = int(prob * 30)
        bar = "█" * bar_length + "░" * (30 - bar_length)
        print(f"      {vowel}: {bar} {prob*100:>5.1f}%")

    return prediction

# --- ディレクトリテスト ---
def test_directory(dir_path):
    """ディレクトリ内のすべてのWAVファイルをテスト"""
    print(f"\n📁 ディレクトリ: {dir_path}")

    wav_files = glob.glob(os.path.join(dir_path, "*.wav"))

    if not wav_files:
        print("❌ WAVファイルが見つかりません")
        return

    print(f"   {len(wav_files)}件のファイルを検出")

    results = []
    for i, file_path in enumerate(wav_files, 1):
        print(f"\n[{i}/{len(wav_files)}] {os.path.basename(file_path)}")
        pred = test_single_file(file_path)
        if pred:
            results.append((os.path.basename(file_path), pred))

    # サマリー
    print("\n" + "="*70)
    print(" 📊 テスト結果サマリー")
    print("="*70)

    from collections import Counter
    pred_counts = Counter([pred for _, pred in results])

    for vowel, count in pred_counts.most_common():
        percentage = (count / len(results)) * 100
        print(f"  '{vowel}': {count}件 ({percentage:.1f}%)")

# --- ラベル付きディレクトリのテスト（精度評価） ---
def test_labeled_directory(base_path):
    """ラベル付きディレクトリでテスト（正解率を計算）"""
    print("\n📁 ラベル付きディレクトリテスト")
    print(f"   ベースパス: {base_path}")

    labels = ["a", "i", "u", "e", "o"]

    total_correct = 0
    total_count = 0

    results_by_label = {}

    for label in labels:
        dir_path = os.path.join(base_path, label)

        if not os.path.exists(dir_path):
            print(f"⚠️  '{label}' ディレクトリが見つかりません")
            continue

        wav_files = glob.glob(os.path.join(dir_path, "*.wav"))

        if not wav_files:
            continue

        print(f"\n📂 '{label}' ({len(wav_files)}件)")

        correct = 0
        predictions = []

        for file_path in wav_files:
            features = extract_features_mel_stats(file_path)

            if features is not None:
                features_scaled = scaler.transform(features)
                pred = model.predict(features_scaled)[0]
                predictions.append(pred)

                if pred == label:
                    correct += 1
                    print(f"   ✅ {os.path.basename(file_path)} → {pred}")
                else:
                    print(f"   ❌ {os.path.basename(file_path)} → {pred} (正解: {label})")

        accuracy = (correct / len(predictions)) * 100 if predictions else 0
        print(f"   精度: {correct}/{len(predictions)} ({accuracy:.1f}%)")

        results_by_label[label] = {
            'correct': correct,
            'total': len(predictions),
            'accuracy': accuracy,
            'predictions': predictions
        }

        total_correct += correct
        total_count += len(predictions)

    # 全体サマリー
    print("\n" + "="*70)
    print(" 🎯 総合結果")
    print("="*70)

    overall_accuracy = (total_correct / total_count * 100) if total_count > 0 else 0
    print(f"  全体精度: {total_correct}/{total_count} ({overall_accuracy:.2f}%)")

    print("\n  母音別精度:")
    for label in labels:
        if label in results_by_label:
            res = results_by_label[label]
            bar_length = int(res['accuracy'] / 100 * 30)
            bar = "█" * bar_length + "░" * (30 - bar_length)
            print(f"    {label}: {bar} {res['accuracy']:>5.1f}%")

# --- メイン ---
def main():
    print("\n" + "="*70)
    print(" 🧪 ChokerEcho モデルテスト")
    print("="*70)

    print("\nテストモードを選択してください:")
    print("  1. 単一ファイルをテスト")
    print("  2. ディレクトリ内の全ファイルをテスト")
    print("  3. ラベル付きディレクトリをテスト（精度評価）")
    print("  4. デフォルト（../../apps/web/uploads）をテスト")

    choice = input("\n選択 (1-4): ").strip()

    if choice == "1":
        file_path = input("WAVファイルのパス: ").strip()
        if os.path.exists(file_path):
            test_single_file(file_path)
        else:
            print("❌ ファイルが見つかりません")

    elif choice == "2":
        dir_path = input("ディレクトリのパス: ").strip()
        if os.path.exists(dir_path):
            test_directory(dir_path)
        else:
            print("❌ ディレクトリが見つかりません")

    elif choice == "3":
        base_path = input("ベースディレクトリのパス: ").strip()
        if os.path.exists(base_path):
            test_labeled_directory(base_path)
        else:
            print("❌ ディレクトリが見つかりません")

    elif choice == "4":
        base_path = "../../apps/web/uploads"
        if os.path.exists(base_path):
            test_labeled_directory(base_path)
        else:
            print("❌ デフォルトディレクトリが見つかりません")

    else:
        print("❌ 無効な選択です")

    print("\n✨ テスト完了\n")

if __name__ == "__main__":
    main()
