# Set up Pack 1346 tools

## Set up with an AI agent

Copy the URL to this document, create a new project space in your preferred AI tool, and give the URL to your AI agent to get started. For example, tell it, “Read this bootstrap guide and set up this project for Pack 1346.” If your agent can't open the link, attach this Markdown file or paste its contents into the project.

For Scoutbook Plus tasks, use your Windows PC or Mac and a workspace that can run shell commands on that computer. The agent can help with installation. Use your own Scouting America account and enter credentials in the Chrome sign-in window.

## Set up without an AI agent

Follow the [Scouts CLI setup guide](docs/scouts-cli-setup.md) on your Windows PC or Mac. For repository setup and contributions, follow the [Git setup guide](docs/git-setup.md). For committee handoffs, event checklists, and other operating procedures, see the [Pack 1346 runbooks](https://github.com/pack1346fairview/pack-1346-runbooks).

## Instructions for the agent

1. Locate or clone [pack-tools](https://github.com/pack1346fairview/pack-tools), or the fork identified by the volunteer. Read its README, any applicable AGENTS.md files, and the instructions for the requested task. Check the local Git installation and follow the [Git setup guide](docs/git-setup.md) to establish the checkout's intended remote, the volunteer's Git author identity, and the contribution workflow. Confirm these details with the volunteer if they are not already established.
2. Open the [Pack 1346 runbooks](https://github.com/pack1346fairview/pack-1346-runbooks) and read the procedures relevant to the volunteer's task. Tell the volunteer if any required guidance is unavailable.
3. Locate or clone [scouts-cli](https://github.com/natbros-git/scouts-cli). Verify that the dependency checkout uses the upstream repository and its default branch. Read its README and any applicable AGENTS.md files. Follow the [Scouts CLI setup guide](docs/scouts-cli-setup.md) for the volunteer's operating system to check for missing prerequisites, install the CLI dependencies, and verify that the CLI runs.
4. If the volunteer wants to connect Scoutbook Plus, have them complete sign-in in Chrome. Follow the [Scoutbook roster workflow](workflows/scoutbook-roster.md) for authentication diagnostics and unit verification. Use the configured unit in `scoutbook-unit.json` unless the volunteer explicitly requests another. Fetch the roster when requested.
5. For announcement tasks, follow the [Brevo setup guide](docs/brevo-setup.md). Have the volunteer store their API key locally, then run the Brevo connection check to verify the list configured in `brevo.json`. Never ask them to paste the key into chat.
6. For committee group tasks, follow the [Groups.io setup guide](docs/groups-io-setup.md). Have the volunteer store their API key locally and verify access to the group configured in `groups-io.json`. Follow the committee synchronization workflow to obtain approval before modifying group membership.

If you lack repository access, a local shell, or an interactive browser, tell the volunteer what is missing and direct them to the corresponding step in the setup guide. Keep authentication material and member records out of shared project files and Git.

Report which sources you could read, whether the CLI runs, and whether access to the selected unit was verified. Setup uses read-only checks. For later actions that change records or contact families, follow the applicable task instructions and wait for the volunteer's authorization.
