import { useEffect, useRef, useState } from "react";
import { Radio, Send } from "lucide-react";
import { useAuth } from "../hooks/useAuth";

export function RealtimePage() {
  const { activeProject, token } = useAuth();
  const [table, setTable] = useState("todos");
  const [channel, setChannel] = useState("room-1");
  const [events, setEvents] = useState<string[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    return () => {
      wsRef.current?.close();
    };
  }, []);

  function connect(): void {
    if (!activeProject || !token) return;
    wsRef.current?.close();
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const url = `${proto}//${window.location.host}/api/v1/projects/${activeProject.id}/realtime?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(url);
    ws.onopen = () => {
      setConnected(true);
      ws.send(JSON.stringify({ type: "subscribe", table }));
      ws.send(JSON.stringify({ type: "subscribe_channel", channel }));
    };
    ws.onmessage = (ev) => {
      setEvents((prev) => [String(ev.data), ...prev].slice(0, 50));
    };
    ws.onclose = () => setConnected(false);
    wsRef.current = ws;
  }

  function sendBroadcast(): void {
    wsRef.current?.send(
      JSON.stringify({
        type: "broadcast",
        channel,
        event: "ping",
        payload: { sentAt: new Date().toISOString() },
      })
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-lg font-semibold text-sb-text">Realtime Inspector</h1>
        <p className="text-xs text-sb-muted">
          Subscribe to Postgres table changes and broadcast channels over WebSockets.
        </p>
      </div>

      <div className="sb-card flex flex-wrap items-center gap-2 p-4">
        <input
          type="text"
          value={table}
          onChange={(e) => setTable(e.target.value)}
          placeholder="Table"
          className="sb-input font-mono text-xs"
        />
        <input
          type="text"
          value={channel}
          onChange={(e) => setChannel(e.target.value)}
          placeholder="Channel"
          className="sb-input font-mono text-xs"
        />
        <button type="button" onClick={connect} className="sb-btn-primary py-1.5 text-xs">
          <Radio className="h-3.5 w-3.5" />
          {connected ? "Reconnect" : "Connect WebSocket"}
        </button>
        {connected && (
          <button
            type="button"
            onClick={sendBroadcast}
            className="sb-btn-secondary py-1.5 text-xs"
          >
            <Send className="h-3.5 w-3.5" />
            Send Broadcast
          </button>
        )}
      </div>

      <div className="sb-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-sb-border bg-sb-surface-2/50 px-4 py-2 text-xs">
          <span className="font-medium text-sb-text">Event Stream</span>
          <span
            className={`rounded-full px-2 py-0.5 font-mono text-[10px] ${
              connected ? "bg-sb-brand/15 text-sb-brand" : "bg-sb-surface-2 text-sb-muted"
            }`}
          >
            {connected ? "Connected" : "Disconnected"}
          </span>
        </div>
        <pre className="max-h-80 overflow-y-auto p-4 font-mono text-xs text-sb-brand">
          {events.length ? events.join("\n") : "No events received yet."}
        </pre>
      </div>
    </div>
  );
}
