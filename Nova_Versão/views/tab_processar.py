# views/tab_processar.py
import tkinter as tk
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from tkinter import filedialog


class ProcessarTab:
    def __init__(self, parent_notebook):
        self.frame = tb.Frame(parent_notebook)

        # ESQUERDA (entradas)
        left = tb.Labelframe(self.frame, text="Entrada de Dados", bootstyle="info", padding=15)
        left.pack(side=LEFT, fill=Y, padx=10, pady=10)

        tb.Label(left, text="Autômatos disponíveis (selecione um ou mais):", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.list_automatos = tk.Listbox(left, selectmode="extended", height=8, exportselection=False)
        self.list_automatos.pack(fill=X, pady=(0, 5))

        self.btn_add_automato = tb.Button(left, text="Carregar Autômato (.txt/.json)", bootstyle="primary",
                                          command=self._callback_add_automato_placeholder)
        self.btn_add_automato.pack(fill=X, pady=(0, 15))

        words_frame = tb.Frame(left)
        words_frame.pack(fill=X, pady=(10, 5))
        tb.Label(words_frame, text="Lista de Palavras pronta:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.combo_palavras = tb.Combobox(words_frame, values=[], state="readonly", width=40)
        self.combo_palavras.pack(fill=X, pady=(0, 5))
        self.btn_load_palavras = tb.Button(words_frame, text="Carregar arquivo de palavras (.txt)",
                                           bootstyle="secondary-outline", command=self._select_palavras_file)
        self.btn_load_palavras.pack(fill=X)

        self.btn_executar = tb.Button(left, text="Executar / Analisar", bootstyle="success",
                                      command=self._executar_callback_placeholder, width=25)
        self.btn_executar.pack(fill=X, pady=(20, 0))

        # DIREITA (resultado)
        right = tb.Labelframe(self.frame, text="Resultado", bootstyle="secondary", padding=10)
        right.pack(side=LEFT, fill=BOTH, expand=True, padx=(0, 10), pady=10)
        self.txt_resultado = tk.Text(right, height=15, wrap="word")
        self.txt_resultado.pack(fill=BOTH, expand=True)

        self.path_palavras_manual = None

    # placeholders (o controller substitui)
    def _callback_add_automato_placeholder(self):
        self._append_result("[ADD_AUTOMATO] placeholder.\n")

    def _executar_callback_placeholder(self):
        self._append_result("[EXECUTAR] placeholder.\n")

    # helpers de view
    def _select_palavras_file(self):
        path = filedialog.askopenfilename(title="Selecione um arquivo de palavras",
                                          filetypes=[("Text files", "*.txt"), ("All files", "*.*")])
        if path:
            self.path_palavras_manual = path
            self._append_result(f"[INFO] Lista de palavras manual selecionada:\n{path}\n")

    def _append_result(self, text):
        self.txt_resultado.insert("end", text + "\n")
        self.txt_resultado.see("end")
