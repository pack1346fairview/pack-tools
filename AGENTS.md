# Pack 1346 tools and runbooks

Pack 1346 is a youth organization. Committee volunteers turn over as their
children age out of the program. Build tools and write procedures that an
incoming volunteer can use without relying on the outgoing volunteer to
explain how the pack operates.

## Repository responsibilities

- [pack-tools](https://github.com/pack1346fairview/pack-tools) holds scripts,
  AI agent instructions, the bootstrap guide, and volunteer guides for setting
  up and using the tools. Keep the volunteer tool guides in `docs/`.
- [pack-1346-runbooks](https://github.com/pack1346fairview/pack-1346-runbooks)
  holds human-facing documentation in Markdown. Put committee role handoffs,
  event checklists, and operating procedures there. Write them for the
  volunteer who will do the work.
- [scouts-cli](https://github.com/natbros-git/scouts-cli) is a dependency of
  `pack-tools`. Use it for Scoutbook Plus operations it already supports.
  Read its setup and usage instructions before invoking it.

## Organization-neutral documentation and configuration

Write reusable documentation for volunteers and agents in any unit. Refer to
“your unit” or “the configured unit” and use placeholders for unit names,
numbers, and identifiers in commands. Commit Pack 1346's non-secret settings
in organization-specific configuration files, such as `scoutbook-unit.json`,
`brevo.json`, and `groups-io.json`, so its committee members can use the tools with minimal
setup. Keep credentials and API keys in local secret storage. Keep
[FORKING.md](FORKING.md) current with every configuration file and value that
another unit needs to replace. Describe local operating rules conditionally
so volunteers can apply their own unit’s practices.

## Agent bootstrap

Build `pack-tools` so it can be used as an AI skill across platforms.
`BOOTSTRAP.md` is the shared entry point for volunteers and agents. Its
human-facing instructions should tell a volunteer to copy the document URL,
create a new project space in their preferred AI tool, and give the URL to
their agent.

The guide should then tell the agent which repositories and instructions to
read, how to install and verify dependencies, and when the volunteer needs
to complete an interactive step. Support both Windows and macOS. Check for
Python, Git, and other prerequisites before relying on them. Give concrete
instructions for installing missing components and verifying setup on each
operating system. If the agent cannot run commands on the volunteer's
computer, give the volunteer the commands to run there.

## Project TODOs

Maintain [TODO.md](TODO.md) with open project tasks. Add items when requested
and mark them complete only after the corresponding work has been verified.

## Local commit and push workflow

During bootstrap, follow [Git setup](docs/git-setup.md) to verify the intended
remote, establish the volunteer's repository-local author identity, and clarify
their contribution workflow. Use that identity for commits. Confirm the branch
and destination before publishing changes.

Commit prepared and verified changes to the local `pack-tools` branch. After
each commit, ask the repository owner whether to push it immediately or keep
it local for now. Push when the owner explicitly authorizes it.

## Every workflow must work without AI

A volunteer must be able to complete every supported operation without an AI
account, an AI tool, or a model. For every agent workflow, provide a complete
human-operated path using `scouts-cli`, Python, or another convenient runtime.
Document any steps the volunteer performs directly, such as signing in,
reviewing proposed changes, or confirming a send. Have the agent invoke
the same scripts and follow the same procedures a volunteer would use.

For Scouts CLI troubleshooting and youth roster requests, follow the
[Scoutbook roster workflow](workflows/scoutbook-roster.md). Read the
Scoutbook unit from [scoutbook-unit.json](scoutbook-unit.json) in the active
checkout so forks can use their own unit.

For Brevo announcement list synchronization, follow the
[Brevo announcement workflow](workflows/brevo-announcements.md). Always read
back the exact proposed membership changes and obtain human approval before
applying the approved plan.

For announcement drafting, ask the volunteer for a subject line if they did
not provide one. Provide the rendered email preview and obtain explicit
approval of the message and audience before sending.

For committee group membership, follow the [Groups.io committee workflow](workflows/groups-io-committee.md). Read back the proposed actions and obtain human approval before applying the plan.

In the relevant tool guide, document prerequisites, permissions, required
inputs, copyable commands for Windows and macOS, expected results, and
recovery steps for common failures. Verify that a volunteer can complete
the workflow from those instructions alone before treating it as ready.
