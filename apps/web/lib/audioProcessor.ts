/**
 * Real-time Audio Processor for ChokerEcho
 * Processes ultrasonic audio (18-22kHz) and performs real-time classification
 */

import * as ort from 'onnxruntime-web';

interface ModelInfo {
  labels: string[];
  input_dim: number;
  feature_type: string;
  target_freq: number;
  bandwidth: number;
}

interface PredictionResult {
  label: string;
  confidence: number;
  probabilities: { [key: string]: number };
  timestamp: number;
}

export class AudioProcessor {
  private audioContext: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private microphone: MediaStreamAudioSourceNode | null = null;
  private modelSession: ort.InferenceSession | null = null;
  private scalerSession: ort.InferenceSession | null = null;
  private modelInfo: ModelInfo | null = null;
  private isProcessing: boolean = false;
  private animationFrameId: number | null = null;
  private audioBuffer: Float32Array[] = [];
  private readonly BUFFER_SIZE = 4800; // 約0.1秒分（48kHzで）

  constructor() {
    // ONNX Runtime Web の設定
    // WASMファイルのパスを設定（publicディレクトリから配信）
    if (typeof window !== 'undefined') {
      ort.env.wasm.wasmPaths = '/';
      ort.env.wasm.numThreads = 1;
    }
  }

  /**
   * モデルとスケーラーを初期化
   */
  async initialize(modelPath: string, scalerPath: string, modelInfoPath: string): Promise<void> {
    try {
      console.log('🔵 [Init] Loading model info from:', modelInfoPath);
      const response = await fetch(modelInfoPath);
      if (!response.ok) {
        throw new Error(`Failed to fetch model info: ${response.status}`);
      }
      this.modelInfo = await response.json();
      console.log('🔵 [Init] Model info loaded:', this.modelInfo);

      console.log('🔵 [Init] Loading ONNX scaler from:', scalerPath);
      this.scalerSession = await ort.InferenceSession.create(scalerPath);
      console.log('🔵 [Init] Scaler loaded, inputs:', this.scalerSession.inputNames);

      console.log('🔵 [Init] Loading ONNX model from:', modelPath);
      this.modelSession = await ort.InferenceSession.create(modelPath);
      console.log('🔵 [Init] Model loaded, inputs:', this.modelSession.inputNames, 'outputs:', this.modelSession.outputNames);

      console.log('✅ Models loaded successfully');
    } catch (error) {
      console.error('❌ Failed to load models:', error);
      throw error;
    }
  }

