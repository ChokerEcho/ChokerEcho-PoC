import os
import numpy as np
import joblib
import pyaudio
import wave
from scipy.io import wavfile
from scipy import signal
from collections import deque
import time
import sys

# --- 設定 ---
MODEL_PATH = "sonar_model.pkl"
SCALER_PATH = "sonar_scaler.pkl"
TARGET_FREQ = 20000
BANDWIDTH = 2500
SAMPLE_RATE = 48000  # 高サンプリングレート（超音波用）
CHUNK_SIZE = 2048
RECORD_SECONDS = 1.0  # 1秒ごとに判定
FORMAT = pyaudio.paInt16

# --- モデルとスケーラーの読み込み ---
print("🤖 モデル読み込み中...")
try:
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    print("✅ モデル読み込み完了")
except FileNotFoundError:
    print("❌ エラー: モデルファイルが見つかりません")
    print("   まず `uv run save_model.py` を実行してモデルを生成してください")
    sys.exit(1)

# --- 特徴量抽出（学習時と同じロジック） ---
def extract_features_mel_stats(audio_data, sr):
    """メルスペクトログラム + 統計量"""
    try:
        if len(audio_data) == 0:
            return None

        # 超音波帯域フィルタリング
        nyquist = sr / 2
        low_freq = max(0, TARGET_FREQ - BANDWIDTH)
        high_freq = min(nyquist, TARGET_FREQ + BANDWIDTH)
        sos = signal.butter(4, [low_freq, high_freq], btype='band', fs=sr, output='sos')
        data_filtered = signal.sosfilt(sos, audio_data)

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
        print(f"⚠️  特徴量抽出エラー: {e}")
        return None

# --- 音声パワー計算 ---
def calculate_power(audio_data):
    """音声のパワーを計算（音声検出用）"""
    return np.sqrt(np.mean(audio_data**2))

# --- リアルタイム判定 ---
def realtime_vowel_recognition():
    """リアルタイム母音認識"""
    print("\n" + "="*70)
    print(" 🎤 ChokerEcho リアルタイム母音認識")
    print("="*70)
    print(f"\n設定:")
    print(f"  サンプリングレート: {SAMPLE_RATE} Hz")
    print(f"  ターゲット周波数: {TARGET_FREQ} Hz (±{BANDWIDTH} Hz)")
    print(f"  判定間隔: {RECORD_SECONDS}秒")
    print(f"\n操作:")
    print(f"  Ctrl+C で終了")
    print("\n" + "="*70)

    # PyAudio初期化
    audio = pyaudio.PyAudio()

    # デバイス情報表示
    print("\n🔊 利用可能な入力デバイス:")
    for i in range(audio.get_device_count()):
        info = audio.get_device_info_by_index(i)
        if info['maxInputChannels'] > 0:
            print(f"  [{i}] {info['name']} (Ch: {info['maxInputChannels']})")

    # デフォルトデバイスを使用
    device_index = None
    default_device = audio.get_default_input_device_info()
    print(f"\n✅ 使用デバイス: {default_device['name']}")

    # ストリーム開始
    try:
        stream = audio.open(
            format=FORMAT,
            channels=1,
            rate=SAMPLE_RATE,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=CHUNK_SIZE
        )
    except Exception as e:
        print(f"❌ オーディオストリーム開始エラー: {e}")
        print("   サンプリングレートを44100Hzに変更して再試行...")
        SAMPLE_RATE = 44100
        stream = audio.open(
            format=FORMAT,
            channels=1,
            rate=SAMPLE_RATE,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=CHUNK_SIZE
        )

    print("\n🎙️  音声入力を開始しました！")
    print("   超音波マイクで母音を発声してください...\n")

    # 統計情報
    recognition_count = 0
    vowel_history = deque(maxlen=10)
    confidence_threshold = 0.6  # 確信度の閾値

    try:
        while True:
            # 指定秒数分の音声を録音
            frames = []
            num_chunks = int(SAMPLE_RATE / CHUNK_SIZE * RECORD_SECONDS)

            for _ in range(num_chunks):
                data = stream.read(CHUNK_SIZE, exception_on_overflow=False)
                frames.append(data)

            # バイトデータをnumpy配列に変換
            audio_data = np.frombuffer(b''.join(frames), dtype=np.int16).astype(np.float32)

            # 音声パワーチェック
            power = calculate_power(audio_data)
            power_db = 20 * np.log10(power + 1e-10)

            # 閾値以上の音声がある場合のみ判定
            if power_db > -40:  # 閾値（調整可能）
                # 特徴量抽出
                features = extract_features_mel_stats(audio_data, SAMPLE_RATE)

                if features is not None:
                    # 正規化
                    features_scaled = scaler.transform(features)

                    # 予測
                    prediction = model.predict(features_scaled)[0]
                    probabilities = model.predict_proba(features_scaled)[0]
                    confidence = np.max(probabilities)

                    # 結果表示
                    recognition_count += 1
                    vowel_history.append(prediction)

                    # 確信度が高い場合のみ表示
                    if confidence >= confidence_threshold:
                        # クラスごとの確率を取得
                        class_probs = dict(zip(model.classes_, probabilities))
                        sorted_probs = sorted(class_probs.items(), key=lambda x: x[1], reverse=True)

                        # カラフルな表示
                        result_line = f"[{recognition_count:03d}] "
                        result_line += f"🎯 予測: '{prediction}' "
                        result_line += f"| 確信度: {confidence*100:.1f}% "
                        result_line += f"| パワー: {power_db:.1f}dB"

                        print(result_line)

                        # 上位3つの確率を表示
                        prob_line = "      確率: "
                        for i, (vowel, prob) in enumerate(sorted_probs[:3]):
                            prob_line += f"{vowel}={prob*100:.1f}% "
                        print(prob_line)

                        # 履歴表示（最近10件）
                        if len(vowel_history) >= 5:
                            from collections import Counter
                            most_common = Counter(vowel_history).most_common(1)[0]
                            history_line = f"      履歴: {list(vowel_history)} → 最頻: '{most_common[0]}' ({most_common[1]}/10)"
                            print(history_line)

                        print()  # 空行

                    else:
                        print(f"[{recognition_count:03d}] ⚠️  低確信度 ({confidence*100:.1f}%) - スキップ")

            else:
                # 静寂時
                print(f"🔇 音声なし (パワー: {power_db:.1f}dB)", end='\r')

            # 短い待機
            time.sleep(0.1)

    except KeyboardInterrupt:
        print("\n\n🛑 停止しました")

        # 統計サマリー
        if vowel_history:
            print("\n" + "="*70)
            print(" 📊 セッション統計")
            print("="*70)
            print(f"  総認識回数: {recognition_count}")
            print(f"  認識した母音:")
            from collections import Counter
            vowel_counts = Counter(vowel_history)
            for vowel, count in vowel_counts.most_common():
                percentage = (count / len(vowel_history)) * 100
                print(f"    - '{vowel}': {count}回 ({percentage:.1f}%)")

    finally:
        # クリーンアップ
        stream.stop_stream()
        stream.close()
        audio.terminate()
        print("\n✅ 終了しました\n")

if __name__ == "__main__":
    realtime_vowel_recognition()
