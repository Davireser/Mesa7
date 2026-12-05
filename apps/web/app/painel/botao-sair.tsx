"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { sair } from "@/lib/autenticacao";

export function BotaoSair() {
  const roteador = useRouter();
  const [saindo, setSaindo] = useState(false);
  const [falhou, setFalhou] = useState(false);

  async function clicar() {
    setSaindo(true);
    setFalhou(false);
    try {
      await sair();
    } catch {
      // Em computador compartilhado (balcão), fingir que saiu deixaria a sessão aberta.
      setFalhou(true);
      setSaindo(false);
      return;
    }
    roteador.replace("/entrar");
    roteador.refresh();
  }

  return (
    <div className="flex items-center gap-2">
      {falhou && (
        <span role="alert" className="text-sm text-red-700">
          Não foi possível sair. Tente de novo.
        </span>
      )}
      <button
        type="button"
        onClick={clicar}
        disabled={saindo}
        className="rounded-lg px-3 py-1.5 text-sm font-medium text-stone-700 hover:bg-stone-100 disabled:opacity-60"
      >
        {saindo ? "Saindo…" : "Sair"}
      </button>
    </div>
  );
}
