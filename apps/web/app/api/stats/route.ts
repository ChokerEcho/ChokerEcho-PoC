import { NextResponse } from "next/server";
import { readdir, stat } from "fs/promises";
import path from "path";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    const uploadsDir = path.join(process.cwd(), "uploads");

    const labelCounts: Record<string, number> = {
      a: 0,
      i: 0,
      u: 0,
      e: 0,
      o: 0,
    };

    let totalSamples = 0;
    let totalSize = 0;
    let fileCount = 0;

    // Check if uploads directory exists
    try {
      await stat(uploadsDir);
    } catch {
      // Directory doesn't exist yet
      return NextResponse.json({
        totalSamples: 0,
        labelCounts,
        labels: Object.keys(labelCounts),
        averageFileSize: 0,
        lastUpdated: Date.now(),
      });
    }

    // Read all label directories
    const labelDirs = await readdir(uploadsDir);

    for (const label of labelDirs) {
      const labelPath = path.join(uploadsDir, label);
      const labelStat = await stat(labelPath);

      if (!labelStat.isDirectory()) continue;

      const files = await readdir(labelPath);
      const wavFiles = files.filter((f) => f.endsWith(".wav"));

      labelCounts[label] = wavFiles.length;
      totalSamples += wavFiles.length;

      // Calculate total size
      for (const file of wavFiles) {
        const filePath = path.join(labelPath, file);
        const fileStat = await stat(filePath);
        totalSize += fileStat.size;
        fileCount++;
      }
    }

    const averageFileSize = fileCount > 0 ? totalSize / fileCount : 0;

    return NextResponse.json({
      totalSamples,
      labelCounts,
      labels: Object.keys(labelCounts),
      averageFileSize,
      lastUpdated: Date.now(),
    });
  } catch (error) {
    console.error("Stats error:", error);
    return NextResponse.json(
      { status: "error", message: "Failed to get statistics" },
      { status: 500 }
    );
  }
}
