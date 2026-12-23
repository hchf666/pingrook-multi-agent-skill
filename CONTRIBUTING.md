# Contribute to Pingrook

Start with an observable interaction. Describe the decision, who owns it, one valid route and one denied route. A small fictional test case is especially useful. Code and examples should stay portable across domains. Keep live host behavior distinct from local process evidence.

## Run locally

Use Python 3.10+ with the standard library. From the repository root run these separately.

```sh
python -I -B -S -m unittest discover -s tests -v
python tools/discovery.py
python pingrook.py demo release
python pingrook.py demo study
```

The wide-roster test is opt-in. In PowerShell set `$env:PINGROOK_SCALE='32'` before the tests. On POSIX use `PINGROOK_SCALE=32 python -I -B -S -m unittest discover -s tests -v`. It starts 32 workers twice, with at most two calculations per batch. Use a smaller value between 5 and 32 on constrained machines.

## Before submitting

- Include a regression for the actual issue, with no API keys or network required.
- Preserve refusal paths for unauthorized handoffs, missing workers, duplicate events and failed recovery. Confirm a single FYI triggers no reply.
- Update both landing pages and the installed references for changes to behavior. Review the install manifest if adding files.
- Keep state, account names, private directories and real transcripts outside contributions. Include only material you can share under MIT.
- For security issues follow [SECURITY.md](SECURITY.md).

中文贡献欢迎从一个具体场景开始。请写清谁提问、谁有权决定、哪条路线应拦截，附虚构配置与可重复测试。
