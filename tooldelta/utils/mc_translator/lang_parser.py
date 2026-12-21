import re

REPLACE_FLAG = tuple[int, str | None]
REPLACER = list[REPLACE_FLAG | str]

_VERB_SPEC = r"[-+#0 ]*(?:\*|[0-9]*)(?:\.(?:\*|[0-9]*))?[hlL]?[A-Za-z]"
placeholder_rule = re.compile(
    rf"(?P<idx>0*[1-9][0-9]*)\$(?P<spec>{_VERB_SPEC})?"
    rf"|(?P<bare>0*[1-9][0-9]*)(?![0-9A-Za-z])"
    rf"|(?P<verb>{_VERB_SPEC})"
)
repl_rule = re.compile(rf"%(?P<esc>%|{placeholder_rule.pattern})")


def extract_placeholder(
    m: re.Match[str], auto_index: int
) -> tuple[REPLACE_FLAG, int]:
    if m.group("idx") is not None:
        spec = m.group("spec")
        return (int(m.group("idx")), f"%{spec}" if spec else None), auto_index
    if m.group("bare") is not None:
        return (int(m.group("bare")), None), auto_index
    return (auto_index, "%" + m.group("verb")), auto_index + 1


def parse_file(content: str):
    pool: dict[str, REPLACER] = {}
    for line in content.splitlines():
        if not line or line.strip().startswith("#"):
            continue
        if parsed := parse_line(line):
            key, repl = parsed
            pool[key] = repl
    return pool


def parse_line(line: str):
    fields = line.split("\t")
    for i, field in enumerate(fields):
        if field.strip().startswith("#"):
            fields = fields[:i]
            break
    key, sep, replacer = "".join(fields).partition("=")
    key, replacer = key.strip(), replacer.strip()
    if not sep or not key or not replacer:
        return None
    return key, parse_replacer(replacer)


def parse_replacer(line: str):
    result: REPLACER = []
    lit = ""
    auto_index = 1
    last = 0
    for m in repl_rule.finditer(line):
        lit += line[last : m.start()]
        if m.group("esc") == "%":
            lit += "%"
        else:
            if lit:
                result.append(lit)
                lit = ""
            flag, auto_index = extract_placeholder(m, auto_index)
            result.append(flag)
        last = m.end()
    lit += line[last:]
    if lit or not result:
        result.append(lit)
    return result
