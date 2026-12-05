import type { ComponentProps } from "react";

export function Botao({ className = "", ...props }: ComponentProps<"button">) {
  return (
    <button
      className={`h-11 rounded-lg bg-orange-600 px-4 font-semibold text-white transition hover:bg-orange-700 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-orange-600 disabled:cursor-not-allowed disabled:opacity-60 ${className}`}
      {...props}
    />
  );
}
