import { Database, FileJson, Filter, GitBranch, Plus } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function PipelinesManager() {
  const [pipelines, setPipelines] = useState([
    { id: 1, name: "DuplicatesFilter", priority: 100, enabled: true },
    { id: 2, name: "JsonExportPipeline", priority: 300, enabled: true },
    { id: 3, name: "SQLiteStorePipeline", priority: 800, enabled: false },
  ]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Item Pipelines</h1>
        <p className="text-sm text-muted">Configure how scraped data is cleaned, validated, and stored.</p>
      </div>

      <div className="grid gap-6">
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <div>
              <CardTitle className="text-base font-medium">Active Pipelines</CardTitle>
              <CardDescription>Drag and drop to reorder priority (coming soon).</CardDescription>
            </div>
            <Button size="sm">
              <Plus className="mr-2 h-4 w-4" />
              Add Pipeline
            </Button>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {pipelines.map((p) => (
                <div key={p.id} className="flex items-center justify-between rounded-lg border border-white/5 bg-white/5 p-4 transition hover:bg-white/[0.08]">
                  <div className="flex items-center gap-3">
                    <div className="rounded-md bg-accent/20 p-2">
                      <GitBranch className="h-4 w-4 text-accent" />
                    </div>
                    <div>
                      <div className="text-sm font-medium">{p.name}</div>
                      <div className="text-[10px] text-muted">Priority: {p.priority}</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-4">
                    <div className={`h-2 w-2 rounded-full ${p.enabled ? "bg-green-500" : "bg-white/20"}`} />
                    <Button variant="ghost" size="sm">Configure</Button>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        <StatCard icon={<Filter className="h-4 w-4" />} label="Validation" count="2 active" />
        <StatCard icon={<FileJson className="h-4 w-4" />} label="Export" count="1 active" />
        <StatCard icon={<Database className="h-4 w-4" />} label="Database" count="0 active" />
      </div>
    </div>
  );
}

function StatCard({ icon, label, count }: { icon: React.ReactNode, label: string, count: string }) {
  return (
    <Card className="bg-white/5 border-none">
      <CardContent className="pt-4 flex items-center gap-3">
        <div className="text-accent">{icon}</div>
        <div>
          <div className="text-[10px] uppercase text-muted">{label}</div>
          <div className="text-sm font-semibold">{count}</div>
        </div>
      </CardContent>
    </Card>
  );
}
