import { Bot, Loader2, Send, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";

import { API_BASE } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/i18n/I18nContext";

type Message = {
  role: "user" | "bot";
  content: string;
};

export function AiChat() {
  const { t } = useI18n();
  const [messages, setMessages] = useState<Message[]>([
    { role: "bot", content: "Hello! I am your Scrapy AI Agent. How can I help you today? I can help you write spiders, debug errors, or explain Scrapy settings." },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [isReady, setIsReady] = useState(false);
  const [initializing, setInitializing] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    checkStatus();
  }, []);

  async function checkStatus() {
    try {
      const res = await fetch(`${API_BASE}/api/ai/status`);
      const data = await res.json();
      setIsReady(data.ready);
    } catch (err) {
      console.error("Status check failed", err);
    }
  }

  async function onInit() {
    setInitializing(true);
    try {
      await fetch(`${API_BASE}/api/ai/init`, { method: "POST" });
      // Poll for readiness
      const interval = setInterval(async () => {
        const res = await fetch(`${API_BASE}/api/ai/status`);
        const data = await res.json();
        if (data.ready) {
          setIsReady(true);
          setInitializing(false);
          clearInterval(interval);
          setMessages(prev => [...prev, { role: "bot", content: "AI is now READY! How can I help you?" }]);
        }
      }, 2000);
    } catch (err) {
      setInitializing(false);
    }
  }

  useEffect(() => {
    scrollRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function onSend(e?: React.FormEvent) {
    e?.preventDefault();
    if (!input.trim() || loading) return;

    const userMsg = input.trim();
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: userMsg }]);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/ai/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMsg }),
      });
      
      if (!res.body) throw new Error("No response body");
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let fullReply = "";
      
      // Add empty bot message that we will populate
      setMessages((prev) => [...prev, { role: "bot", content: "" }]);

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value);
        fullReply += chunk;
        setMessages((prev) => {
          const updated = [...prev];
          updated[updated.length - 1] = { role: "bot", content: fullReply };
          return updated;
        });
      }
    } catch (err) {
      setMessages((prev) => [...prev, { role: "bot", content: "Error: Could not connect to the AI Agent." }]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex h-[calc(100vh-8rem)] flex-col gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">AI Assistant</h1>
        <p className="text-sm text-muted">Chat with your local AI agent to fix or generate Scrapy code.</p>
      </div>

      <Card className="flex flex-1 flex-col overflow-hidden border-white/10 bg-black/20">
        {!isReady && (
          <div className="absolute inset-0 z-10 flex flex-col items-center justify-center bg-black/60 backdrop-blur-sm">
            <Bot className="mb-4 h-12 w-12 text-accent animate-pulse" />
            <h2 className="mb-2 text-xl font-medium">AI Agent is Sleeping</h2>
            <p className="mb-6 text-sm text-white/60">Local model needs to be loaded into memory.</p>
            <Button 
              size="lg" 
              onClick={onInit} 
              disabled={initializing}
              className="bg-accent hover:bg-accent/80 text-accent-foreground font-bold px-8"
            >
              {initializing ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Loading Model...
                </>
              ) : (
                "MAKE AI READY"
              )}
            </Button>
            <p className="mt-4 text-xs text-white/40 italic">This will use about 2-4GB of RAM.</p>
          </div>
        )}
        <CardContent className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((msg, i) => (
            <div key={i} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`flex max-w-[80%] gap-3 rounded-lg p-3 ${msg.role === "user" ? "bg-accent text-accent-foreground" : "bg-white/5 text-foreground"}`}>
                <div className="mt-1 shrink-0">
                  {msg.role === "user" ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4 text-accent" />}
                </div>
                <div className="whitespace-pre-wrap text-sm">{msg.content}</div>
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="flex gap-3 rounded-lg bg-white/5 p-3 text-foreground">
                <Loader2 className="h-4 w-4 animate-spin text-accent" />
                <span className="text-sm italic">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={scrollRef} />
        </CardContent>
        <div className="border-t border-white/10 p-4">
          <form className="flex gap-2" onSubmit={onSend}>
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask anything about Scrapy..."
              disabled={loading}
              className="bg-black/40"
            />
            <Button type="submit" size="icon" disabled={loading || !input.trim()}>
              <Send className="h-4 w-4" />
            </Button>
          </form>
        </div>
      </Card>
    </div>
  );
}
