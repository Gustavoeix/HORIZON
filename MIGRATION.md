# Migration to FRONTIER 5.1

Keep the existing checkout, complete Git history and local backups. FORGE 1.1 retains the 5.0 packet formats, independent replay and mission namespace. New structure-based requests encode typed objects, relations and a target; the historical problem-kind contracts remain accessible. Do not reinterpret an existing proof under changed hypotheses. Use a separate private development/evaluation store.

The historical notes below still apply when migrating from older versions.

# Migration from FRONTIER 4.0

Keep the existing checkout and update it by fast-forward; do not reinitialize its Git history. Previously issued source artifacts and certificate formats are preserved. The old Python distribution name is retained for callers. The active engine name is FORGE 1.0.

- Existing LOGOS theory requests and certificate formats still route through their historical compatibility entry points. See [4.0 release notes](docs/REPORT40.md).
- New calls explicitly use `forge` on RESEARCH/VERIFY and `engine:"forge"` on STATUS/RESUME. They use a separate namespace inside the local store and do not reinterpret old checkpoints as new proof evidence.
- Historical migration remains opt-in via the existing commands. No old structural record is silently promoted into the executable library.
- An exhausted FORGE mission records the input and last outcome. RESUME replays a prior certified outcome or reruns an open request with a changed budget; it is not a claim of resuming an internal search frontier.
- Rollback for the code is a Git checkout of the earlier release. Retain a backup of the private mission store when comparing versions; do not put it in Git.
