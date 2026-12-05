import { useId, type ComponentProps } from "react";

type Props = ComponentProps<"input"> & { rotulo: string; erro?: string };

/** Campo de formulário com rótulo e mensagem de erro ligados por acessibilidade. */
export function Campo({ rotulo, erro, ...input }: Props) {
  const id = useId();
  const idErro = `${id}-erro`;
  return (
    <div className="flex flex-col gap-1.5">
      <label htmlFor={id} className="text-sm font-medium text-stone-800">
        {rotulo}
      </label>
      <input
        id={id}
        aria-invalid={erro ? true : undefined}
        aria-describedby={erro ? idErro : undefined}
        className="h-11 rounded-lg border border-stone-300 bg-white px-3 text-base text-stone-900 transition outline-none focus:border-orange-600 focus:ring-2 focus:ring-orange-600/20 aria-invalid:border-red-600 aria-invalid:focus:ring-red-600/20"
        {...input}
      />
      {erro && (
        <p id={idErro} className="text-sm text-red-700">
          {erro}
        </p>
      )}
    </div>
  );
}
