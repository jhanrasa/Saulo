# views/tab_banco.py
import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

class BancoTab:
    def __init__(self, parent_notebook):
        self.frame = tb.Frame(parent_notebook)

        top_row = tb.Frame(self.frame)
        top_row.pack(fill=X, padx=10, pady=(10,5))

        tb.Label(top_row, text="Visualizar Banco de Dados", font=("Segoe UI", 12, "bold")).pack(side=LEFT)

        spacer = tb.Frame(top_row); spacer.pack(side=LEFT, fill=X, expand=True)

        tb.Label(top_row, text="Tabela:", padding=(10,0)).pack(side=LEFT)
        self.tabela_var = tk.StringVar(value="")
        self.combo_tabelas = tb.Combobox(top_row, textvariable=self.tabela_var, values=[], state="readonly", width=25)
        self.combo_tabelas.pack(side=LEFT, padx=5)

        self.btn_exibir = tb.Button(top_row, text="Exibir", bootstyle="primary", command=lambda: None)
        self.btn_exibir.pack(side=LEFT, padx=5)

        self.table_frame = tb.Frame(self.frame); self.table_frame.pack(fill=BOTH, expand=True, padx=10, pady=(0,10))
        self.tree = None; self.vsb = None

    def _render_table(self, colunas, linhas):
        if self.tree: self.tree.destroy()
        if self.vsb: self.vsb.destroy()

        self.tree = tb.Treeview(self.table_frame, columns=colunas, show="headings", bootstyle="secondary")
        for col in colunas:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor="center")

        for row in linhas:
            self.tree.insert("", "end", values=row)

        self.vsb = tb.Scrollbar(self.table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=self.vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="left", fill="y")
