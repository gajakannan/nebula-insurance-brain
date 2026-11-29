import { cva, type VariantProps } from "class-variance-authority";
import type { ButtonHTMLAttributes } from "react";
import { cn } from "../lib/cn";

const button = cva(
  "inline-flex min-h-11 items-center justify-center rounded px-4 py-2 text-sm font-semibold disabled:opacity-60",
  {
    variants: {
      variant: {
        primary: "bg-accent text-accent-text hover:brightness-110",
        secondary: "border border-border bg-surface text-text hover:bg-surface-muted",
        danger: "bg-danger text-accent-text hover:brightness-110",
      },
    },
    defaultVariants: { variant: "primary" },
  },
);

export interface ButtonProps
  extends ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof button> {}

export function Button({ className, variant, type = "button", ...props }: ButtonProps) {
  return <button type={type} className={cn(button({ variant }), className)} {...props} />;
}
