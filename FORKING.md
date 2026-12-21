# Using these tools for another unit

This repository comes configured for Pack 1346 so its volunteers can get started using the unit's existing services. If you fork it for another unit, update the organization-specific settings before using the tools with live accounts.

## Configure your fork

1. Fork this repository in GitHub and clone your fork locally. Keep the checkout alongside the `scouts-cli` checkout as described in the [bootstrap guide](BOOTSTRAP.md). Follow the [Git setup guide](docs/git-setup.md) to verify that `origin` points to your fork and establish your own author identity and contribution workflow.
2. Edit [scoutbook-unit.json](scoutbook-unit.json) using the settings below.

   | Parameter | Pack 1346 default | How to configure your unit |
   | --- | --- | --- |
   | `unitType` | `"Pack"` | Set the Scoutbook unit type. |
   | `unitNumber` | `"1346"` | Set your unit number. |
   | `orgGuid` | `null` | Clear this value or set it to your own verified Scoutbook organization GUID. |
   | `excludeYouthWithoutDen` | `true` | Enable if your unit uses den assignment to identify active youth. |
   | `missingRenewalStatus` | `"exclude"` | Use `"exclude"` to exclude members with missing renewal status directly, or `"pending"` for separate review. |
   | `includeDenChiefs` | `true` | Set to `true` if your unit includes youth serving as Den Chiefs even when their principal registration is with an older Scouting unit. |
   | `includeExecutiveOfficerInCommittee` | `false` | Include active adults holding an Executive Officer position in the committee roster. |
   | `includeExecutiveOfficerInWholePack` | `true` | Include active Executive Officers as leaders in the whole-pack email roster. |
   | `includeUnitScouterReserveInCommittee` | `false` | Include active adults holding a Unit Scouter Reserve position in the committee roster. |
   | `includeUnitScouterReserveInWholePack` | `false` | Include active Unit Scouter Reserve members as leaders in the whole-pack email roster. |

   Adult position settings are independent and accept `true` or `false`.

3. Edit [brevo.json](brevo.json). Set `listId` to the numeric ID of the announcement list in your own Brevo account and `templateId` to the ID of your active announcement email template. Configure the list name, verified sender, and reply-to address in Brevo's list settings. The tools can retrieve the list name by ID. When creating a campaign through the API, select an active verified sender from the account and let the list's configured sender and reply-to settings take precedence.

   When designing your own announcement template in Brevo, insert an HTML block where the announcement body should appear, usually between the header and footer. The template must contain this variable:

   ```html
   {{ params.announcement_body | safe }}
   ```

   The tools supply email-compatible HTML through `announcement_body`. The `safe` filter allows Brevo to render that HTML as formatted content. Save and activate the template, then record its ID in `brevo.json`. See the [Brevo template language filter documentation](https://help.brevo.com/hc/en-us/articles/4405381108626-Modify-the-output-of-a-variable-using-filters).

Generate a key for your own Brevo account and follow the [Brevo setup guide](docs/brevo-setup.md) to store it in the local ignored `.env` file or process environment as `BREVO_API_KEY`. Commit only the non-secret settings above.

4. Edit [groups-io.json](groups-io.json). Replace `groupName` with the full email address of your own Groups.io committee group. Generate a key using an account with membership-management permissions and store it in the local `.env` file as `GROUPS_IO_API_KEY`. Follow the [Groups.io setup guide](docs/groups-io-setup.md) to verify access.
5. Update the Pack 1346 repository links and introductory text in the `README.md`, `BOOTSTRAP.md`, and `AGENTS.md` files to point to your fork and your own unit's operational documentation.
6. Follow the bootstrap guide and validate Scoutbook, Brevo and Groups.io access for your unit before using any workflow that updates a roster or sends an announcement. Follow your unit's subscription and consent practices.

## Keeping your fork up to date

When you merge changes from the upstream repository, review the organization-specific configuration files and retain your unit's values. Commit local configuration separately from workflow changes so you can resolve configuration conflicts easily.
