import type { Metadata } from "next";
import Link from "next/link";

import { FormularioCadastro } from "./formulario-cadastro";

export const metadata: Metadata = { title: "Criar conta" };

export default function PaginaCadastro() {
  return (
    <>
      <h1 className="mb-1 text-xl font-semibold">Cadastre seu restaurante</h1>
      <p className="mb-6 text-sm text-stone-600">
        Você vira o dono da conta e pode convidar a equipe depois.
      </p>
      <FormularioCadastro />
      <p className="mt-6 text-center text-sm text-stone-600">
        Já tem conta?{" "}
        <Link
          href="/entrar"
          className="font-medium text-orange-700 hover:underline"
        >
          Entrar
        </Link>
      </p>
    </>
  );
}
