# Contributing

Agent Walkie is in the Linux MVP stage. Reproduce issues in a disposable project
and describe the Codex CLI version, transport, browser, OS and input type.
A synthetic WAV or a typed transcript is usually enough.

~~~bash
python -m pip install -e '.[test]'
python -m unittest discover -s tests -v
python -m playwright install chromium
~~~

Run [the live check](docs/validation.md) for changes to Codex session lookup,
confirmation, microphone capture or event handling. It uses a scratch Codex
home and real, read-only test turns. Fixtures and scoring are in
[the benchmark](benchmark/README.md).

Session work should keep these properties.

- Ground the operation on a session ID returned by the backend.
- Ask for an explicit confirmation before sending a task.
- Surface actual backend status and preserve the provider's approval flow.
- Leave a disconnected submission in an unknown state until someone verifies the outcome.

Use the hardware compatibility issue template after the repository is published.
Share device and SDK versions, reproduction steps, and observations you can
disclose. Keep recordings, authentication data, and private session history in
your own environment.
