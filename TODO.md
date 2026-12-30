# TODO

- [x] Change the `scouts-cli` dependency back to the upstream repository, [natbros-git/scouts-cli](https://github.com/natbros-git/scouts-cli), now that [PR #4](https://github.com/natbros-git/scouts-cli/pull/4) has merged.
- [ ] Investigate enabling Chromium sandboxing in `scouts-cli` browser authentication. Chrome displays a `--no-sandbox` warning during interactive sign-in because Playwright defaults to disabling Chromium sandboxing. Test `chromium_sandbox=True` on supported platforms and coordinate the change upstream.
- [x] Clarify the local Git and GitHub parameters for contributions during `pack-tools` bootstrap, including author name and email, the intended repository remote, and the contribution workflow.
- [ ] Maintain a separate test list in Brevo for testing announcements before sending them to the full unit.
