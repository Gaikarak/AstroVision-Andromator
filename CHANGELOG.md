# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.2.0]

### Added
- Test suite (49 tests) with a recording fake phone and a scripted vision client; CI on Python 3.11 and 3.12.
- `step_intent.classify`, a verb-first step interpreter.
- Dry-run mode for `/run_test` (`"execute": false`).
- Dependabot, CodeQL, security policy, contributing guide and templates.

### Fixed
- `click back arrow`, `click center button` and `click home tab` were read as a Back press, typed text and a skipped locate.
- `type ... and press enter` never pressed Enter.
- A navigation suggestion that was a click was performed without coordinates and always failed.
- `/health`, `/screen` and `/query_screen` called methods the agent no longer had and could only return 500.
- Emoji in `print` raised `UnicodeEncodeError` on a cp1252 console and was counted as a failed step.

### Security
- Removed a hardcoded Moondream API key (rotate it: it remains in git history). The key is read from `MOONDREAM_API_KEY`; the server binds to localhost by default.

## [0.1.0]
- Initial vision-based Android automation agent.
