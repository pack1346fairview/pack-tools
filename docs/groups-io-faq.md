# Groups.io frequently asked questions

## How many invitations can we send at once?

Groups.io may hold invitations beyond 20 recipients in a rolling 24-hour period for review before sending them. This threshold can affect initial committee setup or periods of substantial roster turnover. The same review may apply to direct additions on paid plans.

Groups.io supports submitting a large batch for review, but the API can return a generic `HTTP 400 (server)` error after 20 successful invitations instead of a clear pending-review response. A large synchronization may therefore need to be completed over two or more days. Count invitations already sent in the previous 24 hours, including those sent manually through Groups.io.

If an invitation request fails or is held for review:

1. Check Admin > Membership > Invitations and the group activity log in Groups.io. Distinguish sent invitations, requests awaiting Groups.io approval, and requests whose outcome is unverified.
2. Allow time for Groups.io to review held invitations. If invitations were not submitted successfully, wait until capacity becomes available in the rolling 24-hour window before retrying them.
3. Keep the full committee roster for the next synchronization preview. After verifying the outstanding invitations, follow the [pending-state recovery instructions](groups-io-setup.md#apply-the-approved-plan) for any failed invitation that needs to be retried. The preview should propose only outstanding changes and must be approved before it is applied.

For AI agents, report partial progress and the uncertain invitation outcomes to the volunteer. Treat a generic server error as an unverified request, and avoid duplicate invitations. The synchronization script compares the entire supplied roster against existing group membership, so using a subset of the committee roster to split invitations into batches can incorrectly propose removing current members.

See [Groups.io's group owners manual on invitations](https://groups.io/helpcenter/single/web_features.htm#inviting-more-than-20-people-at-a-time) for its invitation review policy.
