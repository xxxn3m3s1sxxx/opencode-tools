import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "churn",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "churn",
        description: `Git churn analysis. Find files with the most changes.

Usage:
  churn                           All files, sorted by commit count
  churn -n <N>                    Top N files (default: 20)
  churn --since <date>            Commits since date (e.g. '2026-01-01')
  churn --min-commits <N>         Minimum commits (default: 2)
  churn --json                    JSON output`,
        input: commandSchema("The churn command and args (e.g. '-n 10', '--since 2026-01-01')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "churn.py",
            command,
            toolName: "churn",
            cwd,
            timeout: 60000,
            prefix: "churn",
          });
        },
    })
  },
}
