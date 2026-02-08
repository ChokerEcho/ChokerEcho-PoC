"use client";

import { useEffect, useState, useCallback } from "react";

interface Status {
  lastUploadTime: number;
  lastFilename: string;
  totalCount: number;
  currentLabel: string;
  isRecording: boolean;
  recordingProgress: number;
  sensorConnected: boolean;
  sensorStatus: string;
  burstProgress: { current: number; total: number };
  recordingState: "idle" | "recording" | "uploading" | "cooldown";
  selectedLabel: string;
  config: {
    recordingDuration: number;
    cooldownDuration: number;
    burstCount: number;
    autoAdvanceLabel: boolean;
  };
}

interface RecordingEvent {
  type: "start" | "progress" | "stop" | "uploaded";
  label: string;
  progress?: number;
  timestamp: number;
}

const playNotificationSound = () => {
  const audioContext = new (window.AudioContext ||
    (window as any).webkitAudioContext)();
  const oscillator = audioContext.createOscillator();
  const gainNode = audioContext.createGain();

  oscillator.connect(gainNode);
  gainNode.connect(audioContext.destination);

  oscillator.frequency.value = 523.25;
  oscillator.type = "sine";

  gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
  gainNode.gain.exponentialRampToValueAtTime(
    0.01,
    audioContext.currentTime + 0.3,
  );

  oscillator.start(audioContext.currentTime);
  oscillator.stop(audioContext.currentTime + 0.3);

  setTimeout(() => {
    const osc2 = audioContext.createOscillator();
    const gain2 = audioContext.createGain();
    osc2.connect(gain2);
    gain2.connect(audioContext.destination);
    osc2.frequency.value = 659.25;
    osc2.type = "sine";
    gain2.gain.setValueAtTime(0.3, audioContext.currentTime);
    gain2.gain.exponentialRampToValueAtTime(
      0.01,
      audioContext.currentTime + 0.3,
    );
    osc2.start(audioContext.currentTime);
    osc2.stop(audioContext.currentTime + 0.3);
  }, 100);
};

