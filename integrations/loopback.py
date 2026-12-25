"""Opt-in local integration test. Uses ports 1884 and 4845."""

import asyncio
import json

from amqtt.broker import Broker
from amqtt.client import MQTTClient
from asyncua import Client

from .bridge import ROOT, TOPIC, URL, replay


async def test():
    data = json.loads((ROOT / "assets/traces.json").read_text())["cases"]["partial"]
    broker = Broker(
        {
            "listeners": {"default": {"type": "tcp", "bind": "127.0.0.1:1884"}},
            "plugins": {
                "amqtt.plugins.authentication.AnonymousAuthPlugin": {
                    "allow_anonymous": True
                }
            },
        }
    )
    await broker.start()
    receiver = MQTTClient()
    try:
        await receiver.connect("mqtt://127.0.0.1:1884/")
        await receiver.subscribe([(TOPIC, 1)])
        task = asyncio.create_task(replay(data, True, True, linger=2, speed=5))
        first = await asyncio.wait_for(receiver.deliver_message(), 15)
        assert json.loads(first.data)["simulated"]
        async with Client(url=URL) as consumer:
            idx = await consumer.get_namespace_index("urn:forge-h1:sim")
            node = await consumer.nodes.objects.get_child_from_string(
                f"/{idx}:ForgeH1/{idx}:verdict"
            )
            while True:
                msg = await asyncio.wait_for(receiver.deliver_message(), 5)
                payload = json.loads(msg.data)
                if payload["verdict"] != "pending":
                    break
            assert payload["verdict"] == await node.read_value() == "hold"
            assert payload["contact"]
            print("PASS. Both subscribers observed hold with continuity.")
        await task
    finally:
        await receiver.disconnect()
        await broker.shutdown()


if __name__ == "__main__":
    asyncio.run(test())
