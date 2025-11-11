
import tkinter as tk
from tkinter import ttk

class View:
    def __init__(self, root, controller):
        self.window = root
        self.controller = controller
        self.window.geometry("760x520")
        self.window.title("Autômatos")

        self.style = ttk.Style()
        try:
            self.style.theme_use('clam')
        except:
            pass
        self.style.configure('Cinza.TFrame', background='#4F4F4F')
        self.style.configure('BrancoTexto.TLabel', background='#4F4F4F', foreground='white')

        self._criar_frame_topo()
        self._criar_frame_principal()
        self._criar_frame_rodape()

    def _criar_frame_topo(self):
        self.top_frame = ttk.Frame(self.window, height=50, style='Cinza.TFrame')
        self.top_frame.pack(fill="x", padx=1, pady=1)
        self.top_frame.pack_propagate(False)
        self.title_label = ttk.Label(self.top_frame, text="Reconhecedor de Autômatos", font=("Helvetica", 16, "bold"), style='BrancoTexto.TLabel')
        self.title_label.place(x=20, y=10)

    def _criar_frame_principal(self):
        self.main_frame = ttk.Frame(self.window)
        self.main_frame.pack(padx=10, pady=10, fill="both", expand=True)

        self.btn_scripts = ttk.Button(self.main_frame, text="Selecionar scripts (.txt)…", command=self.controller.escolher_scripts)
        self.btn_scripts.grid(row=0, column=0, sticky="w")

        self.lbl_scripts = ttk.Label(self.main_frame, text="Nenhum script selecionado")
        self.lbl_scripts.grid(row=0, column=1, sticky="w", padx=8)

        self.btn_txt = ttk.Button(self.main_frame, text="Selecionar TXT de palavras…", command=self.controller.escolher_txt)
        self.btn_txt.grid(row=1, column=0, sticky="w", pady=6)

        self.lbl_txt = ttk.Label(self.main_frame, text="Nenhum arquivo escolhido")
        self.lbl_txt.grid(row=1, column=1, sticky="w", padx=8)

        self.btn_exec = ttk.Button(self.main_frame, text="Executar", command=self.controller.executar)
        self.btn_exec.grid(row=2, column=0, sticky="w", pady=6)

        self.caixa_texto = ttk.Label(self.main_frame, text="Pronto.")
        self.caixa_texto.grid(row=3, column=0, columnspan=2, sticky="w", pady=10)

        self.tree = ttk.Treeview(self.main_frame, columns=("run_id"), show="headings", height=10)
        self.tree.heading("run_id", text="Resumo (Auto → run_id em main.db)")
        self.tree.grid(row=4, column=0, columnspan=2, sticky="nsew")
        self.main_frame.rowconfigure(4, weight=1)
        self.main_frame.columnconfigure(1, weight=1)

    def _criar_frame_rodape(self):
        self.bottom_frame = ttk.Frame(self.window, height=42, style='Cinza.TFrame')
        self.bottom_frame.pack(fill="x", padx=1, pady=1, side="bottom")
        self.bottom_frame.pack_propagate(False)

    def set_scripts(self, nomes):
        self.lbl_scripts.config(text=", ".join(nomes) if nomes else "Nenhum script selecionado")

    def set_input_txt(self, path):
        self.lbl_txt.config(text=path)

    def show_result_summary(self, resumo):
        self.tree.delete(*self.tree.get_children())
        for name, run_id in resumo:
            self.tree.insert("", "end", values=(f"{name} → run {run_id}",))
        self.caixa_texto.config(text="Execução concluída. Resultados gravados.")
