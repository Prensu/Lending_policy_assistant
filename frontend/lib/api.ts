// Every call to our backend API lives in this file.

// The address comes from frontend/.env.local, so it is never written in code.
const API_URL = process.env.NEXT_PUBLIC_API_URL;

// Stop with a clear message if someone forgot to set it.
if (!API_URL) {
  throw new Error("NEXT_PUBLIC_API_URL is missing. Add it to frontend/.env.local.");
}

type Status = "ok" | "down" | "unknown";

// Matches the JSON that the backend's /health address returns.
// "unknown" is ours: we use it when the API cannot be reached.
export type Health = { api: Status; bank: Status; policy: Status };

/** Ask the API for the status of every service. */
export async function getHealth(): Promise<Health> {
  try {
    const response = await fetch(`${API_URL}/health`, {
      // Stop waiting after 5 seconds. The API itself needs up to 2.
      signal: AbortSignal.timeout(5000),
    });
    if (!response.ok) throw new Error("The API returned an error");
    return await response.json();
  } catch {
    // Only the API can check the others, so without it we don't know.
    return { api: "down", bank: "unknown", policy: "unknown" };
  }
}

// The backend has the same two roles. It decides what each one can see.
export type Role = "employee" | "customer";

// Matches the JSON that the backend's /chat address returns.
export type ChatOut = { reply: string };

/** Send one chat message and wait for the whole answer. */
export async function sendMessage(
  sessionId: string,
  role: Role,
  message: string,
): Promise<ChatOut> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, role, message }),
      // The API stops after 60 seconds, so we wait a little longer than that.
      signal: AbortSignal.timeout(70_000),
    });
  } catch {
    throw new Error("The assistant can't be reached. Please try again in a moment.");
  }

  if (!response.ok) {
    // The API explains most problems in "detail", in words we can show.
    const body = await response.json().catch(() => null);
    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : "Something went wrong. Please try again.",
    );
  }
  return await response.json();
}
