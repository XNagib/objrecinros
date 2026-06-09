from __future__ import annotations

from dataclasses import dataclass

from rclpy.action import ActionClient
from rclpy.node import Node

try:
    from irobot_create_msgs.action import Dock, Undock
except ImportError:  # pragma: no cover - optional runtime dependency.
    Dock = None
    Undock = None


@dataclass(frozen=True)
class MissionActionAvailability:
    create_msgs_available: bool
    dock_action: str
    undock_action: str


class Create3MissionClients:
    """Optional dock/undock action clients.

    The helper creates clients only when explicitly requested by later gates.
    Gate 9A does not send any action goals.
    """

    def __init__(
        self,
        node: Node,
        dock_action: str = "/dock",
        undock_action: str = "/undock",
        create_clients: bool = False,
    ) -> None:
        self.node = node
        self.dock_action = dock_action
        self.undock_action = undock_action
        self.dock_client = None
        self.undock_client = None

        if create_clients:
            self.create_clients()

    @property
    def availability(self) -> MissionActionAvailability:
        return MissionActionAvailability(
            create_msgs_available=Dock is not None and Undock is not None,
            dock_action=self.dock_action,
            undock_action=self.undock_action,
        )

    def create_clients(self) -> None:
        if Dock is None or Undock is None:
            raise RuntimeError("irobot_create_msgs is required for Create 3 dock/undock action clients")
        self.dock_client = ActionClient(self.node, Dock, self.dock_action)
        self.undock_client = ActionClient(self.node, Undock, self.undock_action)

    def wait_for_servers(self, timeout_sec: float = 2.0) -> bool:
        if self.dock_client is None or self.undock_client is None:
            return False
        return bool(
            self.dock_client.wait_for_server(timeout_sec=timeout_sec)
            and self.undock_client.wait_for_server(timeout_sec=timeout_sec)
        )

    def send_dock_goal_async(self):
        if self.dock_client is None or Dock is None:
            raise RuntimeError("dock client is not created")
        return self.dock_client.send_goal_async(Dock.Goal())

    def send_undock_goal_async(self):
        if self.undock_client is None or Undock is None:
            raise RuntimeError("undock client is not created")
        return self.undock_client.send_goal_async(Undock.Goal())
