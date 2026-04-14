# Contributing to Hydra Ops

First off, thanks for taking the time to contribute! It's people like you that make Hydra Ops such a great tool for the SRE community.

## How Can I Contribute?

### Reporting Bugs
* Use the GitHub Issue Tracker.
* Describe the bug in detail, including steps to reproduce.
* Provide information about your environment (OS, Python version, LLM Provider).

### Suggesting Enhancements
* Open an issue with the tag `enhancement`.
* Explain the new feature and why it would be useful to Hydra Ops users.

### Pull Requests
1. Fork the repo and create your branch from `main`.
2. Install dependencies: `pip install -r requirements.txt`.
3. If you've added code that should be tested, add tests.
4. Ensure the test suite passes: `pytest`.
5. Format your code with `black`.
6. Submit the PR!

## Development Focus
* **Neural Stack**: We are highly interested in improvements to the Sentinel's context harvesting and the Healer's reasoning accuracy.
* **UI Persistence**: Please maintain the "Quantum Dark" aesthetic if you contribute to the dashboard. All new UI elements should be compatible with our `theme.css`.

## Testing
Please ensure all core loop logic is tested using our `tests/e2e_test.py` as a baseline for self-healing verification.

## Code of Conduct
By participating in this project, you agree to abide by our Code of Conduct.

---
*Happy Engineering!*
