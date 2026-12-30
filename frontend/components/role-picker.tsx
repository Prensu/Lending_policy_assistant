// The first screen: the user says who they are before the chat starts.

import { Building2, User } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import type { Role } from "@/lib/api";

const ROLES: { role: Role; title: string; text: string; Icon: typeof User }[] = [
  {
    role: "employee",
    title: "Bank employee",
    text: "Bank information and lending policies",
    Icon: Building2,
  },
  {
    role: "customer",
    title: "Customer",
    text: "Loans, branches and ATMs",
    Icon: User,
  },
];

export function RolePicker({ onPick }: { onPick: (role: Role) => void }) {
  return (
    <section className="py-10">
      <h2 className="text-2xl font-semibold">Who is asking?</h2>
      <p className="mt-1 mb-6 text-muted-foreground">
        This decides what the assistant can show. You can change it later.
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        {ROLES.map(({ role, title, text, Icon }) => (
          <button
            key={role}
            type="button"
            onClick={() => onPick(role)}
            className="rounded-xl text-left outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
          >
            <Card className="h-full transition-colors hover:bg-muted">
              <CardContent>
                <Icon className="mb-3 text-primary" aria-hidden />
                <p className="font-medium">{title}</p>
                <p className="text-sm text-muted-foreground">{text}</p>
              </CardContent>
            </Card>
          </button>
        ))}
      </div>
    </section>
  );
}
