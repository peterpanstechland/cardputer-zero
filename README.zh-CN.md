# Cardputer Zero 上的 Omarchy 风格桌面

这台机器运行 M5Stack Debian 13、labwc 和 Wayland，使用 Pixman 软件渲染。实机 VC4 硬件加速只提供 GLES 2.0，[Hyprland 要求 GLES 3.0](https://hypr.land/news/update50/)。本次移植了 Tokyo Night 配色、键盘操作和工作区，未安装 Arch Linux、Hyprland 或完整 Omarchy 软件包。

![实机内屏截图](cardputer-zero.png)

[English](README.md) · [中文开发指南](CZTOOL.md)

## 开始使用

按 **Fn + H** 打开中文帮助，也可以按 Alt + 空格，搜索 `Help / Shortcuts`。帮助页不需要网络或鼠标。在任意页按 **L** 切换中文和英文，当前页和选择不变。首次使用默认中文。语言选择保存在 `~/.config/cz-pocket/help-language`，设置了 XDG_CONFIG_HOME 时以该目录为准。此设置只影响帮助页。按数字直接打开主题，**1** 看 Grok 翻页，**3** 看语音输入，**4** 看终端阅读。按 A / D 前后翻页，Tab 回到目录，Esc 关闭并回到原来的窗口。

![帮助目录](help-index.png) ![Grok 翻页](help-scroll.png)

目录中还可以用方向键选中主题并按 Enter 打开。阅读时可用 Fn + L / M 翻页。[预览语音输入页](help-voice.png)。

要在 Ubuntu 或 Windows 上开发工具，参阅[无线安装和远程 Grok 使用说明](CZTOOL.md)。本机菜单的 Card Status 显示 Wi-Fi 地址，Remote Grok 用于连接你自己的 Linux 服务器。

按 **Alt + R** 连接 Ubuntu 的 Grok，在服务器的 `~/cz-kit` 下工作。首次登录用手机扫描卡片机上的二维码，核对官方域名和设备码再授权。按 Ctrl+B，松开后按 D 保留会话。按 **Alt + I** 从 Ubuntu 选择项目，确认来源、包名和版本后按 Y 回车，按提示输入卡片机的 sudo 密码。也可在本地终端执行 `cz-get my-tool` 或 `ssh home-ubuntu`。Alt + 空格里选 Agent Check 可以检查连接及会话状态，不会调用模型。

远程功能使用卡片机上的 SSH 别名 `home-ubuntu`。请为设备生成独立的登录密钥并核对服务器指纹。私钥应留在卡片机上。若设备丢失，在服务器上移除对应的公钥。外网访问可使用自己配置的 WireGuard，桌面开关控制已有的 `wg0`。仓库不包含 SSH 登录配置、WireGuard 密钥或特定家庭网络地址。

按 `Alt + 空格` 打开菜单，可输入应用名筛选。用 `Fn + F` / `Fn + X` 上下移动，按回车打开，按 Esc 取消。方向键位置可参照 [M5Stack 键盘说明](https://docs.m5stack.com/en/compute/cardputerzero/usage)。

| 按键 | 操作 |
| --- | --- |
| Fn + H | 打开或关闭中文帮助 |
| Alt + Enter | 新建终端 |
| Alt + A | 打开本机 Grok CLI，单独登录 |
| Alt + R | 连接或恢复 Ubuntu Grok |
| Alt + V | 开始语音输入，再按一次或按空格停止。录音期间 Esc 取消 |
| Alt + I | 从 Ubuntu 构建并取回工具，确认后安装 |
| Alt + N | 打开 Wi-Fi 菜单，选择网络或开关无线 |
| Alt + G | 开关 WireGuard，保留开机自动连接 |
| Alt + Shift + G | 开关 Grove 串口 4G，开机默认关闭 |
| Alt + 1 / 2 / 3 | 切换工作区 |
| Alt + Shift + 1 / 2 / 3 | 把窗口送到对应工作区 |
| Alt + H / L | 窗口贴左 / 贴右 |
| Alt + M / F | 最大化 / 全屏 |
| Alt + Tab / W | 切换窗口 / 关闭当前窗口 |
| Alt + E / T | 浏览文件 / 系统监视器 |
| Fn + U / I | 降低 / 提高亮度 |
| Alt + Esc | 在适配桌面与 M5 启动器之间切换。请先保存工作 |

### 用键盘回看输出

在 Grok 的普通输入框，按住 **Fn**，点 **L** 往上翻一页，点 **M** 往下翻一页。长按 M 连续下翻到最新内容。当前草稿会保留。补全列表、历史搜索或斜杠菜单展开时，翻页键会先操作列表。

想逐行看时，在没有补全提示的输入框按一次 Tab 切到对话区，再用 Ctrl + K / Ctrl + J 上下滚动一行。按 Tab 回到输入框。在输入框里 Ctrl + K 和 Ctrl + J 有其他作用。详见 [Grok 快捷键](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/03-keyboard-shortcuts.md) 和 [Cardputer Zero 键盘说明](https://docs.m5stack.com/en/compute/cardputerzero/usage)。

在 Alt + Enter 打开的普通终端里，按 Shift + Fn + L / M 上下翻页，Shift + Fn + K / N 到最早或最新输出。终端保留最近 750 行。使用 less 阅读长输出时，按 b 上翻，空格下翻，q 退出。

### 用麦克风输入中文

1. 先按 Alt + R，等远端 Grok 的输入框出现。需要在外面使用时，请保持 WireGuard 连通。
2. 按一次 Alt + V，看到红点和音量条后说话。再按 Alt + V 或空格结束。每次最长 25 秒，到时自动停止并识别。录音中按 Esc 可丢弃。
3. 等面板关闭，在 Grok 里检查或编辑草稿，确认后自己按回车发送。识别程序不会按回车。若没有已连接的 Grok，按 R 打开，等几秒再按 Tab 填入。Esc 放弃。

只想试收音时，按 Alt + 空格，选 **Voice test**。说话后按空格，面板只显示文字，不写入 Grok。收音太小时请靠近内置麦克风。识别期间按 Esc 可以关闭面板，已传出的音频无法撤回。

[卡片机面板](pocket/voice.py) 按需从 ES8389 左声道读取 16 kHz 音频。经 SSH 送到 home-ubuntu，由 [识别脚本](voice/server.py) 在 Ubuntu 的 `~/.local/share/cz-voice` 运行。录音不落盘，语音识别不调用第三方 API。正式模式只会把文字粘贴到已连接的 `cz-grok` 单窗格 Grok 会话。同一会话的其他客户端也能看到草稿。模型收到的是用户在 Grok 中主动提交的文字。

Ubuntu 用独立 Python 环境里的 sherpa-onnx 2.0.4 和 [SenseVoice int8 中文模型](https://k2-fsa.github.io/sherpa/onnx/sense-voice/pretrained.html)。目录下的 `models/zh.wav` 是官方测试样音。没有新增开机服务或监听端口。

### 使用 EC200U-CN 上网

在 Omarchy 桌面按住 Alt 和 Shift，点按 G 后松开。第一次按会通过 Grove 核对模组型号和固件，识别到 EC200U-CN 后才拨号。再次按可取消拨号或断开连接。顶栏的 `4G RDY` 表示已拨号备用，`4G LIVE` 表示当前默认走 4G，`4G OFF` 表示已关闭。重启后需要手动开启。可在终端运行 `4g status` 查看当前出口。

快捷键调用 `/opt/cz-pocket/4g-toggle`。它通过 [4G 规则示例](pocket/90-cz-4g.example) 中的两条固定命令控制卡片机上已有的 `cardputer-4g.service`，沿用服务的设备识别和 Wi-Fi 优先配置。

### Wi-Fi 和 VPN

按 `Alt + N` 后选择 `Choose network` 进入网络列表。系统要求授权时输入卡片机账号密码，再选择热点。需要断开无线时选择 `Turn Wi-Fi off`，重新按快捷键选择 `Turn Wi-Fi on` 可恢复无线。断开无线会中断当前网络连接。

按 `Alt + G` 或在应用菜单选择 `WireGuard VPN` 切换隧道。顶栏的 VPN ON / OFF 表示本地接口是否开启，不能用来判断远端是否在线。[VPN](pocket/90-cz-wg0.example) 和 [4G](pocket/90-cz-4g.example) 的可选 sudoers 模板只包含指定服务的启停命令。部署时将 `CARD_USER` 换成本机用户名，用 visudo 校验。Wi-Fi 管理沿用系统的授权要求。

![Wi-Fi 快捷菜单](wifi-menu.png)

## Grok CLI

本机安装了 xAI 官方 Grok Build 1.0.112（Linux ARM64）。按 `Alt + A` 或在应用菜单选择 `Grok CLI`，会以普通用户身份在 `~/Grok` 目录打开全屏终端。

首次打开时按 Enter 获取设备码，用手机或电脑打开屏幕显示的网址，核对或输入设备码并确认登录。授权成功后会自动进入 Grok。需要重新登录时，可在普通终端执行 `/opt/cz-pocket/pocket grok-login`。此命令只在发起设备码登录时禁止自动打开本机浏览器，保留原有 Chromium 配置。设备码只应输入在官方授权页，请勿分享。详见 [Grok 官方登录文档](https://github.com/xai-org/grok-build/blob/main/crates/codegen/xai-grok-pager/docs/user-guide/02-authentication.md)。

要处理已有项目，按 `Alt + Enter` 打开终端，切换到项目目录后运行 `grok`。可执行文件位于 `~/.grok/bin/grok`，可通过 `grok --version` 查看版本。桌面适配源码不包含 Grok 二进制和登录凭据。

## 启动与恢复

- 测试卡保留了原系统。适配版使用卡内的 12 GiB 稀疏镜像，位于原系统的 `/var/lib/cz-pocket/pocket.ext4`。两个系统的个人文件各自独立，此后不会自动同步。它们共用启动分区，升级内核或重刷整卡前请先备份卡和个人文件。
- 在适配桌面按 `Alt + Esc` 或选菜单里的 `M5 launcher`。从 M5 主屏返回时，按住 Alt，点按 Esc，再松开两个键。也可选 `Omarchy` 图标。切换会结束当前图形会话，不需要重启。两边都使用同一个适配版系统，切换前请保存工作。
- 要改回原系统，先正常关机，将卡插入读卡器，在电脑能看到的启动分区中，把 `config.m5` **复制**并覆盖为 `config.txt`。保留源文件，安全弹出后再插回开机。Windows 若提示格式化其他分区，请取消。
- 要再次默认启动适配版，在同一分区把 `tryboot.txt` 复制并覆盖为 `config.txt`，保留 `initrd-cz` 和卡内的镜像。以上操作只适用于有对应备份文件的测试卡，其他设备不要照搬。

## 更新已有的帮助页

在装有本项目桌面和 Fn + H 入口的卡片机上，进入项目根目录后执行下面的命令。先关闭已打开的帮助页，更新后重新按 Fn + H 即可，无需重启桌面。

```sh
sudo install -m 0644 pocket/help.py pocket/keys.txt /opt/cz-pocket/
```

安装新的帮助入口时，请合并 [labwc 键位](pocket/rc.xml) 和 [启动器](pocket/pocket) 中的 help 相关配置。需要 GTK 3、GtkLayerShell、Python 3 的 PyGObject 与 Cairo、Pango、Noto Sans CJK 和 DejaVu Sans Mono。可以在当前桌面运行 `python3 -B pocket/help.py` 预览。

## 维护

桌面源文件位于本目录的 [pocket](pocket/) 和设备的 `/opt/cz-pocket`。启动脚本先检查内屏输出，连续三次失败会尝试打开 M5 启动器。切换根文件系统的 initramfs 脚本见 [boot/pocket-root](boot/pocket-root)。这份目录只包含适配文件，不包含个人文件或可供其他设备直接刷写的整卡镜像。

在适配版的终端中运行 `findmnt -no LABEL /` 应看到 `cz-pocket`。用 `wlr-randr` 可以查看 SPI-1 的当前模式。原系统挂载于 `/run/cz-host/root`，仅管理员可访问。不要在运行中改动正在使用的镜像文件。
