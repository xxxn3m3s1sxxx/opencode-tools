import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "check",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "check",
        description: `Pre-commit gate. Run lint → mypy → tests, exit 0 only if all pass.

Usage:
  check                             Run all checks (lint + mypy + tests)
  check --lint                      Lint only (ruff)
  check --mypy                      Mypy only
  check --test                      Tests only (pytest)
  check --quick                     Skip tests (lint + mypy only)
  check --json                      JSON output`,
        input: commandSchema("The check command and args (e.g. '--quick', '--lint', '--json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "check.py",
            command,
            toolName: "check",
            cwd,
            timeout: 180000,
            prefix: "check",
          });
        },
    })
  },
}
