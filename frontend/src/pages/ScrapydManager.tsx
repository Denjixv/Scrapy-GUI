import { Activity, Globe, Loader2, Plus, Server } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function ScrapydManager() {
  const [serverUrl, setServerUrl] = useState("http://localhost:6800");
  const [connecting, setConnecting] = useState(false);
  const [status, setStatus] = useState<string | null>(null);

  async function checkStatus() {
    setConnecting(true);
    setStatus(null);
    try {
      const res = await fetch(`${serverUrl}/daemonstatus.json`);
      if (!res.ok) throw new Error("Server unreachable");
      const data = await res.json();
      setStatus(`OK (Jobs: ${data.pending} pending, ${data.running} running, ${data.finished} finished)`);
    } catch (err) {
      setStatus("Error: Connection failed");
    } finally {
      setConnecting(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Scrapyd Control</h1>
        <p className="text-sm text-muted">Manage remote deployments and distribute your scrapers across multiple nodes.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-[1fr_400px]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base font-medium">Remote Nodes</CardTitle>
              <CardDescription>Connect to your Scrapyd instances.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between rounded-lg border border-white/5 bg-white/5 p-4">
                <div className="flex items-center gap-3">
                  <div className="rounded-full bg-green-500/20 p-2">
                    <Server className="h-4 w-4 text-green-400" />
                  </div>
                  <div>
                    <div className="text-sm font-medium">Local Node</div>
                    <div className="text-[10px] text-muted">http://localhost:6800</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-[10px] font-semibold text-green-400 uppercase">Online</span>
                  <Button variant="ghost" size="sm">Manage</Button>
                </div>
              </div>

              <div className="border-t border-white/5 pt-4">
                <Button variant="outline" className="w-full border-dashed">
                  <Plus className="mr-2 h-4 w-4" />
                  Add Remote Scrapyd Server
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Connection Tester</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Server URL</Label>
                <div className="relative">
                  <Globe className="absolute left-2.5 top-2.5 h-4 w-4 text-muted" />
                  <Input 
                    value={serverUrl}
                    onChange={(e) => setServerUrl(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </div>
              <Button className="w-full" onClick={checkStatus} disabled={connecting}>
                {connecting ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Activity className="mr-2 h-4 w-4" />}
                Test Connection
              </Button>
              {status && (
                <div className={`rounded-md p-3 text-xs ${status.includes("Error") ? "bg-red-500/10 text-red-400" : "bg-green-500/10 text-green-400"}`}>
                  {status}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
