import datetime
from core.db import ensure_main_schema, upsert_automaton, get_automaton_db, connect, MAIN_DB
from core.automata_loader import load_automaton
from core.automaton import DFA
from core.automata_loader import parse_txt_string
import graphviz
import io

class Model:

    def pre_visualizar_automato_txt(self, nome: str, txt_content: str):
        """
        Recebe o conteúdo TXT do autômato (como string), valida, 
        cria um DFA temporário e retorna os bytes PNG para visualização.
        """
        if not graphviz:
             raise Exception("Graphviz não está importado. Verifique a instalação da biblioteca Python.")
             
        # 1. Parsing/Validação do Conteúdo TXT
        # Usamos parse_txt_string que já contém toda a lógica de validação do formato TXT.
        # Como o parser exige um script_path, passaremos uma string vazia (não será usado aqui).
        try:
            # O parse_txt_string retorna um dicionário 'meta'
            meta = parse_txt_string(txt_content, script_path="")
        except Exception as e:
            # Se a validação do formato TXT falhar (ParseError), ela será capturada aqui
            raise ValueError(f"Erro de Validação do Autômato: {e}")

        # O nome do autômato deve vir do campo da GUI (para ser mais flexível)
        meta["name"] = nome
        
        # 2. Geração do Diagrama (Reutilizando a lógica existente)
        # O método _gerar_dot_code espera a meta completa (incluindo o runner)
        dot = self._gerar_dot_code(meta)
        
        # 3. Renderizar em PNG e retornar
        png_data = dot.pipe(format="png", renderer="cairo") 
        
        return png_data

    def salvar_automato_txt(self, nome: str, script_path: str, txt_content: str):
        """
        Salva o conteúdo TXT no disco e registra no banco.
        """
        # Salvar o arquivo
        try:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(txt_content)
        except Exception as e:
            raise Exception(f"Erro ao salvar o arquivo do autômato em {script_path}: {e}")

        # Carregar e registrar no banco (reutilizando a lógica existente)
        meta = load_automaton(script_path)
        reg = upsert_automaton(meta)
        
        # Adiciona ao cache do Model (necessário para o run)
        meta.update(reg)
        self.loaded.append(meta)
        
        return meta["name"]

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
    
    def _gerar_dot_code(self, dfa_meta):
        """
        Gera o código DOT (Graphviz) para o DFA.
        Recebe a meta do autômato carregado (com 'runner' do tipo DFA).
        """
        runner = dfa_meta["runner"]
        name = dfa_meta["name"]

        # Configura o grafo
        dot = graphviz.Digraph(
            name,
            comment=f'Autômato {name}',
            graph_attr={'rankdir': 'LR', 'splines': 'spline'},
            node_attr={'shape': 'circle', 'fixedsize': 'true', 'width': '0.75'}
        )

        # 1. Configurar nós (estados)
        dot.attr('node', shape='doublecircle')
        for s in runner.accepting:
            if s in runner.states:
                 dot.node(s) # Estados de aceitação com borda dupla

        dot.attr('node', shape='circle')
        for s in runner.states:
            if s not in runner.accepting:
                dot.node(s) # Outros estados com borda simples

        # 2. Configurar estado inicial
        dot.attr('node', shape='point', style='invis') # Cria um nó invisível
        dot.edge('__start', runner.start) # Conecta o nó invisível ao estado inicial
        
        # 3. Configurar transições
        for q_origem, transicoes in runner.delta.items():
            # Agrupar transições com o mesmo destino
            transicoes_agrupadas = {}
            for simbolo, q_destino in transicoes.items():
                if q_destino not in transicoes_agrupadas:
                    transicoes_agrupadas[q_destino] = []
                transicoes_agrupadas[q_destino].append(simbolo)
            
            # Adicionar arestas (com rótulo dos símbolos agrupados)
            for q_destino, simbolos in transicoes_agrupadas.items():
                label = ', '.join(simbolos)
                dot.edge(q_origem, q_destino, label=label)
        
        return dot

    def visualizar_diagrama(self, automaton_id):
        """
        Encontra o autômato pelo ID, gera o diagrama (DOT) e retorna os dados
        da imagem PNG gerada pelo Graphviz (em bytes).
        Retorna: tuple (bytes_da_imagem_png, nome_do_automato)
        """
        meta = next(
            (a for a in self.loaded if a["id"] == automaton_id),
            None
        )

        if not meta:
            raise ValueError(f"Autômato com ID {automaton_id} não encontrado no cache. Recarregue a aplicação ou o autômato.")

        if meta["type"] != "dfa":
            raise ValueError("Visualização de diagrama suporta apenas DFA.")

        # 1. Gerar o objeto graphviz
        dot = self._gerar_dot_code(meta)
        
        # 2. Renderizar em formato PNG e retornar como bytes
        # O argumento 'format="png"' e 'renderer="cairo"' (ou 'gd') são importantes
        # O 'pipe()' evita a criação de arquivos temporários no disco.
        png_data = dot.pipe(format="png", renderer="cairo") 
        
        # O pipe() retorna bytes
        return png_data, meta["name"]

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
