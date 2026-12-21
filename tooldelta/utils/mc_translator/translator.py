import re
from .lang_parser import REPLACER, extract_placeholder, placeholder_rule
from .pool import ensure_inited, translator_pool

sec_translator = re.compile(
    rf"%%(?:{placeholder_rule.pattern})|%(?P<key>[A-Za-z0-9._:-]+)"
)
key_translator = re.compile(r"%(?P<key>[A-Za-z0-9._:-]+)")

# feat: 内置文本翻译器


def translate(key: str, args: list | None = None, translate_args=True) -> str:
    """
    将 Minecraft 的游戏消息文本翻译为中文。

    Args:
        key (str): 消息文本
        args (list | None, optional): 翻译时附带的参数项
        translate_args (bool, optional): 是否将参数项一并进行翻译

    Returns:
        str: 翻译后的文本, 翻译失败将返回原内容
    """
    ensure_inited()
    resolved_args: list | None = None
    if args:
        resolved_args = [
            _resolve(arg, None) if isinstance(arg, str) and translate_args else arg
            for arg in args
        ]
    if key.startswith("§") and key not in translator_pool:
        # e.g. §emultiplayer.player.joined
        color, key = split_color_and_key(key)
    else:
        color = ""
    return color + _resolve(key, resolved_args)


def _format_arg(arg, mode: str | None) -> str:
    if isinstance(arg, str) or mode is None:
        return str(arg)
    try:
        return mode % arg
    except (TypeError, ValueError):
        return str(arg)


def _format_replacer(res: REPLACER, args: list | None) -> str:
    if len(res) == 1 and isinstance(res[0], str):
        return res[0]
    parts: list[str] = []
    for param in res:
        if isinstance(param, str):
            parts.append(param)
        elif args and 0 < param[0] <= len(args):
            parts.append(_format_arg(args[param[0] - 1], param[1]))
    return "".join(parts)


def _resolve(text: str, args: list | None) -> str:
    if (res := translator_pool.get(text)) is not None:
        return _format_replacer(res, args)
    if "%" not in text:
        return text

    auto_index = 1

    def replace_match(m: re.Match[str]) -> str:
        nonlocal auto_index
        if key_cand := m.group("key"):
            for end in range(len(key_cand), 0, -1):
                if (cand_res := translator_pool.get(key_cand[:end])) is not None:
                    return _format_replacer(cand_res, args) + key_cand[end:]
            return m.group(0)
        (idx, mode), auto_index = extract_placeholder(m, auto_index)
        return _format_arg(args[idx - 1], mode) if args and 0 < idx <= len(args) else ""

    rule = sec_translator if args else key_translator
    return rule.sub(replace_match, text)


def split_color_and_key(key_with_color: str):
    char_idx = 0
    while (
        char_idx + 1 < len(key_with_color)
        and key_with_color[char_idx] == "§"
    ):
        char_idx += 2
    return key_with_color[:char_idx], key_with_color[char_idx:]
