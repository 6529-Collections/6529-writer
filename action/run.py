# SPDX-License-Identifier: Apache-2.0
"""The composite action's entry point.

The action runs this file with `python -I`. In isolated mode Python puts neither the current
directory (the consumer's checkout) nor this script's folder on sys.path, and ignores PYTHONPATH,
so a file in the checkout named like a standard module or like `writer6529` cannot replace the
checker. This launcher then adds the release's own `src/` and nothing else.
"""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from writer6529.cli import main  # noqa: E402

sys.exit(main())
