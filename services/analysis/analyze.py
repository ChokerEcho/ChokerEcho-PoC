import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.io import wavfile
from scipy import signal
from scipy.fft import fft
from skimage.transform import resize
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, VotingClassifier, ExtraTreesClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report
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

# --- 時間領域特徴（補助） ---
def extract_features_time_domain(file_path):
    """時間領域特徴"""
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0: return None
        if len(data.shape) > 1: data = data.mean(axis=1)

        nyquist = sr / 2
        low_freq = max(0, TARGET_FREQ - BANDWIDTH)
        high_freq = min(nyquist, TARGET_FREQ + BANDWIDTH)
        sos = signal.butter(4, [low_freq, high_freq], btype='band', fs=sr, output='sos')
        data_filtered = signal.sosfilt(sos, data)

        features = []

        # 振幅統計
        features.extend([
            np.mean(np.abs(data_filtered)),
            np.std(data_filtered),
            np.max(np.abs(data_filtered)),
            np.median(data_filtered)
        ])

        # RMS Energy
        rms = np.sqrt(np.mean(data_filtered**2))
        features.append(rms)

        # Zero Crossing Rate
        zcr = np.sum(np.abs(np.diff(np.sign(data_filtered)))) / (2 * len(data_filtered))
        features.append(zcr)

        # エンベロープ
        analytic_signal = signal.hilbert(data_filtered)
        envelope = np.abs(analytic_signal)
        features.extend([
            np.mean(envelope),
            np.std(envelope),
            np.max(envelope)
        ])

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
    print(f"\n🔍 外れ値検出（除去前: {len(X)}件、contamination={contamination}）")

    try:
        # Elliptic Envelopeのみ使用（より保守的）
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
        print(f"✅ 外れ値除去完了: {removed}件除去（除去後: {len(X_clean)}件）")

        # クラスバランスをチェック
        labels = np.unique(y_clean)
        print("   クラスバランス:")
        for label in labels:
            count = np.sum(y_clean == label)
            print(f"   - '{label}': {count}件")

        return X_clean, y_clean
    except:
        print("⚠️  外れ値除去スキップ（データが少なすぎる）")
        return X, y

