"use client";

import { useEffect, useState } from "react";
import { readdir } from "fs/promises";

interface DataStats {
  totalSamples: number;
  labelCounts: Record<string, number>;
  labels: string[];
  averageFileSize: number;
  lastUpdated: number;
}

export default function DataAnalysisPage() {
  const [stats, setStats] = useState<DataStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
  }, []);

  useEffect(() => {
    if (!mounted) return;

    const fetchStats = async () => {
      try {
        const res = await fetch("/api/stats");
        const data = await res.json();
        setStats(data);
      } catch (error) {
        console.error("Failed to fetch stats:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchStats();
    const interval = setInterval(fetchStats, 5000);
    return () => clearInterval(interval);
  }, [mounted]);

  if (!mounted) return null;

  const labels = ["a", "i", "u", "e", "o", "ka", "sa", "ta", "na", "ha", "ma", "ya", "ra", "wa", "n"];
  const labelNames: Record<string, string> = {
    a: "あ (A)",
    i: "い (I)",
    u: "う (U)",
    e: "え (E)",
    o: "お (O)",
    ka: "か (KA)",
    sa: "さ (SA)",
    ta: "た (TA)",
    na: "な (NA)",
    ha: "は (HA)",
    ma: "ま (MA)",
    ya: "や (YA)",
    ra: "ら (RA)",
    wa: "わ (WA)",
    n: "ん (N)",
  };

  const colors: Record<string, string> = {
    a: "from-blue-500 to-cyan-500",
    i: "from-purple-500 to-pink-500",
    u: "from-orange-500 to-red-500",
    e: "from-green-500 to-emerald-500",
    o: "from-yellow-500 to-amber-500",
    ka: "from-red-500 to-pink-500",
    sa: "from-cyan-500 to-blue-500",
    ta: "from-green-500 to-teal-500",
    na: "from-indigo-500 to-purple-500",
    ha: "from-pink-500 to-rose-500",
    ma: "from-amber-500 to-orange-500",
    ya: "from-lime-500 to-green-500",
    ra: "from-violet-500 to-purple-500",
    wa: "from-sky-500 to-blue-500",
    n: "from-slate-500 to-gray-500",
  };

  const maxCount = stats
    ? Math.max(...labels.map((l) => stats.labelCounts[l] || 0), 1)
    : 1;

  const downloadCSV = () => {
    if (!stats) return;

    const csvContent = [
      ["Label", "Count", "Percentage"],
      ...labels.map((label) => [
        labelNames[label],
        stats.labelCounts[label] || 0,
        `${(((stats.labelCounts[label] || 0) / stats.totalSamples) * 100).toFixed(1)}%`,
      ]),
    ]
      .map((row) => row.join(","))
      .join("\n");

    const blob = new Blob([csvContent], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `chokerecho_stats_${Date.now()}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 relative overflow-hidden">
      {/* Background effects */}
      <div className="absolute inset-0 overflow-hidden">
        <div className="absolute -top-40 -right-40 w-80 h-80 bg-blue-500/20 rounded-full blur-3xl animate-pulse" />
        <div className="absolute top-1/2 -left-40 w-96 h-96 bg-purple-500/20 rounded-full blur-3xl animate-pulse" />
      </div>

      {/* Grid pattern */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: `linear-gradient(rgba(255,255,255,0.1) 1px, transparent 1px),
                           linear-gradient(90deg, rgba(255,255,255,0.1) 1px, transparent 1px)`,
          backgroundSize: "50px 50px",
        }}
      />

      {/* Main content */}
      <div className="relative z-10 min-h-screen p-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-4xl font-bold bg-gradient-to-r from-white via-slate-200 to-slate-400 bg-clip-text text-transparent">
                Data Analysis
              </h1>
              <p className="text-slate-500 mt-2">
                Research dataset overview and statistics
              </p>
            </div>
            <div className="flex gap-3">
              <a
                href="/"
                className="px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-slate-400 hover:bg-white/10 transition-all"
              >
                Dashboard
              </a>
              <a
                href="/sensor"
                className="px-4 py-2 rounded-xl bg-white/5 border border-white/10 text-slate-400 hover:bg-white/10 transition-all"
              >
                Sensor
              </a>
            </div>
          </div>
        </div>

        {loading ? (
          <div className="flex items-center justify-center h-64">
            <div className="text-slate-500">Loading data...</div>
          </div>
        ) : stats ? (
          <div className="space-y-6">
            {/* Summary cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
                <div className="text-sm text-slate-500 mb-1">Total Samples</div>
                <div className="text-4xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
                  {stats.totalSamples}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
                <div className="text-sm text-slate-500 mb-1">Labels</div>
                <div className="text-4xl font-bold bg-gradient-to-r from-purple-400 to-pink-500 bg-clip-text text-transparent">
                  {labels.length}
                </div>
              </div>

              <div className="p-6 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
                <div className="text-sm text-slate-500 mb-1">Avg File Size</div>
                <div className="text-4xl font-bold bg-gradient-to-r from-orange-400 to-red-500 bg-clip-text text-transparent">
                  {(stats.averageFileSize / 1024).toFixed(0)}
                  <span className="text-lg ml-1">KB</span>
                </div>
              </div>
            </div>

            {/* Label distribution */}
            <div className="p-8 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white">
                  Label Distribution
                </h2>
                <button
                  onClick={downloadCSV}
                  className="px-4 py-2 rounded-xl bg-blue-500/20 border border-blue-500/30 text-blue-400 hover:bg-blue-500/30 transition-all flex items-center gap-2"
                >
                  <svg
                    className="w-4 h-4"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
                    />
                  </svg>
                  Export CSV
                </button>
              </div>

              <div className="space-y-4">
                {labels.map((label) => {
                  const count = stats.labelCounts[label] || 0;
                  const percentage =
                    stats.totalSamples > 0
                      ? (count / stats.totalSamples) * 100
                      : 0;
                  const barWidth = stats.totalSamples > 0
                    ? (count / maxCount) * 100
                    : 0;

                  return (
                    <div key={label} className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-slate-400 font-medium">
                          {labelNames[label]}
                        </span>
                        <div className="flex items-center gap-3">
                          <span className="text-slate-500">
                            {percentage.toFixed(1)}%
                          </span>
                          <span className="text-white font-bold w-12 text-right">
                            {count}
                          </span>
                        </div>
                      </div>
                      <div className="h-3 bg-white/5 rounded-full overflow-hidden">
                        <div
                          className={`h-full bg-gradient-to-r ${colors[label]} transition-all duration-500 rounded-full`}
                          style={{ width: `${barWidth}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Data quality indicators */}
            <div className="p-8 rounded-2xl bg-white/5 border border-white/10 backdrop-blur-sm">
              <h2 className="text-2xl font-bold text-white mb-6">
                Data Quality Assessment
              </h2>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Balance check */}
                <div>
                  <h3 className="text-sm font-medium text-slate-400 mb-3">
                    Dataset Balance
                  </h3>
                  {(() => {
                    const counts = labels.map((l) => stats.labelCounts[l] || 0);
                    const min = Math.min(...counts);
                    const max = Math.max(...counts);
                    const imbalanceRatio = max > 0 ? min / max : 0;
                    const isBalanced = imbalanceRatio > 0.7;

                    return (
                      <div
                        className={`p-4 rounded-xl ${
                          isBalanced
                            ? "bg-emerald-500/10 border border-emerald-500/30"
                            : "bg-amber-500/10 border border-amber-500/30"
                        }`}
                      >
                        <div className="flex items-center gap-2 mb-2">
                          <div
                            className={`w-2 h-2 rounded-full ${
                              isBalanced ? "bg-emerald-400" : "bg-amber-400"
                            }`}
                          />
                          <span
                            className={`text-sm font-medium ${
                              isBalanced ? "text-emerald-400" : "text-amber-400"
                            }`}
                          >
                            {isBalanced ? "Well Balanced" : "Imbalanced"}
                          </span>
                        </div>
                        <div className="text-xs text-slate-500">
                          Ratio: {(imbalanceRatio * 100).toFixed(1)}% (min/max)
                        </div>
                      </div>
                    );
                  })()}
                </div>

                {/* Sample size check */}
                <div>
                  <h3 className="text-sm font-medium text-slate-400 mb-3">
                    Sample Size
                  </h3>
                  {(() => {
                    const recommendedMin = 50;
                    const isSufficient = stats.totalSamples >= recommendedMin * labels.length;

                    return (
                      <div
                        className={`p-4 rounded-xl ${
                          isSufficient
                            ? "bg-emerald-500/10 border border-emerald-500/30"
                            : "bg-amber-500/10 border border-amber-500/30"
                        }`}
                      >
                        <div className="flex items-center gap-2 mb-2">
                          <div
                            className={`w-2 h-2 rounded-full ${
                              isSufficient ? "bg-emerald-400" : "bg-amber-400"
                            }`}
                          />
                          <span
                            className={`text-sm font-medium ${
                              isSufficient ? "text-emerald-400" : "text-amber-400"
                            }`}
                          >
                            {isSufficient ? "Sufficient" : "Needs More Data"}
                          </span>
                        </div>
                        <div className="text-xs text-slate-500">
                          Target: {recommendedMin * labels.length} samples (
                          {recommendedMin} per label)
                        </div>
                      </div>
                    );
                  })()}
                </div>
              </div>
            </div>

            {/* Tips */}
            <div className="p-6 rounded-2xl bg-blue-500/10 border border-blue-500/20 backdrop-blur-sm">
              <h3 className="text-lg font-bold text-blue-400 mb-3">
                📊 Research Tips
              </h3>
              <ul className="space-y-2 text-sm text-slate-400">
                <li className="flex items-start gap-2">
                  <span className="text-blue-400 mt-0.5">•</span>
                  <span>
                    Aim for at least 50-100 samples per label for reliable ML
                    training
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-blue-400 mt-0.5">•</span>
                  <span>
                    Keep label distribution balanced (within 30% variance)
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-blue-400 mt-0.5">•</span>
                  <span>
                    Record samples in various environments (quiet, noisy, outdoor)
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-blue-400 mt-0.5">•</span>
                  <span>
                    Use Quick mode for rapid prototyping, Quality mode for final
                    dataset
                  </span>
                </li>
              </ul>
            </div>
          </div>
        ) : (
          <div className="text-center text-slate-500">No data available</div>
        )}
      </div>
    </div>
  );
}
