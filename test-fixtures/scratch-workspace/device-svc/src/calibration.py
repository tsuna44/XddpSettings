"""Calibration: offset correction applied on top of the sensor reader."""


class Calibration:
    def __init__(self, reader):
        self.reader = reader
        self._offsets = {}

    def set_offset(self, device_id, offset):
        self._offsets[device_id] = float(offset)

    def calibrated_read(self, device_id):
        reading = self.reader.read(device_id)
        reading.value += self._offsets.get(device_id, 0.0)
        return reading

    def calibrate_from_reference(self, device_id, reference_value):
        raw = self.reader.read(device_id).value
        self.set_offset(device_id, reference_value - raw)
        return self._offsets[device_id]
