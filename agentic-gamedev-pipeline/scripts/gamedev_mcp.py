"""Keep existing stdio configurations working with the separately installed GameDev MCP."""

import sys


def launch():
    try:
        from pipeline_mcp.__main__ import main
    except ModuleNotFoundError as error:
        if error.name not in {"pipeline_mcp", "pipeline_mcp.__main__"}:
            raise
        print(
            "GameDev MCP is now a separate package. Install it in this Python environment "
            "following https://github.com/teano/gamedev-mcp and restart the server.",
            file=sys.stderr,
        )
        return 2
    return main()


if __name__ == "__main__":
    sys.exit(launch())
