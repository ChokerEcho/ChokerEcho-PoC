import { NextRequest, NextResponse } from "next/server";
import { spawn } from "child_process";
import { writeFile, unlink, mkdir } from "fs/promises";
import { join } from "path";
import { randomBytes } from "crypto";
import { existsSync } from "fs";

export async function POST(request: NextRequest) {
  let tempFilePath: string | null = null;

  try {
    // リクエストボディからファイルデータを取得
    const formData = await request.formData();
    const audioFile = formData.get("audio") as File;

    if (!audioFile) {
      return NextResponse.json(
        { error: "Audio file is required" },
        { status: 400 }
      );
    }

    // 一時ディレクトリを確保
    const tempDir = join(process.cwd(), "../../temp");
    if (!existsSync(tempDir)) {
      await mkdir(tempDir, { recursive: true });
    }

    // 一時ファイルに保存
    const buffer = Buffer.from(await audioFile.arrayBuffer());
    const tempFileName = `temp_${randomBytes(8).toString("hex")}.wav`;
    tempFilePath = join(tempDir, tempFileName);
    await writeFile(tempFilePath, buffer);

    console.log(`📁 Saved temp file: ${tempFilePath}`);

    // Pythonスクリプトを実行して予測
    const pythonScript = join(
      process.cwd(),
      "../../services/analysis/predict_wav.py"
    );

    const prediction = await runPrediction(pythonScript, tempFilePath);

    // 一時ファイルを削除
    await unlink(tempFilePath);
    tempFilePath = null;

    return NextResponse.json(prediction);
  } catch (error) {
    console.error("Prediction error:", error);

    // エラー時も一時ファイルを削除
    if (tempFilePath) {
      try {
        await unlink(tempFilePath);
      } catch {}
    }

    return NextResponse.json(
      {
        error: "Failed to predict",
        details: error instanceof Error ? error.message : "Unknown error",
      },
      { status: 500 }
    );
  }
}

function runPrediction(
  scriptPath: string,
  audioPath: string
): Promise<{
  vowel: string;
  confidence: number;
  probabilities: Record<string, number>;
  features: number[];
}> {
  return new Promise((resolve, reject) => {
    const python = spawn("uv", ["run", scriptPath, audioPath], {
      cwd: join(process.cwd(), "../../services/analysis"),
    });

    let stdout = "";
    let stderr = "";

    python.stdout.on("data", (data) => {
      stdout += data.toString();
    });

    python.stderr.on("data", (data) => {
      stderr += data.toString();
      console.error(`Python stderr: ${data}`);
    });

    python.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(`Python script failed: ${stderr}`));
        return;
      }

      try {
        // JSONのみを抽出（ログメッセージを除外）
        const jsonMatch = stdout.match(/\{[\s\S]*\}/);
        if (!jsonMatch) {
          reject(new Error(`No JSON found in output: ${stdout}`));
          return;
        }

        const result = JSON.parse(jsonMatch[0]);
        resolve(result);
      } catch (error) {
        reject(new Error(`Failed to parse prediction result: ${stdout}`));
      }
    });

    python.on("error", (error) => {
      reject(new Error(`Failed to spawn Python process: ${error.message}`));
    });
  });
}
