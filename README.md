# pack-tools
Tools and AI agent instructions facilitating Cub Scout pack operations.

Start with the [Pack 1346 bootstrap guide](BOOTSTRAP.md) to set up a project in your preferred AI tool or run the tools yourself on Windows or macOS.

## Adding a workflow

Every workflow must be usable by a volunteer without an AI account or model. When adding agent instructions for a workflow, provide a direct command using `scouts-cli`, a Python script or another practical runtime, or a documented manual procedure for steps a volunteer performs directly. Have the agent use the same commands and procedures so both paths get the same validation and results.

Keep the volunteer-facing instructions in the [Pack 1346 runbooks](https://github.com/pack1346fairview/pack-1346-runbooks). Document prerequisites, copyable commands for Windows and macOS, required inputs and permissions, expected results, and how to recover from common errors. Include the review steps for anything that updates records or sends messages. Verify the volunteer can complete the whole workflow without help from an AI tool before treating the workflow as ready.
