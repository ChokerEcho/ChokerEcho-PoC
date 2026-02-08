#!/usr/bin/env python3
"""
ChokerEcho - Ultrasonic Data Analysis
超音波帯域の音響データから「あ・い・う・え・お」の違いを可視化
"""

import os
import glob
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from scipy.io import wavfile
from scipy import signal
import seaborn as sns
from pathlib import Path

# 日本語フォント設定
plt.rcParams['font.family'] = ['Arial Unicode MS', 'Hiragino Sans', 'Yu Gothic', 'sans-serif']
plt.rcParams['axes.unicode_minus'] = False

# カラーパレット
COLORS = {
    'a': '#3B82F6',  # Blue
    'i': '#A855F7',  # Purple
    'u': '#F97316',  # Orange
    'e': '#10B981',  # Emerald
    'o': '#F59E0B',  # Amber
}

LABELS_JP = {
    'a': 'あ (A)',
    'i': 'い (I)',
    'u': 'う (U)',
    'e': 'え (E)',
    'o': 'お (O)',
}


def load_wav_files(uploads_dir='../../apps/web/uploads'):
    """WAVファイルを読み込み"""
    data = {}

    for label in ['a', 'i', 'u', 'e', 'o']:
        label_dir = os.path.join(uploads_dir, label)
        if not os.path.exists(label_dir):
            continue

        wav_files = glob.glob(os.path.join(label_dir, '*.wav'))
        data[label] = []

        for wav_file in wav_files:
            try:
                sr, audio = wavfile.read(wav_file)
                data[label].append({
                    'sr': sr,
                    'audio': audio,
                    'file': os.path.basename(wav_file)
                })
            except Exception as e:
                print(f"Error loading {wav_file}: {e}")

    return data


def extract_ultrasonic_band(audio, sr, lowcut=18000, highcut=22000):
    """超音波帯域（18-22kHz）を抽出"""
    nyquist = sr / 2
    low = lowcut / nyquist
    high = highcut / nyquist

    # バンドパスフィルタ
    sos = signal.butter(5, [low, high], btype='band', output='sos')
    filtered = signal.sosfilt(sos, audio)

    return filtered


def compute_spectrogram(audio, sr, nperseg=512):
    """スペクトログラムを計算"""
    f, t, Sxx = signal.spectrogram(audio, sr, nperseg=nperseg)

    # 超音波帯域のインデックスを取得
    ultrasonic_idx = (f >= 18000) & (f <= 22000)

    return f[ultrasonic_idx], t, Sxx[ultrasonic_idx, :]


def extract_features(audio, sr):
    """特徴量を抽出"""
    # 超音波帯域を抽出
    ultrasonic = extract_ultrasonic_band(audio, sr)

    features = {
        'rms': np.sqrt(np.mean(ultrasonic ** 2)),  # RMS
        'peak': np.max(np.abs(ultrasonic)),  # ピーク振幅
        'energy': np.sum(ultrasonic ** 2),  # エネルギー
        'zcr': np.mean(np.abs(np.diff(np.sign(ultrasonic))) / 2),  # ゼロクロス率
    }

    # 周波数特徴量
    f, Pxx = signal.periodogram(ultrasonic, sr)
    ultrasonic_idx = (f >= 18000) & (f <= 22000)
    f_ultra = f[ultrasonic_idx]
    Pxx_ultra = Pxx[ultrasonic_idx]

    features['peak_freq'] = f_ultra[np.argmax(Pxx_ultra)]  # ピーク周波数
    features['spectral_centroid'] = np.sum(f_ultra * Pxx_ultra) / np.sum(Pxx_ultra)  # スペクトル重心

    return features


def plot_waveforms(data, output_dir='outputs'):
    """波形の比較プロット"""
    os.makedirs(output_dir, exist_ok=True)

    fig, axes = plt.subplots(len(data), 1, figsize=(14, 3 * len(data)))
    if len(data) == 1:
        axes = [axes]

    for idx, (label, samples) in enumerate(data.items()):
        if not samples:
            continue

        # 最初のサンプルをプロット
        sample = samples[0]
        audio = sample['audio']
        sr = sample['sr']

        # ステレオの場合はモノラルに変換
        if len(audio.shape) > 1:
            audio = audio[:, 0]

        # 超音波帯域を抽出
        ultrasonic = extract_ultrasonic_band(audio, sr)

        t = np.arange(len(ultrasonic)) / sr

        axes[idx].plot(t, ultrasonic, color=COLORS[label], alpha=0.7, linewidth=0.5)
        axes[idx].set_title(f'{LABELS_JP[label]} - 超音波帯域波形 (18-22kHz)', fontsize=14, fontweight='bold')
        axes[idx].set_xlabel('時間 (秒)')
        axes[idx].set_ylabel('振幅')
        axes[idx].grid(True, alpha=0.3)
        axes[idx].set_xlim([0, min(2.0, t[-1])])  # 最大2秒まで表示

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'waveforms_comparison.png'), dpi=150, bbox_inches='tight')
    print(f"✓ 波形比較グラフを保存: {output_dir}/waveforms_comparison.png")
    plt.close()


