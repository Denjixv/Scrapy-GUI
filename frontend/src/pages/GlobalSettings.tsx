import { Globe, Shield, Zap } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";

export function GlobalSettings() {
  const [proxy, setProxy] = useState("");
  const [useProxy, setUseProxy] = useState(false);
  const [userAgent, setUserAgent] = useState("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36");

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Global Settings</h1>
        <p className="text-sm text-muted">Configure proxies, User-Agents, and shared scraping parameters.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Shield className="h-4 w-4 text-accent" />
              Proxy & VPN
            </CardTitle>
            <CardDescription>Routes your requests through a proxy server.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <Label>Enable Global Proxy</Label>
              <Switch checked={useProxy} onCheckedChange={setUseProxy} />
            </div>
            <div className="space-y-2">
              <Label>Proxy URL</Label>
              <Input 
                placeholder="http://user:pass@host:port" 
                value={proxy}
                onChange={(e) => setProxy(e.target.value)}
                disabled={!useProxy}
              />
            </div>
            <p className="text-[10px] text-muted">Note: Individual project settings will override this global proxy.</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Globe className="h-4 w-4 text-sky-400" />
              Browser Simulation
            </CardTitle>
            <CardDescription>Default headers for all outgoing requests.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="space-y-2">
              <Label>Default User-Agent</Label>
              <textarea 
                className="flex min-h-[80px] w-full rounded-md border border-white/10 bg-black/20 px-3 py-2 text-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                value={userAgent}
                onChange={(e) => setUserAgent(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-2 text-[10px] text-muted">
              <Zap className="h-3 w-3" />
              Auto-rotate User-Agents is coming in Phase 5.
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="flex justify-end">
        <Button>Save All Settings</Button>
      </div>
    </div>
  );
}

// Re-using the same Switch component logic
function Switch({ checked, onCheckedChange }: { checked: boolean, onCheckedChange: (v: boolean) => void }) {
  return (
    <button 
      type="button"
      onClick={() => onCheckedChange(!checked)}
      className={`relative inline-flex h-5 w-9 shrink-0 cursor-pointer items-center rounded-full transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background ${checked ? "bg-accent" : "bg-white/20"}`}
    >
      <span className={`pointer-events-none block h-4 w-4 rounded-full bg-white shadow-lg ring-0 transition-transform ${checked ? "translate-x-4" : "translate-x-1"}`} />
    </button>
  );
}
