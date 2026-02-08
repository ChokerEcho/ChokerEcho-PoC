import os
import glob
import numpy as np
import joblib  # モデル保存用
from scipy.io import wavfile
from scipy import signal
from skimage.transform import resize
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score

# --- 設定 ---
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ = 20000
BANDWIDTH = 2500
IMG_SIZE = (32, 32)
AUGMENT_FACTOR = 5

# --- 特徴量抽出 (学習時と同じロジック) ---
def extract_features_as_image(file_path):
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0: return None
        if len(data.shape) > 1: data = data.mean(axis=1)

        f, t, Sxx = signal.spectrogram(data, fs=sr, nperseg=512, noverlap=256)
        freq_mask = (f >= TARGET_FREQ - BANDWIDTH) & (f <= TARGET_FREQ + BANDWIDTH)
        Sxx_target = Sxx[freq_mask, :]
        if Sxx_target.size == 0: return None

        Sxx_db = 10 * np.log10(Sxx_target + 1e-10)

        # Centering
        energy_profile = np.sum(Sxx_target, axis=0)
        peak_idx = np.argmax(energy_profile)
        time_window = 40
        start = max(0, peak_idx - time_window)
        end = min(Sxx_db.shape[1], peak_idx + time_window)
        Sxx_crop = Sxx_db[:, start:end]

        img_resized = resize(Sxx_crop, IMG_SIZE, mode='constant', anti_aliasing=True)
        return img_resized.flatten()
    except:
        return None

# --- データ増強 ---
def augment_data(X, y):
    X_aug = []
    y_aug = []
    for i in range(len(X)):
        X_aug.append(X[i])
        y_aug.append(y[i])
        for _ in range(AUGMENT_FACTOR - 1):
            feat = X[i].copy()
            noise = np.random.normal(0, 0.5, feat.shape)
            feat_aug = feat + noise
            shift = np.random.randint(-2, 3)
            feat_aug = np.roll(feat_aug, shift)
            X_aug.append(feat_aug)
            y_aug.append(y[i])
    return np.array(X_aug), np.array(y_aug)

# --- メイン ---
X_raw = []
y_raw = []
labels = ["a", "i", "u"]

print("データを読み込み中...")
for label in labels:
    files = glob.glob(os.path.join(DATASET_PATH, label, "*.wav"))
    print(f"Label '{label}': {len(files)} files")
    for fname in files:
        feat = extract_features_as_image(fname)
        if feat is not None:
            X_raw.append(feat)
            y_raw.append(label)

X_raw = np.array(X_raw)
y_raw = np.array(y_raw)

# 分割と増強
X_train_raw, X_test, y_train_raw, y_test = train_test_split(
    X_raw, y_raw, test_size=0.2, random_state=42, stratify=y_raw
)
X_train_aug, y_train_aug = augment_data(X_train_raw, y_train_raw)

# 正規化 (このスケーラーも保存する！)
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train_aug)
X_test_scaled = scaler.transform(X_test)

# 学習 (SVM)
print("モデル学習中...")
clf = SVC(kernel='rbf', C=10, gamma='scale', probability=True, random_state=42)
clf.fit(X_train_scaled, y_train_aug)

# 精度確認
acc = accuracy_score(y_test, clf.predict(X_test_scaled))
print(f"最終確認精度: {acc*100:.1f}%")

# 保存
joblib.dump(clf, 'sonar_model.pkl')
joblib.dump(scaler, 'sonar_scaler.pkl')
print("✅ モデル(sonar_model.pkl)とスケーラー(sonar_scaler.pkl)を保存しました！")
