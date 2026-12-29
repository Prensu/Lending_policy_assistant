// Every call to our backend API lives in this file.

// "??" means: use the second value if the first is not set.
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