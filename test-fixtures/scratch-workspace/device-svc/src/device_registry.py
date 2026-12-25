"""Device registry: device attributes including labels."""


class DeviceNotFoundError(KeyError):
    pass


class DeviceRegistry:
    def __init__(self):
        self._devices = {}

    def register(self, device_id, model, labels=None, threshold=None):
        self._devices[device_id] = {
            "model": model,
            "labels": list(labels or []),
            "threshold": threshold,
            "firmware": "1.0.0",
        }

    def get(self, device_id):
        try:
            return self._devices[device_id]
        except KeyError:
            raise DeviceNotFoundError(device_id)

    def get_labels(self, device_id):
        return list(self.get(device_id)["labels"])

    def get_threshold(self, device_id):
        return self.get(device_id)["threshold"]

    def set_firmware(self, device_id, version):
        self.get(device_id)["firmware"] = version

    def device_ids(self):
        return sorted(self._devices)
