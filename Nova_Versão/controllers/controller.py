# controllers/controller.py
from datetime import datetime
import os, re, io
import tkinter as tk
from tkinter import filedialog, messagebox
import ttkbootstrap as tb

from models.model import Model
from core.db import connect, MAIN_DB, ensure_main_schema
from PIL import Image, ImageTk
from views.dfa_editor import DFAGraphEditor

def slugify(name: str) -> str:
    s = name.lower()
    s = re.sub(r"[^a-z0-9_-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s or "automato"

class GUIController:
    def __init__(self, app):
        self.app = app
        self.model = Model(self)
        ensure_main_schema()

        self.tab_proc = app.tab_processar
        self.tab_auto = app.tab_automatos
        self.tab_bd   = app.tab_banco

        self._popular_listbox_automatos()
        self._popular_combobox_palavras()
        self._popular_tabela_automatos()
        self._popular_lista_tabelas_banco()

        self._injetar_callbacks()

    # ---------- populate ----------
    def _popular_listbox_automatos(self):
        ensure_main_schema()
        query = "SELECT id, name FROM automaton ORDER BY id ASC"
        with connect(MAIN_DB) as conn:
            try:
                rows = conn.execute(query).fetchall()
            except Exception:
                rows = []

        self.tab_proc.list_automatos.delete(0, "end")
        self.automatos_cache = []
        if not rows:
            self.tab_proc.list_automatos.insert("end", "(nenhum autômato no banco)")
        else:
            for (aid, name) in rows:
                self.automatos_cache.append({"id": aid, "name": name})
                self.tab_proc.list_automatos.insert("end", f"[{aid}] {name}")

    def _popular_combobox_palavras(self):
        exemplos_dir = "data/exemplos"
        palavras = []
        if os.path.isdir(exemplos_dir):
            for f in os.listdir(exemplos_dir):
                if f.lower().endswith(".txt"):
                    palavras.append(f)
        self.tab_proc.combo_palavras["values"] = palavras

    def _popular_tabela_automatos(self):
        ensure_main_schema()
        query = "SELECT id, name, script_path, type, created_at FROM automaton"
        with connect(MAIN_DB) as conn:
            try:
                rows = conn.execute(query).fetchall()
            except Exception:
                rows = []
        tree = self.tab_auto.tree
        for item in tree.get_children():
            tree.delete(item)
        if not rows:
            tree.insert("", "end", values=("-", "Nenhum autômato registrado", "-", "-", "-"))
        else:
            for row in rows:
                tree.insert("", "end", values=row)

    def _popular_lista_tabelas_banco(self):
        ensure_main_schema()
        tabelas = []
        with connect(MAIN_DB) as conn:
            try:
                res = conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name ASC").fetchall()
            except Exception:
                res = []
        for (nome,) in res:
            tabelas.append(nome)
        if not tabelas:
            tabelas = ["<nenhuma tabela>"]
        self.tab_bd.combo_tabelas["values"] = tabelas
        self.tab_bd.tabela_var.set("" if tabelas[0] == "<nenhuma tabela>" else tabelas[0])

    # ---------- wiring ----------
    def _injetar_callbacks(self):
        # Automatos
        self.tab_auto.btn_refresh.configure(command=self._refresh_automatos_full)
        self.tab_auto.btn_add_from_file.configure(command=self._carregar_script_via_dialog)
        if hasattr(self.tab_auto, "btn_criar_novo"):
            self.tab_auto.btn_criar_novo.configure(command=self._abrir_editor_automato)

        if hasattr(self.tab_auto, "btn_visualizar"):
            self.tab_auto.btn_visualizar.configure(command=self._visualizar_automato_selecionado)

        # Processar
        self.tab_proc.btn_add_automato.configure(command=self._carregar_script_via_dialog)
        self.tab_proc.btn_executar.configure(command=self._executar)

        # Banco
        self.tab_bd.btn_exibir.configure(command=self._mostrar_tabela_banco)

    # ---------- limpeza automática do banco ----------
    def _limpar_duplicados(self):
        """
        Remove duplicados com base no script_path.
        Mantém apenas o registro mais recente para cada script.
        """
        with connect(MAIN_DB) as conn:
            rows = conn.execute("""
                SELECT id, script_path, created_at
                FROM automaton
                ORDER BY script_path ASC, created_at DESC
            """).fetchall()

        vistos = {}
        apagar = []

        for r in rows:
            id_ = r[0]
            path = r[1]

            # primeiro encontrado = mais recente (por causa do ORDER)
            if path not in vistos:
                vistos[path] = id_
            else:
                apagar.append(id_)

        if apagar:
            with connect(MAIN_DB) as conn:
                conn.executemany(
                    "DELETE FROM automaton WHERE id = ?",
                    [(i,) for i in apagar]
                )
                conn.commit()



    def _limpar_registros_orfaos(self):
        """
        Remove entradas do banco cujos arquivos .txt/.json não existem mais.
        """
        with connect(MAIN_DB) as conn:
            rows = conn.execute(
                "SELECT id, script_path FROM automaton"
            ).fetchall()

        apagar = []
        for r in rows:
            id_ = r[0]           # índice 0 = id
            script = r[1]       # índice 1 = script_path

            if not os.path.exists(script):
                apagar.append(id_)

        if apagar:
            with connect(MAIN_DB) as conn:
                conn.executemany(
                    "DELETE FROM automaton WHERE id = ?",
                    [(i,) for i in apagar]
                )
                conn.commit()


    # ---------- actions ----------
    def _refresh_automatos_full(self):
        # primeiro limpa coisas erradas / duplicadas
        self._limpar_registros_orfaos()
        self._limpar_duplicados()

        # depois recarrega as listas
        self._popular_tabela_automatos()
        self._popular_listbox_automatos()


    def _carregar_script_via_dialog(self):
        paths = filedialog.askopenfilenames(
            title="Selecione scripts de autômatos (.txt ou .json)",
            filetypes=[("Text or JSON", "*.txt *.json")]
        )
        if not paths:
            return
        try:
            nomes = self.model.carregar_scripts(paths)
            messagebox.showinfo("Sucesso", "Autômatos carregados:\n" + "\n".join(nomes))
        except Exception as e:
            messagebox.showerror("Erro ao carregar scripts", str(e))
            return
        self._refresh_automatos_full()
        self._popular_lista_tabelas_banco()

    def _executar(self):
        sel = self.tab_proc.list_automatos.curselection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione pelo menos um autômato.")
            return
        ids = []
        for idx in sel:
            if idx < len(self.automatos_cache):
                ids.append(self.automatos_cache[idx]["id"])
        if not ids:
            messagebox.showwarning("Aviso", "Nenhum autômato válido selecionado.")
            return

        palavras_path = getattr(self.tab_proc, "path_palavras_manual", None)
        if not palavras_path:
            escolha = self.tab_proc.combo_palavras.get()
            if escolha:
                palavras_path = os.path.join("data/exemplos", escolha)
        if not palavras_path:
            palavras_path = filedialog.askopenfilename(
                title="Selecione um .txt com palavras (1 por linha)",
                filetypes=[("Text", "*.txt")]
            )
            if not palavras_path:
                return

        script_paths = self._recuperar_script_paths(ids)
        if not script_paths:
            messagebox.showerror("Erro", "Não encontrei os scripts dos autômatos selecionados.")
            return

        try:
            self.model.carregar_scripts(script_paths)
            resumo = self.model.rodar(palavras_path)
        except Exception as e:
            messagebox.showerror("Erro na execução", str(e))
            return

        linhas = [
            "Execução concluída.",
            f"Arquivo de palavras: {palavras_path}",
            "Rodado com autômatos:",
        ]
        for aid in ids:
            nome = next((a["name"] for a in self.automatos_cache if a["id"] == aid), f"id {aid}")
            linhas.append(f" - [{aid}] {nome}")
        linhas.append("")
        linhas.append("Resumo (nome, run_id):")
        for (nome, rid) in resumo:
            linhas.append(f" * {nome}: run_id={rid}")
        self.tab_proc._append_result("\n".join(linhas))
        self._popular_lista_tabelas_banco()

    def _recuperar_script_paths(self, ids):
        if not ids:
            return []
        placeholders = ",".join("?" for _ in ids)
        query = f"SELECT script_path FROM automaton WHERE id IN ({placeholders})"
        with connect(MAIN_DB) as conn:
            try:
                rows = conn.execute(query, ids).fetchall()
            except Exception:
                rows = []
        return [r[0] for r in rows if r and r[0]]

    def _mostrar_tabela_banco(self):
        nome_tab = self.tab_bd.tabela_var.get()
        if not nome_tab or nome_tab == "<nenhuma tabela>":
            messagebox.showwarning("Aviso", "Nenhuma tabela válida selecionada.")
            return
        with connect(MAIN_DB) as conn:
            try:
                cols = [d[1] for d in conn.execute(f"PRAGMA table_info({nome_tab})").fetchall()]
                data = conn.execute(f"SELECT * FROM {nome_tab}").fetchall()
            except Exception as e:
                cols = []
                data = [("Erro ao carregar:", str(e))]
        self.tab_bd._render_table(cols, data)

    # ---------- criar autômato por template ----------
    def _criar_automato_base(self):
        dlg = tk.Toplevel(self.app.root)
        dlg.title("Criar novo Autômato")
        dlg.geometry("440x260")

        frm = tb.Frame(dlg, padding=15); frm.pack(fill="both", expand=True)
        tb.Label(frm, text="Nome interno:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        nome_var = tk.StringVar(value="")
        tb.Entry(frm, textvariable=nome_var).pack(fill="x", pady=(0, 8))

        tb.Label(frm, text="Tipo (AFD/AFN/etc):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tipo_var = tk.StringVar(value="AFD")
        tb.Combobox(frm, textvariable=tipo_var, values=["AFD", "AFN", "Outro"], state="readonly").pack(fill="x", pady=(0, 8))

        tb.Label(frm, text="Será criado um .txt em data/automata/ e registrado no banco.", bootstyle="secondary",
                 wraplength=400).pack(anchor="w", pady=(6, 10))

        btns = tb.Frame(frm); btns.pack(fill="x", pady=(10, 0))
        tb.Button(btns, text="Salvar", bootstyle="success",
                  command=lambda: self._confirmar_criacao(dlg, nome_var.get().strip(), tipo_var.get().strip())).pack(side="left", padx=5)
        tb.Button(btns, text="Cancelar", bootstyle="danger-outline", command=dlg.destroy).pack(side="right", padx=5)

    def _confirmar_criacao(self, dlg, nome, tipo):
        if not nome:
            messagebox.showwarning("Aviso", "Informe um nome.")
            return
        try:
            path = self._gerar_template_automato(nome, tipo or "AFD")
            self._inserir_automato_no_banco(nome, path, tipo or "AFD")
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao criar autômato: {e}")
            return
        messagebox.showinfo("Sucesso", f"Autômato criado e registrado:\n{path}")
        dlg.destroy()
        self._refresh_automatos_full()
        self._popular_lista_tabelas_banco()

    def _gerar_template_automato(self, nome: str, tipo: str) -> str:
        os.makedirs("data/automata", exist_ok=True)
        s = slugify(nome)
        path = os.path.join("data", "automata", f"{s}.txt")
        template = f"""# Autômato base gerado
# Nome: {nome}
# Tipo: {tipo}
TYPE: DFA
NAME: {s}
ALPHABET: 0,1
STATES: q0,q1
START: q0
ACCEPTING: q1
TRANSITIONS:
q0,0->q0
q0,1->q1
q1,0->q1
q1,1->q1
"""
        with open(path, "w", encoding="utf-8") as f:
            f.write(template)
        return path

    def _inserir_automato_no_banco(self, nome: str, script_path: str, tipo: str):
        s = slugify(nome)

        # normalizar tipo para aceitar o CHECK (type IN ('dfa','nfa'))
        tipo_map = {
            "AFD": "dfa",
            "AFN": "nfa",
            "Outro": "dfa"
        }
        tipo_db = tipo_map.get(tipo, "dfa")

        created_at = datetime.now().isoformat(timespec="seconds")

        ensure_main_schema()
        with connect(MAIN_DB) as conn:

            #VERIFICAR SE JÁ EXISTE SCRIPT NO BANCO
            row = conn.execute(
                "SELECT id FROM automaton WHERE script_path = ?",
                (script_path,)
            ).fetchone()

            if row:
                # já existe → não inserir novamente
                print(f"[INFO] Automato já existe no banco (id={row[0]}), não será inserido novamente.")
                return row[0]

            #Caso não exista → inserir
            conn.execute(
                "INSERT INTO automaton (name, slug, script_path, type, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (nome, s, script_path, tipo_db, created_at)
            )
            conn.commit()

            # pegar id recém criado
            new_id = conn.execute(
                "SELECT id FROM automaton WHERE script_path = ?",
                (script_path,)
            ).fetchone()[0]

            print(f"[INFO] Automato inserido com ID={new_id}")
            return new_id





    def _salvar_do_construtor(self, data):
        """
        data: {
          name, alphabet(list[str]), states(list[str]), start(str),
          accepting(list[str]), transitions(dict[q][a]=p)
        }
        """
        os.makedirs("data/automata", exist_ok=True)
        slug = slugify(data["name"])
        path = os.path.join("data", "automata", f"{slug}.txt")

        # monta conteúdo do TXT no formato do parser
        lines = []
        lines.append("TYPE: DFA")
        lines.append(f"NAME: {slug}")
        lines.append(f"ALPHABET: {','.join(data['alphabet'])}")
        lines.append(f"STATES: {','.join(data['states'])}")
        lines.append(f"START: {data['start']}")
        lines.append(f"ACCEPTING: {','.join(data['accepting']) if data['accepting'] else ''}")
        lines.append("TRANSITIONS:")
        # expandir transitions[q][a] = p
        for q in data["states"]:
            if q not in data["transitions"]:
                continue
            for a, p in sorted(data["transitions"][q].items()):
                lines.append(f"{q},{a}->{p}")
        content = "\n".join(lines) + "\n"

        # grava arquivo
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        # cadastra no banco
        ensure_main_schema()
        with connect(MAIN_DB) as conn:
            conn.execute(
                "INSERT INTO automaton (name, slug, script_path, type, created_at) VALUES (?, ?, ?, ?, ?)",
                (data["name"], slug, path, "AFD", datetime.now().isoformat())
            )
            conn.commit()

        messagebox.showinfo("Sucesso", f"Autômato salvo em:\n{path}")
        self._refresh_automatos_full()
        
    # ---------- visualizar ----------
    def _visualizar_automato_selecionado(self):
        tree = self.tab_auto.tree
        sel = tree.selection()
        if not sel:
            messagebox.showwarning("Aviso", "Selecione um autômato para visualizar.")
            return
        item = sel[0]
        values = tree.item(item, "values")
        if not values or values[0] == "-":
            messagebox.showwarning("Aviso", "Selecione uma linha válida.")
            return
        try:
            automaton_id = int(values[0])
        except ValueError:
            messagebox.showerror("Erro", f"ID inválido: {values[0]}")
            return

        try:
            png_data, nome = self.model.visualizar_diagrama(automaton_id)
        except Exception as e:
            messagebox.showerror("Erro de Visualização",
                                 f"Falha ao gerar diagrama.\n"
                                 f"Instale o Graphviz nativo e o pacote Python.\nDetalhes: {e}")
            return

        self._exibir_png(png_data, f"Diagrama do autômato: {nome}")

    def _exibir_png(self, png_data: bytes, title: str):
        dlg = tk.Toplevel(self.app.root)
        dlg.title(title)
        dlg.geometry("800x600")
        main = tb.Frame(dlg, padding=10); main.pack(fill="both", expand=True)

        canvas = tk.Canvas(main, bg="white")
        vs = tb.Scrollbar(main, orient=tk.VERTICAL, command=canvas.yview)
        hs = tb.Scrollbar(main, orient=tk.HORIZONTAL, command=canvas.xview)
        canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)

        vs.pack(side=tk.RIGHT, fill=tk.Y)
        hs.pack(side=tk.BOTTOM, fill=tk.X)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        try:
            img = Image.open(io.BytesIO(png_data))
            self._img_ref = ImageTk.PhotoImage(img)  # manter referência
        except Exception as e:
            messagebox.showerror("Erro", f"Não foi possível abrir a imagem: {e}")
            dlg.destroy()
            return

        w, h = self._img_ref.width(), self._img_ref.height()
        canvas.create_image(0, 0, image=self._img_ref, anchor=tk.NW)
        canvas.config(scrollregion=(0, 0, w, h))
        
    def _abrir_editor_automato(self):
        DFAGraphEditor(self.app.root, on_save=self._editor_salvou)

    def _editor_salvou(self, path, nome_interno, tipo):
        self._inserir_automato_no_banco(nome_interno, path, tipo)
        self._refresh_automatos_full()
        self._popular_lista_tabelas_banco()


