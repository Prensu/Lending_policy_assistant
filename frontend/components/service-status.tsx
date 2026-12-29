// Shows which parts of the backend are working.

import { connection } from "next/server";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { getHealth, type Health } from "@/lib/api";

const SERVICES: { key: keyof Health; label: string }[] = [
  { key: "api", label: "API" },
  { key: "bank", label: "Bank service" },
  { key: "policy", label: "Policy service" },
];

// This runs on the Next.js server, so it can wait for the API directly.
export async function ServiceStatus() {
  // Wait for a real visitor, so the status is checked on every page load.
  await connection();
  const health = await getHealth();

  return (
    <Card>
      <CardContent className="divide-y">
        {/* map() makes one row for each service. */}
        {SERVICES.map(({ key, label }) => (
          <div key={key} className="flex items-center justify-between py-3">
            <span>{label}</span>
            <Badge variant={health[key] === "ok" ? "default" : "destructive"}>
              {health[key]}
            </Badge>
          </div>
        ))}
        {health.api === "down" && (
          <p role="alert" className="py-3 text-muted-foreground">
            The API is not running. Start it with &quot;make services&quot;, then
            refresh this page.
          </p>
        )}
      </CardContent>
    </Card>
  );
}