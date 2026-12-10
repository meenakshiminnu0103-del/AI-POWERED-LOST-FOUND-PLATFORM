import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useAuth } from "@/contexts/AuthContext";
import { apiRequest, apiUrl, getStoredToken } from "@/services/api";
import type { AppNotification } from "@/types";

interface NotificationContextValue {
  notifications: AppNotification[];
  unreadCount: number;
  refreshNotifications: () => Promise<void>;
  markAsRead: (id: string) => Promise<void>;
  markAllRead: () => Promise<void>;
}

const NotificationContext = createContext<NotificationContextValue | undefined>(undefined);

export function NotificationProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const [notifications, setNotifications] = useState<AppNotification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);

  const refreshNotifications = useCallback(async () => {
    if (!user) {
      setNotifications([]);
      setUnreadCount(0);
      return;
    }
    try {
      const data = await apiRequest<{ notifications: AppNotification[]; unread_count: number }>("/api/notifications");
      setNotifications(data.notifications);
      setUnreadCount(data.unread_count);
    } catch {
      // ignore transient error
    }
  }, [user]);

  useEffect(() => {
    refreshNotifications();
  }, [refreshNotifications]);

  // Real-time Server-Sent Events subscription (mirrors Supabase Realtime channel)
  useEffect(() => {
    if (!user) return;
    const token = getStoredToken();
    if (!token) return;

    const es = new EventSource(apiUrl(`/api/notifications/stream?token=${encodeURIComponent(token)}`));
    es.addEventListener("notification", (evt) => {
      try {
        const incoming = JSON.parse((evt as MessageEvent).data) as AppNotification;
        setNotifications((prev) => [incoming, ...prev]);
        setUnreadCount((c) => c + 1);
      } catch {
        // ignore malformed event
      }
    });
    return () => {
      es.close();
    };
  }, [user]);

  const markAsRead = async (id: string) => {
    await apiRequest(`/api/notifications/${id}/read`, { method: "POST" });
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
    setUnreadCount((c) => Math.max(0, c - 1));
  };

  const markAllRead = async () => {
    await apiRequest("/api/notifications/read-all", { method: "POST" });
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
    setUnreadCount(0);
  };

  return (
    <NotificationContext.Provider value={{ notifications, unreadCount, refreshNotifications, markAsRead, markAllRead }}>
      {children}
    </NotificationContext.Provider>
  );
}

export function useNotifications() {
  const ctx = useContext(NotificationContext);
  if (!ctx) throw new Error("useNotifications must be used inside NotificationProvider");
  return ctx;
}
