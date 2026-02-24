import os
import glob
import numpy as np
from scipy.io import wavfile
from scipy import signal
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
import matplotlib.pyplot as plt
import seaborn as sns
import json
import joblib

# --- 設定 ---
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ = 20000
BANDWIDTH = 2500
SEQUENCE_LENGTH = 50  # スペクトログラムの時間フレーム数
N_MELS = 40  # メル周波数の数
AUGMENT_FACTOR = 8
RANDOM_STATE = 42
EPOCHS = 100
BATCH_SIZE = 32

print("="*80)
print(" 🧠 LSTM モデル訓練")
print("="*80)

# --- 特徴量抽出（時系列スペクトログラム） ---
def extract_mel_spectrogram_sequence(file_path):
    """メルスペクトログラムの時系列を抽出"""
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

        # dB変換
        Sxx_db = 10 * np.log10(Sxx + 1e-10)

        # シーケンス長に調整
        if Sxx_db.shape[1] < SEQUENCE_LENGTH:
            # パディング
            pad_width = ((0, 0), (0, SEQUENCE_LENGTH - Sxx_db.shape[1]))
            Sxx_db = np.pad(Sxx_db, pad_width, mode='constant', constant_values=-80)
        else:
            # クロップ（中央部分を取得）
            start = (Sxx_db.shape[1] - SEQUENCE_LENGTH) // 2
            Sxx_db = Sxx_db[:, start:start+SEQUENCE_LENGTH]

        # メル周波数に変換（簡易版：周波数ビンをリサンプリング）
        if Sxx_db.shape[0] != N_MELS:
            from scipy.ndimage import zoom
            zoom_factor = N_MELS / Sxx_db.shape[0]
            Sxx_db = zoom(Sxx_db, (zoom_factor, 1), order=1)

        # 転置 [freq, time] -> [time, freq]
        mel_spec = Sxx_db.T

        return mel_spec.astype(np.float32)
    except Exception as e:
        print(f"⚠️  エラー ({file_path}): {e}")
        return None

# --- データ拡張 ---
def augment_sequence(sequence):
    """時系列データの拡張"""
    augmented = [sequence]

    for _ in range(AUGMENT_FACTOR - 1):
        seq = sequence.copy()

        # ノイズ追加
        noise = np.random.normal(0, 0.3, seq.shape)
        seq = seq + noise

        # 時間シフト
        shift = np.random.randint(-5, 6)
        if shift != 0:
            seq = np.roll(seq, shift, axis=0)

        # スケーリング
        scale = np.random.uniform(0.8, 1.2)
        seq = seq * scale

        augmented.append(seq)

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
        mel_spec = extract_mel_spectrogram_sequence(fname)
        if mel_spec is not None:
            X_raw.append(mel_spec)
            y_raw.append(label)

X_raw = np.array(X_raw)
y_raw = np.array(y_raw)

print(f"✅ 総データ数: {len(X_raw)}件")
print(f"   シーケンス形状: {X_raw.shape}")

# ラベルエンコーディング
label_encoder = LabelEncoder()
y_encoded = label_encoder.fit_transform(y_raw)
y_categorical = keras.utils.to_categorical(y_encoded, len(labels))

# データ分割
X_train_raw, X_test, y_train_raw, y_test = train_test_split(
    X_raw, y_categorical, test_size=0.2, random_state=RANDOM_STATE,
    stratify=y_encoded
)

# データ拡張
print(f"\n🔄 データ拡張中（{AUGMENT_FACTOR}倍）...")
X_train_aug = []
y_train_aug = []

for i in range(len(X_train_raw)):
    augmented = augment_sequence(X_train_raw[i])
    for seq in augmented:
        X_train_aug.append(seq)
        y_train_aug.append(y_train_raw[i])

X_train_aug = np.array(X_train_aug)
y_train_aug = np.array(y_train_aug)

print(f"✅ 拡張後の訓練データ: {len(X_train_aug)}件")

# 正規化
print("\n⚖️  データ正規化...")
scaler = StandardScaler()
X_train_flat = X_train_aug.reshape(-1, X_train_aug.shape[-1])
scaler.fit(X_train_flat)

X_train_scaled = X_train_aug.copy()
X_test_scaled = X_test.copy()

for i in range(len(X_train_scaled)):
    X_train_scaled[i] = scaler.transform(X_train_scaled[i])

for i in range(len(X_test_scaled)):
    X_test_scaled[i] = scaler.transform(X_test_scaled[i])

print("✅ 正規化完了")

# --- LSTMモデル構築 ---
print("\n🏗️  LSTMモデル構築...")

model = keras.Sequential([
    # 入力層
    layers.Input(shape=(SEQUENCE_LENGTH, N_MELS)),

    # LSTM層
    layers.LSTM(128, return_sequences=True),
    layers.Dropout(0.3),
    layers.BatchNormalization(),

    layers.LSTM(64, return_sequences=True),
    layers.Dropout(0.3),
    layers.BatchNormalization(),

    layers.LSTM(32),
    layers.Dropout(0.3),
    layers.BatchNormalization(),

    # 全結合層
    layers.Dense(64, activation='relu'),
    layers.Dropout(0.3),

    layers.Dense(32, activation='relu'),
    layers.Dropout(0.2),

    # 出力層
    layers.Dense(len(labels), activation='softmax')
])

