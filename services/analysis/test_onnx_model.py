#!/usr/bin/env python3
"""
Test ONNX model predictions
Verifies that the ONNX model produces correct predictions
"""

import numpy as np
import onnxruntime as rt
import joblib
from pathlib import Path

print("=" * 60)
print("ONNX Model Test Script")
print("=" * 60)
print()

# Load original scikit-learn models
print("📦 Loading original scikit-learn models...")
try:
    sklearn_model = joblib.load('sonar_model.pkl')
    sklearn_scaler = joblib.load('sonar_scaler.pkl')
    print("✅ Scikit-learn models loaded")
    print(f"   Model type: {type(sklearn_model).__name__}")
    print(f"   Classes: {sklearn_model.classes_}")
except Exception as e:
    print(f"❌ Failed to load scikit-learn models: {e}")
    exit(1)

print()

# Load ONNX models
print("📦 Loading ONNX models...")
try:
    scaler_session = rt.InferenceSession('sonar_scaler.onnx')
    model_session = rt.InferenceSession('sonar_model.onnx')
    print("✅ ONNX models loaded")
    print(f"   Scaler inputs: {scaler_session.get_inputs()[0].name}")
    print(f"   Model inputs: {model_session.get_inputs()[0].name}")
    print(f"   Model outputs: {[o.name for o in model_session.get_outputs()]}")
except Exception as e:
    print(f"❌ Failed to load ONNX models: {e}")
    exit(1)

print()
print("=" * 60)
print("Running Tests")
print("=" * 60)
print()

# Generate random test data (32x32 = 1024 features)
num_tests = 10
test_data = np.random.randn(num_tests, 1024).astype(np.float32)

print(f"🧪 Testing with {num_tests} random samples...")
print()

all_match = True
for i in range(num_tests):
    sample = test_data[i:i+1]

    # Scikit-learn prediction
    sklearn_scaled = sklearn_scaler.transform(sample)
    sklearn_pred = sklearn_model.predict(sklearn_scaled)[0]
    sklearn_proba = sklearn_model.predict_proba(sklearn_scaled)[0]

    # ONNX prediction
    scaler_input_name = scaler_session.get_inputs()[0].name
    scaler_output_name = scaler_session.get_outputs()[0].name
    onnx_scaled = scaler_session.run([scaler_output_name], {scaler_input_name: sample})[0]

    model_input_name = model_session.get_inputs()[0].name
    model_outputs = model_session.run(None, {model_input_name: onnx_scaled})
    onnx_pred = model_outputs[0][0]
    onnx_proba = model_outputs[1][0] if len(model_outputs) > 1 else None

    # Compare predictions
    match = sklearn_pred == onnx_pred
    all_match = all_match and match

    status = "✅" if match else "❌"
    print(f"Test {i+1}:")
    print(f"  Sklearn: {sklearn_pred} {sklearn_proba}")
    print(f"  ONNX:    {onnx_pred} {onnx_proba}")
    print(f"  {status} {'Match' if match else 'MISMATCH'}")
    print()

print("=" * 60)
if all_match:
    print("✅ All tests passed! ONNX model matches scikit-learn model")
else:
    print("❌ Some tests failed! ONNX model does NOT match scikit-learn")
print("=" * 60)
print()

# Test with extreme values
print("=" * 60)
print("Testing edge cases")
print("=" * 60)
print()

# All zeros
print("Test: All zeros")
zero_data = np.zeros((1, 1024), dtype=np.float32)
sklearn_scaled = sklearn_scaler.transform(zero_data)
sklearn_pred = sklearn_model.predict(sklearn_scaled)[0]
onnx_scaled = scaler_session.run([scaler_output_name], {scaler_input_name: zero_data})[0]
onnx_pred = model_session.run(None, {model_input_name: onnx_scaled})[0][0]
print(f"  Sklearn: {sklearn_pred}")
print(f"  ONNX:    {onnx_pred}")
print(f"  {'✅ Match' if sklearn_pred == onnx_pred else '❌ Mismatch'}")
print()

# All ones
print("Test: All ones")
ones_data = np.ones((1, 1024), dtype=np.float32)
sklearn_scaled = sklearn_scaler.transform(ones_data)
sklearn_pred = sklearn_model.predict(sklearn_scaled)[0]
onnx_scaled = scaler_session.run([scaler_output_name], {scaler_input_name: ones_data})[0]
onnx_pred = model_session.run(None, {model_input_name: onnx_scaled})[0][0]
print(f"  Sklearn: {sklearn_pred}")
print(f"  ONNX:    {onnx_pred}")
print(f"  {'✅ Match' if sklearn_pred == onnx_pred else '❌ Mismatch'}")
print()

# Check class distribution
print("=" * 60)
print("Class Distribution Test (1000 random samples)")
print("=" * 60)
print()

random_samples = np.random.randn(1000, 1024).astype(np.float32)
sklearn_scaled = sklearn_scaler.transform(random_samples)
sklearn_preds = sklearn_model.predict(sklearn_scaled)

from collections import Counter
counts = Counter(sklearn_preds)
print("Predictions:")
for label, count in sorted(counts.items()):
    percentage = (count / 1000) * 100
    print(f"  {label}: {count} ({percentage:.1f}%)")
print()

if len(counts) == 1:
    print("⚠️ WARNING: Model always predicts the same class!")
    print("   This suggests the model may not be trained properly.")
else:
    print("✅ Model predicts multiple classes")

print()
print("=" * 60)
print("Test Complete")
print("=" * 60)
