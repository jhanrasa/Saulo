
import tkinter as tk
from tkinter import filedialog, messagebox
from views.view import View
from models.model import Model

class Controller:
    def __init__(self, root):
        self.view = View(root, self)
        self.model = Model(self)
        self.scripts = []
        self.input_txt = None

    def escolher_scripts(self):
        paths = filedialog.askopenfilenames(
            title="Selecione scripts de autômatos (.txt)",
            filetypes=[("Automaton (.txt)", "*.txt"), ("JSON (opcional)", "*.json")]
        )
        if not paths:
            return
        try:
            nomes = self.model.carregar_scripts(paths)
        except Exception as e:
            messagebox.showerror("Erro ao carregar scripts", str(e))
            return
        self.scripts = list(paths)
        self.view.set_scripts(nomes)

    def escolher_txt(self):
        path = filedialog.askopenfilename(
            title="Selecione o arquivo .txt com palavras (1 por linha)",
            filetypes=[("Texto", "*.txt")]
        )
        if not path:
            return
        self.input_txt = path
        self.view.set_input_txt(path)

    def executar(self):
        if not self.scripts:
            messagebox.showwarning("Aviso", "Selecione ao menos um script de autômato.")
            return
        if not self.input_txt:
            messagebox.showwarning("Aviso", "Selecione um arquivo .txt com palavras.")
            return
        try:
            resumo = self.model.rodar(self.input_txt)
        except Exception as e:
            messagebox.showerror("Erro na execução", str(e))
            return
        self.view.show_result_summary(resumo)

    # callbacks de exemplo/legado
    def acao_botao_1(self):
        x = self.model.acessar_bd("Botão 1 acionado")
        self.view.caixa_texto.config(text=x)

    def acao_botao_2(self):
        self.view.caixa_texto.config(text=self.model.acessar_bd("Botão 2 acionado"))