export default function Dashboard() {
  const [status, setStatus] = useState<Status>({
    lastUploadTime: 0,
    lastFilename: "Waiting...",
    totalCount: 0,
    currentLabel: "a",
    isRecording: false,
    recordingProgress: 0,
    sensorConnected: false,
    sensorStatus: "Disconnected",
    burstProgress: { current: 0, total: 0 },
    recordingState: "idle",
    selectedLabel: "a",
    config: {
      recordingDuration: 1000,
      cooldownDuration: 300,
      burstCount: 10,
      autoAdvanceLabel: false,
    },
  });
  const [isFlash, setIsFlash] = useState(false);
  const [mounted, setMounted] = useState(false);
  const [connected, setConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState<RecordingEvent | null>(null);
  const [waveAmplitudes, setWaveAmplitudes] = useState<number[]>(
    Array(20).fill(0),
  );
  const [soundEnabled, setSoundEnabled] = useState(true);

  useEffect(() => {
    setMounted(true);
    const savedPref = localStorage.getItem("soundEnabled");
    if (savedPref !== null) {
      setSoundEnabled(savedPref === "true");
    }
  }, []);

  useEffect(() => {
    if (mounted) {
      localStorage.setItem("soundEnabled", soundEnabled.toString());
    }
  }, [soundEnabled, mounted]);

  useEffect(() => {
    if (!status.isRecording) {
      setWaveAmplitudes(Array(20).fill(0));
      return;
    }

    const interval = setInterval(() => {
      setWaveAmplitudes((prev) => prev.map(() => Math.random() * 100));
    }, 100);

    return () => clearInterval(interval);
  }, [status.isRecording]);

  useEffect(() => {
    if (!mounted) return;

    let eventSource: EventSource | null = null;
    let reconnectTimeout: NodeJS.Timeout;

    const connect = () => {
      eventSource = new EventSource("/api/stream");

      eventSource.onopen = () => {
        setConnected(true);
      };

      eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as Status;
          setStatus(data);

          const now = Date.now() / 1000;
          setIsFlash(now - data.lastUploadTime < 2.0);
        } catch (e) {
          console.error("Failed to parse SSE message:", e);
        }
      };

      eventSource.addEventListener("recording", (event) => {
        try {
          const data = JSON.parse(
            (event as MessageEvent).data,
          ) as RecordingEvent;
          setLastEvent(data);

          if (data.type === "uploaded") {
            setIsFlash(true);
            setTimeout(() => setIsFlash(false), 2000);
            if (soundEnabled) {
              playNotificationSound();
            }
          }
        } catch (e) {
          console.error("Failed to parse recording event:", e);
        }
      });

      eventSource.addEventListener("sensor", (event) => {
        try {
          const data = JSON.parse((event as MessageEvent).data);
        } catch (e) {
          console.error("Failed to parse sensor event:", e);
        }
      });

      eventSource.onerror = () => {
        setConnected(false);
        eventSource?.close();
        reconnectTimeout = setTimeout(connect, 3000);
      };
    };

    connect();

    return () => {
      eventSource?.close();
      clearTimeout(reconnectTimeout);
    };
  }, [mounted, soundEnabled]);

  const getStatusText = useCallback(() => {
    if (status.isRecording) {
      return `Recording ${status.currentLabel.toUpperCase()}...`;
    }
    if (isFlash) {
      return "SAVED!";
    }
    return status.lastFilename;
  }, [status.isRecording, status.currentLabel, status.lastFilename, isFlash]);

  const getStatusColor = useCallback(() => {
    if (status.isRecording) {
      return "text-red-400";
    }
    if (isFlash) {
      return "text-emerald-400";
    }
    return "text-white";
  }, [status.isRecording, isFlash]);

  if (!mounted) return null;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 relative overflow-hidden">
      <div className="absolute inset-0 overflow-hidden">
        <div
          className={`absolute -top-40 -right-40 w-80 h-80 rounded-full blur-3xl transition-all duration-1000 ${
            status.isRecording
              ? "bg-red-500/30 animate-pulse"
              : isFlash
                ? "bg-emerald-500/30"
                : "bg-purple-500/20"
          }`}
        />
        <div
          className={`absolute top-1/2 -left-40 w-96 h-96 rounded-full blur-3xl transition-all duration-1000 ${
            status.isRecording
              ? "bg-orange-500/20 animate-pulse"
              : "bg-blue-500/20"
          }`}
        />
        <div
          className={`absolute -bottom-40 right-1/3 w-72 h-72 rounded-full blur-3xl transition-all duration-500 ${
            isFlash ? "bg-emerald-500/40 scale-150" : "bg-emerald-500/20"
          }`}
        />
      </div>

      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: `linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px),
                           linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)`,
          backgroundSize: "50px 50px",
        }}
      />

      <div className="relative z-10 min-h-screen flex flex-col items-center justify-center p-8">
        <div className="mb-12 text-center">
          <div className="absolute top-8 right-8 flex gap-3">
            {status.sensorConnected && (
              <div className="px-4 py-2 rounded-xl bg-emerald-500/20 border border-emerald-500/30 text-emerald-400 text-sm flex items-center gap-2">
                <div className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                <span className="font-medium">Sensor Online</span>
              </div>
            )}

            <button
              onClick={() => setSoundEnabled(!soundEnabled)}
              className={`p-3 rounded-xl transition-all ${
                soundEnabled
                  ? "bg-blue-500/20 text-blue-400 border border-blue-500/30"
                  : "bg-white/5 text-slate-500 border border-white/10"
              } hover:scale-105`}
              title={soundEnabled ? "サウンド ON" : "サウンド OFF"}
            >
              {soundEnabled ? (
                <svg
                  className="w-5 h-5"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M9.383 3.076A1 1 0 0110 4v12a1 1 0 01-1.707.707L4.586 13H2a1 1 0 01-1-1V8a1 1 0 011-1h2.586l3.707-3.707a1 1 0 011.09-.217zM14.657 2.929a1 1 0 011.414 0A9.972 9.972 0 0119 10a9.972 9.972 0 01-2.929 7.071 1 1 0 01-1.414-1.414A7.971 7.971 0 0017 10c0-2.21-.894-4.208-2.343-5.657a1 1 0 010-1.414zm-2.829 2.828a1 1 0 011.415 0A5.983 5.983 0 0115 10a5.984 5.984 0 01-1.757 4.243 1 1 0 01-1.415-1.415A3.984 3.984 0 0013 10a3.983 3.983 0 00-1.172-2.828 1 1 0 010-1.415z"
                    clipRule="evenodd"
                  />
                </svg>
              ) : (
                <svg
                  className="w-5 h-5"
                  fill="currentColor"
                  viewBox="0 0 20 20"
                >
                  <path
                    fillRule="evenodd"
                    d="M9.383 3.076A1 1 0 0110 4v12a1 1 0 01-1.707.707L4.586 13H2a1 1 0 01-1-1V8a1 1 0 011-1h2.586l3.707-3.707a1 1 0 011.09-.217zM12.293 7.293a1 1 0 011.414 0L15 8.586l1.293-1.293a1 1 0 111.414 1.414L16.414 10l1.293 1.293a1 1 0 01-1.414 1.414L15 11.414l-1.293 1.293a1 1 0 01-1.414-1.414L13.586 10l-1.293-1.293a1 1 0 010-1.414z"
                    clipRule="evenodd"
                  />
                </svg>
              )}
            </button>
          </div>

          <div className="inline-flex items-center gap-2 px-4 py-2 rounded-full bg-white/5 border border-white/10 backdrop-blur-sm mb-6">
            <span
              className={`w-2 h-2 rounded-full transition-all duration-300 ${
                status.isRecording
                  ? "bg-red-500 animate-ping"
                  : isFlash
                    ? "bg-emerald-400 animate-ping"
                    : connected
                      ? "bg-blue-400"
                      : "bg-slate-500"
              }`}
            />
            <span className="text-sm text-slate-400 font-medium tracking-wide">
              {status.isRecording
                ? "RECORDING"
                : isFlash
                  ? "DATA RECEIVED"
                  : connected
                    ? "CONNECTED"
                    : "CONNECTING..."}
            </span>
          </div>
          <h1 className="text-5xl md:text-6xl font-bold bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent tracking-tight">
            ChokerEcho
          </h1>
          <p className="text-slate-500 mt-3 text-lg">Real-time Data Monitor</p>
        </div>

        {status.sensorConnected && (
          <div className="mb-6 w-full max-w-2xl">
            <div className="p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
                <div>
                  <div className="text-xs text-slate-500 mb-1">Selected Label</div>
                  <div className="text-2xl font-bold text-blue-400">
                    {status.selectedLabel.toUpperCase()}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-slate-500 mb-1">Burst Progress</div>
                  <div className="text-2xl font-bold text-purple-400">
                    {status.burstProgress.current}/{status.burstProgress.total}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-slate-500 mb-1">Duration</div>
                  <div className="text-2xl font-bold text-orange-400">
                    {status.config.recordingDuration}ms
                  </div>
                </div>
                <div>
                  <div className="text-xs text-slate-500 mb-1">Burst Count</div>
                  <div className="text-2xl font-bold text-emerald-400">
                    {status.config.burstCount}x
                  </div>
                </div>
              </div>

              {status.burstProgress.total > 0 && (
                <div className="mt-4">
                  <div className="flex justify-between text-xs text-slate-400 mb-1">
                    <span>Burst Progress</span>
                    <span>{Math.round((status.burstProgress.current / status.burstProgress.total) * 100)}%</span>
                  </div>
                  <div className="h-2 bg-white/10 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-500 to-cyan-500 transition-all duration-300"
                      style={{
                        width: `${(status.burstProgress.current / status.burstProgress.total) * 100}%`,
                      }}
                    />
                  </div>
                </div>
              )}

              <div className="mt-4 text-center">
                <div className="text-sm text-slate-400">{status.sensorStatus}</div>
              </div>
            </div>
          </div>
        )}

        {status.isRecording && (
          <div className="mb-8 flex items-end justify-center gap-1 h-16">
            {waveAmplitudes.map((amp, i) => (
              <div
                key={i}
                className="w-2 bg-gradient-to-t from-red-500 to-orange-400 rounded-full transition-all duration-100"
                style={{
                  height: `${Math.max(8, amp * 0.6)}px`,
                }}
              />
            ))}
          </div>
        )}

        <div
          className={`
            relative w-full max-w-lg p-8 rounded-3xl
            backdrop-blur-xl border transition-all duration-500
            ${
              status.isRecording
                ? "bg-red-500/10 border-red-500/30 shadow-2xl shadow-red-500/20 scale-105"
                : isFlash
                  ? "bg-emerald-500/10 border-emerald-500/30 shadow-2xl shadow-emerald-500/20"
                  : "bg-white/5 border-white/10 shadow-2xl shadow-black/20"
            }
          `}
        >
          {(isFlash || status.isRecording) && (
            <div
              className={`absolute inset-0 rounded-3xl blur-xl -z-10 animate-pulse ${
                status.isRecording ? "bg-red-500/20" : "bg-emerald-500/20"
              }`}
            />
          )}

          {status.isRecording && (
            <div className="absolute top-0 left-0 right-0 h-1 bg-white/10 rounded-t-3xl overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-red-500 to-orange-500 transition-all duration-200"
                style={{ width: `${status.recordingProgress}%` }}
              />
            </div>
          )}

          <div className="text-center mb-8">
            <div
              className={`
                text-6xl md:text-7xl font-bold tracking-tight transition-all duration-300
                ${getStatusColor()}
                ${status.isRecording ? "animate-pulse" : ""}
              `}
            >
              {getStatusText()}
            </div>

            {status.isRecording && (
              <div className="mt-4 inline-flex items-center gap-2 px-4 py-2 rounded-full bg-red-500/20 border border-red-500/30">
                <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
                <span className="text-red-300 text-sm font-medium">
                  Recording label: {status.currentLabel.toUpperCase()}
                </span>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="bg-white/5 rounded-2xl p-5 border border-white/5">
              <div className="text-slate-500 text-sm font-medium mb-1">
                Total Count
              </div>
              <div className="text-4xl font-bold text-transparent bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text">
                {status.totalCount}
              </div>
            </div>
            <div className="bg-white/5 rounded-2xl p-5 border border-white/5">
              <div className="text-slate-500 text-sm font-medium mb-1">
                Current Label
              </div>
              <div
                className={`text-4xl font-bold text-transparent bg-gradient-to-r uppercase bg-clip-text ${
                  status.isRecording
                    ? "from-red-400 to-orange-500"
                    : "from-purple-400 to-pink-500"
                }`}
              >
                {status.currentLabel}
              </div>
            </div>
          </div>
        </div>

        <div className="mt-8 w-full max-w-2xl space-y-3">
          {status.recordingState !== "idle" && (
            <div className="px-4 py-3 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm animate-fade-in">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div
                    className={`w-2 h-2 rounded-full ${
                      status.recordingState === "recording"
                        ? "bg-red-500 animate-pulse"
                        : status.recordingState === "uploading"
                          ? "bg-blue-500 animate-ping"
                          : "bg-amber-500"
                    }`}
                  />
                  <span className="text-sm text-slate-400">
                    {status.recordingState === "recording" && "Recording in progress..."}
                    {status.recordingState === "uploading" && "Uploading sample..."}
                    {status.recordingState === "cooldown" && "Cooldown period"}
                  </span>
                </div>
                {status.recordingState === "recording" && (
                  <span className="text-sm font-medium text-white">
                    {Math.round(status.recordingProgress)}%
                  </span>
                )}
              </div>
            </div>
          )}

          {lastEvent && (
            <div className="px-4 py-3 rounded-xl bg-white/5 border border-white/10 backdrop-blur-sm animate-fade-in">
              <div className="flex items-center gap-3">
                <div
                  className={`w-2 h-2 rounded-full ${
                    lastEvent.type === "uploaded"
                      ? "bg-emerald-500"
                      : lastEvent.type === "start"
                        ? "bg-red-500"
                        : "bg-amber-500"
                  }`}
                />
                <span className="text-sm text-slate-400">
                  {lastEvent.type === "uploaded" && (
                    <>
                      Sample{" "}
                      <span className="text-white font-medium">
                        {lastEvent.label.toUpperCase()}
                      </span>{" "}
                      uploaded successfully
                    </>
                  )}
                  {lastEvent.type === "start" && (
                    <>
                      Started recording{" "}
                      <span className="text-white font-medium">
                        {lastEvent.label.toUpperCase()}
                      </span>
                    </>
                  )}
                  {lastEvent.type === "stop" && "Recording stopped"}
                </span>
              </div>
            </div>
          )}
        </div>

        <div className="mt-8 flex items-center gap-3 text-slate-600">
          <div className="flex gap-1">
            {[...Array(3)].map((_, i) => (
              <div
                key={i}
                className={`w-1.5 rounded-full transition-all duration-300 ${
                  status.isRecording
                    ? "bg-red-500"
                    : isFlash
                      ? "bg-emerald-500"
                      : connected
                        ? "bg-blue-500"
                        : "bg-slate-700"
                }`}
                style={{
                  height:
                    status.isRecording || isFlash
                      ? `${(i + 1) * 8 + 8}px`
                      : "24px",
                }}
              />
            ))}
          </div>
          <span className="text-sm">
            {status.isRecording
              ? "Receiving audio data..."
              : isFlash
                ? "Signal received"
                : connected
                  ? "Waiting for signal..."
                  : "Reconnecting..."}
          </span>
        </div>

        <div className="absolute bottom-8 left-0 right-0 flex items-center justify-center gap-4">
          <a
            href="/data"
            className="px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-slate-500 hover:bg-white/10 hover:text-slate-400 transition-all text-sm"
          >
            📊 Data Analysis
          </a>
          <p className="text-slate-700 text-sm">
            Open{" "}
            <code className="px-2 py-1 bg-white/5 rounded-md text-slate-500">
              /sensor
            </code>{" "}
            on your device to start recording
          </p>
        </div>
      </div>
    </div>
  );
}
