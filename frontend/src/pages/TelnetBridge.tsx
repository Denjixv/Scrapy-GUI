import { Command, Loader2, Play, Power, Terminal } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function TelnetBridge() {
  const [port, setPort] = useState("6023");
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(false);

  async function toggleConnect() {
    setLoading(true);
    // Simulate connection
    await new Promise(r => setTimeout(r, 800));
    setConnected(!connected);
    setLoading(false);
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Telnet Bridge</h1>
        <p className="text-sm text-muted">Interact with running spiders via the built-in Telnet console.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-[350px_1fr]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Connection</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-xs text-muted uppercase font-semibold">Telnet Port</label>
                <Input value={port} onChange={(e) => setPort(e.target.value)} disabled={connected} />
              </div>
              <Button className="w-full" variant={connected ? "destructive" : "default"} onClick={toggleConnect} disabled={loading}>
                {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : connected ? <Power className="mr-2 h-4 w-4" /> : <Terminal className="mr-2 h-4 w-4" />}
                {connected ? "Disconnect" : "Connect to Spider"}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-sm text-accent">Quick Actions</CardTitle>
              <CardDescription>Common Telnet commands.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-2">
              <Button variant="outline" className="w-full justify-start text-xs h-8" disabled={!connected}>
                <Play className="mr-2 h-3 w-3" /> engine.pause()
              </Button>
              <Button variant="outline" className="w-full justify-start text-xs h-8" disabled={!connected}>
                <Play className="mr-2 h-3 w-3" /> engine.unpause()
              </Button>
              <Button variant="outline" className="w-full justify-start text-xs h-8" disabled={!connected}>
                <Play className="mr-2 h-3 w-3" /> engine.stop()
              </Button>
            </CardContent>
          </Card>
        </div>

        <Card className="flex flex-col bg-black border-white/10 overflow-hidden min-h-[500px]">
          <CardHeader className="py-2 bg-white/5 border-b border-white/5">
            <CardTitle className="text-[10px] font-mono text-muted uppercase tracking-widest flex items-center gap-2">
              <Command className="h-3 w-3" /> Console Session
            </CardTitle>
          </CardHeader>
          <CardContent className="flex-1 p-4 font-mono text-xs text-green-400">
            {!connected ? (
              <div className="flex h-full items-center justify-center text-muted">
                Not connected to a running spider.
              </div>
            ) : (
              <div className="space-y-1">
              <div className="space-y-1">
                <div>{">>>"} Scrapy 2.11.0 Telnet Console</div>
                <div>{">>>"} Type 'help()' for available objects</div>
                <div>{">>>"} </div>
              </div>
              </div>
            )}
          </CardContent>
          {connected && (
            <div className="p-2 bg-white/5 border-t border-white/5">
              <div className="flex items-center gap-2 px-2">
                <span className="text-accent font-bold">{">>>"}</span>
                <input className="flex-1 bg-transparent border-none outline-none text-xs font-mono py-1" autoFocus />
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
