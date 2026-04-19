import { Globe, Loader2, Play, Terminal } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { API_BASE } from "@/lib/api";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function ScrapyShell() {
  const [url, setUrl] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [history, setHistory] = useState<string[]>(["Scrapy Shell Web Console", "Enter a URL to begin..."]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  async function onInit() {
    if (!url) return;
    setLoading(true);
    setHistory((prev) => [...prev, `> Initializing shell for ${url}...`]);
    try {
      const res = await fetch(`${API_BASE}/api/shell/init`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Init failed");
      setSessionId(data.session_id);
      setHistory((prev) => [...prev, data.message]);
    } catch (err) {
      setHistory((prev) => [...prev, `Error: ${err instanceof Error ? err.message : String(err)}`]);
    } finally {
      setLoading(false);
    }
  }

  async function onExec(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || !sessionId || loading) return;

    const cmd = input.trim();
    setInput("");
    setHistory((prev) => [...prev, `>>> ${cmd}`]);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/shell/exec`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId, command: cmd }),
      });
      const data = await res.json();
      setHistory((prev) => [...prev, data.output]);
    } catch (err) {
      setHistory((prev) => [...prev, "Connection error."]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6 h-[calc(100vh-8rem)] flex flex-col">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Scrapy Shell</h1>
          <p className="text-sm text-muted">Interactive terminal to test expressions against a live response.</p>
        </div>
        <div className="flex gap-2 items-end">
          <div className="space-y-1">
            <Label className="text-[10px] uppercase text-muted">Target URL</Label>
            <Input 
              placeholder="https://example.com" 
              className="h-9 w-64 bg-black/20"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
          </div>
          <Button onClick={onInit} disabled={loading || !url} className="h-9">
            {loading && !sessionId ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            {sessionId ? "Reset Shell" : "Initialize"}
          </Button>
        </div>
      </div>

      <Card className="flex-1 overflow-hidden border-white/10 bg-black flex flex-col shadow-2xl">
        <CardHeader className="border-b border-white/5 bg-white/5 py-2 px-4 flex-row items-center gap-2">
          <Terminal className="h-4 w-4 text-accent" />
          <CardTitle className="text-xs font-mono text-muted uppercase tracking-widest">Interactive Session</CardTitle>
        </CardHeader>
        <CardContent className="flex-1 overflow-y-auto p-4 font-mono text-sm text-zinc-300 space-y-1 scrollbar-thin scrollbar-thumb-white/10">
          {history.map((line, i) => (
            <div key={i} className="whitespace-pre-wrap break-all leading-relaxed">
              {line}
            </div>
          ))}
          {loading && sessionId && (
            <div className="text-accent animate-pulse">...</div>
          )}
          <div ref={scrollRef} />
        </CardContent>
        <div className="p-2 bg-white/5 border-t border-white/5">
          <form className="flex items-center gap-2 px-2" onSubmit={onExec}>
            <span className="text-accent font-bold shrink-0">{">>>"}</span>
            <input 
              className="flex-1 bg-transparent border-none outline-none text-sm font-mono focus:ring-0 py-1"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={!sessionId || loading}
              placeholder={sessionId ? "type python code (e.g. response.css('h1').get())" : "Initialize shell first"}
              autoFocus
            />
          </form>
        </div>
      </Card>
    </div>
  );
}
