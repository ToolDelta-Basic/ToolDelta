import os
import getpass
import requests
from typing import TYPE_CHECKING
from ..auths import fblike_sign_login
from ..constants import tooldelta_cfg, tooldelta_cli
from ..utils import cfg, urlmethod, sys_args, fbtokenFix, if_token, fmts
from .launch_cli import (
    FrameNeOmegaLauncher,
    FrameNeOmgAccessPoint,
    FrameNeOmgAccessPointRemote,
    FrameEulogistLauncher,
    FrameFateArk,
    FrameFateArkIndirect,
    FrameTanGameAccessPoint,
    LAUNCHERS,
    ACCESS_POINT_LAUNCHERS,
)

if TYPE_CHECKING:
    from tooldelta import ToolDelta


"所有启动器框架类型"
LAUNCHERS_SHOWN: list[tuple[str, type[LAUNCHERS]]] = [
    ("§7NeOmega 框架 (NeOmega 模式)", FrameNeOmgAccessPoint),
    (
        "§7NeOmega 框架 (NeOmega 连接模式，需要先启动对应的 neOmega 接入点)",
        FrameNeOmgAccessPointRemote,
    ),
    (
        "§7NeOmega 框架 (NeOmega 并行模式，同时运行NeOmega和ToolDelta)",
        FrameNeOmegaLauncher,
    ),
    ("§7Eulogist 框架 (赞颂者和ToolDelta并行使用)", FrameEulogistLauncher),
    ("FateArk 框架 §a[推荐]", FrameFateArk),
    ("FateArk 远程框架", FrameFateArkIndirect),
    ("NEMCTanGame 本地联机框架", FrameTanGameAccessPoint)
]


