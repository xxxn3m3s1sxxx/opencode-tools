import { spawnSync } from "child_process"
import { detectPython, splitArgs, findToolPy } from "./utils.ts"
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
          try {
            const cwd = ctx?.cwd || process.cwd();
            const raw = command.trim().replace(/^snapshot\s+/, "");
            const args = splitArgs(raw);
            const proc = spawnSync(detectPython(), [findToolPy("snapshot.py", cwd), ...args], { cwd, encoding: "utf-8", timeout: 30000 , windowsHide: true });
            if (proc.error) throw proc.error;
            if (proc.status !== 0) {
              const msg = (proc.stderr?.trim() || proc.stdout?.trim() || `exit ${proc.status}`);
              throw new Error(`snapshot failed: ${msg}`);
            }
            return proc.stdout || "";
          } catch (err: any) {
            return `snapshot error: ${err.message}`;
          }
        },
    })
  },
}

