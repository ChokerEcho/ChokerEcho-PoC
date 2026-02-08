import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.io import wavfile
from scipy import signal
from skimage.transform import resize
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

# --- 1. 設定 (Hyperparameters) ---
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ = 20000       # 超音波の周波数
BANDWIDTH = 2500          # 上下2.5kHzを見る
IMG_SIZE = (32, 32)       # 画像として扱うサイズ
AUGMENT_FACTOR = 5        # データを何倍に増やすか

# --- 2. 特徴量抽出ロジック (スペクトログラム画像化) ---
def extract_features_as_image(file_path):
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0: return None
        if len(data.shape) > 1: data = data.mean(axis=1)

        # スペクトログラム作成
        f, t, Sxx = signal.spectrogram(data, fs=sr, nperseg=512, noverlap=256)

        # 帯域切り出し
        freq_mask = (f >= TARGET_FREQ - BANDWIDTH) & (f <= TARGET_FREQ + BANDWIDTH)
        Sxx_target = Sxx[freq_mask, :]
        if Sxx_target.size == 0: return None

        # デシベル変換
        Sxx_db = 10 * np.log10(Sxx_target + 1e-10)

        # ピーク合わせ (Centering)
        energy_profile = np.sum(Sxx_target, axis=0)
        peak_idx = np.argmax(energy_profile)
        time_window = 40
        start = max(0, peak_idx - time_window)
        end = min(Sxx_db.shape[1], peak_idx + time_window)
        Sxx_crop = Sxx_db[:, start:end]

        # 画像リサイズ & ベクトル化
        img_resized = resize(Sxx_crop, IMG_SIZE, mode='constant', anti_aliasing=True)
        return img_resized.flatten()

    except Exception as e:
        # print(f"Error (Image): {e}")
        return None

# --- 3. データ増強 (Data Augmentation) ---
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

            # 簡易的に配列ローテーションでシフトを表現
            shift = np.random.randint(-2, 3)
            feat_aug = np.roll(feat_aug, shift)

            X_aug.append(feat_aug)
            y_aug.append(y[i])

    return np.array(X_aug), np.array(y_aug)

# --- 4. 実験実行関数 ---
def run_experiment(experiment_name, extract_func):
    print(f"\n{'='*60}")
    print(f" 🧪 実験開始: {experiment_name}")
    print(f"{'='*60}")

    # データ読み込み
    X_raw = []
    y_raw = []
    labels = ["a", "i", "u"]

    print("データを読み込んでいます...")
    for label in labels:
        path = os.path.join(DATASET_PATH, label, "*.wav")
        files = glob.glob(path)
        print(f"Label '{label}': {len(files)} files")
        for fname in files:
            feat = extract_func(fname)
            if feat is not None:
                X_raw.append(feat)
                y_raw.append(label)

    X_raw = np.array(X_raw)
    y_raw = np.array(y_raw)

    if len(X_raw) == 0:
        print("データなし。スキップします。")
        return

    # 分割
    X_train_raw, X_test, y_train_raw, y_test = train_test_split(
        X_raw, y_raw, test_size=0.2, random_state=42, stratify=y_raw
    )

    # 増強
    print(f"増強前: {len(X_train_raw)}件")
    X_train_aug, y_train_aug = augment_data(X_train_raw, y_train_raw)
    print(f"増強後: {len(X_train_aug)}件 (x{AUGMENT_FACTOR}倍)")

    # 正規化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_aug)
    X_test_scaled = scaler.transform(X_test)

    # モデル選手権
    models = {
        "SVM (RBF)": SVC(kernel='rbf', C=10, gamma='scale'),
        "k-NN (k=3)": KNeighborsClassifier(n_neighbors=3),
        "Random Forest": RandomForestClassifier(n_estimators=200, random_state=42),
        "MLP (Neural Net)": MLPClassifier(hidden_layer_sizes=(100, 50), max_iter=1000, random_state=42)
    }

    best_acc = 0
    best_name = ""
    best_pred = []

    print("\n--- モデル評価 ---")
    for name, clf in models.items():
        clf.fit(X_train_scaled, y_train_aug)
        pred = clf.predict(X_test_scaled)
        acc = accuracy_score(y_test, pred)
        print(f"{name}: {acc*100:.1f}%")

        if acc > best_acc:
            best_acc = acc
            best_name = name
            best_pred = pred

    print(f"\n🏆 優勝: {best_name} ({best_acc*100:.1f}%)")
    print(classification_report(y_test, best_pred))

    # 結果保存
    plt.figure(figsize=(6, 5))
    cm = confusion_matrix(y_test, best_pred, labels=labels)
    sns.heatmap(cm, annot=True, fmt='d', cmap='Greens', xticklabels=labels, yticklabels=labels)
    plt.title(f"Confusion Matrix ({best_name})\nAcc: {best_acc*100:.1f}%")
    plt.xlabel('AI Predicted')
    plt.ylabel('Actual')
    plt.tight_layout()
    filename_cm = f'best_confusion_matrix.png'
    plt.savefig(filename_cm)
    print(f"✅ 混同行列を保存: {filename_cm}")

    # PCA分布図
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_train_scaled)
    plt.figure(figsize=(8, 6))
    sns.scatterplot(x=X_pca[:, 0], y=X_pca[:, 1], hue=y_train_aug, style=y_train_aug, palette="deep", s=60, alpha=0.7)
    plt.title(f"Data Distribution (Augmented x{AUGMENT_FACTOR})")
    plt.xlabel("PCA 1")
    plt.ylabel("PCA 2")
    plt.legend()
    plt.tight_layout()
    filename_pca = f'best_feature_space.png'
    plt.savefig(filename_pca)
    print(f"✅ 分布図を保存: {filename_pca}")

# --- メイン実行ブロック ---
if __name__ == "__main__":
    run_experiment("Spectrogram_Image", extract_features_as_image)
    print("\n完了。")