def plot_spectrograms(data, output_dir='outputs'):
    """スペクトログラムの比較プロット"""
    os.makedirs(output_dir, exist_ok=True)

    fig, axes = plt.subplots(len(data), 1, figsize=(14, 4 * len(data)))
    if len(data) == 1:
        axes = [axes]

    for idx, (label, samples) in enumerate(data.items()):
        if not samples:
            continue

        sample = samples[0]
        audio = sample['audio']
        sr = sample['sr']

        if len(audio.shape) > 1:
            audio = audio[:, 0]

        # スペクトログラムを計算
        f, t, Sxx = compute_spectrogram(audio, sr)

        # dBスケールに変換
        Sxx_db = 10 * np.log10(Sxx + 1e-10)

        im = axes[idx].pcolormesh(t, f / 1000, Sxx_db, shading='gouraud', cmap='viridis')
        axes[idx].set_title(f'{LABELS_JP[label]} - スペクトログラム (超音波帯域)', fontsize=14, fontweight='bold')
        axes[idx].set_xlabel('時間 (秒)')
        axes[idx].set_ylabel('周波数 (kHz)')
        plt.colorbar(im, ax=axes[idx], label='強度 (dB)')

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'spectrograms_comparison.png'), dpi=150, bbox_inches='tight')
    print(f"✓ スペクトログラム比較を保存: {output_dir}/spectrograms_comparison.png")
    plt.close()


def plot_feature_comparison(data, output_dir='outputs'):
    """特徴量の比較プロット"""
    os.makedirs(output_dir, exist_ok=True)

    # 全サンプルの特徴量を抽出
    features_by_label = {}

    for label, samples in data.items():
        if not samples:
            continue

        features_list = []
        for sample in samples:
            audio = sample['audio']
            sr = sample['sr']

            if len(audio.shape) > 1:
                audio = audio[:, 0]

            features = extract_features(audio, sr)
            features_list.append(features)

        features_by_label[label] = features_list

    # 特徴量ごとにプロット
    feature_names = ['rms', 'peak', 'energy', 'zcr', 'peak_freq', 'spectral_centroid']
    feature_labels = ['RMS振幅', 'ピーク振幅', 'エネルギー', 'ゼロクロス率', 'ピーク周波数 (Hz)', 'スペクトル重心 (Hz)']

    fig, axes = plt.subplots(2, 3, figsize=(18, 10))
    axes = axes.flatten()

    for idx, (feature_name, feature_label) in enumerate(zip(feature_names, feature_labels)):
        ax = axes[idx]

        # 各ラベルのデータを準備
        plot_data = []
        plot_labels = []
        plot_colors = []

        for label, features_list in features_by_label.items():
            values = [f[feature_name] for f in features_list]
            plot_data.append(values)
            plot_labels.append(LABELS_JP[label])
            plot_colors.append(COLORS[label])

        # バイオリンプロット
        parts = ax.violinplot(plot_data, positions=range(len(plot_data)),
                              showmeans=True, showmedians=True)

        # 色を設定
        for pc, color in zip(parts['bodies'], plot_colors):
            pc.set_facecolor(color)
            pc.set_alpha(0.7)

        ax.set_xticks(range(len(plot_labels)))
        ax.set_xticklabels(plot_labels, rotation=0)
        ax.set_title(feature_label, fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'features_comparison.png'), dpi=150, bbox_inches='tight')
    print(f"✓ 特徴量比較グラフを保存: {output_dir}/features_comparison.png")
    plt.close()


