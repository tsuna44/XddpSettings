"""Firmware updater: applies firmware and raises an alert on failure."""

from severity import SEVERITY_HIGH


class FirmwareUpdater:
    def __init__(self, registry, dispatcher, installer):
        self.registry = registry
        self.dispatcher = dispatcher
        self.installer = installer    # callable(device_id, version) -> bool

    def update(self, device_id, version):
        self.registry.get(device_id)
        if self.installer(device_id, version):
            self.registry.set_firmware(device_id, version)
            return True
        self.dispatcher.raise_alert(device_id, SEVERITY_HIGH)
        return False
