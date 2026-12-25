# AgentTraffic details

The [README](../README.md) shows how to start.

- Without paths or resources, the whole repository is reserved. A resource alone reserves only that name. Combine options to claim both. Paths must be nonempty and are relative to the current directory. Claim files in a nested worktree or submodule from inside that checkout. Parent locks do not cross checkout boundaries. Use a shared resource to coordinate across them.
- Path and whole-checkout claims exit 2 if `GIT_DIR`, `GIT_WORK_TREE` or `GIT_COMMON_DIR` is set, even to an empty value, because these can hide a nested checkout or change the lock identity. Git sets some of them in hooks. Unset them for the wrapper, or claim only a `--resource`. If the child needs one, set it after `--`, as in `-- env GIT_DIR=... command`.
- A directory and every descendant conflict. Siblings can run together. Git worktrees share a common Git directory. Independent clones need a shared named resource.
- Requests acquire all locks or release them and retry. A busy request exits 75. The default wait is zero. The child command keeps its own exit code.
- When a request combines several claims, add `--verbose` before `--` to name one that blocked it. For example, `agenttraffic check --verbose --path src/audio --resource staging` prints `busy`, then `conflict: resource 'staging' is reserved` on stderr. Paths are shown relative to the checkout root, with `.` for the root itself. Only the first conflict found on the last attempt is reported, so others may remain. It never shows the child command or who holds the claim. Without the option, only `busy` is printed.
- Wrap at one level only. A nested command can conflict with its own parent and time out.
- This is cooperative. Every participant must use the wrapper and declare relevant paths. It cannot constrain other programs or inspect what the child edits.
- Use the same user and local cache directory. Names are hashed under `$XDG_CACHE_HOME/agenttraffic-locks` or `~/.cache/agenttraffic-locks`. Never delete lock files while jobs are running. Empty files can remain indefinitely.
- Kernel locks last while the inherited file descriptors remain open. Use foreground commands. A tool that closes inherited descriptors can release locks early. A background child can hold them longer. No fairness guarantee.
