# AgentTraffic

Run two terminal sessions in the same repository without them getting in each other's way. Put `agenttraffic run` in front of a command and name the folder, file or deployment it needs. Another command that asks for the same thing gets `busy` until the first one is done.

One Python file, no daemon. You need Python 3.10 or newer, Git 2.31 or newer and a local filesystem that supports flock.

```sh
git clone https://github.com/dexedrne/agenttraffic.git
cd agenttraffic
./agenttraffic run --path src/ui --resource staging -- sleep 20
```

While that runs, open a second terminal in the same folder:

```sh
./agenttraffic check --path src/ui/menu.js   # busy
./agenttraffic check --path src/audio        # available
./agenttraffic check --resource staging      # busy, even in another repository
```

To use it in your own projects, copy it to a folder on your PATH and wrap the commands that do the work:

```sh
mkdir -p ~/.local/bin && cp agenttraffic ~/.local/bin/
agenttraffic run --path src/ui --wait 60 -- make test-ui
agenttraffic run --resource staging --wait 30 -- make deploy-staging
```

- Without `--path` or `--resource` it reserves the whole repository.
- `check` only looks. It reserves nothing.
- A busy request exits 75 at once, or after the `--wait` seconds. `--verbose` names what blocked it.
- Linked Git worktrees see each other's paths. Separate clones don't, so give them a shared `--resource`.
- It only works if every session uses it. It can't stop a program that was started without it.

[docs/details.md](docs/details.md) covers nested commands, Git hooks and the lock files.

If jobs should wait for a cool CPU or a free slot, use [heatguard](https://github.com/dexedrne/heatguard). To refuse only a second copy of the same command, use `agent-run` from [agent-tools](https://github.com/dexedrne/agent-tools).

Tests: `python3 -B -m unittest -v`. They create a temporary Git repository.

MIT, see [LICENSE](LICENSE).
