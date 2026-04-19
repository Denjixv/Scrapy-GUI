import { ArrowDownLeft, ArrowUpRight, Eye, Search } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

export function RequestInspector() {
  const [requests, setRequests] = useState([
    { id: 1, method: "GET", url: "https://example.com/", status: 200, size: "12.4 KB", time: "142ms" },
    { id: 2, method: "GET", url: "https://example.com/assets/main.css", status: 200, size: "4.1 KB", time: "45ms" },
    { id: 3, method: "POST", url: "https://api.example.com/v1/auth", status: 403, size: "0.2 KB", time: "210ms" },
  ]);

  return (
    <div className="space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Request Inspector</h1>
          <p className="text-sm text-muted">Monitor outgoing requests and incoming responses in real-time.</p>
        </div>
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-4 w-4 text-muted" />
          <Input placeholder="Filter by URL or status..." className="pl-9 w-64" />
        </div>
      </div>

      <div className="grid gap-6">
        <Card>
          <CardContent className="p-0 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-white/5 text-xs text-muted uppercase">
                <tr>
                  <th className="px-4 py-3 text-left font-medium">Method</th>
                  <th className="px-4 py-3 text-left font-medium">URL</th>
                  <th className="px-4 py-3 text-left font-medium">Status</th>
                  <th className="px-4 py-3 text-left font-medium">Size</th>
                  <th className="px-4 py-3 text-left font-medium">Time</th>
                  <th className="px-4 py-3 text-right font-medium">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {requests.map((r) => (
                  <tr key={r.id} className="group hover:bg-white/[0.02]">
                    <td className="px-4 py-3">
                      <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${r.method === "POST" ? "bg-blue-500/20 text-blue-400" : "bg-green-500/20 text-green-400"}`}>
                        {r.method}
                      </span>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs max-w-md truncate">{r.url}</td>
                    <td className="px-4 py-3">
                      <span className={`font-mono ${r.status >= 400 ? "text-red-400" : "text-green-400"}`}>
                        {r.status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-muted">{r.size}</td>
                    <td className="px-4 py-3 text-muted">{r.time}</td>
                    <td className="px-4 py-3 text-right">
                      <Button variant="ghost" size="icon" className="h-8 w-8 opacity-0 group-hover:opacity-100 transition">
                        <Eye className="h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <Card className="bg-white/5 border-none">
          <CardHeader className="py-3">
            <CardTitle className="text-xs uppercase text-muted flex items-center gap-2">
              <ArrowUpRight className="h-3 w-3 text-blue-400" /> Outgoing Bandwidth
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">1.2 MB</div>
          </CardContent>
        </Card>
        <Card className="bg-white/5 border-none">
          <CardHeader className="py-3">
            <CardTitle className="text-xs uppercase text-muted flex items-center gap-2">
              <ArrowDownLeft className="h-3 w-3 text-green-400" /> Incoming Bandwidth
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold tracking-tight">24.8 MB</div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
