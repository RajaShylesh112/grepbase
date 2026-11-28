import { useEffect, useRef, useState } from "react";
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
      <h1 className="text-xl font-bold">Realtime Inspector</h1>
      <div className="flex flex-wrap items-center gap-2">
        <input
          type="text"
          value={table}
          onChange={(e) => setTable(e.target.value)}
          placeholder="Table"
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        />
        <input
          type="text"
          value={channel}
          onChange={(e) => setChannel(e.target.value)}
          placeholder="Channel"
          className="rounded border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-sm"
        />
        <button
          type="button"
          onClick={connect}
          className="rounded bg-emerald-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-500"
        >
          {connected ? "Reconnect" : "Connect WebSocket"}
        </button>
        {connected && (
          <button
            type="button"
            onClick={sendBroadcast}
            className="rounded border border-zinc-700 px-3 py-1.5 text-sm hover:bg-zinc-800"
          >
            Send Broadcast
          </button>
        )}
      </div>

      <div className="rounded-lg border border-zinc-800 bg-zinc-900/50 p-4">
        <div className="mb-2 text-xs text-zinc-400">
          Status: {connected ? "Connected" : "Disconnected"}
        </div>
        <pre className="max-h-80 overflow-y-auto text-xs text-emerald-300">
          {events.length ? events.join("\n") : "No events received yet."}
        </pre>
      </div>
    </div>
  );
}
