// Roda o Prettier de dentro de apps/web (o plugin do Tailwind é resolvido a partir daqui).
// O pre-commit passa caminhos relativos à raiz do repositório.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const web = fileURLToPath(new URL("..", import.meta.url));
const arquivos = process.argv
  .slice(2)
  .map((f) => f.replace(/^apps\/web\//, ""));
const { status } = spawnSync(
  process.execPath,
  [
    "node_modules/prettier/bin/prettier.cjs",
    "--write",
    "--ignore-unknown",
    ...arquivos,
  ],
  { cwd: web, stdio: "inherit" },
);
process.exit(status ?? 1);
