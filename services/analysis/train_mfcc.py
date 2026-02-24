"""
ChokerEcho v2 ローカル訓練スクリプト（scipy版）
特徴量: MFCC(13) + Δ(13) + ΔΔ(13) + スペクトル統計 ≈ 85次元
評価  : K-Fold 交差検証（5-fold）+ Hold-out テスト
出力  : sonar_model.pkl / sonar_scaler.pkl / model_info.json
依存  : numpy, scipy, scikit-learn, joblib のみ
"""
import os, glob, json, copy, warnings
import numpy as np
from scipy.io import wavfile
from scipy import signal as sp_signal
from scipy.fft import dct
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, ExtraTreesClassifier
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.covariance import EllipticEnvelope
import joblib

warnings.filterwarnings('ignore')

# ─── 設定 ──────────────────────────────────────────────────
DATASET_PATH = "../../apps/web/uploads"
TARGET_FREQ  = 20000
BANDWIDTH    = 2500
AUGMENT_N    = 6
RANDOM_STATE = 42
N_MFCC       = 13
N_FOLDS      = 5
LABELS       = ['a', 'i', 'u', 'e', 'o']

# ─── scipy で MFCC を計算 ─────────────────────────────────
def hz_to_mel(hz):
    return 2595 * np.log10(1 + hz / 700)

def mel_to_hz(mel):
    return 700 * (10 ** (mel / 2595) - 1)

