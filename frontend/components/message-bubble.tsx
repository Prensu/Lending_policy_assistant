// One message in the chat, with its sources if it has any.

import { CircleAlert, Landmark } from "lucide-react";
import { motion } from "motion/react";
import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

import type { Message } from "@/lib/saved-chat";
import { splitSources } from "@/lib/sources";
import { cn } from "@/lib/utils";

// Tailwind removes the browser's own list and table styles, so we add them back.
const MARKDOWN_STYLE = cn(
  "space-y-3 [&_ol]:list-decimal [&_ol]:pl-5 [&_ul]:list-disc [&_ul]:pl-5",
  "[&_a]:text-primary [&_a]:underline",
  "[&_table]:block [&_table]:overflow-x-auto",
  "[&_td]:border [&_td]:px-2 [&_td]:py-1 [&_th]:border [&_th]:px-2 [&_th]:py-1",
);

export function MessageBubble({ message }: { message: Message }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      {message.from === "user" ? (
        <p className="ml-auto w-fit max-w-[85%] rounded-2xl bg-primary px-4 py-2 break-words whitespace-pre-wrap text-primary-foreground">
          {message.text}
        </p>
      ) : (
        <Answer message={message} />
      )}
    </motion.div>
  );
}

function Answer({ message }: { message: Message }) {
  if (message.failed) {
    return (
      <p
        role="alert"
        className="flex w-fit gap-2 rounded-2xl bg-destructive/10 px-4 py-2 text-destructive"
      >
        <CircleAlert className="mt-0.5 size-5 shrink-0" aria-hidden />
        {message.text}
      </p>
    );
  }

  const { text, sources } = splitSources(message.text);
  return (
    <div className="flex gap-3">
      <Landmark className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden />
      {/* min-w-0 lets a wide table scroll instead of stretching the page. */}
      <div className="min-w-0 flex-1 break-words">
        <div className={MARKDOWN_STYLE}>
          <Markdown remarkPlugins={[remarkGfm]}>{text}</Markdown>
        </div>
        {sources.length > 0 && (
          <div className="mt-3 rounded-lg border bg-muted/50 px-3 py-2 text-sm">
            <p className="font-medium">Sources</p>
            <ol className="mt-1 list-decimal pl-5 text-muted-foreground">
              {sources.map((source) => (
                <li key={source}>{source}</li>
              ))}
            </ol>
          </div>
        )}
      </div>
    </div>
  );
}
