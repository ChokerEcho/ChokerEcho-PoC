import { NextRequest, NextResponse } from "next/server";
import {
  startRecording,
  updateRecordingProgress,
  stopRecording,
} from "@/lib/store";

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { type, label, progress } = body;

    switch (type) {
      case "start":
        startRecording(label || "a");
        break;
      case "progress":
        updateRecordingProgress(label || "a", progress || 0);
        break;
      case "stop":
        stopRecording(label || "a");
        break;
      default:
        return NextResponse.json(
          { status: "error", message: "Invalid type" },
          { status: 400 }
        );
    }

    return NextResponse.json({ status: "ok", type, label });
  } catch (error) {
    console.error("Recording status error:", error);
    return NextResponse.json(
      { status: "error", message: "Failed to update recording status" },
      { status: 500 }
    );
  }
}
