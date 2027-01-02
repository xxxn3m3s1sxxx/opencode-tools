import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "ghost",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "ghost",
        description: `Dead code finder. Detect unused functions, classes, and imports.

Usage:
  ghost                           Scan current directory
  ghost --lang py                 Python only
  ghost --lang ts                 TypeScript/JS only
  ghost --json                    JSON output
  ghost --min-uses <N>            Minimum uses (default: 1)`,
        input: commandSchema("The ghost command and args (e.g. '--lang py --json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "ghost.py",
            command,
            toolName: "ghost",
            cwd,
            timeout: 60000,
            prefix: "ghost",
          });
        },
    })
  },
}
