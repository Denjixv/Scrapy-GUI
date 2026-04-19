import { Calendar, Clock, Loader2, Play, Plus, Trash2 } from "lucide-react";
import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export function CrawlScheduler() {
  const [tasks, setTasks] = useState([
    { id: 1, name: "Daily Price Check", spider: "amazon_spider", interval: "Every 24h", status: "Active" },
    { id: 2, name: "Weekly News Audit", spider: "cnn_spider", interval: "Every Monday", status: "Paused" },
  ]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Crawl Scheduler</h1>
        <p className="text-sm text-muted">Automate your scraping tasks with time-based triggers (Cron jobs).</p>
      </div>

      <div className="grid gap-6">
        <Card>
          <CardHeader className="flex-row items-center justify-between space-y-0">
            <div>
              <CardTitle className="text-base font-medium">Scheduled Tasks</CardTitle>
              <CardDescription>Manage your recurring scraping jobs.</CardDescription>
            </div>
            <Button size="sm">
              <Plus className="mr-2 h-4 w-4" />
              New Task
            </Button>
          </CardHeader>
          <CardContent>
            <div className="rounded-md border border-white/5 overflow-hidden">
              <table className="w-full text-sm">
                <thead className="bg-white/5 text-xs text-muted uppercase">
                  <tr>
                    <th className="px-4 py-3 text-left font-medium">Task Name</th>
                    <th className="px-4 py-3 text-left font-medium">Spider</th>
                    <th className="px-4 py-3 text-left font-medium">Interval</th>
                    <th className="px-4 py-3 text-left font-medium">Status</th>
                    <th className="px-4 py-3 text-right font-medium">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {tasks.map((t) => (
                    <tr key={t.id} className="hover:bg-white/[0.02]">
                      <td className="px-4 py-3 font-medium">{t.name}</td>
                      <td className="px-4 py-3 text-muted">{t.spider}</td>
                      <td className="px-4 py-3 text-muted flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {t.interval}
                      </td>
                      <td className="px-4 py-3">
                        <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${t.status === "Active" ? "bg-green-500/20 text-green-400" : "bg-white/10 text-muted"}`}>
                          {t.status}
                        </span>
                      </td>
                      <td className="px-4 py-3 text-right space-x-2">
                        <Button variant="ghost" size="icon" className="h-7 w-7"><Play className="h-3 w-3" /></Button>
                        <Button variant="ghost" size="icon" className="h-7 w-7 text-red-400"><Trash2 className="h-3 w-3" /></Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Local Scheduler Status</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-2 rounded-md bg-blue-500/10 p-3 text-xs text-blue-200">
              <Calendar className="h-4 w-4" />
              Scheduler Service is running in background mode.
            </div>
            <p className="text-[10px] text-muted">Tasks are executed using the project's local Scrapy runner.</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
