import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "calltrace",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "calltrace",
        description: `Recursive call chain analyzer. Follow execution paths through the codebase.

Usage:
  trace <symbol> [-d N]         Show call chain N levels deep (default: 2)
  trace <symbol> --up           Show callers only (who calls this)
  trace <symbol> --down         Show callees only (what this calls)
  trace <file>:<line>           Infer symbol from context

Examples:
  trace forward                 Trace forward() through the codebase
  trace generate_c --down -d 3  Deep dive into generate_c callees
  trace AtlasModel --up         Who references AtlasModel`,
        input: commandSchema("Command (e.g. 'forward', 'generate_c --down -d 3', 'AtlasModel --up')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "calltrace.py",
            command,
            toolName: "calltrace",
            cwd,
            timeout: 120000,
            prefix: "calltrace",
          });
        },
    })
  },
}
