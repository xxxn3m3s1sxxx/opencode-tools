import { spawnSync } from "child_process"
import { detectPython, splitArgs, findToolPy } from "./utils.ts"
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
          try {
            const cwd = ctx?.cwd || process.cwd();
            const raw = command.trim().replace(/^churn\s+/, "");
            const args = splitArgs(raw);
            const proc = spawnSync(detectPython(), [findToolPy("churn.py", cwd), ...args], { cwd, encoding: "utf-8", timeout: 60000 , windowsHide: true });
            if (proc.error) throw proc.error;
            if (proc.status !== 0) {
              const msg = (proc.stderr?.trim() || proc.stdout?.trim() || `exit ${proc.status}`);
              throw new Error(`churn failed: ${msg}`);
            }
            return proc.stdout || "";
          } catch (err: any) {
            return `churn error: ${err.message}`;
          }
        },
    })
  },
}

