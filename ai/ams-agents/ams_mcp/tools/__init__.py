"""The tools, one module for each subject.

An agent sees only names, arguments and docstrings, so these are written for a reader who knows nothing else.
Arguments called `start` and `end` are filled in by the AI backend with the time of the incident.
"""

from mcp.types import ToolAnnotations

READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False)
