# Plan: scan progress and Windows terminal output

## Goal

Make `anaya scan` visibly active during a local terminal scan, including Windows CMD and PowerShell, while keeping report output and exit behavior unchanged. Preserve reliable output when findings contain characters that the active Windows code page cannot print.

## Findings from the current checkout

- `anaya scan` calls `ScanOrchestrator.scan_paths()` synchronously and writes its report only after the scan returns. There is no progress callback or terminal progress UI, so silence during the scan is expected behavior.
- The orchestrator first walks and filters the input paths, then scans each selected file. A useful progress display should cover both discovery and scanning, not only the latter.
- Rich is already a required dependency, so a progress display does not require a new package.
- Version 1.1.1 already includes `_console_safe_text()` and a unit test for legacy Windows encodings. The user's installed 1.1.0 predates that fix. Keep the fix and strengthen verification around the full CLI output path.
- The installed PyPI package and this checkout are different versions. Code changes in this checkout will not affect the user's installed `anaya` command until the package is rebuilt/released and upgraded.
- Machine-readable output must remain valid: progress belongs on stderr; JSON, SARIF, and other report formats stay on stdout or in the requested output file.

## Implementation status

Steps 1 through 4 are implemented. The 1.1.2 wheel was built and verified in a
temporary virtual environment by installing 1.1.0 first, upgrading to the local
wheel, and running the installed CLI. Publishing to PyPI remains a separate
release action.

## Implementation steps

1. **Add scan progress events to the engine.**
   - Give `ScanOrchestrator.scan_paths()` an optional progress callback so existing callers remain compatible.
   - Report a discovery phase before walking the tree, then report the selected file count and each completed file.
   - Keep progress concerns out of the rule scanners and summary data model.

2. **Render progress in the CLI.**
   - Wrap `anaya scan` in Rich progress UI on stderr: an initial "Finding source files" spinner, followed by a determinate file count such as "Scanning 42/310 files".
   - Enable the animated display for interactive terminals. Keep redirected and CI output quiet unless progress is explicitly requested.
   - Add `--no-progress` to suppress progress when desired. Ensure progress closes on success, scan errors, and Ctrl+C.
   - Do not change report formats, stdout contents, or severity-based exit codes.

3. **Harden Windows output and add regression coverage.**
   - Retain the 1.1.1 encoding fallback for the final table report.
   - Ensure progress output also handles legacy Windows encodings and does not fail on Unicode filenames, snippets, or findings.
   - Add CLI-level coverage for a legacy encoding, progress on stderr, JSON staying parseable on stdout, `--no-progress`, and a scan with zero findings.
   - Verify report files continue to be written as UTF-8 regardless of the console encoding.

4. **Document the behavior.**
   - Update the CLI README section with the progress behavior, stderr/stdout separation, and `--no-progress` example.
   - Add a 1.1.2 changelog entry for scan progress and Windows terminal hardening.

5. **Close the package update gap.**
   - Bump the package version and build a wheel from this checkout.
   - Install that wheel in a clean virtual environment and verify `anaya --version` reports the expected version and `anaya scan` shows progress and prints Unicode findings safely.
   - [x] Build and locally verify a wheel from this checkout.
   - [ ] Publish the verified release to PyPI, then confirm a fresh `pip install --upgrade anaya` resolves to it. Until publication, treat a local checkout/wheel install as distinct from the globally installed package.

## Verification checklist

- [x] A directory scan emits discovery activity, then per-file progress events.
- [x] A single-file scan completes correctly without a stuck progress display.
- [x] `--no-progress` produces no progress output.
- [x] `--format json` remains parseable on stdout; progress appears on stderr.
- [x] A subprocess regression test covers Unicode output with a legacy Windows encoding.
- [x] Existing test suite passes, including exit-code checks.
- [ ] Verify `pip install --upgrade anaya` after publishing.

## Non-goals

- Do not port the older `anaya-scan` repository's CLI or compliance workflow.
- Do not add an API, telemetry, model calls, or a new dependency for progress.
- Do not change scanner rule behavior or the DPDP pack in this change.
