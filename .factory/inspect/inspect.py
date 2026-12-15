"""Entry point: python3 .factory/inspect/inspect.py --base-dir D --head-dir D [--pr-body FILE] ...

This file's name is also the name of a standard module, so its own folder is put at the END of the
import path: `import inspect` elsewhere still finds the standard one, and the inspector modules load.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:] = [p for p in sys.path if os.path.abspath(p or os.curdir) != HERE] + [HERE]

import driver  # noqa: E402

if __name__ == "__main__":
    sys.exit(driver.main())
