import * as RadixDialog from "@radix-ui/react-dialog";
import type { ReactNode } from "react";

interface DialogProps {
  open: boolean;
  title: string;
  description: string;
  children: ReactNode;
  /** A modal the user must answer (session expiry): no dismissal by Escape or outside click. */
  required?: boolean;
  onOpenChange?: (open: boolean) => void;
}

export function Dialog({ open, title, description, children, required, onOpenChange }: DialogProps) {
  return (
    <RadixDialog.Root open={open} onOpenChange={onOpenChange}>
      <RadixDialog.Portal>
        <RadixDialog.Overlay className="fixed inset-0 bg-black/50" />
        <RadixDialog.Content
          className="fixed top-1/2 left-1/2 w-[min(32rem,calc(100vw-2rem))] -translate-x-1/2 -translate-y-1/2 rounded bg-surface p-6 shadow-lg"
          onEscapeKeyDown={required ? (event) => event.preventDefault() : undefined}
          onInteractOutside={required ? (event) => event.preventDefault() : undefined}
        >
          <RadixDialog.Title className="text-lg font-bold">{title}</RadixDialog.Title>
          <RadixDialog.Description className="mt-2 text-text-muted">
            {description}
          </RadixDialog.Description>
          <div className="mt-4">{children}</div>
        </RadixDialog.Content>
      </RadixDialog.Portal>
    </RadixDialog.Root>
  );
}
