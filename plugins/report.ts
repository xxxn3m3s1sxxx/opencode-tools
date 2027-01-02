import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "report",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "report",
        description: `Project health report. Combines check + audit + fmt + churn + health.

Usage:
  report                          Full report (markdown)
  report --quick                  Skip slow checks
  report --json                   JSON output
  report --output <file>          Write to file`,
        input: commandSchema("The report command and args (e.g. '--quick', '--json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "report.py",
            command,
            toolName: "report",
            cwd,
            timeout: 300000,
            prefix: "report",
          });
        },
    })
  },
}
