import { Suspense } from "react";

import { obterSessao } from "@/lib/sessao";

import { BotaoSair } from "./botao-sair";

/**
 * Casca do painel. O layout NÃO protege as páginas filhas (layouts não re-renderizam a cada
 * navegação): toda página do painel chama obterSessao() por conta própria.
 */
export default function LayoutPainel({ children }: LayoutProps<"/painel">) {
  return (
    <div className="flex flex-1 flex-col">
      <header className="flex h-14 items-center justify-between border-b border-stone-200 bg-white px-4">
        <span className="text-lg font-bold text-orange-600">Mesa 7</span>
        <Suspense
          fallback={
            <div className="h-6 w-40 animate-pulse rounded bg-stone-100" />
          }
        >
          <Usuario />
        </Suspense>
      </header>
      <main className="flex-1 p-6">{children}</main>
    </div>
  );
}

async function Usuario() {
  const { usuario, restaurante } = await obterSessao();
  return (
    <div className="flex items-center gap-3">
      <div className="text-right text-sm leading-tight">
        <p className="font-medium">{restaurante.nome}</p>
        <p className="text-stone-500">{usuario.nome}</p>
      </div>
      <BotaoSair />
    </div>
  );
}
