import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "health",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "health",
        description: `Project health summary. Analyze test status, lint quality, and code metrics.

Usage:
  health                          Show full health summary
  health --json                   JSON output
  health --check                  Exit 0 only if all checks pass
  health --quick                  Skip running tests (faster)

Metrics:
  - pytest:   pass rate, total/fail count
  - mypy:     error count
  - ruff:     violation count
  - lines:    total lines of code per language
  - files:    source file count per language`,
        input: commandSchema("The health command and args (e.g. '--quick', '--check --quick', '--json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "health.py",
            command,
            toolName: "health",
            cwd,
            timeout: 120000,
            prefix: "health",
          });
        },
    })
  },
}
