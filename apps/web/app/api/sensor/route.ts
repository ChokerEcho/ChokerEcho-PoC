import { NextRequest, NextResponse } from "next/server";
import {
  sensorConnect,
  sensorDisconnect,
  sensorLabelChange,
  sensorConfigChange,
  sensorBurstStart,
  sensorBurstProgress,
  sensorBurstComplete,
  sensorSampleStart,
  sensorSampleProgress,
  sensorSampleComplete,
  updateSensorState,
} from "@/lib/store";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { type, data } = body;

    switch (type) {
      case "connect":
        sensorConnect();
        break;

      case "disconnect":
        sensorDisconnect();
        break;

      case "heartbeat":
        // Keep connection alive
        updateSensorState(data?.status || "Connected");
        break;

      case "label_change":
        if (data?.label) {
          sensorLabelChange(data.label);
        }
        break;

      case "config_change":
        if (data?.config) {
          sensorConfigChange(data.config);
        }
        break;

      case "burst_start":
        if (data?.total !== undefined) {
          sensorBurstStart(data.total);
        }
        break;

      case "burst_progress":
        if (data?.current !== undefined && data?.total !== undefined) {
          sensorBurstProgress(data.current, data.total);
        }
        break;

      case "burst_complete":
        sensorBurstComplete();
        break;

      case "sample_start":
        if (data?.label && data?.index !== undefined && data?.total !== undefined) {
          sensorSampleStart(data.label, data.index, data.total);
        }
        break;

      case "sample_progress":
        if (data?.progress !== undefined) {
          sensorSampleProgress(data.progress);
        }
        break;

      case "sample_complete":
        sensorSampleComplete();
        break;

      case "status_update":
        if (data?.status) {
          updateSensorState(data.status, data.recordingState);
        }
        break;

      default:
        return NextResponse.json(
          { status: "error", message: "Invalid event type" },
          { status: 400 }
        );
    }

    return NextResponse.json({ status: "ok", type });
  } catch (error) {
    console.error("Sensor state error:", error);
    return NextResponse.json(
      { status: "error", message: "Failed to update sensor state" },
      { status: 500 }
    );
  }
}
