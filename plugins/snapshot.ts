import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "snapshot",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "snapshot",
        description: `Capture workspace context for MemPalace auto-save.

Takes a snapshot of the current workspace state: git status, file changes,
recent commits, tool versions, and directory structure.

Usage:
  snapshot                          Save snapshot to .opencode/snapshots/
  snapshot --show                   Print snapshot to stdout only
  snapshot --mine                   Save + mine into MemPalace
  snapshot --json                   JSON output`,
        input: commandSchema("The snapshot command and args (e.g. '--show', '--json', '')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "snapshot.py",
            command,
            toolName: "snapshot",
            cwd,
            timeout: 30000,
            prefix: "snapshot",
          });
        },
    })
  },
}
