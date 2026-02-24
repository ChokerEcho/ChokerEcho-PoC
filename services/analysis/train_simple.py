#!/usr/bin/env python3
import os
import glob
import numpy as np
import joblib
from scipy.io import wavfile
from scipy import signal
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
import json

# --- 設定 ---
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ = 20000
BANDWIDTH = 2500
AUGMENT_FACTOR = 8
RANDOM_STATE = 42

print("="*80)
print(" 🚀 シンプル特徴量モデル訓練")
print(" (リアルタイムWeb推論用)")
print("="*80)

# --- シンプル特徴量抽出（FFT統計のみ） ---
def extract_simple_features(file_path):
    """
    シンプルな特徴量抽出
    リアルタイムFFTから直接計算可能な統計量のみ
    """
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

        # FFT
        fft_vals = np.fft.fft(data_filtered)
        fft_mag = np.abs(fft_vals)[:len(fft_vals)//2]
        freqs = np.fft.fftfreq(len(data_filtered), 1/sr)[:len(fft_vals)//2]

        # 超音波帯域のマスク
        freq_mask = (freqs >= low_freq) & (freqs <= high_freq)
        ultrasonic_spectrum = fft_mag[freq_mask]
        ultrasonic_freqs = freqs[freq_mask]

        if len(ultrasonic_spectrum) == 0:
            return None

        # dB変換
        ultrasonic_db = 20 * np.log10(ultrasonic_spectrum + 1e-10)

        features = []

        # === 基本統計量 (10次元) ===
        features.extend([
            np.mean(ultrasonic_db),
            np.std(ultrasonic_db),
            np.max(ultrasonic_db),
            np.min(ultrasonic_db),
            np.median(ultrasonic_db),
            np.percentile(ultrasonic_db, 25),
            np.percentile(ultrasonic_db, 50),
            np.percentile(ultrasonic_db, 75),
            np.ptp(ultrasonic_db),  # peak-to-peak
            np.var(ultrasonic_db)
        ])

        # === ピーク特徴 (5次元) ===
        peak_idx = np.argmax(ultrasonic_spectrum)
        peak_freq = ultrasonic_freqs[peak_idx]
        peak_magnitude = ultrasonic_spectrum[peak_idx]

        # ピーク周辺の特徴
        window = 10
        start = max(0, peak_idx - window)
        end = min(len(ultrasonic_spectrum), peak_idx + window)
        peak_region = ultrasonic_spectrum[start:end]

        features.extend([
            peak_freq,
            peak_magnitude,
            np.mean(peak_region),
            np.std(peak_region),
            len(peak_region)
        ])

        # === スペクトル形状 (8次元) ===
        # スペクトル重心
        spectral_centroid = np.sum(ultrasonic_freqs * ultrasonic_spectrum) / (np.sum(ultrasonic_spectrum) + 1e-10)

        # スペクトル広がり
        spectral_spread = np.sqrt(np.sum(((ultrasonic_freqs - spectral_centroid) ** 2) * ultrasonic_spectrum) / (np.sum(ultrasonic_spectrum) + 1e-10))

        # スペクトル歪度
        spectral_skewness = np.sum(((ultrasonic_freqs - spectral_centroid) ** 3) * ultrasonic_spectrum) / ((spectral_spread ** 3) * np.sum(ultrasonic_spectrum) + 1e-10)

        # スペクトル尖度
        spectral_kurtosis = np.sum(((ultrasonic_freqs - spectral_centroid) ** 4) * ultrasonic_spectrum) / ((spectral_spread ** 4) * np.sum(ultrasonic_spectrum) + 1e-10)

        # スペクトルロールオフ
        cumsum = np.cumsum(ultrasonic_spectrum)
        rolloff_85 = ultrasonic_freqs[np.where(cumsum >= 0.85 * cumsum[-1])[0][0]] if len(np.where(cumsum >= 0.85 * cumsum[-1])[0]) > 0 else ultrasonic_freqs[-1]
        rolloff_95 = ultrasonic_freqs[np.where(cumsum >= 0.95 * cumsum[-1])[0][0]] if len(np.where(cumsum >= 0.95 * cumsum[-1])[0]) > 0 else ultrasonic_freqs[-1]

        # スペクトルフラットネス
        geometric_mean = np.exp(np.mean(np.log(ultrasonic_spectrum + 1e-10)))
        arithmetic_mean = np.mean(ultrasonic_spectrum)
        spectral_flatness = geometric_mean / (arithmetic_mean + 1e-10)

        # スペクトルエントロピー
        normalized_spectrum = ultrasonic_spectrum / (np.sum(ultrasonic_spectrum) + 1e-10)
        spectral_entropy = -np.sum(normalized_spectrum * np.log2(normalized_spectrum + 1e-10))

        features.extend([
            spectral_centroid,
            spectral_spread,
            spectral_skewness,
            spectral_kurtosis,
            rolloff_85,
            rolloff_95,
            spectral_flatness,
            spectral_entropy
        ])

        # === エネルギー特徴 (5次元) ===
        total_energy = np.sum(ultrasonic_spectrum ** 2)

        # 帯域分割エネルギー（5バンド）
        n_bands = 5
        band_size = len(ultrasonic_spectrum) // n_bands
        band_energies = []
        for i in range(n_bands):
            band = ultrasonic_spectrum[i*band_size:(i+1)*band_size]
            band_energies.append(np.sum(band ** 2) / (total_energy + 1e-10))

        features.extend(band_energies)

        # === 時間領域特徴 (7次元) ===
        # RMS
        rms = np.sqrt(np.mean(data_filtered ** 2))

        # ゼロ交差率
        zcr = np.sum(np.abs(np.diff(np.sign(data_filtered)))) / (2 * len(data_filtered))

        # エンベロープ特徴
        analytic_signal = signal.hilbert(data_filtered)
        envelope = np.abs(analytic_signal)

        features.extend([
            rms,
            zcr,
            np.mean(envelope),
            np.std(envelope),
            np.max(envelope),
            np.mean(np.abs(data_filtered)),
            np.std(data_filtered)
        ])

        return np.array(features, dtype=np.float32)

    except Exception as e:
        print(f"⚠️  エラー ({file_path}): {e}")
        return None

# --- データ拡張 ---
def augment_features(features, label):
    """特徴量レベルでの拡張"""
    augmented = [(features, label)]

    for _ in range(AUGMENT_FACTOR - 1):
        feat = features.copy()

        # ノイズ追加
        noise = np.random.normal(0, 0.2, feat.shape)
        feat = feat + noise

        # スケーリング
        scale = np.random.uniform(0.9, 1.1)
        feat = feat * scale

        augmented.append((feat, label))

    return augmented

# --- データ読み込み ---
print("\n📂 データ読み込み中...")
X_raw = []
y_raw = []
labels = ["a", "i", "u", "e", "o"]

for label in labels:
    path = os.path.join(DATASET_PATH, label, "*.wav")
    files = glob.glob(path)
    print(f"   - '{label}': {len(files)} files")

    for fname in files:
        feat = extract_simple_features(fname)
        if feat is not None:
            X_raw.append(feat)
            y_raw.append(label)

X_raw = np.array(X_raw)
y_raw = np.array(y_raw)

print(f"\n✅ 総データ数: {len(X_raw)}件")
print(f"   特徴量次元: {X_raw.shape[1]}")

# データ分割
X_train_raw, X_test, y_train_raw, y_test = train_test_split(
    X_raw, y_raw, test_size=0.2, random_state=RANDOM_STATE, stratify=y_raw
)

# データ拡張
print(f"\n🔄 データ拡張中（{AUGMENT_FACTOR}倍）...")
X_train_aug = []
y_train_aug = []

for i in range(len(X_train_raw)):
    augmented = augment_features(X_train_raw[i], y_train_raw[i])
    for feat, label in augmented:
        X_train_aug.append(feat)
        y_train_aug.append(label)

X_train_aug = np.array(X_train_aug)
y_train_aug = np.array(y_train_aug)

print(f"✅ 拡張後の訓練データ: {len(X_train_aug)}件")

# 正規化
print("\n⚖️  データ正規化...")
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_aug)
X_test_scaled = scaler.transform(X_test)
print("✅ 正規化完了")

# --- モデル訓練 ---
print("\n🌲 Random Forest モデル訓練中...")
model = RandomForestClassifier(
    n_estimators=500,
    max_depth=30,
    min_samples_split=2,
    min_samples_leaf=1,
    max_features='sqrt',
    random_state=RANDOM_STATE,
    n_jobs=-1
)
model.fit(X_train_scaled, y_train_aug)
print("✅ モデル訓練完了")

# --- 評価 ---
print("\n📈 モデル評価...")
y_pred = model.predict(X_test_scaled)
acc = accuracy_score(y_test, y_pred)

print(f"\n🎯 テスト精度: {acc*100:.2f}%")
print("\n詳細レポート:")
print(classification_report(y_test, y_pred))

print("\n混同行列:")
cm = confusion_matrix(y_test, y_pred, labels=labels)
print("     ", "  ".join([f"{l:>3}" for l in labels]))
for i, row in enumerate(cm):
    print(f"{labels[i]:>5}", "  ".join([f"{val:>3}" for val in row]))

# --- モデル保存 ---
print("\n💾 モデル保存中...")
joblib.dump(model, 'simple_model.pkl')
joblib.dump(scaler, 'simple_scaler.pkl')

# メタデータ
metadata = {
    'model_type': 'RandomForestClassifier',
    'feature_type': 'simple_fft_statistics',
    'feature_dim': int(X_raw.shape[1]),
    'accuracy': float(acc),
    'labels': labels,
    'n_estimators': 500,
    'target_freq': TARGET_FREQ,
    'bandwidth': BANDWIDTH,
    'train_samples': len(X_train_aug),
    'test_samples': len(X_test)
}

with open('simple_model_info.json', 'w') as f:
    json.dump(metadata, f, indent=2)

print("✅ simple_model.pkl を保存")
print("✅ simple_scaler.pkl を保存")
print("✅ simple_model_info.json を保存")

# --- 可視化 ---
print("\n📊 可視化生成中...")

# 混同行列
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=labels, yticklabels=labels,
            cbar_kws={'label': 'Count'})
