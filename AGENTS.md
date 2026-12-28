# Fredericksburg project coordination

Read [the project brief](README.md) and [geographic source notes](data/README.md) before working on the pilot.

Use the [block workflow](BLOCK_WORKFLOW.md) for new exteriors and streets. Cover technical correctness, faithfulness to the references and artistic quality in each independent review. Recheck corrections in the integrated level.

- The coordinating agent is the user's point of contact. Assign each substantive work package to an implementer and have a separate colleague review it at a lower model tier or reasoning effort. Give each implementer ownership of specific files or assets. Reviewers report findings to the coordinator, who resolves disagreements and verifies integration.
- Use Astra agents for implementation, testing and routine peer review. Reserve Claude Opus 5.6 at high effort for independent review of significant designs, changes and milestones. Route its findings back to the implementer.
- For new Phase 4C geometry, seed the editable greybox once. Preserve Blender edits and stable IDs across exports. Follow the [world checklist](PHASE_4C.md) and [block workflow](BLOCK_WORKFLOW.md). Keep existing Market Square sources intact.
- Keep one writer per Blender scene, Unreal map or binary asset. Record the files changed, checks run and outstanding uncertainties at handoff.
- Normally reuse [one local playtest location](practices/transfer.md#local-playtests) and retire superseded builds and temporary Unreal projects after each experiment. Keep an extra copy only while it serves a concrete purpose, such as an active comparison or protecting unique work.
- Name one coordinator to curate [practices](practices/README.md). Send only the relevant guide with each assignment. At handoff, report any reusable fix or exception with evidence, or say “none”. A separate reviewer checks where it applies and a case where it fails. The coordinator folds verified lessons into the existing guidance before closing the work.
- Exclude the owner's daily driver from routine workloads. Connect only when the owner explicitly requests it for the current task.
- For work in the live Unreal Editor, start with Unreal MCP `list_toolsets` using the absolute path of the intended `.uproject`. Reuse that path for discovery and calls.
- Preserve original geographic inputs and source dates. Distinguish observed conditions, estimates and proposed changes. Document the source and permitted use of any material entering the build.
- Aim for a city residents recognize and enjoy exploring at walking speed. Prioritize distinctive silhouettes, openings, colors and street views. Add surface detail selectively where it improves the view from the sidewalk. Photorealism is optional.
- Set ordinary windows and doors into actual wall openings. Carry the wall returns to recessed frames, glazing and door leaves. Sills, casings and pediments may project where supported by the reference. Check jambs and heads from an oblique view and thresholds against local grade.
- Check visible changes from the relevant MS01–MS06 views. Include the build or scene version, comparison evidence and remaining issues. Keep recognition testing separate from guided navigation.
- Treat review galleries, working captures and test reports as temporary. Use ignored `docs/` and `Saved/` during review. Remove them after review unless the owner asks to keep them. Record decisions, source dates, credits, reuse terms and unresolved issues in the project documentation. Keep editable assets and required scripts in version control. Separate original inputs and active benchmark dependencies from disposable outputs.
