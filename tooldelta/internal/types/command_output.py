class SubPacket_CmdOutputMsg:
    """命令输出消息子包构建"""

    Success: bool
    Message: str
    Parameters: list[str]

    def __init__(self, pkt: dict):
        self.Success = pkt["Success"]
        self.Parameters = pkt["Parameters"]
        self.Message = pkt["Message"]


class SubPacket_CmdOrigin:
    "命令来源子包构建"

    Origin: int
    UUID: str
    RequestID: str
    PlayerUniqueID: int

    def __init__(self, pkt: dict):
        self.Origin = pkt["Origin"]
        self.UUID = pkt["UUID"]
        self.RequestID = pkt["RequestID"]
        self.PlayerUniqueID = pkt["PlayerUniqueID"]


class Packet_CommandOutput:
    "命令输出包构建"

    CommandOrigin: SubPacket_CmdOrigin
    OutputType: int
    SuccessCount: int
    OutputMessages: list[SubPacket_CmdOutputMsg]
    DataSet: str
    as_dict: dict

    def __init__(self, pkt: dict):
        self.as_dict = pkt

        self.CommandOrigin = SubPacket_CmdOrigin(pkt["CommandOrigin"])
        self.OutputMessages = [
            SubPacket_CmdOutputMsg(imsg) for imsg in pkt["OutputMessages"]
        ]
        self.SuccessCount = pkt["SuccessCount"]
        self.OutputType = pkt["OutputType"]

        if "Set" in pkt["DataSet"]:
            self.DataSet = pkt["DataSet"]["Val"]
            self.as_dict["DataSet"] = self.DataSet
        else:
            self.DataSet = pkt["DataSet"]


class AICommandOutputEvent:
    """
    AICommandOutputEvent represents a single translated output
    notification emitted by the NetEase server-side AI command system.
    """

    AIModel: str
    CommandLine: str
    GenerateType: int
    IsReExecute: bool
    IsLast: bool
    Message: str

    def __init__(self, pkt: dict):
        self.AIModel = pkt.get("AIModel", "")
        self.CommandLine = pkt.get("CommandLine", "")
        self.GenerateType = pkt.get("GenerateType", 0)
        self.IsReExecute = pkt.get("IsReExecute", False)
        self.IsLast = pkt.get("IsLast", False)
        self.Message = pkt.get("Message", "")


class AICommandRawResponse:
    """
    AICommandRawResponse holds the raw metadata extracted
    from the NetEase AI command PyRpc events.
    """

    ExecuteResult: bool | None
    """
    ExecuteResult specifies whether the command was executed successfully.
    If it is None, it means the robot have no permission or the cheat is disabled.
    """
    Outputs: list[AICommandOutputEvent]
    """
    Outputs contains the outputs (chinese characters) of the command execution.
    Should not build system based on this field due if sendcommandfeedback is disabled,
    the outputs will always be empty even if the command should have corresponding outputs.
    """
    PreCheckError: str | None
    """
    PreCheckError is not None if ExecuteResult is None, and this
    string contains the reason why the command cannot be executed.
    """

    def __init__(self, pkt: dict):
        self.ExecuteResult = pkt.get("ExecuteResult")
        raw_outputs = pkt.get("Outputs") or []
        self.Outputs = [AICommandOutputEvent(ev) for ev in raw_outputs]
        self.PreCheckError = pkt.get("PreCheckError")


class AICommandResponse:
    """
    AICommandResponse combines the standard command
    output with the raw AI command PyRpc metadata.
    """

    StdResp: Packet_CommandOutput | None
    """
    StdResp is the standard command output. It is None if the provided command have syntax error.
    In addition, if RawResp.ExecuteResult == None, then StdResp will also be None.
    """
    RawResp: AICommandRawResponse
    """
    RawResp is the raw response that extracts from the PyRpc
    response that sent by AI command system in the server-side.
    """
    as_dict: dict

    def __init__(self, pkt: dict):
        self.as_dict = pkt
        std_resp = pkt.get("StdResp")
        self.StdResp = Packet_CommandOutput(std_resp) if std_resp is not None else None
        self.RawResp = AICommandRawResponse(pkt.get("RawResp") or {})
