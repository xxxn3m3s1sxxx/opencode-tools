import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "lint",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "lint",
        description: `Run project lint/typecheck and parse output into structured results.

Usage:
  lint                            Run auto-detected lint command
  lint <tool>                     Run specific tool (ruff, eslint, tsc, mypy, pylint)
  lint <tool> <file>              Run on specific file
  lint --json                     Structured JSON output

Examples:
  lint                            Auto-detect and run
  lint ruff                       Run ruff on current project
  lint tsc                        Run TypeScript type check
  lint --json                     Machine-readable output`,
        input: commandSchema("The lint command and args (e.g. '', 'ruff', 'tsc', 'ruff src/main.py', '--json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "lint.py",
            command,
            toolName: "lint",
            cwd,
            timeout: 120000,
            prefix: "lint",
          });
        },
    })
  },
}
