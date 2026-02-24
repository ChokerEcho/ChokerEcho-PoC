'use client';

import { useState } from 'react';

interface TestResult {
  filename: string;
  vowel: string;
  confidence: number;
  probabilities: Record<string, number>;
  trueLabel?: string;
}

export default function TestONNXPage() {
  const [results, setResults] = useState<TestResult[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const labels = ['a', 'i', 'u', 'e', 'o'];

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const files = event.target.files;
    if (!files) return;

    setIsProcessing(true);
    setError(null);
    const newResults: TestResult[] = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      console.log(`📁 Processing: ${file.name}`);

      try {
        const formData = new FormData();
        formData.append('audio', file);

        const response = await fetch('/api/test-predict', {
          method: 'POST',
          body: formData,
        });

        if (!response.ok) {
          const errorData = await response.json();
          console.error(`❌ Failed to process ${file.name}:`, errorData);
          continue;
        }

        const data = await response.json();

        const result: TestResult = {
          filename: file.name,
          vowel: data.vowel,
          confidence: data.confidence,
          probabilities: data.probabilities,
        };

        // ファイル名から正解ラベルを推測
        const match = file.name.match(/^([aeiou])_/);
        if (match) {
          result.trueLabel = match[1];
        }

        newResults.push(result);
        console.log(`✅ ${file.name}: ${result.vowel} (${(result.confidence * 100).toFixed(1)}%)`);
      } catch (err) {
        console.error(`❌ Error processing ${file.name}:`, err);
        setError(`Failed to process ${file.name}`);
      }
    }

    setResults(prev => [...newResults, ...prev]);
    setIsProcessing(false);
  };

  const correctResults = results.filter(r => r.trueLabel && r.vowel === r.trueLabel);
  const labeledResults = results.filter(r => r.trueLabel);
  const accuracy = labeledResults.length > 0
    ? (correctResults.length / labeledResults.length) * 100
    : 0;

  // 母音別の統計
  const vowelStats: Record<string, { total: number; correct: number }> = {};
  labels.forEach(label => {
    vowelStats[label] = { total: 0, correct: 0 };
  });

  labeledResults.forEach(result => {
    if (result.trueLabel) {
      vowelStats[result.trueLabel].total++;
      if (result.vowel === result.trueLabel) {
        vowelStats[result.trueLabel].correct++;
      }
    }
  });

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 p-8">
      <div className="max-w-6xl mx-auto">
        <div className="mb-8">
          <h1 className="text-4xl font-bold text-white mb-2">🧪 ONNX Model Test</h1>
          <p className="text-gray-300">Upload WAV files to test model predictions (Python + ONNX)</p>
        </div>

        {/* ファイルアップロード */}
        <div className="bg-white/10 backdrop-blur-lg rounded-lg p-6 mb-6">
          <div className="flex gap-4 items-center">
            <label className="flex-1">
              <div className={`border-2 border-dashed rounded-lg p-8 text-center cursor-pointer transition ${
                isProcessing
                  ? 'border-gray-600 bg-gray-800/50 cursor-not-allowed'
                  : 'border-blue-400 hover:border-blue-300 hover:bg-blue-500/10'
              }`}>
                <input
                  type="file"
                  accept=".wav"
                  multiple
                  onChange={handleFileUpload}
                  disabled={isProcessing}
                  className="hidden"
                />
                <div className="text-white mb-2">
                  {isProcessing ? '⏳ Processing...' : '📁 Click to upload WAV files'}
                </div>
                <div className="text-sm text-gray-400">
                  Multiple files supported • Expects format: vowel_timestamp.wav
                </div>
              </div>
            </label>
          </div>

          {error && (
            <div className="mt-4 p-4 bg-red-500/20 border border-red-500 rounded text-red-200">
              ❌ {error}
            </div>
          )}
        </div>

        {/* 統計サマリー */}
        {results.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-6">
            {/* 全体統計 */}
            <div className="bg-white/10 backdrop-blur-lg rounded-lg p-6">
              <h2 className="text-xl font-bold text-white mb-4">📊 Overall Statistics</h2>
              <div className="space-y-3">
                <div className="flex justify-between items-center">
                  <span className="text-gray-300">Total Files</span>
                  <span className="text-2xl font-bold text-white">{results.length}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-300">With Labels</span>
                  <span className="text-2xl font-bold text-white">{labeledResults.length}</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-gray-300">Correct</span>
                  <span className="text-2xl font-bold text-green-400">{correctResults.length}</span>
                </div>
                <div className="pt-3 border-t border-white/20">
                  <div className="flex justify-between items-center">
                    <span className="text-gray-300 font-semibold">Accuracy</span>
                    <span className="text-3xl font-bold text-green-400">{accuracy.toFixed(1)}%</span>
                  </div>
                </div>
              </div>
            </div>

            {/* 母音別精度 */}
            <div className="bg-white/10 backdrop-blur-lg rounded-lg p-6">
              <h2 className="text-xl font-bold text-white mb-4">📈 Per-Vowel Accuracy</h2>
              <div className="space-y-3">
                {labels.map(label => {
                  const stats = vowelStats[label];
                  const acc = stats.total > 0 ? (stats.correct / stats.total) * 100 : 0;
                  const barWidth = acc;

                  return (
                    <div key={label}>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-gray-300">'{label}'</span>
                        <span className="text-white font-semibold">
                          {stats.correct}/{stats.total} ({acc.toFixed(0)}%)
                        </span>
                      </div>
                      <div className="bg-gray-700 rounded-full h-2 overflow-hidden">
                        <div
                          className="bg-gradient-to-r from-green-500 to-emerald-500 h-full transition-all duration-500"
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* 結果一覧 */}
        <div className="bg-white/10 backdrop-blur-lg rounded-lg p-6">
          <h2 className="text-2xl font-bold text-white mb-4">🎯 Results</h2>

          {results.length === 0 ? (
            <div className="text-center py-12 text-gray-400">
              No results yet. Upload some WAV files to get started!
            </div>
          ) : (
            <div className="space-y-2 max-h-[600px] overflow-y-auto">
              {results.map((result, idx) => {
                const isCorrect = result.trueLabel && result.vowel === result.trueLabel;
                const hasLabel = !!result.trueLabel;

                return (
                  <div
                    key={idx}
                    className={`p-4 rounded-lg transition ${
                      !hasLabel
                        ? 'bg-gray-700/50'
                        : isCorrect
                        ? 'bg-green-500/20 border border-green-500/50'
                        : 'bg-red-500/20 border border-red-500/50'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-3">
                      <div className="font-mono text-sm text-white">{result.filename}</div>
                      <div className="flex items-center gap-4">
                        {hasLabel && (
                          <div className="text-sm text-gray-300">
                            True: <span className="font-bold text-white">{result.trueLabel}</span>
                          </div>
                        )}
                        <div className="text-white">
                          Pred: <span className="font-bold text-xl text-blue-400">{result.vowel}</span>
                        </div>
                        <div className="text-sm text-gray-300">
                          {(result.confidence * 100).toFixed(1)}%
                        </div>
                        {hasLabel && (
                          <div className="text-2xl">
                            {isCorrect ? '✅' : '❌'}
                          </div>
                        )}
                      </div>
                    </div>

                    {/* 確率分布バー */}
                    <div className="grid grid-cols-5 gap-2">
                      {labels.map(label => {
                        const prob = result.probabilities[label] || 0;
                        const isTopPrediction = label === result.vowel;

                        return (
                          <div key={label}>
                            <div className="text-xs text-gray-400 mb-1 text-center font-semibold">
                              {label}
                            </div>
                            <div className="bg-gray-700 rounded-full h-3 overflow-hidden">
                              <div
                                className={`h-full transition-all ${
                                  isTopPrediction
                                    ? 'bg-gradient-to-r from-blue-500 to-purple-500'
                                    : 'bg-gray-500'
                                }`}
                                style={{ width: `${prob * 100}%` }}
                              />
                            </div>
                            <div className="text-xs text-center mt-1 text-gray-300">
                              {(prob * 100).toFixed(1)}%
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* 使い方ガイド */}
        <div className="mt-6 bg-blue-500/10 border border-blue-500/50 rounded-lg p-4">
          <div className="flex items-start gap-3">
            <div className="text-2xl">💡</div>
            <div className="flex-1">
              <div className="font-semibold text-white mb-1">Tip</div>
              <div className="text-sm text-gray-300">
                Files should be named like <code className="bg-black/30 px-2 py-1 rounded">a_1234567890.wav</code> where
                the first letter is the vowel label. This allows automatic accuracy calculation.
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
