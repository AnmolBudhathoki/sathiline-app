import { apiRequest } from "./api.js";

export async function refreshUnreadCount() {
  try {
    const res = await apiRequest("/api/notifications");
    return res.unread_count || 0;
  } catch {
    return 0;
  }
}
