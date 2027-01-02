import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "impact",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "impact",
        description: `Change Impact Analyzer. Find definitions, references, tests, and callers for any symbol in the codebase.

Usage:
  impact def <symbol>          Find definition of symbol
  impact refs <symbol>         Find all references  
  impact tests <symbol>        Find test files using symbol
  impact graph <symbol>        Show callers + callees
  impact <symbol>              Show everything (def + refs + tests)
  impact <file>:<line>         Infer symbol at file:line

Examples:
  impact atlas_valloc          Find all uses of atlas_valloc
  impact atlas_load            Find definition + references
  impact atlas_infer.py:152    Infer symbol at line 152
  impact AtlasModel --py       Limit to Python files
  impact generate --cpp        Limit to C++ files`,
        input: commandSchema("The impact command and symbol to analyze (e.g. 'atlas_load', 'def forward', 'tests AtlasModel', 'graph atlas_valloc')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "impact.py",
            command,
            toolName: "impact",
            cwd,
            timeout: 30000,
            prefix: "impact",
          });
        },
    })
  },
}
