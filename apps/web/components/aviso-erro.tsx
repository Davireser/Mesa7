/** Mensagem de erro do formulário inteiro, anunciada por leitores de tela. */
export function AvisoErro({ mensagem }: { mensagem: string | null }) {
  if (!mensagem) return null;
  return (
    <p
      role="alert"
      className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800"
    >
      {mensagem}
    </p>
  );
}
