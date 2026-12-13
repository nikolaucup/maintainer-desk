"""Allow ``python -m maintainer_desk``."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
