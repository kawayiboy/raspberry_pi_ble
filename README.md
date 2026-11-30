# Raspberry Pi 3 BLE 服务端

Pi 使用 BlueZ 与 Python `bless` 库提供 BLE GATT 服务。iPhone 通过服务 UUID 发现 `Pi3Remote`，不需要输入 IP 或蓝牙地址。

## 安装并运行

建议使用 Raspberry Pi OS Lite / Desktop（Bookworm 或 Bullseye），打开蓝牙并确认 `bluetooth` 服务正在运行。

```bash
sudo apt update
sudo apt install -y bluetooth python3-venv python3-pip
sudo systemctl enable --now bluetooth
cd raspberry_pi
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
sudo .venv/bin/python pi_ble_server.py
```

`bless` 在 Linux 下通过 BlueZ DBus 注册 GATT 服务；以 root 运行是最直接的首次验证方式。连接成功后，iOS App 的“测试连接”和“读取状态”应返回结果。

## 指令与权限

BLE 协议 UUID 与 `iOS/Pi3Remote/RemoteClient.swift` 一致：

- Service: `A13E0001-6D42-4D87-9B23-2E3C8B6A1000`
- Command (write): `A13E0002-6D42-4D87-9B23-2E3C8B6A1000`
- Response (read/notify): `A13E0003-6D42-4D87-9B23-2E3C8B6A1000`

请求是 UTF-8 JSON，例如 `{"action":"ping"}`；响应包含 `ok`、`message`，状态还包含 hostname 和 UTC 时间。服务只处理明确列出的操作，不接受任意 shell 命令。

`ping` 与 `status` 默认可用。重启和关机属于破坏性操作，默认禁用。启用需要设置 `PI_BLE_ENABLE_POWER_ACTIONS=1`，并按需为运行服务的账户配置仅允许 `/sbin/reboot` 和 `/sbin/shutdown` 的 sudoers 规则。服务端收到请求后会延迟一秒执行。请勿把通用 shell 命令入口加到 BLE 服务中。

若 Pi 连接后很快断开，先确认 Raspberry Pi OS / BlueZ 版本和 `bless` 兼容性，并查看终端中的 DBus/蓝牙错误信息。此示例需在实体 Pi 上验证，iOS 模拟器不具备真实 BLE 连接能力。
