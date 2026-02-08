import { NextRequest, NextResponse } from "next/server";
import { readdir, stat } from "fs/promises";
import path from "path";
import { getState } from "@/lib/store";

export const dynamic = "force-dynamic";

interface DatasetStats {
  labels: {
    [key: string]: {
      count: number;
      totalSize: number;
      files: string[];
    };
  };
  totalCount: number;
  totalSize: number;
  lastUpdated: number;
}

export async function GET(request: NextRequest) {
  try {
    const uploadsDir = path.join(process.cwd(), "uploads");
    const stats: DatasetStats = {
      labels: {},
      totalCount: 0,
      totalSize: 0,
      lastUpdated: Date.now(),
    };

    // Get all label directories
    let labelDirs: string[] = [];
    try {
      labelDirs = await readdir(uploadsDir);
    } catch {
      // uploads directory doesn't exist yet
      return NextResponse.json(stats);
    }

    // Scan each label directory
    for (const label of labelDirs) {
      const labelPath = path.join(uploadsDir, label);
      const labelStat = await stat(labelPath);

      if (!labelStat.isDirectory()) continue;

      const files = await readdir(labelPath);
      const wavFiles = files.filter((f) => f.endsWith(".wav"));

      let labelSize = 0;
      for (const file of wavFiles) {
        const filePath = path.join(labelPath, file);
        const fileStat = await stat(filePath);
        labelSize += fileStat.size;
      }

      stats.labels[label] = {
        count: wavFiles.length,
        totalSize: labelSize,
        files: wavFiles,
      };

      stats.totalCount += wavFiles.length;
      stats.totalSize += labelSize;
    }

    // Add current state info
    const currentState = getState();
    const response = {
      ...stats,
      currentState: {
        totalUploaded: currentState.totalCount,
        currentLabel: currentState.currentLabel,
        isRecording: currentState.isRecording,
      },
    };

    return NextResponse.json(response);
  } catch (error) {
    console.error("Export error:", error);
    return NextResponse.json(
      { status: "error", message: "Failed to export data statistics" },
      { status: 500 }
    );
  }
}