def mel_filterbank(sr, n_fft, n_mels=40, fmin=0, fmax=None):
    if fmax is None: fmax = sr / 2
    mel_lo = hz_to_mel(fmin)
    mel_hi = hz_to_mel(fmax)
    mel_pts = np.linspace(mel_lo, mel_hi, n_mels + 2)
    hz_pts  = mel_to_hz(mel_pts)
    bin_pts = np.floor((n_fft + 1) * hz_pts / sr).astype(int)

    fb = np.zeros((n_mels, n_fft // 2 + 1))
    for m in range(1, n_mels + 1):
        lo, ctr, hi = bin_pts[m-1], bin_pts[m], bin_pts[m+1]
        for k in range(lo, ctr):
            if ctr != lo: fb[m-1, k] = (k - lo) / (ctr - lo)
        for k in range(ctr, hi):
            if hi != ctr: fb[m-1, k] = (hi - k) / (hi - ctr)
    return fb

def compute_mfcc(y, sr, n_mfcc=N_MFCC, n_fft=512, hop=256, n_mels=40):
    """MFCC を scipy だけで計算する"""
    # フレーム分割
    frames = []
    win    = np.hanning(n_fft)
    for i in range(0, max(1, len(y) - n_fft), hop):
        frame = y[i:i+n_fft]
        if len(frame) < n_fft:
            frame = np.pad(frame, (0, n_fft - len(frame)))
        frames.append(frame * win)

    if not frames:
        return np.zeros((n_mfcc, 1))

    frames = np.array(frames)                      # (T, n_fft)
    spec   = np.abs(np.fft.rfft(frames))**2        # (T, n_fft//2+1) パワースペクトル

    fb     = mel_filterbank(sr, n_fft, n_mels)    # (n_mels, n_fft//2+1)
    mel_e  = np.dot(spec, fb.T)                   # (T, n_mels)
    log_e  = np.log(mel_e + 1e-10)                # log Mel エネルギー

    mfcc   = dct(log_e, type=2, n=n_mfcc, axis=1, norm='ortho')  # (T, n_mfcc)
    return mfcc.T                                  # (n_mfcc, T)

def delta(x, width=9):
    """デルタ係数（1次差分）"""
    pad = width // 2
    x_p = np.pad(x, ((0,0),(pad,pad)), mode='edge')
    denom = 2 * sum(i**2 for i in range(1, pad+1))
    d = np.zeros_like(x)
    for t in range(x.shape[1]):
        d[:,t] = sum(i*(x_p[:,t+pad+i] - x_p[:,t+pad-i]) for i in range(1,pad+1)) / denom
    return d

# ─── 特徴量抽出 ───────────────────────────────────────────
def extract_features(file_path):
    try:
        sr, data = wavfile.read(file_path)
        if len(data) == 0: return None
        if data.ndim > 1: data = data.mean(axis=1)
        y = data.astype(np.float32)

        # バンドパスフィルタ
        nyq = sr / 2.0
        lo  = max(100.0, TARGET_FREQ - BANDWIDTH)
        hi  = min(nyq - 1, TARGET_FREQ + BANDWIDTH)
        sos = sp_signal.butter(4, [lo, hi], btype='band', fs=sr, output='sos')
        y   = sp_signal.sosfilt(sos, y)

        if np.max(np.abs(y)) > 0:
            y = y / np.max(np.abs(y))

        # MFCC + Δ + ΔΔ
        mfcc   = compute_mfcc(y, sr)
        d_mfcc = delta(mfcc)
        dd_mfcc = delta(d_mfcc)

        feats = []
        for mat in [mfcc, d_mfcc, dd_mfcc]:
            feats.append(np.mean(mat, axis=1))
            feats.append(np.std(mat,  axis=1))
        # → 13×2×3 = 78次元

        # スペクトル統計
        f_ax, _, Sxx = sp_signal.spectrogram(y, fs=sr, nperseg=512, noverlap=256)
        Sxx_db = 10 * np.log10(Sxx + 1e-10)
        sc  = np.sum(f_ax[:,None]*Sxx,axis=0)/(np.sum(Sxx,axis=0)+1e-10)
        cum = np.cumsum(Sxx,axis=0)
        roll = f_ax[np.argmax(cum >= 0.85*cum[-1,:], axis=0)]
        zcr  = np.sum(np.abs(np.diff(np.sign(y))))/2/len(y)
        feats.append(np.array([
            np.mean(Sxx_db), np.std(Sxx_db),
            np.mean(sc),     np.std(sc),
            np.mean(roll),   np.std(roll),
            zcr
        ]))
        # → 7次元

        return np.concatenate(feats)   # 計85次元
    except:
        return None

# ─── データ拡張 ───────────────────────────────────────────
def augment(X, y, n=AUGMENT_N):
    Xa, ya = [X], [y]
    for _ in range(n - 1):
        noise = np.random.normal(0, 0.05, X.shape)
        scale = np.random.uniform(0.9, 1.1, (len(X), 1))
        Xa.append(X * scale + noise)
        ya.append(y)
    return np.vstack(Xa), np.concatenate(ya)

# ─── メイン ───────────────────────────────────────────────
print("=" * 58)
print("  ChokerEcho v2 – MFCC 特徴量 × K-Fold 交差検証")
print("=" * 58)

print("\n📂 データ読み込み中...")
X_raw, y_raw = [], []
for lbl in LABELS:
    files = glob.glob(os.path.join(DATASET_PATH, lbl, "*.wav"))
    cnt = 0
    for f in files:
        feat = extract_features(f)
        if feat is not None:
            X_raw.append(feat); y_raw.append(lbl); cnt += 1
    if cnt: print(f"   {lbl}: {cnt}件")

X_raw = np.array(X_raw); y_raw = np.array(y_raw)
valid = [l for l in LABELS if np.sum(y_raw == l) >= 5]
mask  = np.isin(y_raw, valid)
X_raw, y_raw = X_raw[mask], y_raw[mask]
print(f"✅ 計 {len(X_raw)}件  特徴量: {X_raw.shape[1]}次元  クラス: {valid}")

le    = LabelEncoder()
y_enc = le.fit_transform(y_raw)

# 外れ値除去
try:
    inl = EllipticEnvelope(contamination=0.05, random_state=RANDOM_STATE, support_fraction=0.8
                           ).fit_predict(X_raw) == 1
    print(f"🔍 外れ値除去: {np.sum(~inl)}件除去 → {np.sum(inl)}件")
    X_raw, y_enc = X_raw[inl], y_enc[inl]
except:
    pass

# Hold-out 分割
X_tr, X_te, y_tr, y_te = train_test_split(
    X_raw, y_enc, test_size=0.20, stratify=y_enc, random_state=RANDOM_STATE)

# K-Fold 交差検証
print(f"\n🔁 {N_FOLDS}-Fold 交差検証...")
clfs = {
    'RF' : RandomForestClassifier(n_estimators=400, max_depth=15,
                                  min_samples_leaf=2, random_state=RANDOM_STATE, n_jobs=-1),
    'GBT': GradientBoostingClassifier(n_estimators=200, max_depth=5,
                                      learning_rate=0.05, random_state=RANDOM_STATE),
    'SVM': SVC(kernel='rbf', C=10, gamma='scale', probability=True, random_state=RANDOM_STATE),
    'ET' : ExtraTreesClassifier(n_estimators=400, max_depth=15,
                                min_samples_leaf=2, random_state=RANDOM_STATE, n_jobs=-1),
}
cv = {k: [] for k in clfs}
skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=RANDOM_STATE)

for fold, (ti, vi) in enumerate(skf.split(X_tr, y_tr), 1):
    Xt, Xv, yt, yv = X_tr[ti], X_tr[vi], y_tr[ti], y_tr[vi]
    Xa, ya = augment(Xt, yt)
    sc = StandardScaler()
    Xa_s = sc.fit_transform(Xa); Xv_s = sc.transform(Xv)
    for name, clf in clfs.items():
        c = copy.deepcopy(clf); c.fit(Xa_s, ya)
        cv[name].append(accuracy_score(yv, c.predict(Xv_s)))

print(f"\n{'モデル':<6} {'CV平均':>8} {'±std':>7}")
print("-" * 26)
for k, v in cv.items():
    print(f"  {k:<4} {np.mean(v)*100:>7.2f}%  ±{np.std(v)*100:.2f}%")

best_name = max(cv, key=lambda k: np.mean(cv[k]))
print(f"\n✅ 最良: {best_name}  CV={np.mean(cv[best_name])*100:.2f}%")

# 最終モデル
print("\n🎯 最終モデル訓練中...")
Xa_all, ya_all = augment(X_tr, y_tr)
scaler = StandardScaler()
Xa_s   = scaler.fit_transform(Xa_all)
Xe_s   = scaler.transform(X_te)
clf_f  = copy.deepcopy(clfs[best_name]); clf_f.fit(Xa_s, ya_all)
y_pred = clf_f.predict(Xe_s)
acc    = accuracy_score(y_te, y_pred)

print(f"\n🎯 テスト精度: {acc*100:.2f}%  ({len(X_te)}件)")
print(classification_report(y_te, y_pred, target_names=valid))
print("混同行列:")
cm = confusion_matrix(y_te, y_pred)
print("     " + "  ".join(f"{l:>3}" for l in valid))
for i, row in enumerate(cm):
    print(f"  {valid[i]:>3} " + "  ".join(f"{v:>3}" for v in row))

# 保存
joblib.dump(clf_f,  'sonar_model.pkl')
joblib.dump(scaler, 'sonar_scaler.pkl')
json.dump({
    'model_type'  : type(clf_f).__name__,
    'feature_type': 'mfcc_delta_delta2_spectral_scipy',
    'input_dim'   : X_raw.shape[1],
    'accuracy'    : float(acc),
    'cv_accuracy' : float(np.mean(cv[best_name])),
    'cv_std'      : float(np.std(cv[best_name])),
    'labels'      : valid,
    'n_folds'     : N_FOLDS,
    'train_samples': len(Xa_all),
    'test_samples' : len(X_te),
}, open('model_info.json','w',encoding='utf-8'), indent=2, ensure_ascii=False)

print(f"\n💾 保存完了: sonar_model.pkl / sonar_scaler.pkl / model_info.json")
print("=" * 58)
print(f"  CV精度:   {np.mean(cv[best_name])*100:.2f}% ± {np.std(cv[best_name])*100:.2f}%")
print(f"  テスト精度: {acc*100:.2f}%")
print("=" * 58)
