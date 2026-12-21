# Set up Scouts CLI

Scoutbook holds your unit’s roster and event calendar. `scouts-cli` is a command-line tool for working with Scoutbook Plus. This guide walks you through setting it up on your Windows PC or Mac and checking that your Scouting America account can see your unit. You can complete every step without an AI tool.

## 1. Check your computer

Open PowerShell on Windows or Terminal on macOS. Run the checks for your computer and install anything that’s missing.

| What you need | Windows PowerShell | macOS Terminal |
| --- | --- | --- |
| Git | Run `git --version`. If unavailable, install [Git for Windows](https://git-scm.com/install/windows). | Run `git --version`. If unavailable, run `xcode-select --install` and complete the macOS prompt. |
| Python 3.10 or newer | Run `py -3 --version` or `python --version`. If neither reports a supported version, install [Python for Windows](https://www.python.org/downloads/windows/). | Run `python3 --version`. If it fails or reports an older version, install [Python for macOS](https://www.python.org/downloads/macos/). |
| Google Chrome | Look for Google Chrome in the Start menu or [install it](https://www.google.com/chrome/). | Look for Google Chrome in Applications or [install it](https://www.google.com/chrome/). |

After installing Git or Python, open a fresh PowerShell or Terminal window and rerun the version checks. If Windows opens the Microsoft Store when you run `python --version`, try `py -3 --version` or finish installing Python first.

## 2. Download Scouts CLI

Open PowerShell or Terminal in the folder where you keep your `pack-tools` checkout and its sibling repositories. Run these commands on either platform so `scouts-cli` and `pack-tools` are side by side. If you already have a checkout there, open it and follow the existing-checkout instructions below.

```text
git clone https://github.com/natbros-git/scouts-cli.git
cd scouts-cli
```

For an existing checkout, run `git remote -v` and `git status -sb` from `scouts-cli`. The supported dependency is the upstream `natbros-git/scouts-cli` repository on `main`. The compatible API user-agent fix is included upstream in [PR #4](https://github.com/natbros-git/scouts-cli/pull/4).

If `origin` still points to the earlier `erickolb/scouts-cli` fork, preserve the fork remote and configure the upstream repository as a separate remote. If `upstream` already points to the upstream repository, skip the remote-add command. If the checkout uses the upstream repository as `origin`, skip the remote-add command and substitute `origin` for `upstream` in the remaining commands. Check for local edits first, then run the applicable commands one at a time, stopping if any command fails.

```text
git remote add upstream https://github.com/natbros-git/scouts-cli.git
git fetch upstream main
git switch main
git merge --ff-only upstream/main
git branch --set-upstream-to=upstream/main main
```

If `main` does not exist locally, create it with `git switch --create main --track upstream/main` (or `origin/main` for an upstream `origin`). If the checkout has local edits, existing contribution work, an unexpected remote, or divergent history, review it before switching branches or changing remotes. A fast-forward failure needs manual review. Preserve any local work.

Run the remaining commands from inside `scouts-cli`.

## 3. Install and check the tool

These commands create a Python virtual environment named `.venv` and install the required packages into it. If you already have a working `.venv` for this checkout, start with the pip check.

**Windows PowerShell**

Use `python -m venv .venv` on the first line if `python` was the command that passed your version check.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
.\.venv\Scripts\python.exe bootstrap --install
.\.venv\Scripts\python.exe bootstrap --human
.\.venv\Scripts\python.exe scouts --help
```

**macOS Terminal**

```sh
python3 -m venv .venv
./.venv/bin/python -m pip --version
./.venv/bin/python bootstrap --install
./.venv/bin/python bootstrap --human
./.venv/bin/python scouts --help
```

The prerequisites check should report that the system is ready, and the final command should show Scouts CLI help. If the pip check fails, run `-m ensurepip --upgrade` with the same `.venv` Python executable and try the pip check again. If Python can’t create the environment or run `ensurepip`, reinstall Python using the official installer in step 1. If the prerequisites check still reports an issue, address the item it names and rerun the check.

## 4. Sign in and verify access to your unit

Use your own Scouting America account with the access assigned to your pack role. Start sign-in with the first command below. Complete sign-in in Chrome if prompted, then run the other two commands. Keep your password, sign-in codes, and session files private.

**Windows PowerShell**

```powershell
.\.venv\Scripts\python.exe scouts auth login
.\.venv\Scripts\python.exe scouts auth status
.\.venv\Scripts\python.exe scouts org list --refresh
```

**macOS Terminal**

```sh
./.venv/bin/python scouts auth login
./.venv/bin/python scouts auth status
./.venv/bin/python scouts org list --refresh
```

Setup is complete when the CLI reports an active session and the organization list includes your unit. These checks leave Scoutbook records unchanged. If sign-in fails, verify that you can sign in to [Scoutbook Plus](https://advancements.scouting.org/) in Chrome, then retry the CLI sign-in. If sign-in succeeds but your unit is missing, ask the person who manages Scoutbook access for your unit to confirm that your account has the access required for your role.

To check roster counts, export CSVs, or renew a session, follow the [roster and email export guide](scoutbook-youth-roster.md). For more Scouts CLI commands and troubleshooting, see the [Scouts CLI README](https://github.com/natbros-git/scouts-cli).
