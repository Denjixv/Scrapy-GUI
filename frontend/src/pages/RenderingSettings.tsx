import { Code2, Globe, Settings, Monitor } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Switch } from "@/components/ui/switch";

export function RenderingSettings() {
  const [engine, setEngine] = useState<"playwright" | "splash">("playwright");
  const [headless, setHeadless] = useState(true);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">JS Rendering</h1>
        <p className="text-sm text-muted">Configure JavaScript execution engines for dynamic websites.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Monitor className="h-4 w-4 text-accent" />
              Engine Selection
            </CardTitle>
            <CardDescription>Choose the primary rendering engine.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="flex gap-4">
              <button 
                className={`flex-1 p-4 rounded-xl border transition-all text-left ${engine === "playwright" ? "border-accent bg-accent/10 ring-1 ring-accent" : "border-white/10 bg-white/5 opacity-50 hover:opacity-100"}`}
                onClick={() => setEngine("playwright")}
              >
                <div className="font-bold mb-1">Playwright</div>
                <div className="text-[10px] text-muted">Modern, supports Chrome/Edge/Firefox. Recommended.</div>
              </button>
              <button 
                className={`flex-1 p-4 rounded-xl border transition-all text-left ${engine === "splash" ? "border-accent bg-accent/10 ring-1 ring-accent" : "border-white/10 bg-white/5 opacity-50 hover:opacity-100"}`}
                onClick={() => setEngine("splash")}
              >
                <div className="font-bold mb-1">Splash</div>
                <div className="text-[10px] text-muted">Lightweight, requires Docker. Best for bulk tasks.</div>
              </button>
            </div>

            <div className="space-y-4 pt-2">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <div className="text-sm font-medium">Headless Mode</div>
                  <div className="text-xs text-muted">Run browser without a visible window.</div>
                </div>
                <Switch checked={headless} onCheckedChange={setHeadless} />
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Code2 className="h-4 w-4 text-sky-400" />
              Auto-Injection
            </CardTitle>
            <CardDescription>How the engine is integrated into Scrapy.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="rounded-md bg-black/40 p-4 font-mono text-[10px] leading-relaxed">
              <div className="text-muted"># Automatically added to settings.py:</div>
              <div className="text-accent">DOWNLOADER_MIDDLEWARES = &#123;</div>
              <div className="pl-4">'scrapy_playwright.handler.ScrapyPlaywrightDownloadHandler': 1000,</div>
              <div className="text-accent">&#125;</div>
            </div>
            <p className="text-[10px] text-muted">The GUI will automatically manage these settings based on your choice.</p>
          </CardContent>
        </Card>
      </div>

      <div className="flex justify-end">
        <Button size="lg">Save Engine Configuration</Button>
      </div>
    </div>
  );
}
