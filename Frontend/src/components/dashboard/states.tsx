// Shared loading / empty states so pages never show fabricated placeholder data.

import { Loader2, Inbox } from "lucide-react";
import type { ReactNode } from "react";

export function LoadingState({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 py-16 text-muted-foreground">
      <Loader2 className="size-4 animate-spin" />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="card-elev flex flex-col items-center justify-center gap-3 py-14 px-6 text-center">
      <div className="size-11 rounded-xl bg-secondary grid place-items-center text-muted-foreground">
        <Inbox className="size-5" />
      </div>
      <div>
        <div className="font-medium">{title}</div>
        {description && (
          <p className="text-sm text-muted-foreground mt-1 max-w-md">{description}</p>
        )}
      </div>
      {action}
    </div>
  );
}
