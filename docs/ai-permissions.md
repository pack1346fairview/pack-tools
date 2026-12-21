# Managing AI permissions

## Allow the AI agent to use pack-tools scripts with minimal permission prompts

The volunteer and the agent can run the same commands in the roster guide. Give the AI tool access to the local checkouts and the Python environment used by Scouts CLI. Use stable script invocations so the tool can recognize repeated commands.

- In Codex, save an approval when offered for the exact interpreter, absolute path to the reviewed script, and read-only subcommand. Keep `counts` and `export` scoped separately. Include the destination for an export if your policy allows exact command matching. Windows launchers can wrap the invocation in PowerShell, so check what the approval actually matches. See the [Codex command rules](https://learn.chatgpt.com/docs/agent-configuration/rules).
- On another platform, use its equivalent tool permission or ask the workspace administrator to approve the specific operation. An administrator may need to permit outbound access to `api.scouting.org` under a managed network policy. The agent also needs access to the local Scouts CLI session and cache, and write access to the chosen private CSV directory.
- Keep browser sign-in under a separate approval if your AI tool requires one. The read-only roster commands report a missing, expired, or rejected session and exit. The `login` subcommand uses Scouts CLI’s browser sign-in. A volunteer completes the Chrome prompt if silent refresh is unavailable.
- Scope saved approvals to a trusted checkout and review script changes before relying on them. Grant individual script commands rather than general Python or shell execution. A saved execution approval still uses the volunteer’s Scoutbook access.

- For Brevo, approve the exact `doctor` and `sync preview` command prefixes independently. `sync apply` modifies list membership and must follow the human approval process in the Brevo workflow. A managed network policy may also need to permit `api.brevo.com`.
- For Groups.io, approve the exact `doctor` and `sync preview` command prefixes independently. `sync apply` modifies group membership or sends invitations and requires the human approval described in the Groups.io workflow. A managed network policy may also need to permit `groups.io`.
