#!/usr/bin/env python3
"""Run every server test: the unit tests of the speckit package, then the integration tests
through the MCP tools (needs the mcp SDK — use the interpreter that has it).

Usage:
    python3 spec-kit-mcp-server/test_server.py
"""
import os, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
codes = [subprocess.call([sys.executable, os.path.join(here, name)] + sys.argv[1:]) for name in ("test_units.py", "test_workflow.py")]
sys.exit(max(codes))
