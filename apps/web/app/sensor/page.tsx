"use client";

import { useState, useRef, useCallback, useEffect } from "react";

interface RecordingConfig {
  recordingDuration: number; // ms
  cooldownDuration: number; // ms
  burstCount: number;
  autoAdvanceLabel: boolean;
  sequentialMode: boolean;
  labelDelay: number; // ms between labels in sequential mode
  sequenceLabels: string[]; // labels to cycle through
}

export default function SensorPage() {
  const [label, setLabel] = useState("a");
  const [status, setStatus] = useState("Ready to record");
  const [isRunning, setIsRunning] = useState(false);
  const [recordingState, setRecordingState] = useState<
    "idle" | "recording" | "uploading" | "cooldown"
  >("idle");
  const [uploadCount, setUploadCount] = useState(0);
  const [mounted, setMounted] = useState(false);
  const [recordingProgress, setRecordingProgress] = useState(0);
  const [burstProgress, setBurstProgress] = useState({ current: 0, total: 0 });
  const [sequenceProgress, setSequenceProgress] = useState<{
    labelIndex: number;
    totalLabels: number;
  } | null>(null);
  const [labelCountdown, setLabelCountdown] = useState<{
    seconds: number;
    nextLabel: string;
    nextLabelId: string;
  } | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [config, setConfig] = useState<RecordingConfig>({
    recordingDuration: 1000,
    cooldownDuration: 300,
    burstCount: 10,
    autoAdvanceLabel: false,
    sequentialMode: false,
    labelDelay: 4000,
    sequenceLabels: ["a", "i", "u", "e", "o"],
  });

  const audioCtxRef = useRef<AudioContext | null>(null);
  const oscillatorRef = useRef<OscillatorNode | null>(null);
  const isRunningRef = useRef(false);
  const labelRef = useRef(label);
  const heartbeatIntervalRef = useRef<NodeJS.Timeout | null>(null);

  const labels = [
    { id: "a", display: "あ", color: "from-blue-500 to-cyan-500" },
    { id: "i", display: "い", color: "from-purple-500 to-pink-500" },
    { id: "u", display: "う", color: "from-orange-500 to-red-500" },
    { id: "e", display: "え", color: "from-green-500 to-emerald-500" },
    { id: "o", display: "お", color: "from-yellow-500 to-amber-500" },
    { id: "ka", display: "か", color: "from-red-500 to-pink-500" },
    { id: "sa", display: "さ", color: "from-cyan-500 to-blue-500" },
    { id: "ta", display: "た", color: "from-green-500 to-teal-500" },
    { id: "na", display: "な", color: "from-indigo-500 to-purple-500" },
    { id: "ha", display: "は", color: "from-pink-500 to-rose-500" },
    { id: "ma", display: "ま", color: "from-amber-500 to-orange-500" },
    { id: "ya", display: "や", color: "from-lime-500 to-green-500" },
    { id: "ra", display: "ら", color: "from-violet-500 to-purple-500" },
    { id: "wa", display: "わ", color: "from-sky-500 to-blue-500" },
    { id: "n", display: "ん", color: "from-slate-500 to-gray-500" },
  ];

  // Broadcast sensor state to server
  const broadcastSensorState = useCallback(async (type: string, data?: any) => {
    try {
      await fetch("/api/sensor", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ type, data }),
      });
    } catch (e) {
      console.error("Failed to broadcast sensor state:", e);
    }
  }, []);

  useEffect(() => {
    setMounted(true);
    // Load saved config
    const saved = localStorage.getItem("recordingConfig");
    if (saved) {
      try {
        setConfig(JSON.parse(saved));
      } catch {}
    }

    // Notify server that sensor is connected
    broadcastSensorState("connect");

    // Start heartbeat
    heartbeatIntervalRef.current = setInterval(() => {
      broadcastSensorState("heartbeat", { status: status });
    }, 2000);

    // Cleanup on unmount
    return () => {
      broadcastSensorState("disconnect");
      if (heartbeatIntervalRef.current) {
        clearInterval(heartbeatIntervalRef.current);
      }
    };
  }, []);

  useEffect(() => {
    labelRef.current = label;
    if (mounted) {
      broadcastSensorState("label_change", { label });
    }
  }, [label, mounted, broadcastSensorState]);

  // Save config and broadcast changes
  useEffect(() => {
    if (mounted) {
      localStorage.setItem("recordingConfig", JSON.stringify(config));
      broadcastSensorState("config_change", { config });
    }
  }, [config, mounted, broadcastSensorState]);

  const broadcastStatus = useCallback(
    async (type: "start" | "progress" | "stop", progress?: number) => {
      try {
        await fetch("/api/recording", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            type,
            label: labelRef.current,
            progress,
          }),
        });
      } catch (e) {
        console.error("Failed to broadcast status:", e);
      }
    },
    [],
  );

  const initAudio = useCallback(async () => {
    if (!audioCtxRef.current) {
      audioCtxRef.current = new (
        window.AudioContext ||
        (window as unknown as { webkitAudioContext: typeof AudioContext })
          .webkitAudioContext
      )();
    }
    if (audioCtxRef.current.state === "suspended") {
      await audioCtxRef.current.resume();
    }
  }, []);

  const startSonar = useCallback(() => {
    if (!audioCtxRef.current) return;

    oscillatorRef.current = audioCtxRef.current.createOscillator();
    oscillatorRef.current.type = "sine";
    oscillatorRef.current.frequency.value = 20000;
    const gain = audioCtxRef.current.createGain();
    gain.gain.value = 1.0;
    oscillatorRef.current.connect(gain);
    gain.connect(audioCtxRef.current.destination);
    oscillatorRef.current.start();
  }, []);

  const writeString = (view: DataView, offset: number, str: string) => {
    for (let i = 0; i < str.length; i++) {
      view.setUint8(offset + i, str.charCodeAt(i));
    }
  };

  const exportWAV = useCallback(
    (chunks: Float32Array[], sampleRate: number): Blob => {
      const totalLength = chunks.reduce((acc, chunk) => acc + chunk.length, 0);
      const result = new Float32Array(totalLength);
      let offset = 0;
      for (const chunk of chunks) {
        result.set(chunk, offset);
        offset += chunk.length;
      }

      const buffer = new ArrayBuffer(44 + result.length * 2);
      const view = new DataView(buffer);

      writeString(view, 0, "RIFF");
      view.setUint32(4, 36 + result.length * 2, true);
      writeString(view, 8, "WAVE");
      writeString(view, 12, "fmt ");
      view.setUint32(16, 16, true);
      view.setUint16(20, 1, true);
      view.setUint16(22, 1, true);
      view.setUint32(24, sampleRate, true);
      view.setUint32(28, sampleRate * 2, true);
      view.setUint16(32, 2, true);
      view.setUint16(34, 16, true);
      writeString(view, 36, "data");
      view.setUint32(40, result.length * 2, true);

      let pcmOffset = 44;
      for (let i = 0; i < result.length; i++) {
        let s = Math.max(-1, Math.min(1, result[i]));
        s = s < 0 ? s * 0x8000 : s * 0x7fff;
        view.setInt16(pcmOffset, s, true);
        pcmOffset += 2;
      }

      return new Blob([view], { type: "audio/wav" });
    },
    [],
  );

  const recordAndUpload = useCallback(
    (durationMs: number, currentLabel: string): Promise<void> => {
      return new Promise(async (resolve) => {
        if (!audioCtxRef.current) {
          resolve();
          return;
        }

        await broadcastStatus("start");

        const stream = await navigator.mediaDevices.getUserMedia({
          audio: {
            echoCancellation: false,
            noiseSuppression: false,
            autoGainControl: false,
          },
        });

        const source = audioCtxRef.current.createMediaStreamSource(stream);
        const processor = audioCtxRef.current.createScriptProcessor(4096, 1, 1);

        const chunks: Float32Array[] = [];
        const startTime = Date.now();

        processor.onaudioprocess = (e) => {
          const input = e.inputBuffer.getChannelData(0);
          chunks.push(new Float32Array(input));

          const elapsed = Date.now() - startTime;
          const progress = Math.min(100, (elapsed / durationMs) * 100);
          setRecordingProgress(progress);

          if (Math.floor(progress / 10) > Math.floor((progress - 5) / 10)) {
            broadcastStatus("progress", progress);
            broadcastSensorState("sample_progress", { progress });
          }
        };

        source.connect(processor);
        processor.connect(audioCtxRef.current.destination);

        setTimeout(async () => {
          source.disconnect();
          processor.disconnect();
          stream.getTracks().forEach((t) => t.stop());

          setRecordingState("uploading");
          setStatus("Uploading...");
          setRecordingProgress(100);
          broadcastSensorState("sample_complete");

          const wavBlob = exportWAV(chunks, audioCtxRef.current!.sampleRate);

          const formData = new FormData();
          formData.append("file", wavBlob);
          formData.append("label", currentLabel);

          try {
            await fetch("/api/upload", { method: "POST", body: formData });
            setUploadCount((prev) => prev + 1);
          } catch (e) {
            console.error(e);
          }

          resolve();
        }, durationMs);
      });
    },
    [exportWAV, broadcastStatus, broadcastSensorState],
  );

  const advanceLabel = useCallback(() => {
    const currentIndex = labels.findIndex((l) => l.id === labelRef.current);
    const nextIndex = (currentIndex + 1) % labels.length;
    const nextLabel = labels[nextIndex].id;
    setLabel(nextLabel);
    labelRef.current = nextLabel;
  }, [labels]);

  // Run one burst (N samples) for a given label
  const runBurst = useCallback(
    async (burstLabel: string, totalBursts: number) => {
      setBurstProgress({ current: 0, total: totalBursts });
      await broadcastSensorState("burst_start", { total: totalBursts });

      for (let i = 0; i < totalBursts && isRunningRef.current; i++) {
        setBurstProgress({ current: i + 1, total: totalBursts });
        setRecordingState("recording");
        setStatus(`[${burstLabel.toUpperCase()}] ${i + 1}/${totalBursts}`);
        setRecordingProgress(0);
        await broadcastSensorState("sample_start", {
          label: burstLabel,
          index: i + 1,
          total: totalBursts,
        });
        await recordAndUpload(config.recordingDuration, burstLabel);

        if (i < totalBursts - 1 && isRunningRef.current) {
          setRecordingState("cooldown");
          setStatus(`次まで ${config.cooldownDuration}ms...`);
          setRecordingProgress(0);
          await new Promise((r) => setTimeout(r, config.cooldownDuration));
        }
      }
      await broadcastSensorState("burst_complete");
    },
    [recordAndUpload, config, broadcastSensorState],
  );

  const startBurstRecording = useCallback(async () => {
    if (isRunningRef.current) return;

    await initAudio();
    startSonar();
    setIsRunning(true);
    isRunningRef.current = true;

    if (config.sequentialMode) {
      // ── Sequential mode: cycle through all selected labels ──
      const targets = config.sequenceLabels;
      setSequenceProgress({ labelIndex: 0, totalLabels: targets.length });

      for (let li = 0; li < targets.length && isRunningRef.current; li++) {
        const seqLabel = targets[li];
        const seqDisplay =
          labels.find((l) => l.id === seqLabel)?.display ?? seqLabel;

        // Countdown between labels
        if (li > 0 && isRunningRef.current) {
          const countSecs = Math.max(1, Math.round(config.labelDelay / 1000));
          for (let c = countSecs; c > 0 && isRunningRef.current; c--) {
            setLabelCountdown({
              seconds: c,
              nextLabel: seqDisplay,
              nextLabelId: seqLabel,
            });
            await new Promise((r) => setTimeout(r, 1000));
          }
          setLabelCountdown(null);
        }

        if (!isRunningRef.current) break;

        // Switch label & update progress
        setLabel(seqLabel);
        labelRef.current = seqLabel;
        setSequenceProgress({ labelIndex: li, totalLabels: targets.length });
        await broadcastSensorState("label_change", { label: seqLabel });

        await runBurst(seqLabel, config.burstCount);
      }

      setSequenceProgress(null);
      setStatus("Sequence complete! 🎉");
    } else {
      // ── Normal single-label burst ──
      await runBurst(labelRef.current, config.burstCount);

      if (config.autoAdvanceLabel && isRunningRef.current) {
        advanceLabel();
      }
      setStatus("Burst complete!");
    }

    // Reset
    isRunningRef.current = false;
    setIsRunning(false);
    setRecordingState("idle");
    setRecordingProgress(0);
    setBurstProgress({ current: 0, total: 0 });
    setLabelCountdown(null);

    await broadcastStatus("stop");
    if (oscillatorRef.current) {
      oscillatorRef.current.stop();
      oscillatorRef.current = null;
    }
  }, [
    initAudio,
    startSonar,
    runBurst,
    config,
    labels,
    advanceLabel,
    broadcastStatus,
    broadcastSensorState,
  ]);

  const stopRecording = useCallback(async () => {
    isRunningRef.current = false;
    setIsRunning(false);
    setRecordingState("idle");
    setStatus("Stopped");
    setRecordingProgress(0);
    setBurstProgress({ current: 0, total: 0 });
    setSequenceProgress(null);
    setLabelCountdown(null);

    await broadcastStatus("stop");
    await broadcastSensorState("burst_complete");
    await broadcastSensorState("status_update", {
      status: "Stopped by user",
      recordingState: "idle",
    });

    if (oscillatorRef.current) {
      oscillatorRef.current.stop();
      oscillatorRef.current = null;
    }
  }, [broadcastStatus, broadcastSensorState]);

  if (!mounted) return null;

  const estimatedTime =
    ((config.recordingDuration + config.cooldownDuration) * config.burstCount) /
    1000;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 relative overflow-hidden">
      {/* Background effects */}
      <div className="absolute inset-0 overflow-hidden">
        <div
          className={`absolute top-20 -right-20 w-64 h-64 rounded-full blur-3xl transition-all duration-500 ${
            recordingState === "recording"
              ? "bg-red-500/40 scale-125 animate-pulse"
              : "bg-blue-500/20"
          }`}
        />
        <div
          className={`absolute bottom-20 -left-20 w-64 h-64 rounded-full blur-3xl transition-all duration-500 ${
            recordingState === "recording"
              ? "bg-orange-500/30 animate-pulse"
              : "bg-purple-500/20"
          }`}
        />
      </div>

      {/* Main content */}
      <div className="relative z-10 min-h-screen flex flex-col p-4 pt-8 pb-6">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-2xl font-bold bg-gradient-to-r from-white to-slate-400 bg-clip-text text-transparent">
              ChokerEcho
            </h1>
            <p className="text-slate-500 text-xs">Burst Recording Mode</p>
          </div>
          <button
            onClick={() => setShowSettings(!showSettings)}
            className={`p-3 rounded-xl transition-all ${
              showSettings
                ? "bg-blue-500/20 text-blue-400"
                : "bg-white/5 text-slate-400"
            }`}
          >
            <svg
              className="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"
              />
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"
              />
            </svg>
          </button>
        </div>

        {/* Settings Panel */}
        {showSettings && (
          <div className="mb-6 p-4 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm animate-fade-in">
            <h3 className="text-sm font-medium text-slate-300 mb-4">
              Recording Settings
            </h3>

            <div className="space-y-4">
              {/* Recording Duration */}
              <div>
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Recording Duration</span>
                  <span className="text-white font-medium">
                    {config.recordingDuration}ms
                  </span>
                </div>
                <input
                  type="range"
                  min="300"
                  max="3000"
                  step="100"
                  value={config.recordingDuration}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      recordingDuration: Number(e.target.value),
                    })
                  }
                  className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-blue-500"
                  disabled={isRunning}
                />
              </div>

              {/* Cooldown */}
              <div>
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Cooldown</span>
                  <span className="text-white font-medium">
                    {config.cooldownDuration}ms
                  </span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="2000"
                  step="100"
                  value={config.cooldownDuration}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      cooldownDuration: Number(e.target.value),
                    })
                  }
                  className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-blue-500"
                  disabled={isRunning}
                />
              </div>

              {/* Burst Count */}
              <div>
                <div className="flex justify-between text-xs text-slate-400 mb-1">
                  <span>Burst Count</span>
                  <span className="text-white font-medium">
                    {config.burstCount} samples
                  </span>
                </div>
                <input
                  type="range"
                  min="1"
                  max="50"
                  step="1"
                  value={config.burstCount}
                  onChange={(e) =>
                    setConfig({ ...config, burstCount: Number(e.target.value) })
                  }
                  className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-blue-500"
                  disabled={isRunning}
                />
              </div>

              {/* Sequential Mode */}
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs text-slate-300 font-medium">
                    Sequential Mode
                  </span>
                  <p className="text-xs text-slate-500">
                    全ラベルを自動で順番に録音
                  </p>
                </div>
                <button
                  onClick={() =>
                    setConfig({
                      ...config,
                      sequentialMode: !config.sequentialMode,
                    })
                  }
                  disabled={isRunning}
                  className={`w-12 h-6 rounded-full transition-all ${
                    config.sequentialMode ? "bg-green-500" : "bg-white/10"
                  }`}
                >
                  <div
                    className={`w-5 h-5 rounded-full bg-white shadow transition-transform ${
                      config.sequentialMode
                        ? "translate-x-6"
                        : "translate-x-0.5"
                    }`}
                  />
                </button>
              </div>

              {/* Sequence Labels */}
              {config.sequentialMode && (
                <div>
                  <div className="text-xs text-slate-400 mb-2">
                    録音するラベル
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {labels
                      .filter((l) => ["a", "i", "u", "e", "o"].includes(l.id))
                      .map((l) => (
                        <button
                          key={l.id}
                          disabled={isRunning}
                          onClick={() => {
                            const cur = config.sequenceLabels;
                            const next = cur.includes(l.id)
                              ? cur.filter((x) => x !== l.id)
                              : [...cur, l.id];
                            setConfig({
                              ...config,
                              sequenceLabels: next.length ? next : cur,
                            });
                          }}
                          className={`px-3 py-1 rounded-lg text-sm font-bold transition-all ${
                            config.sequenceLabels.includes(l.id)
                              ? `bg-gradient-to-br ${l.color} text-white`
                              : "bg-white/5 text-slate-500"
                          }`}
                        >
                          {l.display}
                        </button>
                      ))}
                  </div>
                </div>
              )}

              {/* Label Delay */}
              {config.sequentialMode && (
                <div>
                  <div className="flex justify-between text-xs text-slate-400 mb-1">
                    <span>ラベル間の準備時間</span>
                    <span className="text-white font-medium">
                      {config.labelDelay / 1000}s
                    </span>
                  </div>
                  <input
                    type="range"
                    min="2000"
                    max="10000"
                    step="1000"
                    value={config.labelDelay}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        labelDelay: Number(e.target.value),
                      })
                    }
                    className="w-full h-2 bg-white/10 rounded-lg appearance-none cursor-pointer accent-green-500"
                    disabled={isRunning}
                  />
                </div>
              )}

              {/* Auto Advance (only when sequential off) */}
              {!config.sequentialMode && (
                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-400">
                    Auto-advance label after burst
                  </span>
                  <button
                    onClick={() =>
                      setConfig({
                        ...config,
                        autoAdvanceLabel: !config.autoAdvanceLabel,
                      })
                    }
                    disabled={isRunning}
                    className={`w-12 h-6 rounded-full transition-all ${
                      config.autoAdvanceLabel ? "bg-blue-500" : "bg-white/10"
                    }`}
                  >
                    <div
                      className={`w-5 h-5 rounded-full bg-white shadow transition-transform ${
                        config.autoAdvanceLabel
                          ? "translate-x-6"
                          : "translate-x-0.5"
                      }`}
                    />
                  </button>
                </div>
              )}

              {/* Estimated Time */}
              <div className="pt-2 border-t border-white/10">
                <div className="text-xs text-slate-500">
                  {config.sequentialMode
                    ? `推定時間: ~${((estimatedTime + config.labelDelay / 1000) * config.sequenceLabels.length).toFixed(0)}s (${config.sequenceLabels.length}ラベル × ${config.burstCount}件)`
                    : `Estimated time: ~${estimatedTime.toFixed(1)}s for ${config.burstCount} samples`}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Quick presets */}
        <div className="flex gap-2 mb-4 overflow-x-auto pb-2">
          {[
            { label: "Quick", duration: 500, cooldown: 100, count: 20 },
            { label: "Normal", duration: 1000, cooldown: 300, count: 10 },
            { label: "Quality", duration: 2000, cooldown: 500, count: 5 },
          ].map((preset) => (
            <button
              key={preset.label}
              onClick={() =>
                setConfig({
                  ...config,
                  recordingDuration: preset.duration,
                  cooldownDuration: preset.cooldown,
                  burstCount: preset.count,
                })
              }
              disabled={isRunning}
              className={`px-4 py-2 rounded-xl text-xs font-medium whitespace-nowrap transition-all ${
                config.recordingDuration === preset.duration &&
                config.burstCount === preset.count
                  ? "bg-blue-500/20 text-blue-400 border border-blue-500/30"
                  : "bg-white/5 text-slate-400 border border-white/10"
              }`}
            >
              {preset.label} ({preset.count}x)
            </button>
          ))}
        </div>

        {/* Label selector - compact grid */}
        <div className="mb-4">
          <div className="text-xs text-slate-500 uppercase tracking-wider mb-2 font-medium">
            Target Label
          </div>
          <div className="grid grid-cols-5 gap-2">
            {labels.map((l) => (
              <button
                key={l.id}
                onClick={() => !isRunning && setLabel(l.id)}
                disabled={isRunning}
                className={`
                  relative py-3 rounded-xl font-bold text-lg
                  transition-all duration-300
                  ${
                    label === l.id
                      ? `bg-gradient-to-br ${l.color} text-white shadow-lg`
                      : "bg-white/5 text-slate-400 border border-white/10"
                  }
                  ${isRunning ? "opacity-50" : ""}
                `}
              >
                {l.display}
              </button>
            ))}
          </div>
        </div>

        {/* Label countdown overlay */}
        {labelCountdown && (
          <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-slate-950/90 backdrop-blur-sm">
            <p className="text-slate-400 text-sm mb-2">次のラベル</p>
            <div
              className={`text-9xl font-black mb-4 bg-gradient-to-br ${
                labels.find((l) => l.id === labelCountdown.nextLabelId)?.color
              } bg-clip-text text-transparent`}
            >
              {labelCountdown.nextLabel}
            </div>
            <div className="text-6xl font-bold text-white mb-2">
              {labelCountdown.seconds}
            </div>
            <p className="text-slate-500 text-xs">秒後に録音開始</p>
          </div>
        )}

        {/* Main display */}
        <div className="flex-1 flex flex-col items-center justify-center">
          {/* Sequence overall progress */}
          {sequenceProgress && (
            <div className="w-full max-w-xs mb-4">
              <div className="flex justify-between text-xs text-slate-400 mb-1">
                <span>シーケンス進捗</span>
                <span className="text-white font-medium">
                  {sequenceProgress.labelIndex + 1} /{" "}
                  {sequenceProgress.totalLabels}
                </span>
              </div>
              <div className="flex gap-1 mb-2">
                {config.sequenceLabels.map((lid, idx) => {
                  const lbl = labels.find((l) => l.id === lid);
                  const done = idx < sequenceProgress.labelIndex;
                  const active = idx === sequenceProgress.labelIndex;
                  return (
                    <div
                      key={lid}
                      className={`flex-1 h-2 rounded-full transition-all ${
                        done
                          ? `bg-gradient-to-r ${lbl?.color}`
                          : active
                            ? `bg-gradient-to-r ${lbl?.color} animate-pulse`
                            : "bg-white/10"
                      }`}
                    />
                  );
                })}
              </div>
              <div className="flex justify-between">
                {config.sequenceLabels.map((lid, idx) => {
                  const lbl = labels.find((l) => l.id === lid);
                  const done = idx < sequenceProgress.labelIndex;
                  const active = idx === sequenceProgress.labelIndex;
                  return (
                    <span
                      key={lid}
                      className={`text-lg font-bold flex-1 text-center transition-all ${
                        active
                          ? "text-white scale-125"
                          : done
                            ? "text-slate-400"
                            : "text-slate-600"
                      }`}
                    >
                      {done ? "✓" : lbl?.display}
                    </span>
                  );
                })}
              </div>
            </div>
          )}

          {/* Big label display */}
          <div
            className={`
              text-8xl font-black mb-2 transition-all duration-500
              bg-gradient-to-br ${labels.find((l) => l.id === label)?.color} bg-clip-text text-transparent
              ${recordingState === "recording" ? "scale-110 animate-pulse" : ""}
            `}
          >
            {labels.find((l) => l.id === label)?.display ?? label.toUpperCase()}
          </div>

          {/* Burst progress */}
          {burstProgress.total > 0 && (
            <div className="w-full max-w-xs mb-4">
              <div className="flex justify-between text-xs text-slate-400 mb-1">
                <span>録音進捗</span>
                <span className="text-white font-medium">
                  {burstProgress.current} / {burstProgress.total}
                </span>
              </div>
              <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-blue-500 to-cyan-500 transition-all duration-300"
                  style={{
                    width: `${(burstProgress.current / burstProgress.total) * 100}%`,
                  }}
                />
              </div>
            </div>
          )}

          {/* Recording progress ring */}
          {recordingState === "recording" && (
            <div className="relative w-24 h-24 mb-4">
              <svg className="w-full h-full transform -rotate-90">
                <circle
                  cx="48"
                  cy="48"
                  r="42"
                  stroke="currentColor"
                  strokeWidth="6"
                  fill="none"
                  className="text-white/10"
                />
                <circle
                  cx="48"
                  cy="48"
                  r="42"
                  stroke="currentColor"
                  strokeWidth="6"
                  fill="none"
                  strokeLinecap="round"
                  className="text-red-500 transition-all duration-100"
                  style={{
                    strokeDasharray: `${2 * Math.PI * 42}`,
                    strokeDashoffset: `${2 * Math.PI * 42 * (1 - recordingProgress / 100)}`,
                  }}
                />
              </svg>
              <div className="absolute inset-0 flex items-center justify-center">
                <span className="text-lg font-bold text-white">
                  {Math.round(recordingProgress)}%
                </span>
              </div>
            </div>
          )}

          {/* Status */}
          <div
            className={`
              flex items-center gap-2 px-4 py-2 rounded-full backdrop-blur-sm mb-2
              ${
                recordingState === "recording"
                  ? "bg-red-500/20 border border-red-500/30"
                  : recordingState === "uploading"
                    ? "bg-blue-500/20 border border-blue-500/30"
                    : recordingState === "cooldown"
                      ? "bg-amber-500/20 border border-amber-500/30"
                      : "bg-white/5 border border-white/10"
              }
            `}
          >
            <div
              className={`
                w-2 h-2 rounded-full
                ${
                  recordingState === "recording"
                    ? "bg-red-500 animate-pulse"
                    : recordingState === "uploading"
                      ? "bg-blue-500 animate-ping"
                      : recordingState === "cooldown"
                        ? "bg-amber-500"
                        : "bg-slate-500"
                }
              `}
            />
            <span className="text-sm text-slate-300 font-medium">{status}</span>
          </div>

          {/* Upload count */}
          <div className="text-sm text-slate-600">
            Total: {uploadCount} samples
          </div>
        </div>

        {/* Control button */}
        <div className="mt-4">
          {!isRunning ? (
            <button
              onClick={startBurstRecording}
              className={`
                w-full py-5 rounded-2xl text-lg font-bold
                ${
                  config.sequentialMode
                    ? "bg-gradient-to-r from-green-500 to-emerald-600 shadow-green-500/25"
                    : "bg-gradient-to-r from-red-500 to-rose-600 shadow-red-500/25"
                }
                text-white shadow-lg
                active:scale-[0.98] transition-transform
                flex items-center justify-center gap-3
              `}
            >
              <div className="w-3 h-3 rounded-full bg-white/30" />
              {config.sequentialMode
                ? `START SEQUENCE (${config.sequenceLabels.length}ラベル × ${config.burstCount}件)`
                : `START BURST (${config.burstCount}x)`}
            </button>
          ) : (
            <button
              onClick={stopRecording}
              className="
                w-full py-5 rounded-2xl text-lg font-bold
                bg-slate-800 border border-slate-700
                text-slate-300
                active:scale-[0.98] transition-transform
                flex items-center justify-center gap-3
              "
            >
              <div className="w-3 h-3 rounded-sm bg-slate-500" />
              STOP
            </button>
          )}
        </div>

        {/* Audio visualizer */}
        {isRunning && recordingState === "recording" && (
          <div className="flex justify-center gap-1 mt-4">
            {[...Array(20)].map((_, i) => (
              <div
                key={i}
                className="w-1.5 rounded-full bg-gradient-to-t from-red-500 to-orange-400 transition-all duration-75"
                style={{
                  height: `${Math.random() * 24 + 8}px`,
                }}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
