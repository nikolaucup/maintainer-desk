# Contributing

Thanks for helping maintainers. Small, focused changes are easiest to
review.

## Setup

No dependencies. Python 3.10 or newer is enough.

```bash
git clone https://github.com/nikolaucup/maintainer-desk
cd maintainer-desk
PYTHONPATH=src:. python -m unittest discover -s tests -v
```

## Guidelines

- Keep the standard library only rule. New runtime dependencies need a
  strong reason discussed in an issue first.
- Tests must not touch the network. Use the fake transport in
  `tests/fakes.py` and canned GitHub payloads.
- Suggestions the tool makes must stay explainable. If a maintainer
  cannot predict a hint from the code, simplify it.
- Report unknown instead of guessing when the public API cannot answer.
- Update the README example output when CLI output changes.

## Pull requests

Describe the maintainer problem first, then the change. Link the issue
when there is one. CI runs the test suite on Python 3.10, 3.11, and
3.12.