model.compile(
    optimizer=keras.optimizers.Adam(learning_rate=0.001),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

print(model.summary())

# --- コールバック設定 ---
callbacks = [
    keras.callbacks.EarlyStopping(
        monitor='val_loss',
        patience=15,
        restore_best_weights=True
    ),
    keras.callbacks.ReduceLROnPlateau(
        monitor='val_loss',
        factor=0.5,
        patience=5,
        min_lr=1e-6
    ),
    keras.callbacks.ModelCheckpoint(
        'lstm_model_best.h5',
        monitor='val_accuracy',
        save_best_only=True
    )
]

# --- 訓練 ---
print("\n🚀 モデル訓練開始...")
history = model.fit(
    X_train_scaled, y_train_aug,
    validation_split=0.2,
    epochs=EPOCHS,
    batch_size=BATCH_SIZE,
    callbacks=callbacks,
    verbose=1
)

# --- 評価 ---
print("\n📈 モデル評価...")
test_loss, test_accuracy = model.evaluate(X_test_scaled, y_test)
print(f"\n🎯 テスト精度: {test_accuracy*100:.2f}%")

# 予測
y_pred_probs = model.predict(X_test_scaled)
y_pred = np.argmax(y_pred_probs, axis=1)
y_true = np.argmax(y_test, axis=1)

# 詳細レポート
print("\n📋 詳細レポート:")
print(classification_report(y_true, y_pred, target_names=labels))

# 混同行列
print("\n🔢 混同行列:")
cm = confusion_matrix(y_true, y_pred)
print("     ", "  ".join([f"{l:>3}" for l in labels]))
for i, row in enumerate(cm):
    print(f"{labels[i]:>5}", "  ".join([f"{val:>3}" for val in row]))

# --- モデル保存 ---
print("\n💾 モデル保存中...")

# Keras形式で保存
model.save('lstm_model.h5')
print("✅ lstm_model.h5 を保存")

# TensorFlow SavedModel形式でも保存
model.save('lstm_model_saved', save_format='tf')
print("✅ lstm_model_saved/ を保存")

# スケーラー保存
joblib.dump(scaler, 'lstm_scaler.pkl')
print("✅ lstm_scaler.pkl を保存")

# ラベルエンコーダー保存
joblib.dump(label_encoder, 'lstm_label_encoder.pkl')
print("✅ lstm_label_encoder.pkl を保存")

# メタデータ保存
metadata = {
    'model_type': 'LSTM',
    'sequence_length': SEQUENCE_LENGTH,
    'n_mels': N_MELS,
    'labels': labels,
    'accuracy': float(test_accuracy),
    'target_freq': TARGET_FREQ,
    'bandwidth': BANDWIDTH,
    'train_samples': len(X_train_aug),
    'test_samples': len(X_test)
}

with open('lstm_model_info.json', 'w') as f:
    json.dump(metadata, f, indent=2)
print("✅ lstm_model_info.json を保存")

# --- 学習曲線の可視化 ---
print("\n📊 学習曲線を生成中...")

fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# 精度
axes[0].plot(history.history['accuracy'], label='Train Accuracy')
axes[0].plot(history.history['val_accuracy'], label='Val Accuracy')
axes[0].set_title('Model Accuracy', fontsize=14, fontweight='bold')
axes[0].set_xlabel('Epoch')
axes[0].set_ylabel('Accuracy')
axes[0].legend()
axes[0].grid(True, alpha=0.3)

# 損失
axes[1].plot(history.history['loss'], label='Train Loss')
axes[1].plot(history.history['val_loss'], label='Val Loss')
axes[1].set_title('Model Loss', fontsize=14, fontweight='bold')
axes[1].set_xlabel('Epoch')
axes[1].set_ylabel('Loss')
axes[1].legend()
axes[1].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('lstm_training_history.png', dpi=200)
print("✅ lstm_training_history.png を保存")

# 混同行列の可視化
plt.figure(figsize=(10, 8))
sns.heatmap(cm, annot=True, fmt='d', cmap='Blues',
            xticklabels=labels, yticklabels=labels,
            cbar_kws={'label': 'Count'})
plt.title(f'LSTM Confusion Matrix\nAccuracy: {test_accuracy*100:.2f}%',
          fontsize=14, fontweight='bold')
plt.xlabel('Predicted', fontsize=12)
plt.ylabel('Actual', fontsize=12)
plt.tight_layout()
plt.savefig('lstm_confusion_matrix.png', dpi=200)
print("✅ lstm_confusion_matrix.png を保存")

# --- サマリー ---
print("\n" + "="*80)
print(" ✨ 訓練完了！")
print("="*80)
print(f"\n🎉 最終精度: {test_accuracy*100:.2f}%")
print(f"📦 生成されたファイル:")
print(f"   - lstm_model.h5 (Kerasモデル)")
print(f"   - lstm_model_saved/ (TensorFlow SavedModel)")
print(f"   - lstm_scaler.pkl (StandardScaler)")
print(f"   - lstm_label_encoder.pkl (LabelEncoder)")
print(f"   - lstm_model_info.json (メタデータ)")
print(f"   - lstm_training_history.png (学習曲線)")
print(f"   - lstm_confusion_matrix.png (混同行列)")
print("\n" + "="*80)
