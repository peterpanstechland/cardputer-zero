# 在 Ubuntu 上开发，给 Cardputer Zero 无线装工具

[English](CZTOOL.en.md) · [项目首页](README.md)

## 卡片机主动连接服务器

卡片机主动连接 Ubuntu，服务器不需要 USB 连接。在外面先连 Wi-Fi 或 4G，再用 Alt + G 打开 WireGuard。Alt + 空格里选 Agent Check 可以确认 SSH 连接。显示的 Login saved 只表示服务器保存了登录文件，底部为上一次实测的示例回复，检查时不会请求模型。

1. 按 **Alt + R** 打开 Ubuntu Grok，默认进入服务器的 `~/cz-kit`。首次使用会在卡片机显示二维码，用手机打开官方页面，核对设备码再确认。凭据保存在 Ubuntu。若已登录仍提示重新授权，先在 Ubuntu 上用 Grok 的退出登录功能清除旧授权再重试。
2. 例如输入「写一个倒计时工具，项目名 tea-timer，适配卡片机，测试并打包」。开发目录的 AGENTS.md 说明了目标平台和打包命令。先看清改动和依赖。首次进入出现目录信任提示时，只确认自己信任的目录。
3. Ctrl+B 松开后按 D，离开并保留 tmux 会话。再次按 Alt + R 回到 `cz-grok`。断网重连后可继续，退出 Grok 或 Ubuntu 重启会结束该会话。
4. 按 **Alt + I** 打开项目列表，输入编号或项目 ID。核对包名、版本和来源，按 Y 回车，并按提示输入卡片机密码。按 Alt + 空格搜索工具名启动。SSH 传输校验不能替代代码审核。

在 Grok 的普通输入框里，按 Fn + L 上翻，Fn + M 下翻。要逐行阅读，按 Tab 切到对话区，用 Ctrl + K / J 往上或往下滚动，再按 Tab 回到输入框。普通终端回看输出用 Shift + Fn + L / M。

Alt + A 保留为本地 Grok，需要单独登录。自选主机可从 Alt + 空格打开 Remote Grok (custom SSH)。普通远程终端使用 `ssh home-ubuntu`。使用同一 Ubuntu 账号的程序会共享该用户的文件权限。

在 Ubuntu 上运行以下命令创建项目。

```bash
cd ~/cz-kit
python3 cztool.py new my-tool
```

编辑 `~/cz-kit/my-tool/main.py` 后，在**卡片机本地终端**执行 `cz-get my-tool`。服务器会打包，卡片机通过 SSH 取回安装包并检查名称、版本、架构与 SHA-256，按 Y 回车安装。项目文件夹名和 app.json 的 id 需要一致。仅对自己信任的代码使用这个命令。更新时在服务器修改项目版本，卡片机重复同一命令即可。卸载示例可在卡片机执行 `sudo dpkg --remove cz-tool-my-tool`。

此方式使用卡片机到 Ubuntu 的现有 SSH 授权。下面的 --ssh 方式则由开发机主动连接卡片机，需要卡片机账号的 SSH 凭据。

卡片机运行 Debian 13 ARM64。家里的 Ubuntu 与它通过 Wi-Fi 或有线局域网互通即可，服务器不用接 USB。下文用 `carduser@cardputer.local` 举例。请按自己的用户名和主机名替换。IP 变化时，在卡片机按 Alt + 空格，打开 Card Status，查看 Wi-Fi IP。

## 从卡片机取开发包

第一次连接时核对终端显示的主机指纹。请在卡片机上用 `ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub` 查看本机指纹。仅在自己的终端中输入登录密码。以下命令在 Ubuntu 上运行，需要 Python 3.10 或更高版本、OpenSSH 客户端，以及卡片机上能运行 sudo 的账号。

```bash
scp carduser@cardputer.local:cz-kit.tar.gz .
tar -xzf cz-kit.tar.gz
cd cz-kit
python3 cztool.py --ssh carduser@cardputer.local list
```

也可将电脑上的 cz-kit.tar.gz 直接复制到 Ubuntu，解压后使用。开发包包含打包脚本、示例、测试、项目说明和本文档。重新解压时建议使用空目录，避免覆盖已编辑的示例。`python3 cztool.py projects` 会列出当前目录下名称与 id 一致的项目。要让示例也出现在卡片机安装列表中，可在 Ubuntu 的 cz-kit 目录执行 `ln -s examples/agent-check agent-check`。

