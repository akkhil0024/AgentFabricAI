import json
import os

class InMemoryPublisher:
    def __init__(self):
        self.events = []
    def publish(self,event):
        self.events.append(dict(event))

class EventHubsPublisher:
    def __init__(self):
        from azure.eventhub import EventHubProducerClient
        self.client = EventHubProducerClient.from_connection_string(
            conn_str=os.environ["EVENT_HUB_CONNECTION_STRING"],
            eventhub_name=os.environ["EVENT_HUB_NAME"])
    def publish(self,event):
        from azure.eventhub import EventData
        batch = self.client.create_batch(partition_key=event["tenant_id"])
        data = EventData(json.dumps(event))
        data.properties = {"event_id":event["event_id"]}
        batch.add(data)
        self.client.send_batch(batch, timeout=15)
    def close(self):
        self.client.close()
