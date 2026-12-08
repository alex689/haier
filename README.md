# Haier

本插件可将海尔智家中的设备接入HomeAssistant，理论上支持所有设备。

> [!NOTE]
> 提交 Issue 前，请先查阅[常见问题](docs/faq.md)。如果问题仍未解决，请按模板填写并提交 Issue。未按模板填写的 Issue 会被忽略并关闭。

## 已支持实体
- Switch
- Number
- Select
- Sensor
- Binary Sensor
- Climate

## 安装

方法1：下载并复制`custom_components/haier`文件夹到HomeAssistant根目录下的`custom_components`文件夹即可完成安装

方法2：已经安装了HACS，可以点击按钮快速安装 [![通过HACS添加集成](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=alex689&repository=haier&category=integration)

### 统帅三筒洗衣机 XQGL125-MBLDE697WU1

升级并重启 Home Assistant 后，在「设置 → 设备与服务 → Haier」中打开三筒洗衣机。各筒实体以「下筒」「小筒 1」或「小筒 2」开头。1.4.3 起，纯洗机型的设备页仅显示云端提供的实际洗衣功能和状态，包括启动／暂停、洗涤阶段、剩余时间、温度、转速、童锁、智能投放及小筒适用的紫外杀菌和敲敲洗。云端分开上报小时和分钟时，设备页显示合成的剩余时间。程序选项依赖云端提供的程序字段。

升级时，旧版本创建的烘干、语音模块、生产测试和其他未采用的通用协议实体会停用，并从洗衣机的设备页移开。原有实体注册记录保留。旧自动化如果引用这些停用项，请改用设备页上的对应实体。

升级沿用三筒原有的实体 ID 和配置筛选。原先以某个小筒的设备 ID 为目标的设备自动化需要重新选择设备。设备或实体筛选还能逐筒配置。

若升级后仍显示三台，打开「设置 → 设备与服务 → Haier → 配置 → 三筒洗衣机 → 手动指定筒位」。在三个下拉列表中选择同一台洗衣机的下筒和两个小筒。列表末尾显示对应设备序列号的后六位。保存后集成会重新加载。也可在同一菜单恢复自动识别。

自动识别时，「小筒 1」「小筒 2」对应云端的 `_1`、`_2`，可在现场确认左右位置。自动归组需要能够区分同一台机器的主机和两个小筒。各筒可显示和控制的项目取决于海尔云端提供的数字模型。

用 HACS 安装 fork 时，添加自定义仓库 `https://github.com/alex689/haier`，类别选择「集成」，下载 `v1.4.3` 或更新版本后重启 Home Assistant。如果已通过 HACS 管理同域名的上游集成，可改用 fork 作为安装来源。也可以下载版本压缩包，手动覆盖 `/config/custom_components/haier`，然后重启 Home Assistant。

## 配置

配置 > 设备与服务 >  集成 >  添加集成 > 搜索`haier`

或者点击: [![添加集成](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start?domain=haier)

添加集成时，优先选择官方授权页登录。也可以使用账号密码或已有的 Token。登录方式的区别见[常见问题](docs/faq.md#登录与认证)。如果提示回调地址不匹配，请查看[网页授权配置指南](docs/web-auth.md)。

## 发送原始指令

通过 `haier.send_raw_command` 可向指定海尔设备发送原始控制指令。

- `device_id`：海尔侧的原始设备ID，可在对应设备信息的“序列号”中查看，填写时需保留大小写。三筒机的序列号对应主机。给小筒发指令时，可在集成调试日志中按云端型号后缀 `_1`、`_2` 查找各自的 `deviceId`。
- `attrs`： 原始控制指令

以支持以下属性的热水器为例，将目标温度设为 42℃：

```yaml
action: haier.send_raw_command
data:
  device_id: AABBCCDDEEFF
  attrs:
    targetTemp: "42"
```

集成会将 `attrs` 原样提交给网关，不校验或转换其中的内容。调用成功仅表示控制事件已提交，不代表设备已执行指令。

## 调试
在`configuration.yaml`中加入以下配置来打开调试日志。

```yaml
logger:
  default: warn
  logs:
    custom_components.haier: debug
```
