# views/tab_automatos.py

import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import filedialog


class AutomatosTab:
    def __init__(self, parent_notebook):
        self.frame = tb.Frame(parent_notebook)

        top_row = tb.Frame(self.frame)
        top_row.pack(fill=X, padx=10, pady=(10, 5))

        tb.Label(
            top_row,
            text="Autômatos Registrados",
            font=("Segoe UI", 12, "bold")
        ).pack(side=LEFT)

        self.btn_refresh = tb.Button(
            top_row,
            text="Atualizar Lista",
            bootstyle="info-outline",
            command=self._refresh_placeholder
        )
        self.btn_refresh.pack(side=RIGHT, padx=5)

        self.btn_visualizar = tb.Button( 
            top_row,
            text="Visualizar Diagrama",
            bootstyle="warning-outline",
            command=lambda: print("Botão Visualizar Clicado - Controller vai configurar")
        )
        self.btn_visualizar.pack(side=RIGHT, padx=5)

        self.btn_add_from_file = tb.Button(
            top_row,
            text="Adicionar Autômato...",
            bootstyle="primary",
            command=self._add_from_file_placeholder
        )
        self.btn_add_from_file.pack(side=RIGHT, padx=5)

        self.btn_criar_novo = tb.Button(
            top_row,
            text="Criar Novo...",
            bootstyle="success",
            command=self._criar_novo_placeholder
        )
        self.btn_criar_novo.pack(side=RIGHT, padx=5)
     

        table_frame = tb.Frame(self.frame)
        table_frame.pack(fill=BOTH, expand=True, padx=10, pady=(0, 10))

        columns = ("id", "nome", "caminho", "tipo", "criado_em")
        self.tree = tb.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            bootstyle="secondary"
        )

        self.tree.heading("id", text="ID")
        self.tree.heading("nome", text="Nome")
        self.tree.heading("caminho", text="Caminho")
        self.tree.heading("tipo", text="Tipo")
        self.tree.heading("criado_em", text="Criado em")

        self.tree.column("id", width=50, anchor=CENTER)
        self.tree.column("nome", width=150)
        self.tree.column("caminho", width=300)
        self.tree.column("tipo", width=80, anchor=CENTER)
        self.tree.column("criado_em", width=120, anchor=CENTER)

        vsb = tb.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side=LEFT, fill=BOTH, expand=True)
        vsb.pack(side=LEFT, fill=Y)

    def _refresh_placeholder(self):
        # depois integra controller -> SELECT no banco e repopula self.tree
        self._log_local("[ATUALIZAR] Aqui recarrega do banco")

    def _add_from_file_placeholder(self):
        path = filedialog.askopenfilename(
            title="Selecione o arquivo do autômato",
            initialdir="data/automata",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if not path:
            return
        self._open_register_dialog(path)

    def _open_register_dialog(self, caminho):
        dialog = tb.Toplevel(self.frame)
        dialog.title("Registrar Autômato")
        dialog.geometry("400x250")

        frm = tb.Frame(dialog, padding=15)
        frm.pack(fill=BOTH, expand=True)

        tb.Label(frm, text="Nome interno:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        nome_var = tk.StringVar(value="")
        tb.Entry(frm, textvariable=nome_var).pack(fill=X, pady=(0, 10))

        tb.Label(frm, text="Tipo (AFD/AFN/etc):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tipo_var = tk.StringVar(value="AFD")
        tipo_combo = tb.Combobox(
            frm,
            textvariable=tipo_var,
            values=["AFD", "AFN", "Outro"],
            state="readonly"
        )
        tipo_combo.pack(fill=X, pady=(0, 10))

        tb.Label(frm, text="Caminho selecionado:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tb.Label(frm, text=caminho, wraplength=360).pack(anchor="w", pady=(0, 10))

        btn_row = tb.Frame(frm)
        btn_row.pack(fill=X, pady=10)

        def confirmar():
            # depois chamar controller.inserir_automato(...)
            self._log_local(f"[REGISTRAR] {nome_var.get()} | {tipo_var.get()} | {caminho}")
            dialog.destroy()

        tb.Button(
            btn_row,
            text="Salvar",
            bootstyle="success",
            command=confirmar
        ).pack(side=LEFT, padx=5)

        tb.Button(
            btn_row,
            text="Cancelar",
            bootstyle="danger-outline",
            command=dialog.destroy
        ).pack(side=RIGHT, padx=5)

    def _log_local(self, msg):
        self.tree.insert("", "end", values=("-", msg, "-", "-", "-"))
