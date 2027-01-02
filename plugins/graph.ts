import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "graph",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "graph",
        description: `File-level dependency analyzer. Show imports, dependents, and cycles.

Usage:
  graph <file>                  Show imports + dependents of a file
  graph <file> --in             Show what imports this file
  graph <file> --out            Show what this file imports
  graph <file> --tree           Full dependency tree
  graph --circular              Find circular dependencies
  graph --stats                 Project-wide dependency stats

Examples:
  graph src/main.py             Deps of main.py
  graph src/utils.py --tree     Full dependency tree
  graph --circular              Find cycles`,
        input: commandSchema("The graph command and args (e.g. 'src/main.py', 'src/utils.py --tree', '--circular')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "graph.py",
            command,
            toolName: "graph",
            cwd,
            timeout: 30000,
            prefix: "graph",
          });
        },
    })
  },
}
