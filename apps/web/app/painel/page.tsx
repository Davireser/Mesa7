import type { Metadata } from "next";
import { Suspense } from "react";

import { obterSessao } from "@/lib/sessao";

export const metadata: Metadata = { title: "Painel" };

export default function PaginaPainel() {
  return (
    <Suspense
      fallback={<div className="h-8 w-64 animate-pulse rounded bg-stone-200" />}
    >
      <BoasVindas />
    </Suspense>
  );
}

const PAPEIS = {
  dono: "Dono",
  gerente: "Gerente",
  atendente: "Atendente",
  entregador: "Entregador",
};

async function BoasVindas() {
  const { usuario, restaurante } = await obterSessao();
  return (
    <section className="flex flex-col gap-2">
      <h1 className="text-2xl font-semibold">
        Olá, {usuario.nome.split(" ")[0]}!
      </h1>
      <p className="text-stone-600">
        {restaurante.nome} · {PAPEIS[usuario.papel]}
      </p>
      <p className="text-sm text-stone-500">
        Cardápio, pedidos e caixa chegam nas próximas fases.
      </p>
    </section>
  );
}
