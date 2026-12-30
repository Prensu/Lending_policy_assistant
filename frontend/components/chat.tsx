"use client";

// The chat screen: pick a role, ask, and read the answer.

import { type FormEvent, useEffect, useRef, useState } from "react";
import { Landmark, Plus, SendHorizontal, UserRoundCog } from "lucide-react";
import { MotionConfig } from "motion/react";

import { MessageBubble } from "@/components/message-bubble";
import { RolePicker } from "@/components/role-picker";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { type Role, sendMessage } from "@/lib/api";
import { loadChat, type Message, newChat, saveChat } from "@/lib/saved-chat";

// Only employees can ask about policy, so each role gets its own examples.
const STARTERS: Record<Role, string[]> = {
  employee: [
    "What is the maximum home loan amount?",
    "What changed in the latest securities loan policy?",
    "Which district is Pokhara in?",
  ],
  customer: [
    "What home loans do you offer?",
    "Where can I find an ATM in Kaski?",
    "Which district is Pokhara in?",
  ],
};

export function Chat() {
  // Passing the function itself makes React read the storage only once.
  const [chat, setChat] = useState(loadChat);
  const [input, setInput] = useState("");
  const [waiting, setWaiting] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  // After every change, save the chat and scroll to the newest message.
  useEffect(() => {
    saveChat(chat);
    bottom.current?.scrollIntoView({ block: "end" });
  }, [chat, waiting]);

  function startNewChat(role: Role | null) {
    setChat(newChat(role));
    setInput("");
  }

  function addMessage(message: Message) {
    // The function form always adds to the newest version of the chat.
    setChat((old) => ({ ...old, messages: [...old.messages, message] }));
  }

  async function send(text: string) {
    const message = text.trim();
    if (!message || waiting || !chat.role) return;

    addMessage({ from: "user", text: message });
    setInput("");
    setWaiting(true);
    try {
      const { reply } = await sendMessage(chat.sessionId, chat.role, message);
      addMessage({ from: "assistant", text: reply });
    } catch (error) {
      const reason = error instanceof Error ? error.message : "Something went wrong.";
      addMessage({ from: "assistant", text: reason, failed: true });
      // Put the question back, so the user can send it again.
      setInput(message);
    } finally {
      setWaiting(false);
    }
  }

  function handleSubmit(event: FormEvent) {
    // Without this, the browser would reload the page.
    event.preventDefault();
    send(input);
  }

  return (
    // "user" turns the motion off for people who asked their device for less.
    <MotionConfig reducedMotion="user">
      <div className="flex h-dvh flex-col">
        <header className="border-b">
          <div className="mx-auto flex w-full max-w-3xl items-center gap-2 px-4 py-3">
            <Landmark className="shrink-0 text-primary" aria-hidden />
            <h1 className="truncate text-lg font-semibold">Lending policy assistant</h1>
            {chat.role && (
              <div className="ml-auto flex items-center gap-2">
                <Badge variant="secondary" className="capitalize">
                  {chat.role}
                </Badge>
                {/* Both buttons wait, so an old answer can't land in a new chat. */}
                <Button
                  variant="ghost"
                  disabled={waiting}
                  onClick={() => startNewChat(null)}
                  aria-label="Change role"
                >
                  <UserRoundCog aria-hidden />
                  <span className="hidden sm:inline">Change role</span>
                </Button>
                <Button
                  variant="outline"
                  disabled={waiting}
                  onClick={() => startNewChat(chat.role)}
                  aria-label="New chat"
                >
                  <Plus aria-hidden />
                  <span className="hidden sm:inline">New chat</span>
                </Button>
              </div>
            )}
          </div>
        </header>

        <main className="flex-1 overflow-y-auto">
          <div className="mx-auto w-full max-w-3xl px-4">
            {!chat.role && <RolePicker onPick={startNewChat} />}

            {chat.role && chat.messages.length === 0 && (
              <section className="py-10">
                <h2 className="text-2xl font-semibold">What would you like to know?</h2>
                <p className="mt-1 mb-6 text-muted-foreground">
                  Type a question, or start with one of these.
                </p>
                <div className="flex flex-col items-start gap-2">
                  {STARTERS[chat.role].map((question) => (
                    <Button
                      key={question}
                      variant="outline"
                      size="lg"
                      onClick={() => send(question)}
                    >
                      {question}
                    </Button>
                  ))}
                </div>
              </section>
            )}

            {/* aria-live makes screen readers read new messages aloud. */}
            <div aria-live="polite" className="space-y-6 py-6">
              {chat.messages.map((message, index) => (
                <MessageBubble key={index} message={message} />
              ))}
              {waiting && (
                <p role="status" className="animate-pulse text-muted-foreground">
                  Looking for the answer...
                </p>
              )}
            </div>
            <div ref={bottom} />
          </div>
        </main>

        {chat.role && (
          <footer className="border-t">
            <form
              onSubmit={handleSubmit}
              className="mx-auto flex w-full max-w-3xl gap-2 px-4 py-3"
            >
              <Input
                value={input}
                onChange={(event) => setInput(event.target.value)}
                placeholder="Ask a question"
                aria-label="Your question"
                maxLength={2000}
                autoFocus
                className="h-10"
              />
              <Button
                type="submit"
                aria-label="Send"
                disabled={waiting || !input.trim()}
                className="size-10"
              >
                <SendHorizontal aria-hidden />
              </Button>
            </form>
          </footer>
        )}
      </div>
    </MotionConfig>
  );
}
