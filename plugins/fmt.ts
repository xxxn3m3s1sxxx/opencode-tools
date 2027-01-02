import { splitArgs, runToolPy } from "./utils.ts"
import { registerTool, commandSchema } from "./utils.ts"

export default {
  id: "fmt",
  async setup(ctx: any) {
    await registerTool(ctx, {
        name: "fmt",
        description: `Format runner. Run ruff format and/or prettier on the project.

Usage:
  fmt                               Format all supported files
  fmt --check                       Check mode (read-only, exit 1 if unformatted)
  fmt --ruff                        Ruff format only (default)
  fmt --prettier                    Prettier only
  fmt --all                         Both ruff and prettier
  fmt --json                        JSON output`,
        input: commandSchema("The fmt command and args (e.g. '--check', '--ruff --json')"),
        async run({ command }: { command: string }, ctx: any) {
          const cwd = ctx?.cwd;
          return await runToolPy({
            pyName: "fmt.py",
            command,
            toolName: "fmt",
            cwd,
            timeout: 120000,
            prefix: "fmt",
          });
        },
    })
  },
}
