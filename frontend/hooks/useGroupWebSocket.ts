"use client";

import { useEffect, useRef, useState } from "react";
import { getAccessToken, WS_BASE } from "@/services/api";
import type { GroupCart } from "@/types";

export interface GroupWsEvent {
  event: string;
  action?: string;
  group_id?: string;
  actor_name?: string;
  user_name?: string;
  item_name?: string;
  message?: string;
  order_id?: string;
  order_number?: string;
  cart?: GroupCart;
}

export function useGroupWebSocket(
  groupId: string | null | undefined,
  onEvent: (ev: GroupWsEvent) => void
) {
  const [connected, setConnected] = useState(false);
  const onEventRef = useRef(onEvent);
  onEventRef.current = onEvent;

  useEffect(() => {
    if (!groupId) return;
    const token = getAccessToken();
    if (!token) return;

    let ws: WebSocket | null = null;
    let pingTimer: ReturnType<typeof setInterval> | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    let unmounted = false;

    const connect = () => {
      if (unmounted) return;
      const url = `${WS_BASE}/ws/groups/${groupId}?token=${encodeURIComponent(token)}`;
      ws = new WebSocket(url);

      ws.onopen = () => {
        setConnected(true);
        pingTimer = setInterval(() => {
          if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 25000);
      };

      ws.onmessage = (evt) => {
        try {
          const data = JSON.parse(evt.data) as GroupWsEvent;
          if (data.event !== "pong") {
            onEventRef.current(data);
          }
        } catch {
          // ignore malformed messages
        }
      };

      ws.onclose = () => {
        setConnected(false);
        if (pingTimer) clearInterval(pingTimer);
        if (!unmounted) {
          reconnectTimer = setTimeout(connect, 2500);
        }
      };

      ws.onerror = () => {
        ws?.close();
      };
    };

    connect();

    return () => {
      unmounted = true;
      if (pingTimer) clearInterval(pingTimer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [groupId]);

  return { connected };
}