plt.title(f'Simple Model Confusion Matrix\nAccuracy: {acc*100:.2f}%',
          fontsize=14, fontweight='bold')
plt.xlabel('Predicted', fontsize=12)
plt.ylabel('Actual', fontsize=12)
plt.tight_layout()
plt.savefig('simple_confusion_matrix.png', dpi=200)
print("✅ simple_confusion_matrix.png を保存")

# 特徴量重要度
importances = model.feature_importances_
indices = np.argsort(importances)[::-1][:20]  # 上位20個

plt.figure(figsize=(12, 8))
plt.bar(range(len(indices)), importances[indices])
plt.title('Feature Importances (Top 20)', fontsize=14, fontweight='bold')
plt.xlabel('Feature Index', fontsize=12)
plt.ylabel('Importance', fontsize=12)
plt.xticks(range(len(indices)), indices)
plt.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig('simple_feature_importances.png', dpi=200)
print("✅ simple_feature_importances.png を保存")

# --- サマリー ---
print("\n" + "="*80)
print(" ✨ 訓練完了！")
print("="*80)
print(f"\n🎉 最終精度: {acc*100:.2f}%")
print(f"📊 特徴量次元: {X_raw.shape[1]}")
print(f"📦 生成されたファイル:")
print(f"   - simple_model.pkl")
print(f"   - simple_scaler.pkl")
print(f"   - simple_model_info.json")
print(f"   - simple_confusion_matrix.png")
print(f"   - simple_feature_importances.png")
print(f"\n💡 次のステップ:")
print(f"   1. ONNX変換: uv run convert_simple_to_onnx.py")
print(f"   2. Web配置: cp simple_*.onnx ../../apps/web/public/models/")
print("\n" + "="*80)
