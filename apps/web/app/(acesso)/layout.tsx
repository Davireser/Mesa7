import Link from "next/link";

export default function LayoutAcesso({ children }: LayoutProps<"/">) {
  return (
    <main className="flex flex-1 items-center justify-center px-4 py-12">
      <div className="w-full max-w-sm">
        <Link
          href="/"
          className="mb-8 block text-center text-2xl font-bold text-orange-600"
        >
          Mesa 7
        </Link>
        <div className="rounded-2xl border border-stone-200 bg-white p-6 shadow-sm">
          {children}
        </div>
      </div>
    </main>
  );
}
