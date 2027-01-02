import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "search",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "search",
        description: `Rich grep wrapper with Regex, file filters, and context lines.

Usage:
  search <pattern>                    Search in current directory
  search <pattern> <path>            Search in specific path
  search <pattern> --include *.py    Only Python files
  search <pattern> --context 3       Show 3 lines of context
  search <pattern> --json            JSON output (for plugin)

Examples:
  search "def main"                  Find all Python main function defs
  search "from .* import" --include *.py
  search "TODO|FIXME" --context 2`,
        input: commandSchema("The search command and args (e.g. 'def main', '\"from .* import\" --include *.py', 'TODO --context 2')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "search.py",
            command,
            toolName: "search",
            cwd,
            timeout: 30000,
            prefix: "search",
          });
        },
    })
  },
}
