import joblib
import numpy as np
import json
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType

print("="*70)
print(" 🔄 モデルをONNX形式に変換")
print("="*70)

# 学習済みモデルとスケーラーを読み込み
print("\n📂 モデルファイル読み込み中...")
try:
    model = joblib.load('sonar_model.pkl')
    scaler = joblib.load('sonar_scaler.pkl')
    with open('model_info.json', 'r') as f:
        model_info = json.load(f)
    print("✅ モデル読み込み完了")
except FileNotFoundError as e:
    print(f"❌ エラー: {e}")
    print("   まず `uv run save_model.py` を実行してください")
    exit(1)

print(f"\nモデル情報:")
print(f"  - モデルタイプ: {type(model).__name__}")
print(f"  - スケーラータイプ: {type(scaler).__name__}")
print(f"  - 特徴量次元: {model_info.get('train_samples', 'N/A')}")
print(f"  - 認識可能な母音: {model_info['labels']}")
print(f"  - 精度: {model_info.get('accuracy', 0)*100:.2f}%")

# 特徴量の次元数を取得（実際にスケーラーから読み込む）
print("\n📊 特徴量次元を確認中...")
input_dim = scaler.n_features_in_

print(f"\n📊 入力次元: {input_dim}")

# 入力の形状を定義
initial_type = [('float_input', FloatTensorType([None, input_dim]))]

# 1. スケーラーをONNXに変換
print("\n🔧 [1/2] スケーラーを変換中...")
try:
    scaler_onnx = convert_sklearn(
        scaler,
        initial_types=initial_type,
        target_opset=12
    )

    with open("sonar_scaler.onnx", "wb") as f:
        f.write(scaler_onnx.SerializeToString())
    print("✅ sonar_scaler.onnx を保存しました")
except Exception as e:
    print(f"❌ スケーラー変換エラー: {e}")
    exit(1)

# 2. モデルをONNXに変換
print("\n🔧 [2/2] モデルを変換中...")
try:
    model_onnx = convert_sklearn(
        model,
        initial_types=initial_type,
        target_opset=12,
        options={type(model): {'zipmap': False}}  # 確率を配列として出力
    )

    with open("sonar_model.onnx", "wb") as f:
        f.write(model_onnx.SerializeToString())
    print("✅ sonar_model.onnx を保存しました")
except Exception as e:
    print(f"❌ モデル変換エラー: {e}")
    exit(1)

# 3. ONNXモデルの検証
print("\n🧪 ONNXモデルの検証...")
try:
    import onnxruntime as rt

    # テストデータを作成（ランダムな27次元ベクトル）
    test_input = np.random.randn(1, input_dim).astype(np.float32)
    print(f"   テスト入力: shape={test_input.shape}, dtype={test_input.dtype}")

    # スケーラーで正規化
    sess_scaler = rt.InferenceSession("sonar_scaler.onnx")
    input_name_scaler = sess_scaler.get_inputs()[0].name
    output_name_scaler = sess_scaler.get_outputs()[0].name
    scaled = sess_scaler.run([output_name_scaler], {input_name_scaler: test_input})[0]

    print(f"   正規化前: mean={test_input.mean():.3f}, std={test_input.std():.3f}")
    print(f"   正規化後: mean={scaled.mean():.3f}, std={scaled.std():.3f}")

    # モデルで推論
    sess_model = rt.InferenceSession("sonar_model.onnx")
    input_name_model = sess_model.get_inputs()[0].name
    outputs = sess_model.get_outputs()

    print(f"\n   モデル入力: {input_name_model}")
    print(f"   モデル出力: {[out.name for out in outputs]}")

    label_output = outputs[0].name
    prob_output = outputs[1].name if len(outputs) > 1 else None

    # 予測実行
    prediction = sess_model.run([label_output], {input_name_model: scaled})[0]
    print(f"\n   予測ラベル: {prediction[0]}")

    if prob_output:
        probabilities = sess_model.run([prob_output], {input_name_model: scaled})[0]
        print(f"   確率分布:")
        for i, label in enumerate(model_info['labels']):
            prob = probabilities[0][i] if len(probabilities[0]) > i else 0
            print(f"      {label}: {prob*100:.2f}%")

    print("\n✅ ONNX検証成功！")

except Exception as e:
    print(f"⚠️  検証エラー: {e}")
    print("   変換は完了していますが、検証に失敗しました")

# 4. Web用のmodel_info.jsonを更新
print("\n📝 model_info.json を更新中...")
web_model_info = {
    "labels": model_info['labels'],
    "input_dim": input_dim,
    "feature_type": "mel_spectrogram_statistics",
    "target_freq": model_info.get('target_freq', 20000),
    "bandwidth": model_info.get('bandwidth', 2500),
    "model_type": model_info.get('model_type', 'RandomForestClassifier'),
    "accuracy": model_info.get('accuracy', 0),
    "train_samples": model_info.get('train_samples', 0)
}

with open("model_info.json", "w") as f:
    json.dump(web_model_info, f, indent=2)
print("✅ model_info.json を更新しました")

# 5. サマリー
print("\n" + "="*70)
print(" ✨ ONNX変換完了！")
print("="*70)
print("\n📦 生成されたファイル:")
print("   - sonar_scaler.onnx (特徴量正規化用)")
print("   - sonar_model.onnx (母音分類用)")
print("   - model_info.json (メタデータ)")
print("\n🌐 次のステップ:")
print("   1. これらのファイルを apps/web/public/models/ にコピー")
print("   2. Webアプリケーションを起動してリアルタイム認識をテスト")
print("\n💡 コマンド例:")
print("   cp sonar_*.onnx model_info.json ../../apps/web/public/models/")
print("   cd ../../apps/web && bun run dev")
print("\n" + "="*70)
