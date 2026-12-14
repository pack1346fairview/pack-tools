# Set up Pack 1346 tools

## Set up with an AI agent

Copy the URL to this document, create a new project space in your preferred AI tool, and give the URL to your AI agent to get started. For example, tell it, “Read this bootstrap guide and set up this project for Pack 1346.” If your agent can't open the link, attach this Markdown file or paste its contents into the project.

For Scoutbook Plus tasks, use your Windows PC or Mac and a workspace that can run shell commands on that computer. The agent will check what is installed and let you know if you need to finish an installer or sign in. Use your own Scouting America account with the permissions for your committee role. Enter your credentials in the sign-in window and keep them out of the project chat.

## Set up without an AI agent

You can follow the setup below yourself in Windows PowerShell or macOS Terminal. For committee handoffs, event checklists, and other operating procedures, start with the [Pack 1346 runbooks](https://github.com/pack1346fairview/pack-1346-runbooks). You only need the tools required by the procedure you are following.

For Scoutbook Plus, check the prerequisites below, clone `scouts-cli` into a folder where you keep your pack tools, and enter that checkout before following the setup table.

```text
git clone https://github.com/erickolb/scouts-cli.git
cd scouts-cli
```

Use your own Scouting America account when the CLI opens Chrome, then run the authentication check again. The [Scouts CLI README](https://github.com/erickolb/scouts-cli#quick-start) has command examples. Look up the applicable pack runbook before working with live records or sending messages.

## Setup steps for volunteers and agents

### Check the computer and install prerequisites

Identify the operating system where the CLI will run. Use PowerShell on Windows or Terminal on macOS. If your shell runs in a hosted environment, guide the volunteer through the steps on their own computer so Scoutbook Plus can open Chrome there. Use the relevant commands below to check what is installed before attempting setup.

| Prerequisite | Windows PowerShell | macOS Terminal |
| --- | --- | --- |
| Git, if you need to clone a checkout | Run `git --version`. If unavailable, install [Git for Windows](https://git-scm.com/install/windows). | Run `git --version`. If unavailable, run `xcode-select --install` and complete the system prompt. See [Git for macOS](https://git-scm.com/install/mac). |
| Python 3.10 or newer | Run `py -3 --version` or `python --version`. If neither finds a supported Python version, use the [Python for Windows installer](https://www.python.org/downloads/windows/). | Run `python3 --version`. If it fails or reports a version older than 3.10, use the [Python for macOS installer](https://www.python.org/downloads/macos/). |
| Google Chrome for Scoutbook Plus browser sign-in | Look for Google Chrome in the Start menu. If missing, use the [Chrome installer](https://www.google.com/chrome/). | Look for Google Chrome in Applications. If missing, use the [Chrome installer](https://www.google.com/chrome/). |

Install missing prerequisites using the links or commands above. If an installer needs a desktop prompt or administrator approval, the volunteer completes it. Open a fresh shell after installing Git or Python and rerun the version checks. A Windows `python` command that opens the Microsoft Store without reporting a version still needs a usable Python installation.

### Open the project sources as an agent

1. Locate [pack-tools](https://github.com/pack1346fairview/pack-tools) in the workspace or clone it if needed. Read its `README.md`, any `AGENTS.md` files that apply, and the instructions for the requested task. This repository contains the pack's scripts and agent instructions.
2. Open [pack-1346-runbooks](https://github.com/pack1346fairview/pack-1346-runbooks) for committee handoffs, event checklists, and operating procedures. Read the Markdown relevant to the volunteer's task and use it to guide the work. If the repository is empty or you can't access the relevant document, tell the volunteer which guidance is missing.
3. Locate or clone [scouts-cli](https://github.com/erickolb/scouts-cli) in the workspace, alongside `pack-tools`. Verify the source before using an existing checkout. Read its `README.md` for setup and command usage, including the Agent Integration Guide if present, and follow any applicable `AGENTS.md` files.

### Set up and verify Scouts CLI

Use the instructions in the `scouts-cli` checkout as the source of truth for its setup. The CLI requires Python 3.10 or later, pip, and the `requests` and `playwright` Python packages. Browser sign-in requires Google Chrome.

From the `scouts-cli` directory, create a virtual environment if one is absent. Use the Python command that passed the version check. If a suitable environment already exists, reuse it. The commands below call its interpreter directly, so shell activation is unnecessary.

| Action | Windows PowerShell | macOS Terminal |
| --- | --- | --- |
| Create the virtual environment | `py -3 -m venv .venv` or `python -m venv .venv` | `python3 -m venv .venv` |
| Verify pip in the virtual environment | `.\.venv\Scripts\python.exe -m pip --version` | `./.venv/bin/python -m pip --version` |
| Check prerequisites | `.\.venv\Scripts\python.exe bootstrap --human` | `./.venv/bin/python bootstrap --human` |
| Install missing Python packages | `.\.venv\Scripts\python.exe bootstrap --install` | `./.venv/bin/python bootstrap --install` |
| Check the CLI entry point | `.\.venv\Scripts\python.exe scouts --help` | `./.venv/bin/python scouts --help` |
| Check authentication | `.\.venv\Scripts\python.exe scouts auth status` | `./.venv/bin/python scouts auth status` |
| Start browser sign-in when needed | `.\.venv\Scripts\python.exe scouts auth login` | `./.venv/bin/python scouts auth login` |

If the virtual environment is missing pip, run `-m ensurepip --upgrade` with its interpreter and verify pip again. If virtual environment creation fails or `ensurepip` is unavailable, use a Python installation with `venv` and `ensurepip` from the official installer above. Rerun `bootstrap --human` after installing the packages and resolve any remaining prerequisites for the volunteer's task.

If you need Scoutbook Plus access and the CLI needs a session, start browser sign-in. The volunteer completes sign-in in Chrome, then reruns `auth status` or has the agent rerun it. Before the first pack-scoped operation, use the same interpreter to run `scouts org list` and identify Pack 1346. If several units match, the volunteer confirms which unit to use.

### Report setup results as an agent

If your platform lacks repository access, a shell, or an interactive browser, tell the volunteer which capability is missing and what they need to do to continue. You can still help with tasks based on available runbooks and project files. Keep authentication material and member records out of shared project files and Git.

Report which sources you could read, whether the CLI runs, and whether Scoutbook Plus access was verified. Setup itself requires no roster changes, advancement updates, or messages. For any later action that changes records or contacts families, follow the applicable task instructions and wait for the volunteer's authorization.
