import { Database, Loader2, RefreshCw, Share2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function DistributedCrawl() {
  const [redisUrl, setRedisUrl] = useState("redis://localhost:6379/0");
  const [loading, setLoading] = useState(false);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Distributed Crawling</h1>
        <p className="text-sm text-muted">Monitor shared queues and distributed spider state via Scrapy-Redis.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-[1fr_400px]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base font-medium">Shared Queues</CardTitle>
              <CardDescription>Real-time queue sizes from Redis.</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="rounded-md border border-white/5 overflow-hidden">
                <table className="w-full text-sm">
                  <thead className="bg-white/5 text-xs text-muted uppercase">
                    <tr>
                      <th className="px-4 py-3 text-left font-medium">Spider / Queue</th>
                      <th className="px-4 py-3 text-right font-medium">Count</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    <tr className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3 font-mono text-xs">amazon:requests</td>
                      <td className="px-4 py-3 text-right text-accent font-bold">14,203</td>
                    </tr>
                    <tr className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3 font-mono text-xs">amazon:dupefilter</td>
                      <td className="px-4 py-3 text-right text-muted">82,901</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Redis Connection</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-xs text-muted uppercase font-semibold">URL</label>
                <div className="relative">
                  <Database className="absolute left-2.5 top-2.5 h-4 w-4 text-muted" />
                  <Input value={redisUrl} onChange={(e) => setRedisUrl(e.target.value)} className="pl-9" />
                </div>
              </div>
              <Button className="w-full" onClick={() => setLoading(true)}>
                {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <RefreshCw className="mr-2 h-4 w-4" />}
                Refresh State
              </Button>
            </CardContent>
          </Card>

          <Card className="bg-accent/10 border-accent/20">
            <CardHeader className="py-3">
              <CardTitle className="text-xs uppercase flex items-center gap-2">
                <Share2 className="h-3 w-3" /> Distribution Node
              </CardTitle>
            </CardHeader>
            <CardContent className="text-[10px] text-accent/80 leading-relaxed">
              To enable distribution, add <code className="bg-black/40 px-1">SCHEDULER = "scrapy_redis.scheduler.Scheduler"</code> to your spider settings.
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
