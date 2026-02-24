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
from sklearn.covariance import EllipticEnvelope
import warnings
warnings.filterwarnings('ignore')

# --- 設定 ---
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ = 20000
BANDWIDTH = 2500
AUGMENT_FACTOR = 8
RANDOM_STATE = 42

# --- 特徴量抽出: メルスペクトログラム統計量（最良手法） ---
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

        return np.array(features)
    except:
        return None

# --- データ拡張（バランス型） ---
def augment_data_balanced(X, y, factor=AUGMENT_FACTOR):
    """各クラスのバランスを保ちながら拡張"""
    X_aug = []
    y_aug = []

    for i in range(len(X)):
        # 元データを追加
        X_aug.append(X[i])
        y_aug.append(y[i])

        # 拡張データ生成
        for j in range(factor - 1):
            feat = X[i].copy()

            # 多様なノイズパターン
            noise_intensity = np.random.uniform(0.1, 0.4)
            noise = np.random.normal(0, noise_intensity, feat.shape)
            feat_aug = feat + noise

            # スケーリング（より控えめに）
            scale = np.random.uniform(0.85, 1.15)
            feat_aug = feat_aug * scale

            # シフト
            shift = np.random.randint(-3, 4)
            feat_aug = np.roll(feat_aug, shift)

            # ランダムドロップアウト（10%の確率）
            if np.random.random() > 0.9:
                dropout_mask = np.random.random(feat_aug.shape) > 0.1
                feat_aug = feat_aug * dropout_mask

            X_aug.append(feat_aug)
            y_aug.append(y[i])

    return np.array(X_aug), np.array(y_aug)

# --- 外れ値検出（緩和版） ---
def remove_outliers_soft(X, y, contamination=0.05):
    """控えめな外れ値除去"""
    print(f"🔍 外れ値検出（除去前: {len(X)}件）")

    try:
        outlier_detector = EllipticEnvelope(
            contamination=contamination,
            random_state=RANDOM_STATE,
            support_fraction=0.8
        )
        outlier_pred = outlier_detector.fit_predict(X)

        inlier_mask = outlier_pred == 1
        X_clean = X[inlier_mask]
        y_clean = y[inlier_mask]

        removed = len(X) - len(X_clean)
        print(f"✅ 外れ値除去: {removed}件除去（除去後: {len(X_clean)}件）")

        return X_clean, y_clean
    except:
        print("⚠️  外れ値除去スキップ")
        return X, y

# --- メイン処理 ---
def build_and_save_model():
    print("\n" + "="*80)
    print(" 🏗️  ChokerEcho モデル構築")
    print("="*80)

    # データ読み込み
    print("\n📂 データ読み込み中...")
    X_raw = []
    y_raw = []
    labels = ["a", "i", "u", "e", "o"]

    for label in labels:
        path = os.path.join(DATASET_PATH, label, "*.wav")
        files = glob.glob(path)
        print(f"   - '{label}': {len(files)} files")
        for fname in files:
            feat = extract_features_mel_stats(fname)
            if feat is not None:
                X_raw.append(feat)
                y_raw.append(label)

    X_raw = np.array(X_raw)
    y_raw = np.array(y_raw)
    print(f"✅ 総データ数: {len(X_raw)}件")

    # 外れ値除去
    X_clean, y_clean = remove_outliers_soft(X_raw, y_raw, contamination=0.05)

    # データ分割
    print(f"\n📊 データ分割...")
    X_train_raw, X_test, y_train_raw, y_test = train_test_split(
        X_clean, y_clean, test_size=0.2, random_state=RANDOM_STATE, stratify=y_clean
    )
    print(f"   - 訓練データ: {len(X_train_raw)}件")
    print(f"   - テストデータ: {len(X_test)}件")

    # データ拡張
    print(f"\n🔄 データ拡張中（{AUGMENT_FACTOR}倍）...")
    X_train_aug, y_train_aug = augment_data_balanced(X_train_raw, y_train_raw)
    print(f"✅ 拡張後の訓練データ: {len(X_train_aug)}件")

    # 正規化
    print("\n⚖️  データ正規化...")
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_aug)
    X_test_scaled = scaler.transform(X_test)
    print("✅ 正規化完了")

    # モデル訓練
    print("\n🌲 Random Forest モデル訓練中...")
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=20,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features='sqrt',
        random_state=RANDOM_STATE,
        n_jobs=-1
    )
    model.fit(X_train_scaled, y_train_aug)
    print("✅ モデル訓練完了")

    # 精度評価
    print("\n📈 モデル評価...")
    y_pred = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n🎯 テスト精度: {acc*100:.2f}%")

    print("\n詳細レポート:")
    print(classification_report(y_test, y_pred))

    print("\n混同行列:")
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    print("     ", "  ".join(labels))
    for i, row in enumerate(cm):
        print(f"{labels[i]:>5}", "  ".join(f"{val:>2}" for val in row))

    # モデル保存
    print("\n💾 モデル保存中...")
    joblib.dump(model, 'sonar_model.pkl')
    joblib.dump(scaler, 'sonar_scaler.pkl')

    # メタデータ保存
    metadata = {
        'model_type': 'RandomForestClassifier',
        'feature_extraction': 'mel_spectrogram_statistics',
        'accuracy': float(acc),
        'labels': labels,
        'n_estimators': 300,
        'max_depth': 20,
        'target_freq': TARGET_FREQ,
        'bandwidth': BANDWIDTH,
        'augment_factor': AUGMENT_FACTOR,
        'train_samples': len(X_train_aug),
        'test_samples': len(X_test)
    }

    import json
    with open('model_info.json', 'w') as f:
        json.dump(metadata, f, indent=2)

    print("✅ モデル保存完了:")
    print("   - sonar_model.pkl (Random Forest)")
    print("   - sonar_scaler.pkl (StandardScaler)")
    print("   - model_info.json (メタデータ)")

    print("\n" + "="*80)
    print(" ✨ モデル構築完了！")
    print("="*80)

    return model, scaler, metadata

if __name__ == "__main__":
    build_and_save_model()
