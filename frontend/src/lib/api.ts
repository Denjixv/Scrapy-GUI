/** Vite dev: empty → same-origin + proxy. Production / file://: talk to local FastAPI. */
export const API_BASE = import.meta.env.DEV ? "" : "http://127.0.0.1:8899";

export type Project = { id: string; name: string; path: string; created_at: string };

export async function fetchProjects(): Promise<Project[]> {
  const r = await fetch(`${API_BASE}/api/projects`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function createProject(name: string): Promise<Project> {
  const r = await fetch(`${API_BASE}/api/projects/create`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function listSpiders(projectId: string): Promise<string[]> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/spiders`);
  if (!r.ok) throw new Error(await r.text());
  const j = await r.json();
  return j.spiders as string[];
}

export async function genspider(
  projectId: string,
  name: string,
  domain: string,
  template: string,
): Promise<{ path: string; code: string }> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/spiders`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, domain, template }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function fetchSpider(projectId: string, spiderName: string): Promise<{ path: string; code: string }> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/spiders/${spiderName}`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function saveSpider(projectId: string, spiderName: string, code: string): Promise<void> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/spiders/${spiderName}`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code }),
  });
  if (!r.ok) throw new Error(await r.text());
}

export async function launchZainTech(url: string, showBrowser: boolean): Promise<void> {
  const r = await fetch(`${API_BASE}/api/zaintech/launch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, show_browser: showBrowser }),
  });
  if (!r.ok) throw new Error(await r.text());
}

export async function startCrawl(projectId: string, spiderName: string, logLevel: string): Promise<{ job_id: string }> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/crawl/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ spider_name: spiderName, log_level: logLevel }),
  });
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function stopCrawl(jobId: string): Promise<void> {
  const r = await fetch(`${API_BASE}/api/crawl/stop`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ job_id: jobId }),
  });
  if (!r.ok) throw new Error(await r.text());
}

export async function fetchSettings(projectId: string): Promise<{ settings_py: string; overlay: Record<string, unknown> }> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/settings`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export async function saveOverlay(projectId: string, overlay: Record<string, unknown>): Promise<void> {
  const r = await fetch(`${API_BASE}/api/projects/${projectId}/settings/overlay`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ overlay }),
  });
  if (!r.ok) throw new Error(await r.text());
}

export async function fetchJobs(): Promise<
  Array<{
    id: string;
    project_id: string;
    spider_name: string;
    status: string;
    started_at: string;
    ended_at: string | null;
    project_name: string;
    stats: Record<string, unknown>;
  }>
> {
  const r = await fetch(`${API_BASE}/api/jobs`);
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}

export function logsWebSocketUrl(): string {
  if (import.meta.env.DEV) {
    const proto = window.location.protocol === "https:" ? "wss" : "ws";
    return `${proto}://${window.location.host}/ws/logs`;
  }
  return "ws://127.0.0.1:8899/ws/logs";
}
