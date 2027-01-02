import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "refactor",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "refactor",
        description: `AST-based symbol renaming (safer than word-boundary).

Usage:
  refactor <old_name> <new_name>              Rename in all Python files
  refactor <old_name> <new_name> --dry-run    Preview only, no changes
  refactor <old_name> <new_name> --file <f>   Only in specific file
  refactor <old_name> <new_name> --json       Machine-readable output

Uses Python AST to find exact symbol references, not substring matches.
Safer than rename: no false positives on partial matches.

Examples:
  refactor foo bar                       Rename foo -> bar everywhere
  refactor myFunc myFunc2 --dry-run      Preview before renaming
  refactor old_name new_name --file src/main.py`,
        input: commandSchema("The refactor command (e.g. 'foo bar', 'foo bar --dry-run', 'foo bar --file src/main.py')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "refactor.py",
            command,
            toolName: "refactor",
            cwd,
            timeout: 60000,
            prefix: "refactor",
          });
        },
    })
  },
}
