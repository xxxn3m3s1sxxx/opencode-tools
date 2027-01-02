import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "rename",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "rename",
        description: `Word-boundary symbol rename across project files.

Usage:
  rename <old_name> <new_name>              Rename symbol in all source files
  rename <old_name> <new_name> --dry-run    Preview only, no changes
  rename <old_name> <new_name> --lang py    Only Python files

Searches all source files (.py, .ts, .js, .cpp, .c, .rs, .go, .java)
within the project tree, skipping .git, node_modules, __pycache__, etc.
Uses \\b word-boundary matching for safe renames.

Examples:
  rename foo bar                       Rename foo -> bar everywhere
  rename myFunc myFunc2 --dry-run      Preview before renaming
  rename old_name new_name --lang py   Only Python files`,
        input: commandSchema("The rename command and args (e.g. 'foo bar', 'foo bar --dry-run', 'foo bar --lang py')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "rename.py",
            command,
            toolName: "rename",
            cwd,
            timeout: 60000,
            prefix: "rename",
          });
        },
    })
  },
}