## 生成、安装和更新

```bash
python3 cztool.py new my-tool
# 编辑 my-tool/main.py，再执行下面一行
python3 cztool.py --ssh carduser@cardputer.local install my-tool
```

安装命令先在开发机生成 dist 目录下的标准 Debian 安装包，再通过 SSH 传输。卡片机核对 SHA-256、包名、版本和已安装的依赖，然后用 sudo 调用 dpkg。可能会提示两次 SSH 登录以及一次 sudo 密码。命令没有把密码写入脚本。按 Alt + 空格，输入工具名即可启动。应用以当前桌面用户运行。

更新时修改 app.json 中的 version，再执行同一条 install 命令。开发时也可覆盖相同版本。删除工具时使用 id。

```bash
python3 cztool.py --ssh carduser@cardputer.local remove my-tool
```

如果已有单独的 .deb 文件，可以手动传输并安装。仅安装你信任的包。

```bash
python3 cztool.py build my-tool
scp dist/cz-tool-my-tool_1.0.0_all.deb carduser@cardputer.local:
ssh -t carduser@cardputer.local 'sudo apt install ./cz-tool-my-tool_1.0.0_all.deb'
```

Windows 本机连接 USB 数据线并开启 ADB 后，用 `python cztool.py install my-tool`。同一台电脑也可使用上面的 --ssh 命令，将 python3 换成 python。USB 安装需要这台适配系统提供的 root ADB。通过 SSH 操作不需要 ADB。

## 打包自己的项目

把 app.json 放到项目根目录，按实际情况填写。最小配置只需要 id、name、version 和 entry。

```json
{
  "id": "weather",
  "name": "Weather",
  "version": "1.0.0",
  "entry": "main.py",
  "files": ["weather/api.py", "assets/icon.png"],
  "depends": ["python3-requests"],
  "gui": false
}
```

- entry 和 files 列出的文件会打包。其他文件不会自动带入，包括 .env。不要将密码、私钥或令牌列进 files。
- .py 入口用系统 Python 3 执行，.sh 入口用 /bin/sh 执行。原生入口请先编译成 Linux ARM64 ELF。Ubuntu x86_64 直接生成的 x86 可执行文件不能在卡片机运行。
- depends 是 Debian 包名列表。工具只检查依赖。缺包时先在卡片机上用 apt 安装。带原生扩展的库也要匹配 ARM64 和目标 Python 版本。
- gui 为 false 时在全屏终端运行，结束后按回车关闭。设为 true 时直接运行 Wayland 图形程序。请为 320 × 170 屏幕和键盘操作设计界面。
- 安装目录为 `/opt/cz-apps/<id>/app`，也是默认工作目录。应用数据应写入用户主目录内的 .local/share，配置写入 .config。卸载应用包不会清除这些用户数据。
- 包名为 cz-tool- 加 id。菜单名请保持唯一。菜单集成适用于本机的适配桌面。要发布到 M5 商店，可另看 [CardputerZero AppBuilder](https://github.com/CardputerZero/AppBuilder)。

## 反过来，让卡片机连接 Ubuntu

在 Ubuntu 上安装并登录 [Grok Build CLI](https://github.com/xai-org/grok-build) 和 tmux，确认 Ubuntu 的 SSH 服务可用。没有本地浏览器的服务器可运行 `BROWSER=/usr/bin/true grok login --device-auth`，按提示在个人设备上授权。用普通账号执行，注意远端 Grok 在 Ubuntu 用户的主目录启动，能访问的是该账号有权限访问的文件。

在卡片机按 Alt + 空格，选 Remote Grok，输入服务器的 `用户名@主机` 或卡片机 ~/.ssh/config 中的别名。首次连接时请向服务器管理员核对指纹。远程会话名为 cz-grok，按 Ctrl+B，松开后按 D 可离开，重新连接会接回仍在运行的会话。服务器重启后会话会结束。要保存默认地址，把地址单独写在卡片机 `~/.config/cz-remote-grok/host` 的第一行，不要写密码。

这个入口连接 Ubuntu 上的 Grok Build CLI。若需要官方 Grok Bot 的云端任务，可参考 [Grok Bot 的 Webhook 触发方式](https://docs.grok.com/grok-bot/routine-triggers)，结果在 Bot 聊天里查看。
