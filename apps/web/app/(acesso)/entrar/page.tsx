import type { Metadata } from "next";
import Link from "next/link";

import { FormularioEntrar } from "./formulario-entrar";

export const metadata: Metadata = { title: "Entrar" };

export default function PaginaEntrar() {
  return (
    <>
      <h1 className="mb-6 text-xl font-semibold">Entrar no painel</h1>
      <FormularioEntrar />
      <p className="mt-6 text-center text-sm text-stone-600">
        Ainda não tem conta?{" "}
        <Link
          href="/cadastro"
          className="font-medium text-orange-700 hover:underline"
        >
          Cadastre seu restaurante
        </Link>
      </p>
    </>
  );
}
