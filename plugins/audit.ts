import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "audit",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "audit",
        description: `Secret scanner. Find API keys, passwords, tokens, private keys.

Usage:
  audit                           Scan current directory
  audit --root <dir>              Scan specific directory
  audit --json                    JSON output
  audit --quiet                   Only show secrets, no header/footer
  audit --allowlist <file>        File with allowed patterns`,
        input: commandSchema("The audit command and args (e.g. '--json', '--quiet')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "audit.py",
            command,
            toolName: "audit",
            cwd,
            timeout: 120000,
            prefix: "audit",
          });
        },
    })
  },
}
