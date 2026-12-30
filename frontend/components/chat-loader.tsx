"use client";

// Loads the chat only in the browser, because it reads the browser's storage.

import dynamic from "next/dynamic";

export const ChatLoader = dynamic(
  () => import("@/components/chat").then((file) => file.Chat),
  {
    ssr: false,
    loading: () => (
      <p role="status" className="p-8 text-center text-muted-foreground">
        Loading the chat...
      </p>
    ),
  },
);
