"""CLI commands for genart."""

# Export command functions and apps
from genart.cli.commands.list import cmd_list
from genart.cli.commands.doctor import cmd_doctor
from genart.cli.commands.render import render_app
from genart.cli.commands.animate import animate_app
from genart.cli.commands.sweep import sweep_app
from genart.cli.commands.gallery import gallery_app
from genart.cli.commands.preset import preset_app
from genart.cli.commands.recipe import recipe_app
from genart.cli.commands.explore import explore_app
from genart.cli.commands.watch import watch_app
from genart.cli.commands.plugin import plugin_app
from genart.cli.commands.params import params_app
from genart.cli.commands.evolve import evolve_app
from genart.cli.commands.schema import schema_app
from genart.cli.commands.meta import meta_app
from genart.cli.commands.compose import compose_app
# compose_recipe commands are added to compose_app
from genart.cli.commands import compose_recipe  # noqa: F401
from genart.cli.commands.library import library_app
from genart.cli.commands.lab import lab_app
from genart.cli.commands.api import api_app
from genart.cli.commands.intent import intent_app, taste_app

__all__ = [
    "cmd_list",
    "cmd_doctor",
    "render_app",
    "animate_app",
    "sweep_app",
    "gallery_app",
    "preset_app",
    "recipe_app",
    "explore_app",
    "watch_app",
    "plugin_app",
    "params_app",
    "evolve_app",
    "schema_app",
    "meta_app",
    "compose_app",
    "library_app",
    "lab_app",
    "api_app",
    "intent_app",
    "taste_app",
]

