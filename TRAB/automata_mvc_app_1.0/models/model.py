
import datetime
from core.db import ensure_main_schema, upsert_automaton, get_automaton_db, connect, MAIN_DB
from core.automata_loader import load_automaton

class Model:
    def __init__(self, controller):
        self.controller = controller
        ensure_main_schema()
        self.loaded = []  # metas de autômatos carregados

    def carregar_scripts(self, paths):
        self.loaded = []
        nomes = []
        for p in paths:
            meta = load_automaton(p)
            reg = upsert_automaton(meta)
            meta.update(reg)  # adiciona id, slug
            self.loaded.append(meta)
            nomes.append(meta["name"])
        return nomes

    def rodar(self, input_txt_path: str):
        with open(input_txt_path, "r", encoding="utf-8") as f:
            words = [w.strip() for w in f.readlines()]
        words = [w for w in words if w != ""]

        results_resume = []
        now = datetime.datetime.utcnow().isoformat()

        with connect(MAIN_DB) as conn:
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

        # grava também no DB específico por autômato
        from core.db import get_automaton_db
        for meta in self.loaded:
            auto_db = get_automaton_db(meta["slug"])
            with connect(auto_db) as aconn:
                # reexecuta (isolado por autômato)
                for w in words:
                    accepted, trace = meta["runner"].run(w)
                    aconn.execute(
                        "INSERT INTO result(run_id, word, accepted, trace_json, run_at) VALUES(?,?,?,?,?)",
                        (results_resume[0][1], w, 1 if accepted else 0, str(trace), now)
                    )

        return results_resume

    # legado
    def acessar_bd(self, acao: str):
        return "Consultei o BD! vindo de '"+acao+"'"
