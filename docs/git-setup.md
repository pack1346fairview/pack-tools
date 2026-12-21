# Git setup and contributions

Follow this guide during bootstrap on Windows or macOS, whether working with an AI agent or directly from PowerShell or Terminal. If Git is missing, follow the [prerequisites in the Scouts CLI setup guide](scouts-cli-setup.md).

## Verify the repository and branch

Identify the GitHub repository that will hold your unit's tools. Use the repository linked in the [bootstrap guide](../BOOTSTRAP.md), or the unit's own fork if it has one. Confirm the repository with the volunteer when its ownership or intended use is unclear.

If you have no local checkout, copy the HTTPS clone URL from that repository's GitHub Code menu, replace the example URL below, and run these commands from your project folder.

```text
git clone https://github.com/YOUR-OWNER/pack-tools.git
cd pack-tools
```

From the checkout, run these checks. They work on both platforms.

```text
git status -sb
git remote -v
git branch -vv
```

Confirm that the fetch and push URLs for `origin` belong to the intended repository or fork. Identify the current branch and its tracking branch, if configured. If a remote differs from the volunteer's intended destination, review it with them before changing the repository configuration. For a fork, follow [FORKING.md](../FORKING.md) before using live unit services.

## Establish the Git author identity

Ask the volunteer whether they intend to contribute changes. For contributions, confirm their preferred author name and email address, even if Git already has a global identity. They may use an email verified on their GitHub account or their GitHub-provided `noreply` address. Git records this identity in commits, where it can be visible to other repository users. It does not authenticate the person to GitHub.

Run the following commands from `pack-tools` to set the values for this checkout. Replace both example values with the volunteer's confirmed identity. Read-only use of the tools can proceed without configuring a commit identity.

```text
git config --local user.name "Your Name"
git config --local user.email "your-email@example.com"
git var GIT_AUTHOR_IDENT
git var GIT_COMMITTER_IDENT
```

The final two commands should report the intended name and email address, followed by a timestamp. Verify both identities before committing. If they differ from the configured values, check for environment variables or other Git overrides. Use the confirmed identity for both authorship and committing. Repository-local settings apply to this checkout, so repeat them for other repositories where the volunteer will contribute.

## Agree on the contribution workflow

During bootstrap, establish whether the volunteer has write access to the unit repository or will contribute through a fork and pull request. Agree on the working branch, the repository and branch that would receive the changes, and who reviews or merges pull requests. Users without push access can still use the scripts and make local commits. Sign in to GitHub with the volunteer's own account when Git prompts for authentication on an authorized push.

When making changes to `pack-tools`:

1. Review the checkout's `AGENTS.md` and current branch, and follow the agreed branch workflow. For a new contribution to be reviewed by others, create a descriptive feature branch using `git switch -c YOUR-BRANCH-NAME` from the intended base. Use the existing working branch for agreed local commits.
2. Verify the changes and ensure that credentials, roster exports, preview reports and other private data are excluded from the commit.
3. Review `git status` and `git diff`, stage only the intended files with `git add` and review `git diff --cached`. Commit with the confirmed identity using `git commit -m "Describe the change"`.
4. Report the local commit and ask the repository owner whether to push immediately or keep it local. An AI agent must obtain approval before pushing. Report the exact remote and branch that will receive the changes.
5. After approval, use `git push -u origin YOUR-BRANCH-NAME` with the agreed branch substituted. If a pull request is required, open it from the pushed branch into the agreed target branch on GitHub for review. Confirm any required approval before merging.

Contributions to an upstream dependency follow that project's contribution instructions. Keep its checkout and any fork separate from the `pack-tools` contribution destination.

An AI agent should report the confirmed Git identity, repository remote, branch and publishing workflow at the end of bootstrap, along with any details the volunteer still needs to establish. For future sessions, reuse established local settings after checking them against the active checkout and the volunteer's instructions.