def plot_frequency_distribution(data, output_dir='outputs'):
    """周波数分布の比較"""
    os.makedirs(output_dir, exist_ok=True)

    fig, axes = plt.subplots(2, 1, figsize=(14, 10))

    # 1. パワースペクトル密度の平均
    ax1 = axes[0]

    for label, samples in data.items():
        if not samples:
            continue

        all_psd = []
        for sample in samples:
            audio = sample['audio']
            sr = sample['sr']

            if len(audio.shape) > 1:
                audio = audio[:, 0]

            ultrasonic = extract_ultrasonic_band(audio, sr)
            f, Pxx = signal.periodogram(ultrasonic, sr)

            ultrasonic_idx = (f >= 18000) & (f <= 22000)
            all_psd.append(Pxx[ultrasonic_idx])

        # 平均を計算
        mean_psd = np.mean(all_psd, axis=0)
        std_psd = np.std(all_psd, axis=0)

        f_ultra = f[ultrasonic_idx]

        ax1.plot(f_ultra / 1000, 10 * np.log10(mean_psd + 1e-10),
                color=COLORS[label], linewidth=2, label=LABELS_JP[label])
        ax1.fill_between(f_ultra / 1000,
                         10 * np.log10(mean_psd - std_psd + 1e-10),
                         10 * np.log10(mean_psd + std_psd + 1e-10),
                         color=COLORS[label], alpha=0.2)

    ax1.set_xlabel('周波数 (kHz)', fontsize=12)
    ax1.set_ylabel('パワースペクトル密度 (dB)', fontsize=12)
    ax1.set_title('超音波帯域のパワースペクトル密度 (平均±標準偏差)', fontsize=14, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(True, alpha=0.3)

    # 2. ピーク周波数のヒストグラム
    ax2 = axes[1]

    for label, samples in data.items():
        if not samples:
            continue

        peak_freqs = []
        for sample in samples:
            audio = sample['audio']
            sr = sample['sr']

            if len(audio.shape) > 1:
                audio = audio[:, 0]

            features = extract_features(audio, sr)
            peak_freqs.append(features['peak_freq'])

        ax2.hist(np.array(peak_freqs) / 1000, bins=15, alpha=0.6,
                color=COLORS[label], label=LABELS_JP[label], edgecolor='black')

    ax2.set_xlabel('ピーク周波数 (kHz)', fontsize=12)
    ax2.set_ylabel('サンプル数', fontsize=12)
    ax2.set_title('ピーク周波数の分布', fontsize=14, fontweight='bold')
    ax2.legend(fontsize=10)
    ax2.grid(True, alpha=0.3, axis='y')

    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'frequency_distribution.png'), dpi=150, bbox_inches='tight')
    print(f"✓ 周波数分布グラフを保存: {output_dir}/frequency_distribution.png")
    plt.close()


def plot_summary_stats(data, output_dir='outputs'):
    """統計サマリーを表示"""
    os.makedirs(output_dir, exist_ok=True)

    print("\n" + "="*60)
    print("データセット統計サマリー")
    print("="*60)

    for label, samples in data.items():
        if not samples:
            continue

        print(f"\n【{LABELS_JP[label]}】")
        print(f"  サンプル数: {len(samples)}")

        # 特徴量の平均を計算
        features_list = []
        for sample in samples:
            audio = sample['audio']
            sr = sample['sr']

            if len(audio.shape) > 1:
                audio = audio[:, 0]

            features = extract_features(audio, sr)
            features_list.append(features)

        avg_features = {k: np.mean([f[k] for f in features_list]) for k in features_list[0].keys()}

        print(f"  平均RMS振幅: {avg_features['rms']:.6f}")
        print(f"  平均ピーク振幅: {avg_features['peak']:.6f}")
        print(f"  平均エネルギー: {avg_features['energy']:.2e}")
        print(f"  平均ピーク周波数: {avg_features['peak_freq']:.1f} Hz")
        print(f"  スペクトル重心: {avg_features['spectral_centroid']:.1f} Hz")


def main():
    """メイン処理"""
    print("="*60)
    print("ChokerEcho - 超音波データ分析")
    print("="*60)

    # データ読み込み
    print("\n📂 データを読み込み中...")
    data = load_wav_files('../../apps/web/uploads')

    # フィルタリング（データがあるラベルのみ）
    data = {k: v for k, v in data.items() if v}

    if not data:
        print("❌ データが見つかりません。uploads/ にWAVファイルを配置してください。")
        return

    print(f"✓ {sum(len(v) for v in data.values())} サンプルを読み込みました")
    for label, samples in data.items():
        print(f"  {LABELS_JP[label]}: {len(samples)} サンプル")

    # 統計サマリー
    plot_summary_stats(data)

    # グラフ生成
    print("\n📊 グラフを生成中...")

    plot_waveforms(data)
    plot_spectrograms(data)
    plot_feature_comparison(data)
    plot_frequency_distribution(data)

    print("\n" + "="*60)
    print("✅ 分析完了！outputs/ フォルダを確認してください。")
    print("="*60)


if __name__ == '__main__':
    main()
