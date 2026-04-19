import { Browser, Lock, Play, Settings, Loader2, Sparkles } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { launchZainTech } from "@/lib/api";

export function ZainTechScraper() {
  const [url, setUrl] = useState("");
  const [useEdge, setUseEdge] = useState(true);
  const [showBrowser, setShowBrowser] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onLaunch() {
    if (!url || busy) return;
    setBusy(true);
    setError(null);
    try {
      await launchZainTech(url, showBrowser);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch ZainTech engine");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">ZainTech Super Scrapper</h1>
        <p className="text-sm text-muted">Advanced engine for high-security environments (Duo MFA, SSO).</p>
      </div>

      <div className="grid gap-6 md:grid-cols-[1fr_350px]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Target Configuration</CardTitle>
              <CardDescription>Enter the URL and parameters for the ZainTech environment.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Target URL</Label>
                <Input 
                  placeholder="https://zaintech.service-now.com/..." 
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                />
              </div>
              <div className="flex items-center justify-between rounded-lg border border-white/5 bg-white/5 p-3">
                <div className="space-y-0.5">
                  <div className="text-sm font-medium">Browser Interactive Mode</div>
                  <div className="text-xs text-muted">Keep window open for Duo MFA login.</div>
                </div>
                <Switch 
                  checked={showBrowser}
                  onCheckedChange={setShowBrowser}
                />
              </div>
              <Button className="w-full" size="lg" onClick={onLaunch} disabled={!url || busy}>
                {busy ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Play className="mr-2 h-4 w-4" />}
                Launch ZainTech Engine
              </Button>
              {error && <p className="text-xs text-red-400">{error}</p>}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <Settings className="h-4 w-4" />
                Environment Settings
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label className="text-[10px] uppercase">Browser Engine</Label>
                <select className="w-full rounded-md border border-white/10 bg-black/20 p-2 text-sm">
                  <option>Microsoft Edge (System)</option>
                  <option>Chromium (Bundled)</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label className="text-[10px] uppercase">Edge Profile</Label>
                <Input placeholder="Default" defaultValue="Default" className="h-8 text-xs" />
              </div>
              <div className="flex items-center gap-2 rounded-md bg-blue-500/10 p-2 text-[10px] text-blue-200">
                <Lock className="h-3 w-3" />
                Duo MFA enabled: Session will wait for manual approval.
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

// Simple Switch component since we don't have it yet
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
