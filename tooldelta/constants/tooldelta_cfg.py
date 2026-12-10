LAUNCH_CFG: dict = {
    "启动器启动模式(请不要手动更改此项, 改为0可重置)": 0,
    "是否记录日志": True,
    "全局GitHub镜像": "",
    "插件市场源": "",
    "重定向命令发送到魔法指令": True,
}
"默认登录配置"

LAUNCH_CFG_STD: dict = {
    "启动器启动模式(请不要手动更改此项, 改为0可重置)": int,
    "是否记录日志": bool,
    "全局GitHub镜像": str,
    "插件市场源": str,
    "重定向命令发送到魔法指令": bool,
}
"默认登录配置标准验证格式"

LAUNCHER_NEOMEGA_STD: dict = {
    "服务器号": (int, str),
    "密码": str,
    "验证服务器地址(更换时记得更改fbtoken)": str,
}
LAUNCHER_NEOMEGA_DEFAULT: dict = {
    "服务器号": 0,
    "密码": "",
    "验证服务器地址(更换时记得更改fbtoken)": "",
}
LAUNCHER_NEOMEGARM_STD: dict = {"远程连接地址": str}
LAUNCHER_NEOMEGARM_DEFAULT: dict = {"远程连接地址": "tcp://127.0.0.1:24020"}
LAUNCHER_NEOMG2TD_STD: dict = {
    "服务器号": (int, str),
    "密码": str,
    "验证服务器地址(更换时记得更改fbtoken)": str,
}
LAUNCHER_NEOMG2TD_DEFAULT: dict = {
    "服务器号": 0,
    "密码": "",
    "验证服务器地址(更换时记得更改fbtoken)": "",
}
LAUNCHER_EULOGIST_DEFAULT: dict = {}
LAUNCHER_EULOGIST_STD: dict = {}
LAUNCHER_FATEARK_STD: dict = {
    "服务器号": (int, str),
    "密码": str,
    "验证服务器地址(更换时记得更改fbtoken)": str,
}
LAUNCHER_FATEARK_DEFAULT: dict = {
    "服务器号": 0,
    "密码": "",
    "验证服务器地址(更换时记得更改fbtoken)": "",
}
LAUNCHER_FATEARK_INDIRECT_STD: dict = {
    "服务器号": int,
    "密码": str,
    "验证服务器地址(更换时记得更改fbtoken)": str,
}
LAUNCHER_FATEARK_INDIRECT_DEFAULT: dict = {
    "服务器号": 0,
    "密码": "",
    "验证服务器地址(更换时记得更改fbtoken)": "",
}
LAUNCHER_NEMCTANGAME_STD: dict = {
    "房间号": int,
    "密码": str,
    "验证服务器地址(更换时记得更改fbtoken)": str,
}
LAUNCHER_NEMCTANGAME_DEFAULT: dict = {
    "房间号": 0,
    "密码": "",
    "验证服务器地址(更换时记得更改fbtoken)": "",
}
