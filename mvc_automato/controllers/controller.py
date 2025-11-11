import os
import textwrap
from tkinter import filedialog, messagebox
from models.model import Model
from core.db import connect, MAIN_DB, ensure_main_schema
import tkinter as tk
import ttkbootstrap as tb # Importação já adicionada por você
from PIL import Image, ImageTk
import io
try:
    import graphviz
except ImportError:
    graphviz = None

class GUIController:
    def __init__(self, app):
        self.app = app
        self.model = Model(self)
        ensure_main_schema()

        # atalhos locais pras abas
        self.tab_proc = app.tab_processar
        self.tab_auto = app.tab_automatos
        self.tab_bd = app.tab_banco

        # carregar conteúdo inicial de cada aba
        self._popular_listbox_automatos()     # aba Processar Texto
        self._popular_combobox_palavras()     # aba Processar Texto
        self._popular_tabela_automatos()      # aba Gerenciar Autômatos
        self._popular_lista_tabelas_banco()   # aba Banco de Dados

        # conectar botões dos tabs -> funções aqui
        self._injetar_callbacks()

    # ============================================================
    # INICIALIZAÇÃO DE CONTEÚDO (chamado no __init__)
    # ============================================================

    def _pre_visualizar_automato(self):
        """
        Coleta dados da GUI, gera a string TXT, valida via Model e exibe a pré-visualização.
        """
        # 1. Coletar dados da interface
        nome = self.nome_var.get().strip()
        estados = self.estados_var.get().strip()
        alfabeto = self.alfabeto_var.get().strip()
        inicial = self.inicial_var.get().strip()
        aceitacao = self.aceitacao_var.get().strip()
        transicoes = self.transicoes_text.get("1.0", tk.END).strip()

        if not nome or not estados or not alfabeto or not inicial or not aceitacao or not transicoes:
            messagebox.showwarning("Validação", "Todos os campos (Nome, Estrutura e Transições) são obrigatórios.")
            return

        # 2. Construir a string TXT
        # O formato deve ser EXATAMENTE igual ao seu arquivo binario_m3.txt
        txt_content = textwrap.dedent(f"""
        # Autômato gerado via GUI
        TYPE: DFA
        NAME: {nome}
        ALPHABET: {alfabeto}
        STATES: {estados}
        START: {inicial}
        ACCEPTING: {aceitacao}
        TRANSITIONS:
        {transicoes}
        """).strip()

        # 3. Chamar o Model para validar e gerar o PNG
        try:
            png_data = self.model.pre_visualizar_automato_txt(nome, txt_content)
        except ValueError as e:
            messagebox.showerror("Erro de Validação", str(e))
            # Limpar o canvas em caso de erro
            self.preview_canvas.delete("all")
            return
        except Exception as e:
            messagebox.showerror("Erro de Geração", f"Erro inesperado ao gerar diagrama: {e}")
            self.preview_canvas.delete("all")
            return

        # 4. Exibir no Canvas de Pré-visualização
        
        # Conversão de PNG para PhotoImage do Tkinter
        try:
            image_stream = io.BytesIO(png_data)
            pil_image = Image.open(image_stream)
            
            # Manter a referência da imagem no objeto Canvas
            self.preview_canvas.diagram_image = ImageTk.PhotoImage(pil_image)
            
        except Exception as e:
            messagebox.showerror("Erro de Imagem", f"Não foi possível converter a imagem para exibição: {e}")
            self.preview_canvas.delete("all")
            return

        # Limpar e desenhar no Canvas
        self.preview_canvas.delete("all")
        img_width = self.preview_canvas.diagram_image.width()
        img_height = self.preview_canvas.diagram_image.height()

        self.preview_canvas.create_image(
            10, 10, # Uma pequena margem
            image=self.preview_canvas.diagram_image, 
            anchor=tk.NW
        )

        # Configurar a área de rolagem do Canvas
        self.preview_canvas.config(scrollregion=(0, 0, img_width + 20, img_height + 20))


