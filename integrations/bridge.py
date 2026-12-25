"""Replay selected simulated telemetry. No subscriber, command interface, or write to hardware."""

import argparse
import asyncio
import json

from forge import ROOT

URL = "opc.tcp://127.0.0.1:4845/forge/"
TOPIC = "forge/sim/v1/cycle"


def records(clip):
    for i, f in enumerate(clip["frames"]):
        if i % 5 == 0 or i == len(clip["frames"]) - 1:
            yield {
                "simulated": True,
                "case": clip["case"],
                "seed": clip["seed"],
                "t": f[0],
                "phase": f[1],
                "attempt": f[2],
                "depth_mm": f[4],
                "axial_N": f[5],
                "side_N": f[6],
                "contact": bool(f[8]),
                "verdict": clip["decision"]
                if i == len(clip["frames"]) - 1
                else "pending",
            }


async def replay(clip, mqtt=False, opc=False, linger=3, speed=1):
    client = server = None
    try:
        if opc:
            from asyncua import Server

            server = Server()
            await server.init()
            server.set_endpoint(URL)
            idx = await server.register_namespace("urn:forge-h1:sim")
            root = await server.nodes.objects.add_object(idx, "ForgeH1")
            tags = {
                k: await root.add_variable(idx, k, v)
                for k, v in next(records(clip)).items()
            }
            await server.start()
        if mqtt:
            import paho.mqtt.client as paho

            client = paho.Client(paho.CallbackAPIVersion.VERSION2)
            client.connect("127.0.0.1", 1884, 30)
            client.loop_start()
        start = asyncio.get_running_loop().time()
        for row in records(clip):
            await asyncio.sleep(
                max(0, start + row["t"] / speed - asyncio.get_running_loop().time())
            )
            if opc:
                for k, v in row.items():
                    await tags[k].write_value(v)
            if mqtt:
                receipt = client.publish(TOPIC, json.dumps(row), qos=1, retain=False)
                await asyncio.to_thread(receipt.wait_for_publish, 3)
                if not receipt.is_published():
                    raise TimeoutError("MQTT delivery")
            if not mqtt and not opc:
                print(json.dumps(row))
        await asyncio.sleep(linger)
    finally:
        if client:
            client.disconnect()
            client.loop_stop()
        if server:
            await server.stop()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    data = json.loads((ROOT / "assets/traces.json").read_text())["cases"]
    p.add_argument("case", choices=list(data))
    p.add_argument("--mqtt", action="store_true")
    p.add_argument("--opc", action="store_true")
    a = p.parse_args()
    asyncio.run(replay(data[a.case], a.mqtt, a.opc))
