// Keeps the chat in this browser tab, so refreshing the page doesn't lose it.

import type { Role } from "@/lib/api";

const KEY = "lending-policy-assistant-chat";

export type Message = {
  from: "user" | "assistant";
  text: string;
  failed?: boolean;
};

// role is null until the user picks one.
export type SavedChat = {
  sessionId: string;
  role: Role | null;
  messages: Message[];
};

/** A new ID makes the backend start with an empty history. */
export function newChat(role: Role | null): SavedChat {
  return { sessionId: crypto.randomUUID(), role, messages: [] };
}

/** Return the saved chat, or a new one if there is nothing usable. */
export function loadChat(): SavedChat {
  // Storage can be blocked or hold old data, and the page must still work.
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) ?? "null");
    if (saved?.sessionId && Array.isArray(saved.messages)) return saved;
  } catch {}
  return newChat(null);
}

export function saveChat(chat: SavedChat) {
  try {
    sessionStorage.setItem(KEY, JSON.stringify(chat));
  } catch {}
}
