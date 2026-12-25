"""Delivery queue: FIFO of rendered messages waiting to be sent."""

from collections import deque


class DeliveryQueue:
    def __init__(self, sender=None):
        self._queue = deque()
        self.sender = sender          # callable(channel, address, text) -> bool

    def enqueue(self, channel, address, text):
        self._queue.append((channel, address, text))

    def __len__(self):
        return len(self._queue)

    def drain(self):
        """Send all queued messages. Returns (sent, failed) counts; failed ones are re-queued."""
        sent = failed = 0
        retry = []
        while self._queue:
            item = self._queue.popleft()
            if self.sender is None or self.sender(*item):
                sent += 1
            else:
                failed += 1
                retry.append(item)
        self._queue.extend(retry)
        return sent, failed