def _salvar_novo_automato(self, dialog):
    """
    Salva o conteúdo TXT gerado em disco, registra no banco e atualiza a interface.
    """
    # 1. Coletar dados da interface (Igual a _pre_visualizar_automato)
    nome = self.nome_var.get().strip()
    estados = self.estados_var.get().strip()
    alfabeto = self.alfabeto_var.get().strip()
    inicial = self.inicial_var.get().strip()
    aceitacao = self.aceitacao_var.get().strip()
    transicoes = self.transicoes_text.get("1.0", tk.END).strip()

    if not nome or not estados or not alfabeto or not inicial or not aceitacao or not transicoes:
        messagebox.showwarning("Validação", "Todos os campos são obrigatórios.")
        return

    # 2. Construir a string TXT
    # USAR textwrap.dedent (necessário o import no topo)
    txt_content = textwrap.dedent(f"""
    # Autômato gerado via GUI
    TYPE: DFA
    NAME: {nome}
    ALPHABET: {alfabeto}
    STATES: {estados}
    START: {inicial}
    ACCEPTING: {aceitacao}
    TRANSITIONS:
    {transicoes}
    """).strip()
    
    # 3. Gerar caminho do arquivo e criar pasta
    import re
    slug = re.sub(r'[^a-z0-9]+','-', nome.lower()).strip('-')
    
    destino_dir = os.path.join("data", "automata", "gui")
    
    # Garantir que o nome do arquivo é único antes de salvar (opcional, mas bom)
    base_script_path = os.path.join(destino_dir, f"{slug}.txt")
    i = 0
    while os.path.exists(base_script_path):
        i += 1
        base_script_path = os.path.join(destino_dir, f"{slug}-{i}.txt")
    
    script_path = base_script_path

    # 4. Chamar o Model para salvar, carregar e registrar
    try:
        nome_final = self.model.salvar_automato_txt(nome, script_path, txt_content)
    except Exception as e:
        messagebox.showerror("Erro ao Salvar", str(e))
        return
        
    # 5. Sucesso e Atualização da Interface
    messagebox.showinfo("Sucesso", f"Autômato '{nome_final}' criado e registrado com sucesso!")
    
    self._refresh_automatos_full()
    self._popular_lista_tabelas_banco()
    dialog.destroy()

    def _popular_combobox_palavras(self):
        """
        Mostra arquivos .txt de palavras dentro de data/exemplos
        na combobox da aba Processar Texto.
        """
        exemplos_dir = "data/exemplos"
        palavras = []

        if os.path.isdir(exemplos_dir):
            for f in os.listdir(exemplos_dir):
                if f.lower().endswith(".txt"):
                    palavras.append(f)

        self.tab_proc.combo_palavras["values"] = palavras

    def _popular_tabela_automatos(self):
        """
        Preenche a Treeview da aba Gerenciar Autômatos com o conteúdo
        da tabela automaton.
        """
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
        """
        Lê todas as tabelas existentes no SQLite (main.db)
        e coloca seus nomes no combo da aba Banco de Dados.
        """
        ensure_main_schema()
        tabelas = []

        with connect(MAIN_DB) as conn:
            try:
                # sqlite_master retorna todas as tabelas do banco
                result = conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name ASC"
                ).fetchall()
            except Exception:
                result = []

        for (nome,) in result:
            tabelas.append(nome)

        if not tabelas:
            tabelas = ["<nenhuma tabela>"]

        self.tab_bd.combo_tabelas["values"] = tabelas

        # se existir pelo menos uma tabela válida, já seleciona por padrão
        if tabelas and tabelas[0] != "<nenhuma tabela>":
            self.tab_bd.tabela_var.set(tabelas[0])
        else:
            self.tab_bd.tabela_var.set("")

    # ============================================================
    # CALLBACKS / EVENTOS DA INTERFACE
    # ============================================================

    def _injetar_callbacks(self):
        # --- Aba Gerenciar Autômatos ---
        self.tab_auto.btn_refresh.configure(
            command=self._refresh_automatos_full
        )
        self.tab_auto.btn_add_from_file.configure(
            command=self._carregar_script_via_dialog
        )
        self.tab_auto.btn_visualizar.configure(
            command=self._visualizar_automato_selecionado
        )
        # Placeholder para o novo botão 'Criar Novo...' (Objetivo 2)
        # Note: Você precisa adicionar o btn_criar_novo em views/tab_automatos.py
        # self.tab_auto.btn_criar_novo.configure(
        #     command=self._abrir_dialogo_criacao 
        # )

        # --- Aba Processar Texto ---
        self.tab_proc.btn_add_automato.configure(
            command=self._carregar_script_via_dialog
        )
        self.tab_proc.btn_executar.configure(
            command=self._executar
        )

        # --- Aba Banco de Dados ---
        self.tab_bd.btn_exibir.configure(
            command=self._mostrar_tabela_banco
        )

        # --- Aba criar automato ---
        self.tab_auto.btn_criar_novo.configure(
            command=self._abrir_dialogo_criacao
        )
        

    def _visualizar_automato_selecionado(self):
        """
        Pega o ID do autômato selecionado na Treeview da aba Gerenciar Autômatos,
        chama o Model para gerar o diagrama e exibe em uma janela interna.
        """
        if graphviz is None:
            messagebox.showerror(
                "Erro de Visualização",
                "A biblioteca 'graphviz' do Python não está instalada. Execute 'pip install graphviz'."
            )
            return

        # 1. Obter o ID selecionado (código existente)
        tree = self.tab_auto.tree
        selecionado = tree.selection()

        if not selecionado:
            messagebox.showwarning("Aviso", "Selecione um autômato na lista para visualizar.")
            return

        item = selecionado[0]
        valores = tree.item(item, "values")
        
        if not valores or valores[0] == '-':
             messagebox.showwarning("Aviso", "Selecione um autômato válido (não a linha placeholder).")
             return

        try:
            automaton_id = int(valores[0])
        except ValueError:
            messagebox.showerror("Erro", f"ID do autômato inválido: {valores[0]}.")
            return

        # 2. Chamar o Model para gerar os bytes PNG
        try:
            png_data, nome_automato = self.model.visualizar_diagrama(automaton_id)
        except ValueError as e:
            messagebox.showerror("Erro de Visualização", str(e))
            return
        except Exception as e:
            messagebox.showerror("Erro de Visualização", 
                                 f"Ocorreu um erro ao gerar o diagrama.\nCertifique-se que o **Graphviz nativo** esteja instalado no sistema e no PATH.\nDetalhes: {e}")
            return
        
        # 3. Exibir a imagem em uma nova janela Toplevel
        self._exibir_diagrama_interno(png_data, nome_automato)


    def _exibir_diagrama_interno(self, png_data: bytes, nome_automato: str):
        """Cria e exibe uma janela Toplevel com a imagem do diagrama."""
        
        # Cria a janela pop-up
        dialog = tk.Toplevel(self.app.root)
        dialog.title(f"Diagrama do Autômato: {nome_automato}")
        dialog.geometry("800x600")

        # Configura o Toplevel para usar o tema ttkbootstrap (se possível)
        main_frame = tb.Frame(dialog) # JÁ CORRIGIDO
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 1. Converter bytes PNG para PhotoImage do Tkinter
        try:
            image_stream = io.BytesIO(png_data)
            pil_image = Image.open(image_stream)
            
            # Anexar a referência da imagem diretamente ao DIALOG 
            dialog.tk_diagram_image = ImageTk.PhotoImage(pil_image) 
            
        except Exception as e:
            messagebox.showerror("Erro de Imagem", f"Não foi possível converter a imagem para exibição: {e}")
            dialog.destroy()
            return
            
        # 2. Criar um Canvas com barra de rolagem para a imagem
        canvas = tk.Canvas(main_frame, bg="white")
        
        # Adicionar Scrollbars
        # CORREÇÃO APLICADA AQUI: Trocando self.app.style.Scrollbar por tb.Scrollbar
        v_scroll = tb.Scrollbar(main_frame, orient=tk.VERTICAL, command=canvas.yview)
        h_scroll = tb.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=canvas.xview)
        
        canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)
        
        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 3. Adicionar a imagem no Canvas
        img_width = dialog.tk_diagram_image.width()
        img_height = dialog.tk_diagram_image.height()
        
        canvas.create_image(
            0, 0, # Posição (x, y) superior esquerda
            image=dialog.tk_diagram_image, 
            anchor=tk.NW
        )
        
        # 4. Configurar a área de rolagem do Canvas
        canvas.config(scrollregion=(0, 0, img_width, img_height))

    def _refresh_automatos_full(self):
        """
        Atualiza visual da aba Gerenciar Autômatos e
        também a listbox da aba Processar Texto.
        """
        self._popular_tabela_automatos()
        self._popular_listbox_automatos()

    def _carregar_script_via_dialog(self):
        """
        Seleciona um ou mais scripts de autômato (.txt/.json),
        registra no banco via Model (self.model.carregar_scripts),
        e depois atualiza as telas que dependem dessa info.
        """
        paths = filedialog.askopenfilenames(
            title="Selecione scripts de autômatos (.txt ou .json)",
            filetypes=[("Text or JSON", "*.txt *.json")]
        )
        if not paths:
            return

        try:
            nomes = self.model.carregar_scripts(paths)
            messagebox.showinfo(
                "Sucesso",
                "Autômatos carregados:\n" + "\n".join(nomes)
            )
        except Exception as e:
            messagebox.showerror("Erro ao carregar scripts", str(e))
            return

        # depois de cadastrar novos autômatos:
        self._refresh_automatos_full()
        self._popular_lista_tabelas_banco()  # banco mudou, atualiza lista de tabelas

    def _executar(self):
        """
        Roda somente os autômatos selecionados na listbox da aba Processar Texto,
        usando arquivo de palavras vindo da combobox ou upload manual.
        """
        indices_sel = self.tab_proc.list_automatos.curselection()
        if not indices_sel:
            messagebox.showwarning(
                "Aviso",
                "Selecione pelo menos um autômato na lista."
            )
            return

        # traduz posição selecionada -> IDs de automato
        ids_escolhidos = []
        for idx in indices_sel:
            if idx < len(self.automatos_cache):
                ids_escolhidos.append(self.automatos_cache[idx]["id"])

        if not ids_escolhidos:
            messagebox.showwarning(
                "Aviso",
                "Nenhum autômato válido selecionado."
            )
            return

        # decidir qual arquivo de palavras usar
        palavras_path = None

        # prioridade 1: upload manual já feito
        if getattr(self.tab_proc, "path_palavras_manual", None):
            palavras_path = self.tab_proc.path_palavras_manual
        else:
            # prioridade 2: combobox
            escolha_combo = self.tab_proc.combo_palavras.get()
            if escolha_combo:
                palavras_path = os.path.join("data/exemplos", escolha_combo)

        # prioridade 3: perguntar agora
        if not palavras_path:
            palavras_path = filedialog.askopenfilename(
                title="Selecione um arquivo .txt com palavras (1 por linha)",
                filetypes=[("Text", "*.txt")]
            )
            if not palavras_path:
                return

        # buscar os caminhos dos scripts desses IDs
        script_paths = self._recuperar_script_paths(ids_escolhidos)
        if not script_paths:
            messagebox.showerror(
                "Erro",
                "Não encontrei os scripts dos autômatos selecionados."
            )
            return

        # carregar no Model e rodar
        try:
            self.model.carregar_scripts(script_paths)
            resumo = self.model.rodar(palavras_path)
        except Exception as e:
            messagebox.showerror("Erro na execução", str(e))
            return

        # montar resumo bonitinho
        texto = []
        texto.append("Execução concluída.")
        texto.append(f"Arquivo de palavras: {palavras_path}")
        texto.append("Rodado com autômatos:")

        for aid in ids_escolhidos:
            nome = next(
                (a["name"] for a in self.automatos_cache if a["id"] == aid),
                f"id {aid}"
            )
            texto.append(f" - [{aid}] {nome}")

        texto.append("")
        texto.append("Resumo (nome, run_id):")
        for (nome, rid) in resumo:
            texto.append(f" * {nome}: run_id={rid}")

        self.tab_proc._append_result("\n".join(texto))

        # banco recebeu novos runs/result -> atualizar lista de tabelas do banco
        self._popular_lista_tabelas_banco()

    def _recuperar_script_paths(self, ids):
        """
        Retorna caminhos script_path dos autômatos selecionados
        com base nos IDs da tabela automaton.
        """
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
        """
        Lê a tabela selecionada na combobox da aba Banco de Dados
        e desenha na Treeview com _render_table.
        """
        nome_tab = self.tab_bd.tabela_var.get()

        if not nome_tab or nome_tab == "<nenhuma tabela>":
            messagebox.showwarning(
                "Aviso",
                "Nenhuma tabela válida selecionada."
            )
            return

        with connect(MAIN_DB) as conn:
            try:
                cols = [d[1] for d in conn.execute(
                    f"PRAGMA table_info({nome_tab})"
                ).fetchall()]

                data = conn.execute(
                    f"SELECT * FROM {nome_tab}"
                ).fetchall()
            except Exception as e:
                cols = []
                data = [("Erro ao carregar:", str(e))]

        # chama o método de renderização da própria aba
        self.tab_bd._render_table(cols, data)

    def _abrir_dialogo_criacao(self):
        """Abre o diálogo para criação manual de um novo autômato."""
        
        dialog = tk.Toplevel(self.app.root)
        dialog.title("Criar Novo Autômato (Editor Simplificado)")
        dialog.geometry("700x750")
        
        frm = tb.Frame(dialog, padding=15)
        frm.pack(fill=tk.BOTH, expand=True)

        # ------------------------------------
        # VARIÁVEIS DE ENTRADA
        # ------------------------------------
        self.nome_var = tk.StringVar(value="novo_automato_dfa")
        self.estados_var = tk.StringVar(value="q0,q1,q2")
        self.alfabeto_var = tk.StringVar(value="0,1")
        self.inicial_var = tk.StringVar(value="q0")
        self.aceitacao_var = tk.StringVar(value="q2")
        # As transições serão preenchidas em um Text widget

        # ------------------------------------
        # ENTRADAS DE DADOS ESTRUTURAIS
        # ------------------------------------
        
        row = 0
        def criar_label_entrada(texto, var):
            nonlocal row
            tb.Label(frm, text=f"**{texto}** (CSV/Único):", font=("Segoe UI", 10, "bold")).grid(row=row, column=0, sticky="w", pady=(10, 0))
            tb.Entry(frm, textvariable=var, bootstyle="secondary").grid(row=row, column=1, sticky="ew", padx=10, pady=(10, 0))
            row += 1

        criar_label_entrada("Nome", self.nome_var)
        criar_label_entrada("Estados (q0,q1,...) ", self.estados_var)
        criar_label_entrada("Alfabeto (a,b,...) ", self.alfabeto_var)
        criar_label_entrada("Estado Inicial", self.inicial_var)
        criar_label_entrada("Estados de Aceitação (CSV) ", self.aceitacao_var)

        # ------------------------------------
        # ENTRADA DE TRANSIÇÕES (Área de Texto)
        # ------------------------------------
        tb.Label(frm, text="**TRANSITIONS:** (q,a->p por linha)", font=("Segoe UI", 10, "bold")).grid(row=row, column=0, sticky="w", pady=(20, 0))
        
        # Área de entrada de texto
        text_frame = tb.Frame(frm)
        text_frame.grid(row=row+1, column=0, columnspan=2, sticky="nsew", pady=5)
        
        self.transicoes_text = tk.Text(text_frame, height=10, width=60, wrap=tk.NONE)
        self.transicoes_text.insert(tk.END, "q0,0->q0\nq0,1->q1\nq1,0->q2\nq1,1->q0\nq2,0->q1\nq2,1->q2") # Exemplo DFA m3
        
        # Scrollbars para a área de texto
        text_vsb = tb.Scrollbar(text_frame, orient=tk.VERTICAL, command=self.transicoes_text.yview)
        text_hsb = tb.Scrollbar(text_frame, orient=tk.HORIZONTAL, command=self.transicoes_text.xview)
        self.transicoes_text.configure(yscrollcommand=text_vsb.set, xscrollcommand=text_hsb.set)

        text_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        text_hsb.pack(side=tk.BOTTOM, fill=tk.X)
        self.transicoes_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        frm.grid_columnconfigure(1, weight=1)
        frm.grid_rowconfigure(row+1, weight=1)

        # ------------------------------------
        # VISUALIZAÇÃO EM TEMPO REAL (Canvas)
        # ------------------------------------
        tb.Label(frm, text="**Diagrama (Pré-visualização)**", font=("Segoe UI", 10, "bold")).grid(row=row+2, column=0, columnspan=2, sticky="w", pady=(10, 0))

        canvas_frame = tb.Frame(frm)
        canvas_frame.grid(row=row+3, column=0, columnspan=2, sticky="nsew", pady=(0, 10))
        canvas_frame.grid_rowconfigure(0, weight=1)
        canvas_frame.grid_columnconfigure(0, weight=1)

        self.preview_canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=1, highlightbackground="gray")
        self.preview_canvas.grid(row=0, column=0, sticky="nsew")

        # Configurações iniciais do Canvas
        self.canvas_scroll_v = tb.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.preview_canvas.yview)
        self.canvas_scroll_h = tb.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.preview_canvas.xview)
        self.preview_canvas.configure(yscrollcommand=self.canvas_scroll_v.set, xscrollcommand=self.canvas_scroll_h.set)
        
        self.canvas_scroll_v.grid(row=0, column=1, sticky="ns")
        self.canvas_scroll_h.grid(row=1, column=0, sticky="ew")

        frm.grid_rowconfigure(row+3, weight=3) # Garante que o Canvas expanda

        # ------------------------------------
        # BOTÕES DE AÇÃO
        # ------------------------------------
        btn_row = tb.Frame(frm)
        btn_row.grid(row=row+4, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        tb.Button(
            btn_row,
            text="Pré-visualizar / Validar",
            bootstyle="info",
            command=self._pre_visualizar_automato
        ).pack(side=tk.LEFT, padx=5)

        tb.Button(
            btn_row,
            text="SALVAR Autômato",
            bootstyle="success",
            command=lambda: self._salvar_novo_automato(dialog)
        ).pack(side=tk.RIGHT, padx=5)

        tb.Button(
            btn_row,
            text="Cancelar",
            bootstyle="danger-outline",
            command=dialog.destroy
        ).pack(side=tk.RIGHT, padx=5)
        
        # Chamada inicial da pré-visualização (para mostrar o exemplo)
        self._pre_visualizar_automato()
        
    def _pre_visualizar_automato(self):
        # Implementaremos esta função no Passo 2
        messagebox.showinfo("Pré-visualização", "Lógica de validação e geração de imagem será implementada em seguida.")
        pass

    def _salvar_novo_automato(self, dialog):
        # Implementaremos esta função no Passo 3
        messagebox.showinfo("Salvar", "Lógica de salvamento em TXT será implementada em seguida.")
        pass