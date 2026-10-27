# ███████╗███████╗██╗     ███████╗ ██████╗████████╗    ██████╗ ██████╗  ██████╗
# ██╔════╝██╔════╝██║     ██╔════╝██╔════╝╚══██╔══╝    ██╔══██╗██╔══██╗██╔═══██╗
# ███████╗█████╗  ██║     █████╗  ██║        ██║       ██████╔╝██████╔╝██║   ██║
# ╚════██║██╔══╝  ██║     ██╔══╝  ██║        ██║       ██╔═══╝ ██╔══██╗██║   ██║
# ███████║███████╗███████╗███████╗╚██████╗   ██║       ██║     ██║  ██║╚██████╔╝
# ╚══════╝╚══════╝╚══════╝╚══════╝ ╚═════╝   ╚═╝       ╚═╝     ╚═╝  ╚═╝ ╚═════╝
# Select Pro: Every selection tool in one menu, with smart predictions
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from . import modules
from .common import bootstrap
from .common.host import Host, Link, Metadata


METADATA: Metadata = {
    "version": (2, 0, 1),
    "hash": None,
    "rev": None,
    "formal_release": False,
}

HOST = Host(
    name="Select Pro",
    metadata=METADATA,
    support_url="https://extensions.hugemenace.co/select-pro/docs/support",
    links=(
        Link("Documentation", "HELP", "https://extensions.hugemenace.co/select-pro/docs"),
        Link("YouTube", "URL", "https://www.hugemenace.co/youtube"),
        Link("Discord", "COMMUNITY", "https://www.hugemenace.co/discord"),
        Link("Patreon", "FUND", "https://www.hugemenace.co/patreon"),
    ),
)


def register() -> None:
    bootstrap.register(HOST, modules)


def unregister() -> None:
    bootstrap.unregister()
