import { Suspense } from "react";
import { Landmark } from "lucide-react";

import { ServiceStatus } from "@/components/service-status";

export default function StatusPage() {
  return (
    <main className="mx-auto w-full max-w-3xl px-4 py-8">
      <h1 className="flex items-center gap-2 text-2xl font-semibold">
        <Landmark className="text-primary" aria-hidden />
        Lending policy assistant
      </h1>
      <p className="mt-1 mb-6 text-muted-foreground">Service status</p>

      {/* Suspense shows the fallback text until ServiceStatus is ready. */}
      <Suspense fallback={<p role="status">Checking services...</p>}>
        <ServiceStatus />
      </Suspense>
    </main>
  );
}
