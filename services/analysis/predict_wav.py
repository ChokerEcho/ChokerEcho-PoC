#!/usr/bin/env python3
import sys
import json
import numpy as np
import onnxruntime as rt
from scipy.io import wavfile
from scipy import signal

# --- 設定 ---
MODEL_PATH = "sonar_model.onnx"
SCALER_PATH = "sonar_scaler.onnx"
TARGET_FREQ = 20000
BANDWIDTH = 2500

def extract_features_mel_stats(file_path):
    """メルスペクトログラム統計量を抽出"""
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0:
            return None
        if len(data.shape) > 1:
            data = data.mean(axis=1)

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
        print(f"Error extracting features: {e}", file=sys.stderr)
        return None

def predict_onnx(features, labels=['a', 'i', 'u', 'e', 'o']):
    """ONNX推論"""
    try:
        # セッション作成
        sess_scaler = rt.InferenceSession(SCALER_PATH)
        sess_model = rt.InferenceSession(MODEL_PATH)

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
        print(f"Error in ONNX prediction: {e}", file=sys.stderr)
        return None, None

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "No audio file provided"}))
        sys.exit(1)

    audio_path = sys.argv[1]

    # 特徴量抽出
    features = extract_features_mel_stats(audio_path)
    if features is None:
        print(json.dumps({"error": "Failed to extract features"}))
        sys.exit(1)

    # ONNX推論
    labels = ['a', 'i', 'u', 'e', 'o']
    prediction, probabilities = predict_onnx(features, labels)

    if prediction is None:
        print(json.dumps({"error": "Failed to predict"}))
        sys.exit(1)

    # 確率分布を辞書に変換
    prob_dict = {}
    if probabilities is not None:
        for i, label in enumerate(labels):
            prob_dict[label] = float(probabilities[i])

    confidence = max(prob_dict.values()) if prob_dict else 0.0

    # JSON出力
    result = {
        "vowel": prediction,
        "confidence": confidence,
        "probabilities": prob_dict,
        "features": features[0].tolist()
    }

    print(json.dumps(result))

if __name__ == "__main__":
    main()
