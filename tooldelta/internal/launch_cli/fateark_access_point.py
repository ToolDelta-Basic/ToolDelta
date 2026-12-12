import os
import subprocess
import time
from grpc import RpcError
import grpc

from ... import utils
from ...constants import SysStatus
from ...internal.types import AICommandResponse, Packet_CommandOutput
from ...mc_bytes_packet import base_bytes_packet, pool
from ...utils import fmts, urlmethod, sys_args
from .standard_launcher import StandardFrame
from .fateark_libs import core_conn as fateark_core, utils as fateark_utils


class FrameFateArk(StandardFrame):
    launch_type = "FateArk"

    def __init__(self) -> None:
        super().__init__()
        self.bot_name = ""

    def init(self) -> None:
        if "no-download-libs" not in sys_args.sys_args_to_dict().keys():
            fateark_utils.check_update(urlmethod.get_global_github_src_url())

    def set_launch_data(
        self, serverNumber: int | str, password: str, fbToken: str, auth_server_url: str
    ):
        self.serverNumber = serverNumber
        self.serverPassword = password
        self.fbToken = fbToken
        self.auth_server = auth_server_url

    def launch(self):
        self.update_status(SysStatus.LAUNCHING)
        free_port = urlmethod.get_free_port(19200)
        self.start_fateark_proc(free_port)
        fmts.print_suc(f"将在 {free_port} 端口启动 FateArk 接入点")
        con_retries = 0
        while True:
            try:
                fateark_core.connect(f"localhost:{free_port}")
                break
            except grpc.RpcError:
                con_retries += 1
                time.sleep(0.5)
                if con_retries > 20:
                    return SystemError("FateArk gRPC 进程连接超时")
        fmts.print_suc("§9FateArk 接入点进程已弹射")
        con_retries = 0
        while True:
            try:
                fateark_core.ping()
                break
            except grpc.RpcError as err:
                fmts.print_war(
                    f"FateArk 连接失败, 重试第 {con_retries + 1} 次", end="\r"
                )
                con_retries += 1
                time.sleep(0.5)
                if con_retries >= 20:
                    self.update_status(SysStatus.CRASHED_EXIT)
                    self._safe_exit()
                    return SystemError(
                        f"FateArk 与 ToolDelta 断开连接: {err.details()}"
                    )
                fateark_core.connect(f"localhost:{free_port}")
        fmts.print_suc("§9成功与 FateArk 建立神经网络连接")
        self._start_message_show_thread()
        self._start_proc_message_show_thread()
        self._start_proc_stderr_show_thread()
        status, _, err_msg = fateark_core.login(
            self.auth_server,
            self.fbToken,
            str(self.serverNumber),
            self.serverPassword,
        )
        if status != 0:
            self.update_status(SysStatus.CRASHED_EXIT)
            self.kill_proc()
            return SystemError(f"FateArk 无法通过我的世界网络登录到租赁服: {err_msg}")
        self.update_status(SysStatus.RUNNING)
        fateark_core.set_listen_packets(set(self.need_listen_packets))
        self._packets_handler_thread()
        self._bytes_packets_handler_thread()
        self._exec_launched_listen_cbs()
        self._start_wait_and_handle_dead_thread()
        self.wait_crashed()
        self._safe_exit()
        if self.status == SysStatus.NORMAL_EXIT:
            return SystemExit("正常退出")
        if self.status == SysStatus.CRASHED_EXIT:
            return Exception("接入点进程已崩溃")
        return SystemError("未知的退出状态")

    def start_fateark_proc(self, port: int):
        path = fateark_utils.get_bin_path()
        if not path.is_file():
            fmts.print_err(f"FateArk 接入点不存在: {path!s}")
            raise SystemExit
        if not path.name.endswith(".exe"):
            # Maybe is linux and so on
            os.system("chmod +x " + str(path))
        args = [str(path), "-p", str(port)]
        if sec_auth_proxy_url := sys_args.sys_args_to_dict().get(
            "secondary-auth-proxy"
        ):
            args.extend(["-s", sec_auth_proxy_url])
        self.proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.PIPE
        )

    @utils.thread_func("FateArk 主输出线程", thread_level=utils.ToolDeltaThread.SYSTEM)
    def _start_message_show_thread(self):
        try:
            for msg_prefix, msg, err_msg in fateark_core.read_output():
                fmts.print_with_info(f"§b[{msg_prefix}]§r {msg}", "§b FARK ")
                if err_msg:
                    fmts.print_err("FateArk: " + err_msg)
                if msg_prefix == "Crash":
                    fmts.print_err("FateArk: " + err_msg)
                    self.update_status(SysStatus.CRASHED_EXIT)
        except RpcError:
            fmts.print_inf("FateArk 输出通道已断开连接")

    @utils.thread_func(
        "FateArk 报错输出线程", thread_level=utils.ToolDeltaThread.SYSTEM
    )
    def _start_proc_stderr_show_thread(self):
        if self.proc.stderr is None:
            fmts.print_war("FateArk 错误输出通道不可用")
            return
        while True:
            msg = self.proc.stderr.readline().decode("utf-8")
            if msg == "":
                break
            fmts.print_with_info(msg.removesuffix("\n"), "§c FARK ")
        # fmts.print_inf("FateArk 进程已退出")

    @utils.thread_func("FateArk 等待退出线程")
    def _start_wait_and_handle_dead_thread(self):
        dead_reason = fateark_core.wait_dead()
        fmts.print_err(f"FateArk 已崩溃: {dead_reason}")
        self.update_status(SysStatus.CRASHED_EXIT)

    @utils.thread_func(
        "FateArk 进程输出线程", thread_level=utils.ToolDeltaThread.SYSTEM
    )
    def _start_proc_message_show_thread(self):
        assert self.proc.stdout
        while True:
            msg = self.proc.stdout.readline().decode("utf-8").strip()
            if msg == "":
                break
            fmts.print_with_info(msg, "§6 FARK ")
        fmts.print_inf("FateArk 进程已退出")

    @utils.thread_func(
        "FateArk 数据包处理线程", thread_level=utils.ToolDeltaThread.SYSTEM
    )
    def _packets_handler_thread(self):
        try:
            for id, packet in fateark_core.read_packet():
                self._packets_handler(id, packet)
        except RpcError:
            fmts.print_inf("FateArk 数据包处理通道已断开连接")
            self.update_status(SysStatus.CRASHED_EXIT)

    @utils.thread_func(
        "FateArk 字节流数据包处理线程", thread_level=utils.ToolDeltaThread.SYSTEM
    )
    def _bytes_packets_handler_thread(self):
        try:
            for pkID, packet_bytes in fateark_core.read_bytes_packet():
                packet = pool.bytes_packet_by_id(pkID)
                packet.decode(packet_bytes)
                self._packets_handler(pkID, packet)
        except RpcError:
            fmts.print_inf("FateArk 字节数据包处理通道已断开连接")
            self.update_status(SysStatus.CRASHED_EXIT)

    @utils.thread_func("单数据包处理线程")
    def _packets_handler(self, pkID: int, pk: dict | base_bytes_packet.BaseBytesPacket):
        if isinstance(pk, base_bytes_packet.BaseBytesPacket):
            self.bytes_packet_handler(pkID, pk)
        else:
            self.dict_packet_handler(pkID, pk)

    def _safe_exit(self):
        self.kill_proc()

    def kill_proc(self):
        self.proc.kill()

    def check_avaliable(self):
        if self.status != SysStatus.RUNNING:
            raise ValueError("未连接到游戏")

    def sendwocmd(self, cmd: str):
        self.check_avaliable()
        fateark_core.send_wo_command(cmd)

    def sendwscmd(
        self,
        cmd: str,
        waitForResp: bool = False,
        timeout: float = 30,
        use_native: bool = False,
    ) -> Packet_CommandOutput | None:
        self.check_avaliable()
        if waitForResp:
            if use_native:
                co, err = fateark_core.send_native_ws_command_with_response(
                    cmd, timeout
                )
            else:
                co, err = fateark_core.send_ws_command_with_response(cmd, timeout)
            if err == "timeout":
                raise TimeoutError(f"获取命令 {cmd} 返回超时")
            elif err != "":
                raise Exception(f"执行命令 {cmd} 时出现未知的错误: {err}")
            return Packet_CommandOutput(co)
        fateark_core.send_ws_command(cmd)
        return None

    def sendcmd(
        self,
        cmd: str,
        waitForResp: bool = False,
        timeout: float = 30,
        use_native: bool = False,
    ) -> Packet_CommandOutput | None:
        self.check_avaliable()
        if waitForResp:
            if use_native:
                co, err = fateark_core.send_native_player_command_with_response(
                    cmd, timeout
                )
            else:
                co, err = fateark_core.send_player_command_with_response(cmd, timeout)
            if err == "timeout":
                raise TimeoutError(f"获取命令 {cmd} 返回超时")
            elif err != "":
                raise Exception(f"执行命令 {cmd} 时出现未知的错误: {err}")
            return Packet_CommandOutput(co)
        fateark_core.send_player_command(cmd)
        return None

    def sendaicmd(
        self, cmd: str, waitForResp: bool = False, timeout: float = 30
    ) -> Packet_CommandOutput | None:
        self.check_avaliable()
        if waitForResp:
            co, err = fateark_core.send_ai_command_with_response(cmd, timeout)
            if err == "timeout":
                raise TimeoutError(f"获取命令 {cmd} 返回超时")
            elif err != "":
                raise Exception(f"执行命令 {cmd} 时出现未知的错误: {err}")
            return Packet_CommandOutput(co)
        fateark_core.send_ai_command(cmd)
        return None

    def sendaicmd_with_full_resp(
        self, cmd: str, timeout: float = 30
    ) -> AICommandResponse:
        self.check_avaliable()
        co, err = fateark_core.send_ai_command_with_full_response(cmd, timeout)
        if err == "timeout":
            raise TimeoutError(f"获取命令 {cmd} 返回超时")
        elif err != "":
            raise Exception(f"执行命令 {cmd} 时出现未知的错误: {err}")
        return AICommandResponse(co)

    def sendPacket(
        self, pkID: int, pk: dict | base_bytes_packet.BaseBytesPacket
    ) -> None:
        """发送数据包

        Args:
            pkID (int): 数据包 ID
            pk (str | BaseBytesPacket): 数据包内容

        """
        if type(pk) is not dict:
            raise Exception("sendPacket: Bytes packet is not supported")
        fateark_core.sendPacket(pkID, pk)

    def get_players_info(self):
        uuids = fateark_core.get_online_player_uuids()
        return {
            fateark_core.get_unready_player(uuid).name: fateark_core.get_unready_player(
                uuid
            )
            for uuid in uuids
        }

    def get_bot_name(self) -> str:
        """获取机器人名字

        Returns:
            str: 机器人名字
        """
        self.check_avaliable()
        if not self.bot_name:
            self.bot_name = fateark_core.get_bot_name()
        return self.bot_name