class ConfigLoader:
    def __init__(self, frame: "ToolDelta"):
        self.frame = frame
        self.redirect_cmd_to_ai: bool = False

    def load_tooldelta_cfg_and_get_launcher(self) -> LAUNCHERS:
        """加载配置文件"""
        cfg.write_default_cfg_file("ToolDelta基本配置.json", tooldelta_cfg.LAUNCH_CFG)
        outer_launch_args = sys_args.sys_args_to_dict()
        try:
            # 读取配置文件
            cfgs = cfg.get_cfg("ToolDelta基本配置.json", tooldelta_cfg.LAUNCH_CFG_STD)
            self.launcherMode = (
                int(outer_launch_args.get("launcherMode", "0") or "0")
                or cfgs["启动器启动模式(请不要手动更改此项, 改为0可重置)"]
            )
            self.plugin_market_url = cfgs["插件市场源"]
            self.redirect_cmd_to_ai = cfgs["重定向命令发送到魔法指令"]
            fmts.logger.switch_logger(cfgs["是否记录日志"])
            if self.launcherMode != 0 and self.launcherMode not in range(
                1, len(LAUNCHERS_SHOWN) + 1
            ):
                raise cfg.ConfigError("你不该随意修改启动器模式，现在赶紧把它改回 0 吧")
        except cfg.ConfigError as err:
            # 配置文件有误
            r = self.upgrade_cfg()
            if r:
                fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
            else:
                fmts.print_err(f"ToolDelta 基本配置有误，需要更正：{err}")
            raise SystemExit from err
        # 配置全局 GitHub 镜像 URL
        if cfgs["全局GitHub镜像"] == "":
            cfgs["全局GitHub镜像"] = urlmethod.get_fastest_github_mirror()
            if cfgs["插件市场源"] == "":
                cfgs["插件市场源"] = (
                    cfgs["全局GitHub镜像"]
                    + "/https://raw.githubusercontent.com/ToolDelta-Basic/PluginMarket/main"
                )
            cfg.write_default_cfg_file("ToolDelta基本配置.json", cfgs, True)
        urlmethod.set_global_github_src_url(cfgs["全局GitHub镜像"])

        # 每个启动器框架的单独启动配置之前
        if self.launcherMode == 0:
            fmts.print_inf("请选择启动器启动模式 (之后可在 ToolDelta 启动配置更改):")
            for i, (launcher_name, _) in enumerate(LAUNCHERS_SHOWN):
                fmts.print_inf(f" {i + 1} - {launcher_name}")
            while True:
                try:
                    ch = int(input(fmts.fmt_info("请选择：", "§f 输入 ")))
                    if ch not in range(1, len(LAUNCHERS_SHOWN) + 1):
                        raise ValueError
                    cfgs["启动器启动模式(请不要手动更改此项, 改为0可重置)"] = ch
                    break
                except ValueError:
                    fmts.print_err("输入不合法，或者是不在范围内，请重新输入")
            cfg.write_default_cfg_file("ToolDelta基本配置.json", cfgs, True)
        section: int = cfgs["启动器启动模式(请不要手动更改此项, 改为0可重置)"]
        launcher = LAUNCHERS_SHOWN[section - 1][1]()
        launcher_type = type(launcher)
        # 每个启动器框架的单独启动配置
        LAUNCHER_CONFIG_KEY = ""
        # 这是 普通 NeOmega 接入点
        if launcher_type is FrameNeOmgAccessPoint:
            launch_data = cfgs.get(
                "NeOmega接入点启动模式", tooldelta_cfg.LAUNCHER_NEOMEGA_DEFAULT
            )
            LAUNCHER_CONFIG_KEY = "NeOmega接入点启动模式"
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_NEOMEGA_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-NeOmega 启动配置有误，需要更正：{err}"
                    )
                raise SystemExit from err
        # 这是 NeOmega 和 ToolDelta 并行启动
        elif launcher_type is FrameNeOmegaLauncher:
            LAUNCHER_CONFIG_KEY = "NeOmega并行ToolDelta启动模式"
            launch_data = cfgs.get(
                LAUNCHER_CONFIG_KEY,
                tooldelta_cfg.LAUNCHER_NEOMG2TD_DEFAULT,
            )
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_NEOMG2TD_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-NeOmega 启动配置有误，需要更正：{err}"
                    )
                raise SystemExit from err
        elif launcher_type is FrameNeOmgAccessPointRemote:
            LAUNCHER_CONFIG_KEY = "NeOmega远程接入点模式"
            launch_data = cfgs.get(
                LAUNCHER_CONFIG_KEY, tooldelta_cfg.LAUNCHER_NEOMEGARM_DEFAULT
            )
            cfgs[LAUNCHER_CONFIG_KEY] = launch_data
            cfg.write_default_cfg_file("ToolDelta基本配置.json", cfgs, True)
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_NEOMEGARM_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-远程NeOmega 启动配置有误，需要更正：{err}"
                    )
        elif launcher_type is FrameEulogistLauncher:
            # 不需要任何配置文件
            ...
        elif launcher_type is FrameFateArk:
            LAUNCHER_CONFIG_KEY = "FateArk接入点启动模式"
            launch_data = cfgs.get(
                LAUNCHER_CONFIG_KEY, tooldelta_cfg.LAUNCHER_FATEARK_DEFAULT
            )
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_FATEARK_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-FateArk 启动配置有误，需要更正：{err}"
                    )
                raise SystemExit from err
        elif launcher_type is FrameFateArkIndirect:
            LAUNCHER_CONFIG_KEY = "FateArk远程接入点启动模式"
            launch_data = cfgs.get(
                LAUNCHER_CONFIG_KEY, tooldelta_cfg.LAUNCHER_FATEARK_INDIRECT_DEFAULT
            )
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_FATEARK_INDIRECT_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-FateArk 启动配置有误，需要更正：{err}"
                    )
                raise SystemExit from err
        elif launcher_type is FrameTanGameAccessPoint:
            LAUNCHER_CONFIG_KEY = "NEMCTanGame接入点启动模式"
            launch_data = cfgs.get(
                LAUNCHER_CONFIG_KEY, tooldelta_cfg.LAUNCHER_NEMCTANGAME_DEFAULT
            )
            try:
                cfg.check_auto(tooldelta_cfg.LAUNCHER_NEMCTANGAME_STD, launch_data)
            except cfg.ConfigError as err:
                r = self.upgrade_cfg()
                if r:
                    fmts.print_war("配置文件未升级，已自动升级，请重启 ToolDelta")
                else:
                    fmts.print_err(
                        f"ToolDelta 基本配置-NEMCTanGame 启动配置有误，需要更正：{err}"
                    )
                raise SystemExit from err
        else:
            raise ValueError(f"LAUNCHER error: {launcher_type.__name__}")

        if launcher_type in ACCESS_POINT_LAUNCHERS:
            if "server" in outer_launch_args:
                # 优先使用参数启动
                _s = outer_launch_args.get("server")
                if _s is None:
                    raise SystemExit("参数启动有误: --server 无参数")
                server_number = _s # 支持山头
            elif "服务器号" in launch_data.keys():
                server_number = launch_data["服务器号"]
                is_server = True
            elif "房间号" in launch_data.keys():
                server_number = launch_data["房间号"]
                is_server = False
            else:
                raise ValueError("Need server_number or roomID")
            serverPasswd = launch_data["密码"]
            if "auth_server" in outer_launch_args:
                # 优先使用参数启动
                auth_server = outer_launch_args.get("auth_server")
                if auth_server is None:
                    raise SystemExit("参数启动有误: --auth_server 无参数")
            else:
                auth_server = launch_data.get(
                    "验证服务器地址(更换时记得更改fbtoken)", ""
                )
            if server_number == 0:
                while True:
                    try:
                        server_number_prompt = (
                            "请输入租赁服/山头号" if is_server else "请输入房间号"
                        )
                        server_pwd_prompt = (
                            "请输入租赁服密码(山头直接回车)" if is_server else "请输入房间密码"
                        )
                        server_number = input(fmts.fmt_info(f"{server_number_prompt}:", "§b 输入 ")).strip()
                        if cfg.only_digits(server_number): # 租赁服号
                            server_number = int(server_number)
                        elif cfg.has_both_digit_and_letter(server_number) and len(server_number) == 11: # nv1验证 -山头码
                            pass
                        elif server_number.startswith("#") and len(server_number) == 9: # bunker-web验证 -山头号 #XXXXXXXXX
                            pass
                        elif server_number.count(":") == 1:
                            pass
                        else:
                            raise ValueError("输入有误，租赁服号和山头号应当是纯数字或包含数字和字母")
                        serverPasswd = (
                            getpass.getpass(
                                fmts.fmt_info(
                                    f"{server_pwd_prompt} (不会回显，没有请直接回车): ",
                                    "§b 输入 ",
                                )
                            )
                            or ""
                        )
                        if is_server:
                            launch_data["服务器号"] = server_number
                        else:
                            launch_data["房间号"] = int(server_number)
                        launch_data["密码"] = serverPasswd
                        cfgs[LAUNCHER_CONFIG_KEY] = launch_data
                        cfg.write_default_cfg_file("ToolDelta基本配置.json", cfgs, True)
                        fmts.print_suc("登录配置设置成功")
                        break
                    except ValueError as err:
                        fmts.print_err(f"{err}")
            auth_servers = tooldelta_cli.AUTH_SERVERS
            # 选择验证服务器
            if auth_server == "":
                fmts.print_inf("选择 ToolDelta 机器人账号 使用的验证服务器：")
                i = 0
                for i, (auth_server_name, _) in enumerate(auth_servers):
                    fmts.print_inf(f" {i + 1} - {auth_server_name}")
                fmts.print_inf(f" {i + 2} - 手动输入")
                fmts.print_inf(
                    "§cNOTE: 使用的机器人账号是在哪里获取的就选择哪一个验证服务器，不能混用"
                )
                while True:
                    try:
                        ch = int(input(fmts.fmt_info("请选择: ", "§f 输入 ")))
                        if ch not in range(1, len(auth_servers) + 1):
                            if ch == len(auth_servers) + 1:
                                auth_server = input(
                                    fmts.fmt_info(
                                        "请手动输入验证服务器地址: ", "§f 输入 "
                                    )
                                )
                                cfgs[LAUNCHER_CONFIG_KEY][
                                    "验证服务器地址(更换时记得更改fbtoken)"
                                ] = auth_server
                                break
                        else:
                            auth_server = auth_servers[ch - 1][1]
                            cfgs[LAUNCHER_CONFIG_KEY][
                                "验证服务器地址(更换时记得更改fbtoken)"
                            ] = auth_server
                            break
                    except ValueError:
                        fmts.print_err("输入不合法，或者是不在范围内，请重新输入")
                cfg.write_default_cfg_file("ToolDelta基本配置.json", cfgs, True)
            # 读取 token
            if "T" in outer_launch_args:
                fbtoken = outer_launch_args.get("T")
                if fbtoken is None:
                    raise SystemExit("参数启动有误: -T 无参数")
            else:
                if not os.path.isfile("fbtoken"):
                    fmts.print_inf(
                        "请选择登录方法:\n 1 - 使用账号密码获取 fbtoken\n 2 - 手动输入 fbtoken\r"
                    )
                    login_method = input(fmts.fmt_info("请输入你的选择：", "§6 输入 "))
                    while True:
                        if login_method.isdigit() is False or int(
                            login_method
                        ) not in range(1, 3):
                            login_method = input(
                                fmts.fmt_info(
                                    "输入有误, 请输入正确的序号：", "§6 警告 "
                                )
                            )
                        else:
                            break
                    if login_method == "1":
                        try:
                            token = fblike_sign_login(
                                cfgs[LAUNCHER_CONFIG_KEY][
                                    "验证服务器地址(更换时记得更改fbtoken)"
                                ],
                                tooldelta_cli.FBLIKE_APIS,
                            )
                            with open("fbtoken", "w", encoding="utf-8") as f:
                                f.write(token)
                        except requests.exceptions.RequestException as e:
                            fmts.print_err(
                                f"登录失败, 原因: {e}\n请尝试选择手动输入 fbtoken"
                            )
                            raise SystemExit
                if_token()
                fbtokenFix()
                with open("fbtoken", encoding="utf-8") as f:
                    fbtoken = f.read()
            if isinstance(launcher, FrameTanGameAccessPoint):
                launcher.set_launch_data(
                    int(server_number), serverPasswd, fbtoken, auth_server
                )
            elif isinstance(launcher, ACCESS_POINT_LAUNCHERS):
                launcher.set_launch_data(
                    server_number, serverPasswd, fbtoken, auth_server
                )
        fmts.print_suc("配置文件读取完成")
        return launcher

    @staticmethod
    def upgrade_cfg() -> bool:
        """升级配置文件

        Returns:
            bool: 是否升级了配置文件
        """
        old_cfg: dict = cfg.get_cfg("ToolDelta基本配置.json", {})
        old_cfg_keys = old_cfg.keys()
        need_upgrade_cfg = False
        for k, v in tooldelta_cfg.LAUNCH_CFG.items():
            if k not in old_cfg_keys:
                old_cfg[k] = v
                need_upgrade_cfg = True
        if need_upgrade_cfg:
            cfg.write_default_cfg_file("ToolDelta基本配置.json", old_cfg, True)
        return need_upgrade_cfg

    @staticmethod
    def change_config():
        """修改配置文件"""
        try:
            old_cfg = cfg.get_cfg(
                "ToolDelta基本配置.json", tooldelta_cfg.LAUNCH_CFG_STD
            )
        except FileNotFoundError:
            fmts.clean_print("§c未初始化配置文件, 无法进行修改")
            return
        except cfg.ConfigError as err:
            fmts.print_err(f"配置文件损坏：{err}")
            return
        if (
            old_cfg["启动器启动模式(请不要手动更改此项, 改为0可重置)"] - 1
        ) not in range(0, 2):
            fmts.print_err(
                f"配置文件损坏：启动模式错误：{old_cfg['启动器启动模式(请不要手动更改此项, 改为0可重置)']}"
            )
            return
        while True:
            md = (
                "NeOmega 框架 (NeOmega 模式，租赁服适应性强，推荐)",
                "NeOmega 框架 (NeOmega 连接模式，需要先启动对应的 neOmega 接入点)",
                "混合启动模式 (同一个机器人同时启动 ToolDelta 和 NeOmega)",
                "Eulogist 框架 (赞颂者和 ToolDelta 并行运行)",
            )
            fmts.clean_print("§b现有配置项如下:")
            fmts.clean_print(
                f" 1. 启动器启动模式：{md[old_cfg['启动器启动模式(请不要手动更改此项, 改为0可重置)'] - 1]}"
            )
            fmts.clean_print(f" 2. 是否记录日志：{old_cfg['是否记录日志']}")
            fmts.clean_print("    §a直接回车: 保存并退出")
            resp = input(fmts.clean_fmt("§6输入序号可修改配置项(0~4): ")).strip()
            if resp == "":
                cfg.write_default_cfg_file("ToolDelta基本配置.json", old_cfg, True)
                fmts.clean_print("§a配置已保存!")
                return
            match resp:
                case "1":
                    fmts.print_inf(
                        "选择启动器启动模式 (之后可在 ToolDelta 启动配置更改):"
                    )
                    for i, (launcher_name, _) in enumerate(LAUNCHERS_SHOWN):
                        fmts.print_inf(f" {i + 1} - {launcher_name}")
                    while True:
                        try:
                            ch = int(input(fmts.clean_fmt("请选择：")))
                            if ch not in range(1, len(LAUNCHERS_SHOWN) + 1):
                                raise ValueError
                            old_cfg[
                                "启动器启动模式(请不要手动更改此项, 改为0可重置)"
                            ] = ch
                            break
                        except ValueError:
                            fmts.print_err("输入不合法，或者是不在范围内，请重新输入")
                            continue
                    input(
                        fmts.clean_fmt(
                            f"§a已选择启动器启动模式：§f{md[old_cfg['启动器启动模式(请不要手动更改此项, 改为0可重置)'] - 1]}, 回车键继续"
                        )
                    )
                case "2":
                    old_cfg["是否记录日志"] = [True, False][old_cfg["是否记录日志"]]
                    input(
                        fmts.clean_fmt(
                            f"日志记录模式已改为：{['§c关闭', '§a开启'][old_cfg['是否记录日志']]}, 回车键继续"
                        )
                    )
