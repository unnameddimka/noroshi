"""Expected refusals. Nothing was changed when one of these is raised."""

from __future__ import annotations

from noroshi.application.model import BossView


class RequestError(Exception):
    """Base class for refusals that are explained to the user."""


class NotAllowedError(RequestError):
    """Wrong server, missing administrator permission, or somebody else's confirmation."""


class BossGoneError(RequestError):
    """The boss does not exist or was removed."""


class StaleActionError(RequestError):
    """Someone changed the boss, or its schedule moved beyond the occurrence acted on."""

    def __init__(self, boss: BossView) -> None:
        super().__init__("stale")
        self.boss = boss


class ConfirmationGoneError(RequestError):
    """The confirmation expired, was used, or did not survive a restart."""


class DuplicateRequestError(RequestError):
    """Discord delivered an interaction again that has already been carried out."""


class PanelGoneError(RequestError):
    """The newly posted panel was deleted before it could become the active one."""


class DashboardChangedError(RequestError):
    """Another administrator created a panel at the same time."""
