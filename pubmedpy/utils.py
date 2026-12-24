import os
from collections.abc import Callable
from typing import Any

# type hint for path-like objects
PathType = os.PathLike[str] | str

# type hint for tqdm.tqdm and compatible progress bars
TqdmType = Callable[..., Any]
