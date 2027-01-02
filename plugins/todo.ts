import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "todo",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "todo",
        description: `Scan for TODO, FIXME, HACK, XXX markers across the codebase.

Usage:
  todo                              Scan and show all markers grouped by file
  todo --count                      Just show counts per tag type
  todo --json                       JSON output
  todo --file <path>                Scan a specific file only
  todo --root <dir>                 Scan a specific directory

Tag types: TODO, FIXME, HACK, XXX, BUG, OPTIMIZE, NOTE, REVIEW, WORKAROUND`,
        input: commandSchema("The todo command and args (e.g. '--count', '--json', '')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "todo.py",
            command,
            toolName: "todo",
            cwd,
            timeout: 30000,
            prefix: "todo",
          });
        },
    })
  },
}
