# Agent Walkie 硬件借测与 SDK 合作

Agent Walkie 把普通麦克风变成 Codex 会话的语音入口。用户说出要控制的会话，
核对识别到的目标和任务，确认后可看到 Codex 的实际执行状态。

## 当前可展示

Linux + Chromium 已验收测试音频 → ASR → 第二条已有 Codex CLI 会话 →
确认 → 原生事件 → 旧上下文应答。F8 和 Esc 使用浏览器键盘事件。
[本地 Demo](demo.mp4)

USB Audio、Bluetooth Audio 及真实按键需要借测。当前没有已验收的商业麦克风。

## 借测计划

- 建议借用 1–2 套设备，含麦克风、接收器及常用连接线。记录型号、固件和
  连接方式。在 MacBook 上测插拔、无线重连、权限、增益、低电量和长时间使用。
- 先用系统级输入录音。记录录音开始、取消、语音停顿、转录完成及原生执行
  事件时间，测试双设备切换和后台窗口焦点。
- 提供可公开引用的 USB HID、BLE GATT、设备 SDK 或示例。优先验证按键
  按下/释放、LED 状态、电量和连接恢复。屏显、降噪模式等根据 SDK 能力排期。
- 对照统一的公开命令集。经厂商确认可公开的接口与测试记录后，发布兼容性矩阵、
  Benchmark 方法和可维护的适配层。补丁可优先贡献给适配协议或上游驱动项目。

合作候选包括 DJI、Insta360、Hollyland、RØDE、BOYA、Saramonic、
Sennheiser 和 Nexting。项目公开后通过 **Issues → Hardware compatibility or technical partnership** 收集设备信息和 SDK 建议。
合作以独立开源项目名义进行。报告按实际测试结果发布，借测不附带正面评价承诺。

## Demo 录制脚本

| 时间 | 画面 |
| --- | --- |
| 0–5 秒 | 展示提前创建的两个 Codex CLI 会话。短按 F8 后按 Esc，界面显示丢弃。 |
| 5–20 秒 | 再按 F8 输入 “Continue the second session.”。停录后查看真实转录和第二行的 thread ID。 |
| 20–27 秒 | 点击 **Confirm and send**。显示 App Server 接受任务及完成事件。 |
| 27–35 秒 | 展示旧会话返回测试词，说明测试音频来源。后续 Mac 版用现场麦克风重录。 |