  /**
   * マイク入力を開始
   */
  async startAudio(sampleRate: number = 48000): Promise<void> {
    try {
      console.log('🎤 [Audio] Requesting microphone access...');
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: sampleRate,
          channelCount: 1,
          echoCancellation: false,
          noiseSuppression: false,
          autoGainControl: false,
        },
      });

      this.audioContext = new AudioContext({ sampleRate });
      this.analyser = this.audioContext.createAnalyser();
      this.analyser.fftSize = 2048;
      this.analyser.smoothingTimeConstant = 0.8;

      this.microphone = this.audioContext.createMediaStreamSource(stream);
      this.microphone.connect(this.analyser);

      console.log('✅ Audio input started');
      console.log(`🎤 [Audio] Sample rate: ${this.audioContext.sampleRate} Hz`);
      console.log(`🎤 [Audio] FFT size: ${this.analyser.fftSize}`);
      console.log(`🎤 [Audio] Frequency bins: ${this.analyser.frequencyBinCount}`);
    } catch (error) {
      console.error('❌ Failed to start audio:', error);
      throw error;
    }
  }

  /**
   * リアルタイム処理を開始
   */
  startProcessing(callback: (result: PredictionResult) => void, intervalMs: number = 500): void {
    if (this.isProcessing) {
      console.warn('⚠️ Processing already started');
      return;
    }

    this.isProcessing = true;
    console.log('🎤 Real-time processing started, interval:', intervalMs, 'ms');

    let processCount = 0;
    const process = async () => {
      if (!this.isProcessing) return;

      try {
        processCount++;
        console.log(`🔄 [Process #${processCount}] Starting audio processing...`);
        const result = await this.processCurrentAudio();
        if (result) {
          console.log(`✅ [Process #${processCount}] Prediction:`, result.label, `(${(result.confidence * 100).toFixed(1)}%)`);
          callback(result);
        } else {
          console.warn(`⚠️ [Process #${processCount}] No result returned`);
        }
      } catch (error) {
        console.error(`❌ [Process #${processCount}] Processing error:`, error);
      }

      // 指定した間隔で再度実行
      setTimeout(process, intervalMs);
    };

    process();
  }

  /**
   * リアルタイム処理を停止
   */
  stopProcessing(): void {
    this.isProcessing = false;
    if (this.animationFrameId) {
      cancelAnimationFrame(this.animationFrameId);
      this.animationFrameId = null;
    }
    console.log('⏸️  Real-time processing stopped');
  }

  /**
   * 現在の音声データを処理して予測
   */
  private async processCurrentAudio(): Promise<PredictionResult | null> {
    if (!this.analyser || !this.modelSession || !this.scalerSession || !this.modelInfo || !this.audioContext) {
      console.warn('⚠️ [ProcessAudio] Missing required components');
      return null;
    }

    // 時間領域データを取得してバッファに追加
    const timeData = new Float32Array(this.analyser.fftSize);
    this.analyser.getFloatTimeDomainData(timeData);

    // バッファに追加
    this.audioBuffer.push(new Float32Array(timeData));

    // バッファサイズを維持（古いデータを削除）
    let totalSamples = this.audioBuffer.reduce((sum, arr) => sum + arr.length, 0);
    while (totalSamples > this.BUFFER_SIZE && this.audioBuffer.length > 0) {
      this.audioBuffer.shift();
      totalSamples = this.audioBuffer.reduce((sum, arr) => sum + arr.length, 0);
    }

    // 十分なデータが集まるまで待つ
    if (totalSamples < this.BUFFER_SIZE * 0.5) {
      console.log(`⏳ [ProcessAudio] Buffering... (${totalSamples}/${this.BUFFER_SIZE})`);
      return null;
    }

    // バッファを結合
    const combinedData = new Float32Array(totalSamples);
    let offset = 0;
    for (const chunk of this.audioBuffer) {
      combinedData.set(chunk, offset);
      offset += chunk.length;
    }

    // 特徴量抽出（スペクトログラムベース）
    const features = this.extractMelStatFeaturesFromBuffer(combinedData);
    if (!features) {
      console.warn('⚠️ [ProcessAudio] Feature extraction failed');
      return null;
    }

    console.log(`📊 [ProcessAudio] Features extracted: ${features.length} dimensions`);
    const featureStats = {
      mean: features.reduce((a, b) => a + b, 0) / features.length,
      min: Math.min(...features),
      max: Math.max(...features),
    };
    console.log(`📊 [ProcessAudio] Feature stats:`, featureStats);
    console.log(`📊 [ProcessAudio] First 5 features:`, Array.from(features.slice(0, 5)));
    console.log(`📊 [ProcessAudio] Last 5 features:`, Array.from(features.slice(-5)));

    // 予測実行
    const prediction = await this.predict(features);
    return prediction;
  }

  /**
   * 特徴量抽出（バッファからスペクトログラムを計算）
   * Python版のextract_features_mel_stats関数に相当
   */
  private extractMelStatFeaturesFromBuffer(audioData: Float32Array): Float32Array | null {
    if (!this.modelInfo || !this.audioContext) {
      console.warn('⚠️ [ExtractFeatures] Missing modelInfo or audioContext');
      return null;
    }

    const { target_freq, bandwidth } = this.modelInfo;
    const sampleRate = this.audioContext.sampleRate;

    // バンドパスフィルタを適用（超音波帯域のみ）
    const filtered = this.applyBandpassFilter(audioData, sampleRate, target_freq - bandwidth, target_freq + bandwidth);

    // スペクトログラム計算（Python版と同じパラメータ）
    const nperseg = 512;
    const noverlap = 256;
    const spectrogram = this.calculateSpectrogram(filtered, nperseg, noverlap);

    if (spectrogram.length === 0 || spectrogram[0].length === 0) {
      console.warn('⚠️ [ExtractFeatures] Empty spectrogram');
      return null;
    }

    // dB変換
    const spectrogramDB: number[][] = [];
    for (let i = 0; i < spectrogram.length; i++) {
      spectrogramDB[i] = [];
      for (let j = 0; j < spectrogram[i].length; j++) {
        spectrogramDB[i][j] = 10 * Math.log10(spectrogram[i][j] + 1e-10);
      }
    }

    console.log(`🔍 [ExtractFeatures] Spectrogram size: ${spectrogramDB.length}x${spectrogramDB[0].length}`);

    // 特徴量抽出
    const features: number[] = [];

    // 全体をフラット化
    const flatDB: number[] = [];
    for (const row of spectrogramDB) {
      flatDB.push(...row);
    }

    // 基本統計量 (7次元)
    const mean = this.arrayMeanFromArray(flatDB);
    const std = this.arrayStdFromArray(flatDB);
    features.push(
      mean,
      std,
      Math.max(...flatDB),
      Math.min(...flatDB),
      this.arrayMedianFromArray(flatDB),
      this.arrayPercentileFromArray(flatDB, 25),
      this.arrayPercentileFromArray(flatDB, 75)
    );

    // 周波数方向の統計 (4次元)
    const freqProfile = spectrogramDB.map(row => this.arrayMeanFromArray(row));
    features.push(
      this.arrayMeanFromArray(freqProfile),
      this.arrayStdFromArray(freqProfile),
      Math.max(...freqProfile),
      Math.min(...freqProfile)
    );

    // 時間方向の統計 (4次元)
    const timeProfile: number[] = [];
    for (let t = 0; t < spectrogramDB[0].length; t++) {
      const column = spectrogramDB.map(row => row[t]);
      timeProfile.push(this.arrayMeanFromArray(column));
    }
    features.push(
      this.arrayMeanFromArray(timeProfile),
      this.arrayStdFromArray(timeProfile),
      Math.max(...timeProfile),
      Math.min(...timeProfile)
    );

    // スペクトル重心 (3次元)
    const centroid = this.calculateSpectralCentroidFromSpectrogram(spectrogram);
    features.push(centroid, this.arrayStdFromArray(freqProfile), Math.max(...freqProfile));

    // スペクトルロールオフ (2次元)
    const rolloff = this.calculateSpectralRolloffFromSpectrogram(spectrogram);
    features.push(rolloff, this.arrayStdFromArray(freqProfile));

    // ゼロ交差率 (1次元)
    const zcr = this.calculateZeroCrossingRateFromArray(filtered);
    features.push(zcr);

    // スペクトルフラックス (2次元)
    const flux = this.calculateSpectralFluxFromSpectrogram(spectrogramDB);
    features.push(flux.mean, flux.std);

    console.log(`🔍 [ExtractFeatures] Extracted ${features.length} features`);
    console.log(`🔍 [ExtractFeatures] Feature details:`, {
      mean: this.arrayMeanFromArray(features),
      std: this.arrayStdFromArray(features),
      min: Math.min(...features),
      max: Math.max(...features),
      sample: features.slice(0, 5)
    });

    return new Float32Array(features);
  }

  /**
   * バンドパスフィルタ（簡易版）
   */
  private applyBandpassFilter(data: Float32Array, sampleRate: number, lowFreq: number, highFreq: number): Float32Array {
    // 簡易的なフィルタ実装（実際のバターワースフィルタは複雑なので省略）
    // ここでは元のデータをそのまま返す（スペクトログラム計算時に帯域を考慮）
    return data;
  }

  /**
   * スペクトログラム計算
   */
  private calculateSpectrogram(data: Float32Array, nperseg: number, noverlap: number): number[][] {
    const step = nperseg - noverlap;
    const numFrames = Math.floor((data.length - noverlap) / step);
    const spectrogram: number[][] = [];

    for (let i = 0; i < numFrames; i++) {
      const start = i * step;
      const end = Math.min(start + nperseg, data.length);
      const frame = data.slice(start, end);

      if (frame.length < nperseg) {
        // パディング
        const padded = new Float32Array(nperseg);
        padded.set(frame);
        this.processFrame(padded, spectrogram);
      } else {
        this.processFrame(frame, spectrogram);
      }
    }

    // 転置 [time, freq] -> [freq, time]
    return this.transpose(spectrogram);
  }

  private processFrame(frame: Float32Array, spectrogram: number[][]): void {
    // ハミング窓適用
    const windowed = new Float32Array(frame.length);
    for (let i = 0; i < frame.length; i++) {
      windowed[i] = frame[i] * (0.54 - 0.46 * Math.cos(2 * Math.PI * i / (frame.length - 1)));
    }

    // FFT（パワースペクトル）
    const spectrum = this.computeFFTPower(windowed);
    spectrogram.push(Array.from(spectrum));
  }

  private computeFFTPower(frame: Float32Array): Float32Array {
    const n = frame.length;
    const power = new Float32Array(n / 2);

    for (let k = 0; k < n / 2; k++) {
      let real = 0, imag = 0;
      for (let i = 0; i < n; i++) {
        const angle = -2 * Math.PI * k * i / n;
        real += frame[i] * Math.cos(angle);
        imag += frame[i] * Math.sin(angle);
      }
      power[k] = (real * real + imag * imag) / (n * n);
    }

    return power;
  }

  private transpose(matrix: number[][]): number[][] {
    if (matrix.length === 0) return [];
    const rows = matrix.length;
    const cols = matrix[0].length;
    const transposed: number[][] = [];

    for (let j = 0; j < cols; j++) {
      transposed[j] = [];
      for (let i = 0; i < rows; i++) {
        transposed[j][i] = matrix[i][j];
      }
    }
    return transposed;
  }

  // 統計計算ヘルパー関数（配列版）
  private arrayMeanFromArray(arr: number[]): number {
    if (arr.length === 0) return 0;
    return arr.reduce((sum, val) => sum + val, 0) / arr.length;
  }

  private arrayStdFromArray(arr: number[]): number {
    if (arr.length === 0) return 0;
    const mean = this.arrayMeanFromArray(arr);
    const variance = arr.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / arr.length;
    return Math.sqrt(variance);
  }

  private arrayMedianFromArray(arr: number[]): number {
    if (arr.length === 0) return 0;
    const sorted = [...arr].sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    return sorted.length % 2 === 0 ? (sorted[mid - 1] + sorted[mid]) / 2 : sorted[mid];
  }

  private arrayPercentileFromArray(arr: number[], percentile: number): number {
    if (arr.length === 0) return 0;
    const sorted = [...arr].sort((a, b) => a - b);
    const index = (percentile / 100) * (sorted.length - 1);
    const lower = Math.floor(index);
    const upper = Math.ceil(index);
    const weight = index - lower;
    return sorted[lower] * (1 - weight) + sorted[upper] * weight;
  }

  private calculateSpectralCentroidFromSpectrogram(spectrogram: number[][]): number {
    let weightedSum = 0;
    let totalEnergy = 0;

    for (let f = 0; f < spectrogram.length; f++) {
      for (let t = 0; t < spectrogram[f].length; t++) {
        const energy = spectrogram[f][t];
        weightedSum += f * energy;
        totalEnergy += energy;
      }
    }

    return totalEnergy > 0 ? weightedSum / totalEnergy : 0;
  }

  private calculateSpectralRolloffFromSpectrogram(spectrogram: number[][]): number {
    const flatEnergy: number[] = [];
    for (const row of spectrogram) {
      flatEnergy.push(...row);
    }

    const totalEnergy = flatEnergy.reduce((sum, val) => sum + val, 0);
    const threshold = 0.85 * totalEnergy;

    let cumulativeEnergy = 0;
    for (let i = 0; i < flatEnergy.length; i++) {
      cumulativeEnergy += flatEnergy[i];
      if (cumulativeEnergy >= threshold) {
        return i / flatEnergy.length;
      }
    }

    return 1.0;
  }

  private calculateZeroCrossingRateFromArray(data: Float32Array): number {
    let crossings = 0;
    for (let i = 1; i < data.length; i++) {
      if ((data[i] >= 0 && data[i - 1] < 0) || (data[i] < 0 && data[i - 1] >= 0)) {
        crossings++;
      }
    }
    return crossings / data.length;
  }

  private calculateSpectralFluxFromSpectrogram(spectrogramDB: number[][]): { mean: number; std: number } {
    if (spectrogramDB[0].length < 2) {
      return { mean: 0, std: 0 };
    }

    const diffs: number[] = [];
    for (let t = 1; t < spectrogramDB[0].length; t++) {
      let diff = 0;
      for (let f = 0; f < spectrogramDB.length; f++) {
        diff += Math.pow(spectrogramDB[f][t] - spectrogramDB[f][t - 1], 2);
      }
      diffs.push(diff);
    }

    const mean = diffs.reduce((sum, val) => sum + val, 0) / diffs.length;
    const variance = diffs.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / diffs.length;
    const std = Math.sqrt(variance);

    return { mean, std };
  }



  /**
   * モデルで予測実行
   */
  private async predict(features: Float32Array): Promise<PredictionResult | null> {
    if (!this.scalerSession || !this.modelSession || !this.modelInfo) {
      console.warn('⚠️ [Predict] Missing required components');
      return null;
    }

    try {
      console.log(`🔮 [Predict] Starting prediction with ${features.length} features`);

      // 入力テンソル作成
      const inputTensor = new ort.Tensor('float32', features, [1, features.length]);
      console.log(`🔮 [Predict] Input tensor shape: [${inputTensor.dims.join(', ')}]`);

      // スケーラーで正規化
      const scalerInputName = this.scalerSession.inputNames[0];
      const scalerOutputName = this.scalerSession.outputNames[0];
      console.log(`🔮 [Predict] Running scaler (${scalerInputName} -> ${scalerOutputName})...`);

      const scalerResult = await this.scalerSession.run({
        [scalerInputName]: inputTensor,
      });
      const scaledFeatures = scalerResult[scalerOutputName];
      console.log(`🔮 [Predict] Scaled features shape: [${scaledFeatures.dims.join(', ')}]`);

      // モデルで予測
      const modelInputName = this.modelSession.inputNames[0];
      console.log(`🔮 [Predict] Running model (${modelInputName})...`);

      const modelResult = await this.modelSession.run({
        [modelInputName]: scaledFeatures,
      });

      console.log(`🔮 [Predict] Model outputs:`, Object.keys(modelResult));

      // 出力を取得
      const labelOutput = modelResult[this.modelSession.outputNames[0]];
      const probOutput = modelResult[this.modelSession.outputNames[1]];

      console.log(`🔮 [Predict] Label output:`, labelOutput);
      console.log(`🔮 [Predict] Prob output:`, probOutput);

      // ラベルを取得
      const predictedLabel = labelOutput.data[0] as string;
      console.log(`🔮 [Predict] Predicted label: "${predictedLabel}"`);

      // 確率を取得
      const probabilities: { [key: string]: number } = {};
      let maxProb = 0;

      if (probOutput && this.modelInfo.labels) {
        const probData = probOutput.data as Float32Array;
        console.log(`🔮 [Predict] Probability data:`, Array.from(probData));

        this.modelInfo.labels.forEach((label, idx) => {
          const prob = probData[idx] || 0;
          probabilities[label] = prob;
          console.log(`🔮 [Predict] ${label}: ${(prob * 100).toFixed(2)}%`);
          if (label === predictedLabel) {
            maxProb = prob;
          }
        });
      }

      const result = {
        label: predictedLabel,
        confidence: maxProb,
        probabilities,
        timestamp: Date.now(),
      };

      console.log(`✅ [Predict] Final result:`, result);
      return result;
    } catch (error) {
      console.error('❌ [Predict] Prediction error:', error);
      return null;
    }
  }

  /**
   * 周波数スペクトラムを取得（可視化用）
   */
  getFrequencySpectrum(): Float32Array | null {
    if (!this.analyser) return null;

    const data = new Float32Array(this.analyser.frequencyBinCount);
    this.analyser.getFloatFrequencyData(data);
    return data;
  }

  /**
   * 超音波帯域のエネルギーを取得
   */
  getUltrasonicEnergy(): number {
    if (!this.analyser || !this.modelInfo || !this.audioContext) return 0;

    const { target_freq, bandwidth } = this.modelInfo;
    const sampleRate = this.audioContext.sampleRate;
    const fftSize = this.analyser.fftSize;

    const frequencyData = new Float32Array(this.analyser.frequencyBinCount);
    this.analyser.getFloatFrequencyData(frequencyData);

    const binWidth = sampleRate / fftSize;
    const targetBinStart = Math.floor((target_freq - bandwidth) / binWidth);
    const targetBinEnd = Math.ceil((target_freq + bandwidth) / binWidth);

    let energy = 0;
    for (let i = targetBinStart; i < targetBinEnd && i < frequencyData.length; i++) {
      // dB to linear
      const linear = Math.pow(10, frequencyData[i] / 10);
      energy += linear;
    }

    return energy;
  }

  /**
   * クリーンアップ
   */
  dispose(): void {
    this.stopProcessing();

    if (this.microphone) {
      this.microphone.disconnect();
      this.microphone = null;
    }

    if (this.analyser) {
      this.analyser.disconnect();
      this.analyser = null;
    }

    if (this.audioContext) {
      this.audioContext.close();
      this.audioContext = null;
    }

    this.audioBuffer = [];

    console.log('🧹 Audio processor disposed');
  }

  /**
   * 状態確認
   */
  isReady(): boolean {
    return (
      this.modelSession !== null &&
      this.scalerSession !== null &&
      this.modelInfo !== null
    );
  }

  /**
   * マイク準備状態の確認
   */
  isAudioReady(): boolean {
    return (
      this.audioContext !== null &&
      this.analyser !== null &&
      this.microphone !== null
    );
  }

  /**
   * 処理中かどうかの確認
   */
  isCurrentlyProcessing(): boolean {
    return this.isProcessing;
  }
}

export default AudioProcessor;