# --- 高度なアンサンブル構築 ---
def create_optimized_ensemble():
    """最適化されたアンサンブルモデル"""

    # 強力なベースモデル群
    rf1 = RandomForestClassifier(
        n_estimators=400,
        max_depth=25,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features='sqrt',
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    rf2 = RandomForestClassifier(
        n_estimators=300,
        max_depth=20,
        min_samples_split=3,
        min_samples_leaf=2,
        max_features='log2',
        random_state=RANDOM_STATE + 1,
        n_jobs=-1
    )

    et = ExtraTreesClassifier(
        n_estimators=300,
        max_depth=25,
        min_samples_split=2,
        random_state=RANDOM_STATE,
        n_jobs=-1
    )

    gb = GradientBoostingClassifier(
        n_estimators=200,
        max_depth=5,
        learning_rate=0.1,
        subsample=0.8,
        random_state=RANDOM_STATE
    )

    svm = SVC(
        kernel='rbf',
        C=10,
        gamma='scale',
        probability=True,
        random_state=RANDOM_STATE
    )

    # ソフト投票アンサンブル
    voting = VotingClassifier(
        estimators=[
            ('rf1', rf1),
            ('rf2', rf2),
            ('et', et),
            ('gb', gb),
            ('svm', svm)
        ],
        voting='soft',
        weights=[3, 2, 2, 2, 1]  # Random Forestに重みをつける
    )

    return voting

# --- メイン実験 ---
def run_ultimate_experiment():
    print("\n" + "="*85)
    print(" 🎯 ChokerEcho ULTIMATE - 最終決戦")
    print("="*85)

    # データ読み込み
    print("\n📂 データ読み込み中...")
    X_mel = []
    X_time = []
    y_raw = []
    labels = ["a", "i", "u", "e", "o"]

    for label in labels:
        path = os.path.join(DATASET_PATH, label, "*.wav")
        files = glob.glob(path)
        for fname in files:
            feat_mel = extract_features_mel_stats(fname)
            feat_time = extract_features_time_domain(fname)

            if feat_mel is not None and feat_time is not None:
                X_mel.append(feat_mel)
                X_time.append(feat_time)
                y_raw.append(label)

    X_mel = np.array(X_mel)
    X_time = np.array(X_time)
    y_raw = np.array(y_raw)

    print(f"✅ データ読み込み完了: {len(X_mel)}件")
    for label in labels:
        count = np.sum(y_raw == label)
        print(f"   - '{label}': {count}件")

    # === 実験A: メルスペクトログラム統計量のみ（ベストプラクティス） ===
    print("\n" + "="*85)
    print(" 📊 実験A: メルスペクトログラム統計量（単体 + アンサンブル）")
    print("="*85)

    results = []

    # 外れ値除去（緩和版）
    X_mel_clean, y_clean = remove_outliers_soft(X_mel, y_raw, contamination=0.05)

    # データ分割
    X_train_raw, X_test, y_train_raw, y_test = train_test_split(
        X_mel_clean, y_clean, test_size=0.2, random_state=RANDOM_STATE, stratify=y_clean
    )

    # データ拡張
    print(f"\n🔄 データ拡張中（拡張前: {len(X_train_raw)}件）")
    X_train_aug, y_train_aug = augment_data_balanced(X_train_raw, y_train_raw)
    print(f"✅ データ拡張完了（拡張後: {len(X_train_aug)}件）")

    # 正規化
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_aug)
    X_test_scaled = scaler.transform(X_test)

    # モデル1: Random Forest（デフォルト）
    print("\n🌲 Random Forest 訓練中...")
    rf_default = RandomForestClassifier(n_estimators=300, max_depth=20, random_state=RANDOM_STATE)
    rf_default.fit(X_train_scaled, y_train_aug)
    pred_rf = rf_default.predict(X_test_scaled)
    acc_rf = accuracy_score(y_test, pred_rf)
    print(f"✅ Random Forest: {acc_rf*100:.2f}%")
    results.append({
        'name': 'Random Forest (Default)',
        'accuracy': acc_rf,
        'y_pred': pred_rf,
        'model': rf_default
    })

    # モデル2: Random Forest（最適化）
    print("\n🌲 Random Forest (Optimized) 訓練中...")
    rf_opt = RandomForestClassifier(
        n_estimators=400,
        max_depth=25,
        min_samples_split=2,
        min_samples_leaf=1,
        max_features='sqrt',
        random_state=RANDOM_STATE
    )
    rf_opt.fit(X_train_scaled, y_train_aug)
    pred_rf_opt = rf_opt.predict(X_test_scaled)
    acc_rf_opt = accuracy_score(y_test, pred_rf_opt)
    print(f"✅ Random Forest (Optimized): {acc_rf_opt*100:.2f}%")
    results.append({
        'name': 'Random Forest (Optimized)',
        'accuracy': acc_rf_opt,
        'y_pred': pred_rf_opt,
        'model': rf_opt
    })

    # モデル3: Extra Trees
    print("\n🌳 Extra Trees 訓練中...")
    et = ExtraTreesClassifier(n_estimators=300, max_depth=25, random_state=RANDOM_STATE)
    et.fit(X_train_scaled, y_train_aug)
    pred_et = et.predict(X_test_scaled)
    acc_et = accuracy_score(y_test, pred_et)
    print(f"✅ Extra Trees: {acc_et*100:.2f}%")
    results.append({
        'name': 'Extra Trees',
        'accuracy': acc_et,
        'y_pred': pred_et,
        'model': et
    })

    # モデル4: Gradient Boosting
    print("\n📈 Gradient Boosting 訓練中...")
    gb = GradientBoostingClassifier(n_estimators=200, max_depth=5, random_state=RANDOM_STATE)
    gb.fit(X_train_scaled, y_train_aug)
    pred_gb = gb.predict(X_test_scaled)
    acc_gb = accuracy_score(y_test, pred_gb)
    print(f"✅ Gradient Boosting: {acc_gb*100:.2f}%")
    results.append({
        'name': 'Gradient Boosting',
        'accuracy': acc_gb,
        'y_pred': pred_gb,
        'model': gb
    })

    # モデル5: 最適化アンサンブル
    print("\n🎭 Ultimate Ensemble 訓練中...")
    ensemble = create_optimized_ensemble()
    ensemble.fit(X_train_scaled, y_train_aug)
    pred_ensemble = ensemble.predict(X_test_scaled)
    acc_ensemble = accuracy_score(y_test, pred_ensemble)
    print(f"✅ Ultimate Ensemble: {acc_ensemble*100:.2f}%")
    results.append({
        'name': 'Ultimate Ensemble (Weighted Voting)',
        'accuracy': acc_ensemble,
        'y_pred': pred_ensemble,
        'model': ensemble
    })

    # === 実験B: 複合特徴量版 ===
    print("\n" + "="*85)
    print(" 📊 実験B: 複合特徴量（メル + 時間領域）")
    print("="*85)

    X_combined = np.concatenate([X_mel, X_time], axis=1)
    X_comb_clean, y_comb_clean = remove_outliers_soft(X_combined, y_raw, contamination=0.05)

    X_train_comb, X_test_comb, y_train_comb, y_test_comb = train_test_split(
        X_comb_clean, y_comb_clean, test_size=0.2, random_state=RANDOM_STATE, stratify=y_comb_clean
    )

    X_train_comb_aug, y_train_comb_aug = augment_data_balanced(X_train_comb, y_train_comb)

    scaler_comb = StandardScaler()
    X_train_comb_scaled = scaler_comb.fit_transform(X_train_comb_aug)
    X_test_comb_scaled = scaler_comb.transform(X_test_comb)

    print("\n🌲 Random Forest (Combined) 訓練中...")
    rf_comb = RandomForestClassifier(n_estimators=400, max_depth=25, random_state=RANDOM_STATE)
    rf_comb.fit(X_train_comb_scaled, y_train_comb_aug)
    pred_comb = rf_comb.predict(X_test_comb_scaled)
    acc_comb = accuracy_score(y_test_comb, pred_comb)
    print(f"✅ Random Forest (Combined Features): {acc_comb*100:.2f}%")
    results.append({
        'name': 'Random Forest (Combined Features)',
        'accuracy': acc_comb,
        'y_pred': pred_comb,
        'model': rf_comb
    })

    # === 最終ランキング ===
    print("\n" + "="*85)
    print(" 🏆 ULTIMATE RANKING")
    print("="*85)

    results_sorted = sorted(results, key=lambda x: x['accuracy'], reverse=True)

    medals = ["🥇", "🥈", "🥉"]
    for i, res in enumerate(results_sorted):
        medal = medals[i] if i < 3 else f"{i+1}位"
        print(f"{medal} {res['name']}")
        print(f"    精度: {res['accuracy']*100:.2f}%")
        print()

    # === チャンピオン詳細 ===
    champion = results_sorted[0]
    print("\n" + "="*85)
    print(f" 👑 CHAMPION: {champion['name']}")
    print("="*85)
    print(f"\n🎯 最終精度: {champion['accuracy']*100:.2f}%")
    print(f"📈 改善幅: ベースライン68.8% → {champion['accuracy']*100:.2f}% (+{(champion['accuracy']-0.688)*100:.1f}ポイント)\n")

    print("詳細レポート:")
    print(classification_report(y_test, champion['y_pred']))

    # === 可視化 ===

    # 1. チャンピオン混同行列
    fig, axes = plt.subplots(1, 2, figsize=(16, 7))

    # 混同行列
    cm = confusion_matrix(y_test, champion['y_pred'], labels=labels)
    sns.heatmap(cm, annot=True, fmt='d', cmap='YlGnBu', ax=axes[0],
                xticklabels=labels, yticklabels=labels,
                cbar_kws={'label': 'Count'}, annot_kws={'size': 14})
    axes[0].set_title(f"🏆 {champion['name']}\nAccuracy: {champion['accuracy']*100:.2f}%",
                      fontsize=14, fontweight='bold', pad=10)
    axes[0].set_xlabel('Predicted', fontsize=12, fontweight='bold')
    axes[0].set_ylabel('Actual', fontsize=12, fontweight='bold')

    # Per-class accuracy
    per_class_acc = cm.diagonal() / cm.sum(axis=1)
    class_names = labels
    colors_bar = plt.cm.viridis(per_class_acc)
    bars = axes[1].bar(class_names, per_class_acc * 100, color=colors_bar, edgecolor='black', linewidth=2)
    axes[1].set_ylim(0, 105)
    axes[1].set_ylabel('Accuracy (%)', fontsize=12, fontweight='bold')
    axes[1].set_xlabel('Vowel Class', fontsize=12, fontweight='bold')
    axes[1].set_title('Per-Class Accuracy', fontsize=14, fontweight='bold', pad=10)
    axes[1].grid(axis='y', alpha=0.3, linestyle='--')

    for bar, acc in zip(bars, per_class_acc * 100):
        axes[1].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                     f'{acc:.1f}%', ha='center', va='bottom', fontsize=11, fontweight='bold')

    plt.tight_layout()
    plt.savefig('ultimate_champion_analysis.png', dpi=250, bbox_inches='tight')
    print("\n✅ チャンピオン分析を保存: ultimate_champion_analysis.png")

    # 2. 全モデル比較
    plt.figure(figsize=(14, 8))
    model_names = [r['name'] for r in results_sorted]
    accuracies = [r['accuracy'] * 100 for r in results_sorted]

    colors_gradient = plt.cm.RdYlGn(np.linspace(0.3, 0.9, len(results_sorted)))
    bars = plt.barh(model_names, accuracies, color=colors_gradient, edgecolor='black', linewidth=1.5)

    # 値とランクを表示
    for i, (bar, acc) in enumerate(zip(bars, accuracies)):
        rank_label = medals[i] if i < 3 else f"#{i+1}"
        plt.text(acc + 1, bar.get_y() + bar.get_height()/2,
                f'{rank_label} {acc:.2f}%', va='center', fontsize=11, fontweight='bold')

    plt.xlabel('Accuracy (%)', fontsize=13, fontweight='bold')
    plt.title('🏆 ChokerEcho Ultimate - Model Performance Ranking 🏆',
              fontsize=16, fontweight='bold', pad=15)
    plt.xlim(0, 110)
    plt.grid(axis='x', alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig('ultimate_all_models_ranking.png', dpi=250, bbox_inches='tight')
    print("✅ 全モデルランキングを保存: ultimate_all_models_ranking.png")

    # 3. 特徴空間可視化
    plt.figure(figsize=(12, 9))
    pca = PCA(n_components=2)
    X_pca = pca.fit_transform(X_train_scaled)

    colors_vowel = {'a': '#FF6B6B', 'i': '#4ECDC4', 'u': '#FFE66D', 'e': '#95E1D3', 'o': '#A78BFA'}
    for label in labels:
        mask = y_train_aug == label
        plt.scatter(X_pca[mask, 0], X_pca[mask, 1],
                   c=colors_vowel[label], label=f"Vowel '{label}'",
                   alpha=0.6, s=50, edgecolors='black', linewidth=0.5)

    plt.title(f"Feature Space Visualization\nExplained Variance: PC1={pca.explained_variance_ratio_[0]*100:.1f}% | PC2={pca.explained_variance_ratio_[1]*100:.1f}%",
              fontsize=14, fontweight='bold')
    plt.xlabel('Principal Component 1', fontsize=12, fontweight='bold')
    plt.ylabel('Principal Component 2', fontsize=12, fontweight='bold')
    plt.legend(fontsize=11, loc='best', framealpha=0.9)
    plt.grid(True, alpha=0.3, linestyle='--')
    plt.tight_layout()
    plt.savefig('ultimate_feature_space.png', dpi=250, bbox_inches='tight')
    print("✅ 特徴空間を保存: ultimate_feature_space.png")

    # === 最終サマリー ===
    print("\n" + "="*85)
    print(" ✨ EXPERIMENT COMPLETE!")
    print("="*85)
    print(f"\n🎉 最高精度: {champion['accuracy']*100:.2f}%")
    print(f"🏆 最良モデル: {champion['name']}")
    print(f"📊 テストサンプル数: {len(y_test)}件")
    print(f"💾 生成ファイル:")
    print(f"   - ultimate_champion_analysis.png")
    print(f"   - ultimate_all_models_ranking.png")
    print(f"   - ultimate_feature_space.png")
    print("\n" + "="*85)

if __name__ == "__main__":
    run_ultimate_experiment()
