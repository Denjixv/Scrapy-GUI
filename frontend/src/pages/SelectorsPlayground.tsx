import { Code2, Globe, Loader2, Play, Search } from "lucide-react";
import { useState } from "react";
import { API_BASE } from "@/lib/api";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";

export function SelectorsPlayground() {
  const [url, setUrl] = useState("");
  const [selector, setSelector] = useState("");
  const [type, setType] = useState<"css" | "xpath">("css");
  const [results, setResults] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onTest() {
    if (!url || !selector) return;
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/playground/test`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, selector, type }),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      setResults(data.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch or evaluate");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Selectors Playground</h1>
        <p className="text-sm text-muted">Test your CSS or XPath selectors against a live URL before writing your spider.</p>
      </div>

      <div className="grid gap-6 md:grid-cols-[400px_1fr]">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Input</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <Label>Target URL</Label>
                <div className="relative">
                  <Globe className="absolute left-2.5 top-2.5 h-4 w-4 text-muted" />
                  <Input 
                    placeholder="https://example.com" 
                    className="pl-9"
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                  />
                </div>
              </div>

              <div className="space-y-2">
                <Label>Selector Type</Label>
                <Tabs value={type} onValueChange={(v) => setType(v as "css" | "xpath")}>
                  <TabsList className="grid w-full grid-cols-2">
                    <TabsTrigger value="css">CSS</TabsTrigger>
                    <TabsTrigger value="xpath">XPath</TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>

              <div className="space-y-2">
                <Label>Selector String</Label>
                <div className="relative">
                  <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted" />
                  <Input 
                    placeholder={type === "css" ? ".title, h1" : "//h1/text()"} 
                    className="pl-9"
                    value={selector}
                    onChange={(e) => setSelector(e.target.value)}
                  />
                </div>
              </div>

              <Button className="w-full" onClick={onTest} disabled={loading || !url || !selector}>
                {loading ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Play className="mr-2 h-4 w-4" />}
                Run Test
              </Button>

              {error && <p className="text-xs text-red-400">{error}</p>}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          <Card className="flex h-full min-h-[500px] flex-col overflow-hidden">
            <CardHeader className="border-b border-white/5 bg-white/5 py-3">
              <CardTitle className="flex items-center gap-2 text-sm">
                <Code2 className="h-4 w-4" />
                Results {results.length > 0 && `(${results.length})`}
              </CardTitle>
            </CardHeader>
            <CardContent className="flex-1 overflow-y-auto p-0">
              {results.length === 0 ? (
                <div className="flex h-full items-center justify-center text-sm text-muted">
                  No results to display. Run a test to see extracted data.
                </div>
              ) : (
                <div className="divide-y divide-white/5">
                  {results.map((res, i) => (
                    <div key={i} className="p-3 font-mono text-xs hover:bg-white/5">
                      <div className="mb-1 text-[10px] text-accent uppercase">Match {i + 1}</div>
                      <div className="break-all whitespace-pre-wrap">{res}</div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
