import Link from "next/link";

export default function Inicio() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-6 px-4 text-center">
      <h1 className="text-4xl font-bold text-orange-600">Mesa 7</h1>
      <p className="max-w-md text-stone-700">
        Cardápio digital, pedidos e gestão para restaurantes e lanchonetes.
      </p>
      <div className="flex gap-3">
        <Link
          href="/cadastro"
          className="rounded-lg bg-orange-600 px-4 py-2.5 font-semibold text-white hover:bg-orange-700"
        >
          Criar conta
        </Link>
        <Link
          href="/entrar"
          className="rounded-lg border border-stone-300 bg-white px-4 py-2.5 font-semibold hover:bg-stone-100"
        >
          Entrar
        </Link>
      </div>
    </main>
  );
}
