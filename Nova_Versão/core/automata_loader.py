# core/automata_loader.py
import json
import re
from dataclasses import dataclass

class ParseError(Exception):
    pass

@dataclass
class DFA:
    alphabet: list[str]
    states: list[str]
    start: str
    accepting: list[str]
    transitions: dict[str, dict[str, str]]  # delta[q][a] = p

    def run(self, word: str):
        """Retorna (accepted: bool, trace: list[str])"""
        current = self.start
        trace = [current]
        for ch in word:
            try:
                current = self.transitions[current][ch]
            except Exception:
                return False, trace
            trace.append(current)
        return (current in self.accepting), trace


# ---------------- TXT ----------------

def _split_csv(s: str) -> list[str]:
    return [x.strip() for x in s.split(",") if x.strip()]

def parse_txt_string(text: str, script_path: str = "") -> dict:
    """
    Formato suportado:

    TYPE: DFA
    NAME: binario_multiplo_de_3
    ALPHABET: 0,1
    STATES: q0,q1,q2
    START: q0
    ACCEPTING: q0
    TRANSITIONS:
    q0,0->q0
    q0,1->q1
    ...
    """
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
            q, a, p = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
            transitions.append((q, a, p))

    for required in ["TYPE", "NAME", "ALPHABET", "STATES", "START", "ACCEPTING"]:
        if required not in kv:
            raise ParseError(f"Campo obrigatório ausente: {required}")

    if kv["TYPE"].strip().upper() != "DFA":
        raise ParseError("Somente TYPE: DFA é suportado.")

    name = kv["NAME"].strip()
    alphabet = _split_csv(kv["ALPHABET"])
    states = _split_csv(kv["STATES"])
    start = kv["START"].strip()
    accepting = _split_csv(kv["ACCEPTING"])

    st_set = set(states)
    if start not in st_set:
        raise ParseError(f"START '{start}' não está em STATES.")
    for acc in accepting:
        if acc not in st_set:
            raise ParseError(f"ACCEPTING contém estado inexistente: {acc}")

    alpha_set = set(alphabet)
    delta: dict[str, dict[str, str]] = {s: {} for s in states}
    for q, a, p in transitions:
        if q not in st_set or p not in st_set:
            raise ParseError(f"Estados inexistentes em transição: {q},{p}")
        if a not in alpha_set:
            raise ParseError(f"Símbolo '{a}' fora do alfabeto {alphabet}")
        if a in delta[q]:
            raise ParseError(f"Transição duplicada para ({q},{a})")
        delta[q][a] = p

    faltando = [(q, a) for q in states for a in alphabet if a not in delta[q]]
    if faltando:
        msg = ", ".join(f"({q},{a})" for (q, a) in faltando)
        raise ParseError(f"DFA incompleto: faltam {msg}")

    runner = DFA(alphabet=alphabet, states=states, start=start, accepting=accepting, transitions=delta)
    return {"name": name, "type": "dfa", "runner": runner, "script_path": script_path}

def _parse_txt_automaton(text: str, path: str) -> dict:
    return parse_txt_string(text, script_path=path)


# ---------------- JSON (opcional e simples) ----------------

def parse_json_string(text: str, script_path: str = "") -> dict:
    """
    JSON esperado:
    {
      "type":"dfa",
      "name":"meu_dfa",
      "alphabet":["0","1"],
      "states":["q0","q1"],
      "start":"q0",
      "accepting":["q1"],
      "transitions": {"q0":{"0":"q0","1":"q1"}, "q1":{"0":"q1","1":"q1"}}
    }
    """
    obj = json.loads(text)
    if obj.get("type", "").lower() != "dfa":
        raise ParseError("JSON: apenas 'type':'dfa' é suportado.")
    req = ["name", "alphabet", "states", "start", "accepting", "transitions"]
    for k in req:
        if k not in obj:
            raise ParseError(f"JSON: campo obrigatório ausente: {k}")
    runner = DFA(
        alphabet=list(obj["alphabet"]),
        states=list(obj["states"]),
        start=obj["start"],
        accepting=list(obj["accepting"]),
        transitions=dict(obj["transitions"]),
    )
    return {"name": obj["name"], "type": "dfa", "runner": runner, "script_path": script_path}


# ---------------- API compatível ----------------

def load_automaton(path: str) -> dict:
    """Compatível com Model antigo: abre TXT/JSON e retorna meta."""
    ext = path.lower().rsplit(".", 1)[-1]
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    if ext == "txt":
        return parse_txt_string(text, script_path=path)
    elif ext == "json":
        return parse_json_string(text, script_path=path)
    else:
        raise ParseError("Formato não suportado. Use .txt ou .json.")
