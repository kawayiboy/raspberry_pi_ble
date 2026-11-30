#!/usr/bin/env python3
"""BLE GATT command server for Raspberry Pi 3 (BlueZ + bless).

Commands are JSON objects such as {"action":"ping"}. This server exposes only
an explicit allowlist; it never accepts arbitrary shell commands from a phone.
"""

import asyncio
import json
import logging
import os
import platform
from datetime import datetime, timezone

from bless import BlessServer
from bless.backends.characteristic import GATTCharacteristicProperties, GATTAttributePermissions

SERVICE_UUID = "A13E0001-6D42-4D87-9B23-2E3C8B6A1000"
COMMAND_UUID = "A13E0002-6D42-4D87-9B23-2E3C8B6A1000"
RESPONSE_UUID = "A13E0003-6D42-4D87-9B23-2E3C8B6A1000"
DEVICE_NAME = os.environ.get("PI_BLE_NAME", "Pi3Remote")

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pi-ble")


def response(ok: bool, message: str, **extra) -> bytearray:
    payload = {"ok": ok, "message": message, **extra}
    return bytearray(json.dumps(payload, ensure_ascii=False).encode("utf-8"))


async def main() -> None:
    server = BlessServer(name=DEVICE_NAME)

    def on_write(characteristic, value, **kwargs):
        response_characteristic = server.get_characteristic(RESPONSE_UUID)
        try:
            request = json.loads(bytes(value).decode("utf-8"))
            action = request.get("action") if isinstance(request, dict) else None
            log.info("Received action: %s", action)

            if action == "ping":
                reply = response(True, "Pi BLE 服务正常", device=DEVICE_NAME)
            elif action == "status":
                reply = response(True, "Pi 在线", device=DEVICE_NAME,
                                 hostname=platform.node(),
                                 time=datetime.now(timezone.utc).isoformat())
            elif action in ("reboot", "shutdown"):
                # Destructive controls are opt-in and should be enabled only
                # after installing the service with narrowly scoped privileges.
                if os.environ.get("PI_BLE_ENABLE_POWER_ACTIONS") != "1":
                    reply = response(False, "重启/关机未启用；请设置 PI_BLE_ENABLE_POWER_ACTIONS=1")
                else:
                    reply = response(True, "Pi 即将重启" if action == "reboot" else "Pi 即将关机")
                    response_characteristic.value = reply
                    if action == "reboot":
                        asyncio.get_event_loop().call_later(1.0, os.system, "sudo /sbin/reboot")
                    else:
                        asyncio.get_event_loop().call_later(1.0, os.system, "sudo /sbin/shutdown -h now")
                    return
            else:
                reply = response(False, "未知操作", error="unsupported_action")
        except (UnicodeDecodeError, json.JSONDecodeError, AttributeError, TypeError) as exc:
            reply = response(False, "指令格式错误", error=str(exc))

        response_characteristic.value = reply

    await server.add_gatt_service(SERVICE_UUID)
    await server.add_gatt_characteristic(
        SERVICE_UUID, COMMAND_UUID,
        GATTCharacteristicProperties.write | GATTCharacteristicProperties.write_without_response,
        None, GATTAttributePermissions.writeable,
    )
    await server.add_gatt_characteristic(
        SERVICE_UUID, RESPONSE_UUID,
        GATTCharacteristicProperties.read | GATTCharacteristicProperties.notify,
        bytearray(json.dumps({"ok": True, "message": "Pi BLE 服务已启动"}, ensure_ascii=False).encode("utf-8")),
        GATTAttributePermissions.readable,
    )
    server.get_characteristic(COMMAND_UUID).set_write_callback(on_write)

    await server.start()
    log.info("Advertising %s as %s", DEVICE_NAME, SERVICE_UUID)
    try:
        while True:
            await asyncio.sleep(3600)
    finally:
        await server.stop()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
