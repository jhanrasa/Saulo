import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *

from .tab_processar import ProcessarTab
from .tab_automatos import AutomatosTab
from .tab_banco import BancoTab


class MainApp:
    def __init__(self):
        self.root = tb.Window(
            title="Analisador de Autômatos",
            themename="flatly",      # tema inicial claro
            size=(1000, 600),
            resizable=(True, True),
        )

        self.style = self.root.style  # pega style da janela

        self._build_header()

        self.notebook = tb.Notebook(self.root, bootstyle="secondary")
        self.notebook.pack(fill=BOTH, expand=True, padx=10, pady=(0, 10))

        self.tab_processar = ProcessarTab(self.notebook)
        self.tab_automatos = AutomatosTab(self.notebook)
        self.tab_banco = BancoTab(self.notebook)

        self.notebook.add(self.tab_processar.frame, text="Processar Texto")
        self.notebook.add(self.tab_automatos.frame, text="Gerenciar Autômatos")
        self.notebook.add(self.tab_banco.frame, text="Banco de Dados")

    def _build_header(self):
        header = tb.Frame(self.root)
        header.pack(fill=X, padx=10, pady=10)

        title_label = tb.Label(
            header,
            text="Analisador de Autômatos",
            font=("Segoe UI", 16, "bold")
        )
        title_label.pack(side=LEFT)

        spacer = tb.Frame(header)
        spacer.pack(side=LEFT, fill=X, expand=True)

        self.dark_mode_var = tk.BooleanVar(value=False)

        self.theme_switch = tb.Checkbutton(
            header,
            text="Tema escuro",
            bootstyle="secondary",
            variable=self.dark_mode_var,
            command=self._toggle_theme
        )
        self.theme_switch.pack(side=RIGHT)

    def _toggle_theme(self):
        if self.dark_mode_var.get():
            self.style.theme_use("darkly")
        else:
            self.style.theme_use("flatly")

    def run(self):
        self.root.mainloop()