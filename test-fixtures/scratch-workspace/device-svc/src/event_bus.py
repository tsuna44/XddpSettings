"""EventBus: publishes event payloads as JSON to a transport."""

import json


class InMemoryTransport:
    def __init__(self):
        self.messages = []

    def send(self, topic, body):
        self.messages.append((topic, body))


class FileTransport:
    """Appends one JSON line per message to an outbox file."""

    def __init__(self, path):
        self.path = path

    def send(self, topic, body):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"topic": topic, "body": body}) + "\n")


class EventBus:
    def __init__(self, transport):
        self.transport = transport

    def publish(self, topic, payload):
        body = json.dumps(payload, sort_keys=True)
        self.transport.send(topic, body)
        return body
