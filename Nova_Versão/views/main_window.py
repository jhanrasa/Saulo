# views/main_window.py
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from .tab_processar import ProcessarTab
from .tab_automatos import AutomatosTab
from .tab_banco import BancoTab

class MainApp:
    def __init__(self):
        self.root = tb.Window(title="Analisador de Autômatos", themename="flatly", size=(1000, 600), resizable=(True, True))
        self.style = self.root.style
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
        header = tb.Frame(self.root); header.pack(fill=X, padx=10, pady=10)
        tb.Label(header, text="Analisador de Autômatos", font=("Segoe UI", 16, "bold")).pack(side=LEFT)
        spacer = tb.Frame(header); spacer.pack(side=LEFT, fill=X, expand=True)

        self.dark_mode_var = tb.BooleanVar(value=False)
        tb.Checkbutton(header, text="Tema escuro", bootstyle="secondary", variable=self.dark_mode_var,
                       command=self._toggle_theme).pack(side=RIGHT)

    def _toggle_theme(self):
        self.style.theme_use("darkly" if self.dark_mode_var.get() else "flatly")

    def run(self):
        self.root.mainloop()
