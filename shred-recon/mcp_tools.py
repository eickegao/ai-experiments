#!/usr/bin/env python3
"""MCP server that gives Claude Code the same two tools the API models get, backed by the same Box code (run.py)."""
import json, os

from mcp.server.mcpserver import Image, MCPServer

from run import Box

box = Box(None, None, None, attach=json.loads(os.environ["SHRED_BOX"]))
box.n = 1000                                    # step files of this process: _step_1001.py ...
srv = MCPServer("bench", log_level="ERROR")


@srv.tool()
def run_python(code: str) -> str:
    """Run a Python script in the working directory (180 s limit per call). Returns stdout and stderr, truncated. State does not persist between calls: save what you need to files."""
    return box.call("run_python", {"code": code})[0]


@srv.tool()
def view_image(path: str, x0: int | None = None, y0: int | None = None, x1: int | None = None, y1: int | None = None):
    """Look at an image file in the working directory, or a crop of it (pixel box). It is shown to you downscaled so the longer side is at most 1568 px."""
    args = {"path": path, **({"x0": x0, "y0": y0, "x1": x1, "y1": y1} if None not in (x0, y0, x1, y1) else {})}
    text, img = box.call("view_image", args)
    return [text, Image(data=img, format="jpeg")] if img else text


if __name__ == "__main__":
    srv.run("stdio")
