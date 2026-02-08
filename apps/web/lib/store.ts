// シンプルなインメモリストア（状態管理用）
// EventEmitter でリアルタイム通知をサポート

import { EventEmitter } from "events";

interface AppState {
  lastUploadTime: number;
  lastFilename: string;
  totalCount: number;
  currentLabel: string;
  isRecording: boolean;
  recordingProgress: number; // 0-100

  // Sensor detailed state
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
  lastActivity: number;
}

interface RecordingEvent {
  type: "start" | "progress" | "stop" | "uploaded";
  label: string;
  progress?: number;
  timestamp: number;
}

interface SensorEvent {
  type:
    | "connect"
    | "disconnect"
    | "label_change"
    | "config_change"
    | "burst_start"
    | "burst_progress"
    | "burst_complete"
    | "sample_start"
    | "sample_progress"
    | "sample_complete";
  data?: any;
  timestamp: number;
}

// グローバルイベントエミッター
export const stateEmitter = new EventEmitter();
stateEmitter.setMaxListeners(100); // 複数クライアント対応

const state: AppState = {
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
  lastActivity: 0,
};

export function getState(): AppState {
  return { ...state };
}

export function updateState(updates: Partial<AppState>): void {
  Object.assign(state, updates);
  state.lastActivity = Date.now();
  stateEmitter.emit("stateChange", getState());
}

export function recordUpload(label: string): void {
  state.lastUploadTime = Date.now() / 1000;
  state.lastFilename = `Got ${label.toUpperCase()}!`;
  state.totalCount += 1;
  state.currentLabel = label;
  state.isRecording = false;
  state.recordingProgress = 0;
  state.lastActivity = Date.now();

  const event: RecordingEvent = {
    type: "uploaded",
    label,
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("recordingEvent", event);
}

export function startRecording(label: string): void {
  state.isRecording = true;
  state.recordingProgress = 0;
  state.currentLabel = label;
  state.recordingState = "recording";
  state.lastActivity = Date.now();

  const event: RecordingEvent = {
    type: "start",
    label,
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("recordingEvent", event);
}

export function updateRecordingProgress(label: string, progress: number): void {
  state.recordingProgress = progress;
  state.lastActivity = Date.now();

  const event: RecordingEvent = {
    type: "progress",
    label,
    progress,
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("recordingEvent", event);
}

export function stopRecording(label: string): void {
  state.isRecording = false;
  state.recordingProgress = 0;
  state.recordingState = "idle";
  state.lastActivity = Date.now();

  const event: RecordingEvent = {
    type: "stop",
    label,
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("recordingEvent", event);
}

// Sensor-specific state updates
export function sensorConnect(): void {
  state.sensorConnected = true;
  state.sensorStatus = "Connected";
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "connect",
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorDisconnect(): void {
  state.sensorConnected = false;
  state.sensorStatus = "Disconnected";
  state.recordingState = "idle";
  state.isRecording = false;
  state.burstProgress = { current: 0, total: 0 };
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "disconnect",
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorLabelChange(label: string): void {
  state.selectedLabel = label;
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "label_change",
    data: { label },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorConfigChange(config: Partial<AppState["config"]>): void {
  Object.assign(state.config, config);
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "config_change",
    data: { config: state.config },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorBurstStart(total: number): void {
  state.burstProgress = { current: 0, total };
  state.sensorStatus = `Starting burst (${total} samples)`;
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "burst_start",
    data: { total },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorBurstProgress(current: number, total: number): void {
  state.burstProgress = { current, total };
  state.sensorStatus = `Recording ${current}/${total}`;
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "burst_progress",
    data: { current, total },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorBurstComplete(): void {
  state.burstProgress = { current: 0, total: 0 };
  state.sensorStatus = "Burst complete";
  state.recordingState = "idle";
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "burst_complete",
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorSampleStart(
  label: string,
  index: number,
  total: number,
): void {
  state.recordingState = "recording";
  state.sensorStatus = `Recording sample ${index}/${total}`;
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "sample_start",
    data: { label, index, total },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorSampleProgress(progress: number): void {
  state.recordingProgress = progress;
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "sample_progress",
    data: { progress },
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function sensorSampleComplete(): void {
  state.recordingState = "uploading";
  state.recordingProgress = 100;
  state.sensorStatus = "Uploading...";
  state.lastActivity = Date.now();

  const event: SensorEvent = {
    type: "sample_complete",
    timestamp: Date.now(),
  };

  stateEmitter.emit("stateChange", getState());
  stateEmitter.emit("sensorEvent", event);
}

export function updateSensorState(
  status: string,
  recordingState?: "idle" | "recording" | "uploading" | "cooldown",
): void {
  state.sensorStatus = status;
  if (recordingState) {
    state.recordingState = recordingState;
  }
  state.lastActivity = Date.now();

  stateEmitter.emit("stateChange", getState());
}

// Check if sensor is active (last activity within 5 seconds)
export function isSensorActive(): boolean {
  const now = Date.now();
  return state.sensorConnected && now - state.lastActivity < 5000;
}
