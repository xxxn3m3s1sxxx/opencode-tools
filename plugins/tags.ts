import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "tags",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "tags",
        description: `ctags-style symbol indexer. Build a searchable index of all definitions.

Usage:
  tags                              Build and show tag index for current project
  tags <symbol>                     Look up a specific symbol
  tags --build                      Force rebuild index
  tags --json                       JSON output
  tags --root <dir>                 Index a specific directory
  tags --stats                      Show index statistics
  tags --max-files <N>              Limit files to index (default: 10000)`,
        input: commandSchema("The tags command and args (e.g. '--stats', 'ImpactAnalyzer', '--json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "tags.py",
            command,
            toolName: "tags",
            cwd,
            timeout: 30000,
            prefix: "tags",
          });
        },
    })
  },
}
