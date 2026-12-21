"""ros2cli plugin: makes `ros2 medic ...` available."""
from ros2cli.command import CommandExtension

from rosmedic.cli import add_subcommands, dispatch


class MedicCommand(CommandExtension):
    """Find, explain and auto-fix common ROS 2 problems."""

    def add_arguments(self, parser, cli_name):
        self._parser = parser
        add_subcommands(parser)

    def main(self, *, parser, args):
        return dispatch(args, self._parser)
