# views/tab_automatos.py
import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import filedialog

class AutomatosTab:
    def __init__(self, parent_notebook):
        self.frame = tb.Frame(parent_notebook)

        top = tb.Frame(self.frame); top.pack(fill=X, padx=10, pady=(10,5))
        tb.Label(top, text="Autômatos Registrados", font=("Segoe UI", 12, "bold")).pack(side=LEFT)

        self.btn_refresh = tb.Button(top, text="Atualizar", bootstyle="info-outline", command=self._refresh_placeholder)
        self.btn_refresh.pack(side=RIGHT, padx=5)

        self.btn_visualizar = tb.Button(top, text="Visualizar", bootstyle="secondary", command=self._vis_placeholder)
        self.btn_visualizar.pack(side=RIGHT, padx=5)

        self.btn_criar_novo = tb.Button(top, text="Criar Novo…", bootstyle="secondary", command=self._criar_novo_placeholder)
        self.btn_criar_novo.pack(side=RIGHT, padx=5)

        self.btn_add_from_file = tb.Button(top, text="Adicionar Autômato…", bootstyle="primary",
                                           command=self._add_from_file_placeholder)
        self.btn_add_from_file.pack(side=RIGHT, padx=5)

        table = tb.Frame(self.frame); table.pack(fill=BOTH, expand=True, padx=10, pady=(0,10))
        cols = ("id","nome","caminho","tipo","criado_em")
        self.tree = tb.Treeview(table, columns=cols, show="headings", bootstyle="secondary")
        for c, txt, w, anc in [
            ("id","ID",60,CENTER),("nome","Nome",180,W),("caminho","Caminho",360,W),
            ("tipo","Tipo",80,CENTER),("criado_em","Criado em",160,CENTER)
        ]:
            self.tree.heading(c, text=txt); self.tree.column(c, width=w, anchor=anc)
        vsb = tb.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side=LEFT, fill=BOTH, expand=True); vsb.pack(side=LEFT, fill=Y)

    # placeholders (seguros se controller ainda não conectou)
    def _refresh_placeholder(self): self.tree.insert("", "end", values=("-", "[atualizar] controller faz", "-", "-", "-"))
    def _vis_placeholder(self): self.tree.insert("", "end", values=("-", "[visualizar] controller faz", "-", "-", "-"))

    def _add_from_file_placeholder(self):
        path = filedialog.askopenfilename(
            title="Selecione arquivo do autômato (.txt ou .json)",
            initialdir="data/automata",
            filetypes=[("Text/JSON", "*.txt *.json"), ("All files", "*.*")]
        )
        if not path: return
        self._open_register_dialog(path)

    def _criar_novo_placeholder(self):
        self.tree.insert("", "end", values=("-", "[criar novo] controller abre diálogo", "-", "-", "-"))

    def _open_register_dialog(self, caminho):
        dialog = tb.Toplevel(self.frame); dialog.title("Registrar Autômato"); dialog.geometry("420x260")
        frm = tb.Frame(dialog, padding=15); frm.pack(fill=BOTH, expand=True)
        tb.Label(frm, text="Nome interno:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        nome_var = tk.StringVar(value=""); tb.Entry(frm, textvariable=nome_var).pack(fill=X, pady=(0,10))
        tb.Label(frm, text="Tipo (AFD/AFN/etc):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tipo_var = tk.StringVar(value="AFD")
        tb.Combobox(frm, textvariable=tipo_var, values=["AFD","AFN","Outro"], state="readonly").pack(fill=X, pady=(0,10))
        tb.Label(frm, text="Caminho:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tb.Label(frm, text=caminho, wraplength=380).pack(anchor="w", pady=(0,10))
        btn_row = tb.Frame(frm); btn_row.pack(fill=X, pady=10)
        tb.Button(btn_row, text="Salvar", bootstyle="success", command=dialog.destroy).pack(side=LEFT, padx=5)
        tb.Button(btn_row, text="Cancelar", bootstyle="danger-outline", command=dialog.destroy).pack(side=RIGHT, padx=5)
