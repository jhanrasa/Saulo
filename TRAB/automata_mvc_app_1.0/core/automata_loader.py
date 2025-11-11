
import os, json, re
from core.automaton import DFA

_WS_COMMA = re.compile(r"\s*,\s*")

class ParseError(Exception):
    pass

def _split_csv(value: str):
    if not value.strip():
        return []
    return _WS_COMMA.split(value.strip())

def _parse_txt_automaton(text: str, script_path: str):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for raw in text.split("\n"):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        lines.append(line)

    kv = {}
    transitions = []
    mode = "kv"
    for line in lines:
        if mode == "kv":
            up = line.upper()
            if up == "TRANSITIONS:" or up.startswith("TRANSITIONS:"):
                mode = "trans"
                continue
            if ":" not in line:
                raise ParseError(f"Linha inválida (esperava 'CHAVE: valor'): {line}")
            k, v = line.split(":", 1)
            kv[k.strip().upper()] = v.strip()
        else:
            m = re.match(r"^([^,]+),([^->\s]+)->(.+)$", line)
            if not m:
                raise ParseError(f"Transição inválida (use 'estado,simbolo->destino'): {line}")
            q = m.group(1).strip()
            a = m.group(2).strip()
            p = m.group(3).strip()
            transitions.append((q, a, p))

    for required in ["TYPE", "NAME", "ALPHABET", "STATES", "START", "ACCEPTING"]:
        if required not in kv:
            raise ParseError(f"Campo obrigatório ausente: {required}")

    atype = kv["TYPE"].strip().upper()
    if atype != "DFA":
        raise ParseError("Somente TYPE: DFA é suportado nesta versão.")

    name = kv["NAME"].strip()
    alphabet = _split_csv(kv["ALPHABET"])
    states = _split_csv(kv["STATES"])
    start = kv["START"].strip()
    accepting = _split_csv(kv["ACCEPTING"])

    st_set = set(states)
    if start not in st_set:
        raise ParseError(f"START '{start}' não pertence a STATES {states}." )
    for acc in accepting:
        if acc not in st_set:
            raise ParseError(f"ACCEPTING inclui estado inexistente: {acc}")

    alpha_set = set(alphabet)
    delta = {s: {} for s in states}
    for (q, a, p) in transitions:
        if q not in st_set:
            raise ParseError(f"Estado fonte inexistente: {q}")
        if p not in st_set:
            raise ParseError(f"Estado destino inexistente: {p}")
        if a not in alpha_set:
            raise ParseError(f"Símbolo '{a}' fora do ALPHABET {alphabet}")
        if a in delta[q]:
            raise ParseError(f"Transição duplicada para ({q},{a})")
        delta[q][a] = p

    missing = []
    for q in states:
        for a in alphabet:
            if a not in delta[q]:
                missing.append((q, a))
    if missing:
        msg = ", ".join([f"({q},{a})" for (q,a) in missing])
        raise ParseError(f"Tabela de transições incompleta para DFA: faltam {msg}")

    runner = DFA(alphabet=alphabet, states=states, start=start, accepting=accepting, transitions=delta)
    return {
        "name": name,
        "type": "dfa",
        "runner": runner,
        "script_path": script_path
    }

def load_automaton(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".txt":
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        return _parse_txt_automaton(text, path)
    elif ext == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        runner = DFA(
            alphabet=data["alphabet"],
            states=data["states"],
            start=data["start"],
            accepting=data["accepting"],
            transitions=data["transitions"]
        )
        return {
            "name": data["name"],
            "type": data.get("type","dfa").lower(),
            "runner": runner,
            "script_path": path
        }
    else:
        raise ParseError("Formato não suportado. Envie autômato em .txt (ou .json opcional).")
