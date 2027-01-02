import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "changelog",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "changelog",
        description: `Formatted git log with category grouping.

Usage:
  changelog                         Recent commits (last 20)
  changelog -n 50                   Last 50 commits
  changelog v1.0..HEAD              Commits between tags
  changelog --file <path>           Commits touching a file
  changelog --since 2024-01-01      Commits since date

Groups commits by conventional-commit prefix (feat/fix/docs/refactor/etc).

Examples:
  changelog -n 10                   Last 10 commits
  changelog --since 2025-01-01      This year's commits
  changelog --file src/main.ts      File history`,
        input: commandSchema("The changelog command and args (e.g. '-n 10', '--since 2025-01-01', 'v1.0..HEAD')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "changelog.py",
            command,
            toolName: "changelog",
            cwd,
            timeout: 30000,
            prefix: "changelog",
          });
        },
    })
  },
}
