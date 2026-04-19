import { BarChart3, Loader2, Play, Zap } from "lucide-react";
import { useState } from "react";
import { API_BASE } from "@/lib/api";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function Benchmarking() {
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<string | null>(null);

  async function runBench() {
    setLoading(true);
    setResult(null);
    try {
      // scrapy bench
      const res = await fetch(`${API_BASE}/api/bench/run`, { method: "POST" });
      const data = await res.json();
      setResult(data.output);
    } catch (err) {
      setResult("Error running benchmark.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Scrapy Benchmark</h1>
        <p className="text-sm text-muted">Run 'scrapy bench' to measure your current environment's scraping speed.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Zap className="h-4 w-4 text-accent" />
              Standard Benchmark
            </CardTitle>
            <CardDescription>Tests hardware/network limits by fetching a local loopback site.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <Button className="w-full" onClick={runBench} disabled={loading}>
              {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Play className="mr-2 h-4 w-4" />}
              Run scrapy bench
            </Button>
            <p className="text-[10px] text-muted text-center">This may take 30-60 seconds.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <BarChart3 className="h-4 w-4 text-blue-400" />
              Previous Runs
            </CardTitle>
          </CardHeader>
          <CardContent className="py-8 text-center text-xs text-muted">
            No historical data yet. Run your first benchmark to see comparisons.
          </CardContent>
        </Card>
      </div>

      {result && (
        <Card className="bg-black border-white/10">
          <CardHeader className="py-3 bg-white/5 border-b border-white/5">
            <CardTitle className="text-xs font-mono uppercase">Terminal Output</CardTitle>
          </CardHeader>
          <CardContent className="p-4">
            <pre className="text-xs font-mono text-zinc-300 whitespace-pre-wrap">{result}</pre>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
