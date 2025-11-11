# models/model.py
import datetime
from core.db import ensure_main_schema, upsert_automaton, connect, MAIN_DB, get_automaton_db
from core.automata_loader import load_automaton
import graphviz

class Model:
    def __init__(self, controller):
        self.controller = controller
        ensure_main_schema()
        self.loaded = []  # metas de autômatos carregados (name, type, runner, script_path, id, slug)

    def carregar_scripts(self, paths):
        """Carrega e cadastra (ou atualiza) autômatos a partir de TXT/JSON."""
        self.loaded = []
        nomes = []
        for p in paths:
            meta = load_automaton(p)
            reg = upsert_automaton(meta)   # adiciona id, slug
            meta.update(reg)
            self.loaded.append(meta)
            nomes.append(meta["name"])
        return nomes

    # ---------- Execução ----------
    def rodar(self, input_txt_path: str):
        with open(input_txt_path, "r", encoding="utf-8") as f:
            words = [w.strip() for w in f.readlines()]
        words = [w for w in words if w]

        results_resume = []
        now = datetime.datetime.utcnow().isoformat()

        # grava no banco central
        with connect(MAIN_DB) as conn:
            # de-dup das palavras
            word_ids = {}
            for w in words:
                conn.execute("INSERT OR IGNORE INTO word(text) VALUES(?)", (w,))
                wid = conn.execute("SELECT id FROM word WHERE text=?", (w,)).fetchone()[0]
                word_ids[w] = wid

            for meta in self.loaded:
                cur = conn.execute(
                    "INSERT INTO run(automaton_id, input_file, run_at) VALUES(?,?,?)",
                    (meta["id"], input_txt_path, now)
                )
                run_id = cur.lastrowid

                for w in words:
                    accepted, trace = meta["runner"].run(w)
                    conn.execute(
                        "INSERT INTO result(run_id, word_id, accepted, trace_json) VALUES(?,?,?,?)",
                        (run_id, word_ids[w], 1 if accepted else 0, str(trace))
                    )

                results_resume.append((meta["name"], run_id))

        # banco individual por autômato
        for meta in self.loaded:
            auto_db = get_automaton_db(meta["slug"])
            with connect(auto_db) as aconn:
                for w in words:
                    accepted, trace = meta["runner"].run(w)
                    aconn.execute(
                        "INSERT INTO result(run_id, word, accepted, trace_json, run_at) VALUES(?,?,?,?,?)",
                        (results_resume[0][1], w, 1 if accepted else 0, str(trace), now)
                    )

        return results_resume

    # ---------- Visualização ----------
    def _gerar_dot_code(self, meta):
        r = meta["runner"]
        name = meta["name"]
        dot = graphviz.Digraph(
            name,
            comment=f'Autômato {name}',
            graph_attr={'rankdir': 'LR', 'splines': 'spline'},
            node_attr={'shape': 'circle', 'fixedsize': 'true', 'width': '0.75'}
        )

        # estados de aceitação
        dot.attr('node', shape='doublecircle')
        for s in r.accepting:
            dot.node(s)

        # demais estados
        dot.attr('node', shape='circle')
        for s in r.states:
            if s not in r.accepting:
                dot.node(s)

        # estado inicial (seta a partir de nó oculto)
        dot.attr('node', shape='point')
        dot.node('__start', label='', width='0.0')
        dot.edge('__start', r.start)

        # transições (agrupa símbolos por destino)
        for q, trans in r.transitions.items():
            grouped = {}
            for sym, dest in trans.items():
                grouped.setdefault(dest, []).append(sym)
            for dest, symbols in grouped.items():
                dot.edge(q, dest, label=",".join(symbols))

        return dot

    def visualizar_diagrama(self, automaton_id: int):
        meta = next((m for m in self.loaded if m.get("id") == automaton_id), None)
        if not meta:
            raise ValueError(
                "Autômato não está em cache. Selecione-o e clique em 'Carregar Autômato' "
                "ou carregue a partir do Gerenciar Autômatos."
            )
        if meta["type"] != "dfa":
            raise ValueError("Visualização suporta apenas DFA.")

        dot = self._gerar_dot_code(meta)
        # precisa do Graphviz nativo instalado no SO
        # pip install graphviz  (python)
        # e instalar o binário do graphviz (dot) no PATH do sistema
        png = dot.pipe(format="png")
        return png, meta["name"]
