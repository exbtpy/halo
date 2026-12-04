# Export agent trajectories

Create `trajectories/` at the repository root and copy in only the session logs used for this submission. Do not create placeholder logs or include sessions from unrelated work.

From the repository root, scan the copied files:

```bash
trufflehog filesystem ./trajectories
```

Review every finding. Redact any secret from the trajectory file, then rerun the scan and confirm the secret is gone. Keep the scan output with the review record; do not add credentials to the repository while investigating a finding.

After the scan is clear, compress the directory:

```bash
tar -czf trajectories.tar.gz trajectories/
```

If an archive is over 10 MB, keep it out of the repository and link its Hugging Face address in the manifest after the owner approves publication. Otherwise, the archive path can go in `trajectories`. Leave the manifest value empty if no real session logs are available; do not invent them.
