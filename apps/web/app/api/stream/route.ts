import { NextRequest } from "next/server";
import { stateEmitter, getState } from "@/lib/store";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";

export async function GET(request: NextRequest) {
  const encoder = new TextEncoder();

  const stream = new ReadableStream({
    start(controller) {
      // 初期状態を送信
      const initialState = getState();
      controller.enqueue(
        encoder.encode(`data: ${JSON.stringify(initialState)}\n\n`),
      );

      // 状態変更リスナー
      const onStateChange = (state: ReturnType<typeof getState>) => {
        try {
          controller.enqueue(
            encoder.encode(`data: ${JSON.stringify(state)}\n\n`),
          );
        } catch {
          // クライアントが切断された場合
          stateEmitter.off("stateChange", onStateChange);
          stateEmitter.off("recordingEvent", onRecordingEvent);
        }
      };

      // 録音イベントリスナー
      const onRecordingEvent = (event: unknown) => {
        try {
          controller.enqueue(
            encoder.encode(
              `event: recording\ndata: ${JSON.stringify(event)}\n\n`,
            ),
          );
        } catch {
          stateEmitter.off("stateChange", onStateChange);
          stateEmitter.off("recordingEvent", onRecordingEvent);
          stateEmitter.off("sensorEvent", onSensorEvent);
        }
      };

      // センサーイベントリスナー
      const onSensorEvent = (event: unknown) => {
        try {
          controller.enqueue(
            encoder.encode(`event: sensor\ndata: ${JSON.stringify(event)}\n\n`),
          );
        } catch {
          stateEmitter.off("stateChange", onStateChange);
          stateEmitter.off("recordingEvent", onRecordingEvent);
          stateEmitter.off("sensorEvent", onSensorEvent);
        }
      };

      stateEmitter.on("stateChange", onStateChange);
      stateEmitter.on("recordingEvent", onRecordingEvent);
      stateEmitter.on("sensorEvent", onSensorEvent);

      // ハートビート（接続維持）
      const heartbeat = setInterval(() => {
        try {
          controller.enqueue(encoder.encode(`: heartbeat\n\n`));
        } catch {
          clearInterval(heartbeat);
          stateEmitter.off("stateChange", onStateChange);
          stateEmitter.off("recordingEvent", onRecordingEvent);
          stateEmitter.off("sensorEvent", onSensorEvent);
        }
      }, 15000);

      // クリーンアップ
      request.signal.addEventListener("abort", () => {
        clearInterval(heartbeat);
        stateEmitter.off("stateChange", onStateChange);
        stateEmitter.off("recordingEvent", onRecordingEvent);
        stateEmitter.off("sensorEvent", onSensorEvent);
        controller.close();
      });
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
      "X-Accel-Buffering": "no",
    },
  });
}
