# Synchronize the Brevo announcement list

Use the [Brevo setup and synchronization guide](../docs/brevo-setup.md). Verify the configured list with `doctor` if access is uncertain. Use the private unit-wide email CSV from the [Scoutbook roster workflow](scoutbook-roster.md), or an explicitly supplied test CSV. Run `sync preview` with `--report` to produce the standardized review report outside the Git checkout. Present the target list name and ID and all five category counts in chat, then link the full report for itemized review. For a small preview, include the specific additions and removals in the readback as well.

Obtain explicit volunteer approval for the specific preview, including authorization to enroll the proposed contacts. Only after approval run `sync apply` with the corresponding `planId` and the same CSV. If the list or roster changes and the plan no longer matches, show the new preview and obtain new approval. Never treat a general request to synchronize as approval for a specific change list. Report the final verification counts. The sync command changes contact/list membership only and sends no announcement.

## Send an announcement

Run `doctor` and use its troubleshooting result to help the volunteer fix missing credentials, configuration, template access, or document conversion dependencies. Follow the setup guide for local prerequisites.

Ask the volunteer to provide a subject line if they have not supplied one. Do not infer or invent a subject. Use the supplied Markdown, DOCX, RTF, HTML, or text file as the body. For a Google Doc, export the authorized document as DOCX using the available Google Drive connection, or ask the volunteer to download it if the connection is unavailable. The volunteer can run the same script with the exported file.

Follow the `campaign draft`, `campaign send`, and `campaign status` commands in the setup guide. Provide the volunteer with the HTML preview, subject, target list, and recipient count. Obtain explicit authorization for that preview and audience before sending. Use its `approvalId` and the same approved recipient CSV to send. If the recipient list or campaign changes, verify the new details with the volunteer. For a test announcement, use only the explicitly supplied test roster. Confirm the send status after submitting it.
