import math
import os
import re
import ttkbootstrap as tb
import tkinter as tk
from ttkbootstrap.constants import *
from tkinter import simpledialog, messagebox

# ---------------- helpers ----------------

def slugify(s: str) -> str:
    s = s.lower()
    s = re.sub(r"[^a-z0-9_-]+", "-", s)
    s = re.sub(r"-{2,}", "-", s).strip("-")
    return s or "automato"

# ---------------- diálogo de símbolos ----------------

class SymbolsDialog(tb.Toplevel):
    """
    Dialog para cadastrar símbolos da transição.
    - Campo de texto onde o usuário pode digitar:
        "0,1"  ou  "0 1"  ou  em linhas separadas
    - Mostra uma listinha dos símbolos atuais (somente leitura)
    Retorna set de símbolos via callback on_ok(simbolos:set[str])
    """
    def __init__(self, master, existentes):
        super().__init__(master)
        self.title("Símbolos")
        self.geometry("360x280")
        self.existent = sorted(set(existentes or []))
        self.result = None

        frm = tb.Frame(self, padding=10)
        frm.pack(fill=BOTH, expand=True)

        tb.Label(frm, text="Símbolos (separe por vírgula, espaço ou quebre linha).\nUse '?' para transição vazia (se desejar).",
                 bootstyle="secondary").pack(anchor="w", pady=(0,6))

        self.txt = tk.Text(frm, height=5, wrap="word")
        self.txt.pack(fill=X, pady=(0,10))

        tb.Label(frm, text="Símbolos reconhecidos:", font=("Segoe UI", 10, "bold")).pack(anchor="w")

        self.listbox = tk.Listbox(frm, height=6)
        self.listbox.pack(fill=BOTH, expand=True, pady=(2,10))
        for s in self.existent:
            self.listbox.insert("end", s)

        btns = tb.Frame(frm)
        btns.pack(fill=X)
        tb.Button(btns, text="OK", bootstyle="success", command=self._ok).pack(side=LEFT, padx=5)
        tb.Button(btns, text="Cancelar", bootstyle="danger-outline", command=self.destroy).pack(side=RIGHT, padx=5)

    def _ok(self):
        raw = self.txt.get("1.0", "end").strip()
        parts = re.split(r"[\s,;]+", raw) if raw else []
        parts = [p for p in parts if p != ""]
        self.result = set(parts)
        self.destroy()

# ---------------- editor principal ----------------

class EdgeEditDialog(tb.Toplevel):
    """
    Editor de conexão (src -> dst).
    - Mostra/remover símbolos atuais
    - Permite adicionar novos
    - Botão de excluir a conexão inteira
    Retorno:
      self.result = set(...)   -> nova lista de símbolos
      self.delete_edge = True  -> apagar completamente
    """
    def __init__(self, master, src, dst, symbols):
        super().__init__(master)
        self.title(f"Editar conexão: {src} → {dst}")
        self.geometry("360x350")
        self.delete_edge = False
        self.result = None

        frm = tb.Frame(self, padding=10)
        frm.pack(fill=tk.BOTH, expand=True)

        tb.Label(frm, text=f"Conexão: {src}  →  {dst}",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0,6))

        # lista
        self.listbox = tk.Listbox(frm, height=10, exportselection=False)
        self.listbox.pack(fill=tk.BOTH, expand=True)
        for s in sorted(symbols):
            self.listbox.insert("end", s)

        # adicionar
        row = tb.Frame(frm); row.pack(fill=tk.X, pady=8)
        self.sym_var = tk.StringVar()
        tb.Entry(row, textvariable=self.sym_var).pack(side=tk.LEFT, fill=tk.X, expand=True)
        tb.Button(row, text="Adicionar", bootstyle="secondary",
                  command=self._add).pack(side=tk.LEFT, padx=6)

        # botões
        btns = tb.Frame(frm); btns.pack(fill=tk.X, pady=(4,0))
        tb.Button(btns, text="Remover selecionado",
                  bootstyle="warning",
                  command=self._remove).pack(side=tk.LEFT)
        tb.Button(btns, text="Excluir conexão",
                  bootstyle="danger",
                  command=self._delete_edge).pack(side=tk.RIGHT)

        okrow = tb.Frame(frm); okrow.pack(fill=tk.X, pady=(8,0))
        tb.Button(okrow, text="OK", bootstyle="success",
                  command=self._ok).pack(side=tk.RIGHT, padx=6)
        tb.Button(okrow, text="Cancelar", bootstyle="secondary",
                  command=self.destroy).pack(side=tk.RIGHT)

    def _add(self):
        txt = self.sym_var.get().strip()
        if not txt:
            return
        parts = [p for p in re.split(r"[\s,;]+", txt) if p]
        for p in parts:
            # evitar duplicados
            items = self.listbox.get(0, "end")
            if p not in items:
                self.listbox.insert("end", p)
        self.sym_var.set("")

    def _remove(self):
        sel = list(self.listbox.curselection())
        sel.reverse()
        for i in sel:
            self.listbox.delete(i)

    def _delete_edge(self):
        self.delete_edge = True
        self.destroy()

    def _ok(self):
        self.result = set(self.listbox.get(0, "end"))
        self.destroy()

class DFAGraphEditor(tb.Toplevel):
    """
    Editor visual interativo de DFA.
    Recursos:
      - Botões *toggle* (adicionar estado, criar conexão)
      - Clique direito sobre estado abre menu: Inicial/Final (toggle), Renomear…, Deletar
      - Arrastar estados com o mouse
      - Seleção de aresta por clique; Delete (teclado) remove estado/aresta
      - Indicador de inicial = triângulo azul acima do estado
      - Salva no formato TXT do projeto
    """
    RADIUS = 22

    def __init__(self, master, on_save):
        super().__init__(master)
        self.title("Editor de Autômato (DFA)")
        self.geometry("1000x640")
        self.on_save = on_save

        # dados do autômato
        self.states: list[str] = []       # ["q0", "q1", ...]
        self.accepting: set[str] = set()
        self.start: str | None = None     # <- começa SEM estado inicial
        self.alphabet: set[str] = set()
        # delta[src][symbol] = dst
        self.delta: dict[str, dict[str, str]] = {}

        # UI/state
        self._node_positions: dict[str, tuple[float, float]] = {}
        self._edge_labels: dict[tuple[str, str], set[str]] = {}
        self._selected = None    # ("node", q) ou ("edge", (src, dst, symbols:set))
        self._counter = 0        # para nomear q0, q1, ...
        self._mode = None        # None | "add_node" | "add_edge"
        self._edge_src = None    # quando em modo criar conexão
        self._drag_node = None
        self._drag_off = (0, 0)

        self._build_ui()
        self._redraw()

        # atalhos
        self.bind("<Delete>", self._key_delete)
        self.canvas.bind("<Button-1>", self._on_left_click)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
    # -------- UI --------

    def _build_ui(self):
        top = tb.Frame(self, padding=8)
        top.pack(fill=X)

        # ====== Campo para escolher o tipo do autômato (dfa/nfa) ======
        self.tipo_var = tk.StringVar(value="dfa")
        tb.Label(top, text="Tipo:", bootstyle="secondary").pack(side=LEFT, padx=(10,4))
        tb.Combobox(
            top, textvariable=self.tipo_var,
            values=["dfa", "nfa"], width=7,
            state="readonly"
        ).pack(side=LEFT)
        # ===============================================================

        # toggles
        self.btn_add = tb.Button(top, text="Adicionar estado (toggle)",
                                bootstyle="secondary", command=self._toggle_add_state)
        self.btn_add.pack(side=LEFT, padx=4)

        self.btn_edge = tb.Button(top, text="Criar conexão (toggle)",
                                bootstyle="secondary", command=self._toggle_add_edge)
        self.btn_edge.pack(side=LEFT, padx=4)

        tb.Button(top, text="Salvar…", bootstyle="success", command=self._save_file)\
            .pack(side=RIGHT, padx=4)
        tb.Button(top, text="Cancelar", bootstyle="secondary", command=self.destroy)\
            .pack(side=RIGHT, padx=4)

        self.canvas = tk.Canvas(self, bg="#202225")
        self.canvas.pack(fill=BOTH, expand=True, padx=8, pady=8)


    def _set_mode(self, mode):
        # alterna; clicar de novo desativa
        if self._mode == mode:
            self._mode = None
        else:
            self._mode = mode

        # feedback visual nos botões
        self.btn_add.configure(bootstyle=("primary" if self._mode == "add_node" else "secondary"))
        self.btn_edge.configure(bootstyle=("primary" if self._mode == "add_edge" else "secondary"))

        # reset de seleção de origem em modo edge
        if self._mode != "add_edge":
            self._edge_src = None
        self._redraw()

    def _toggle_add_state(self):
        self._set_mode("add_node")

    def _toggle_add_edge(self):
        self._set_mode("add_edge")

    # -------- Dados --------

    def _ensure_state(self, q):
        if q not in self.states:
            self.states.append(q)
            self.delta[q] = {}
        if q not in self._node_positions:
            self._node_positions[q] = (100 + 56*len(self.states), 120 + 40*(len(self.states) % 4))

    def _new_state_at(self, x, y):
        q = f"q{self._counter}"
        self._counter += 1
        self._ensure_state(q)
        self._node_positions[q] = (x, y)
        self._redraw()

    # -------- Eventos do Canvas --------

    def _on_left_click(self, ev):
        x, y = ev.x, ev.y

        if self._mode == "add_node":
            self._new_state_at(x, y)
            return

        hit_node = self._hit_node(x, y)
        hit_edge = None if hit_node else self._edge_hit(x, y)

        if self._mode == "add_edge":
            if hit_node:
                if self._edge_src is None:
                    self._edge_src = hit_node
                    self._selected = ("node", hit_node)
                    self._redraw()
                else:
                    src = self._edge_src
                    dst = hit_node
                    self._edge_src = None
                    self._selected = None
                    self._ask_symbols_and_create(src, dst)
                return
            # clique fora cancela seleção da origem
            self._edge_src = None
            self._selected = None
            self._redraw()
            return

        # modo normal: seleção e arraste
        if hit_node:
            self._selected = ("node", hit_node)
            # começa arraste
            self._drag_node = hit_node
            nx, ny = self._node_positions[hit_node]
            self._drag_off = (x - nx, y - ny)
            self._redraw()
            return

        if hit_edge:
            self._selected = ("edge", hit_edge)
            self._redraw()
            return

        self._selected = None
        self._redraw()

    def _on_drag(self, ev):
        if self._drag_node and self._mode is None:
            x, y = ev.x - self._drag_off[0], ev.y - self._drag_off[1]
            self._node_positions[self._drag_node] = (x, y)
            self._redraw()

    def _on_release(self, _ev):
        self._drag_node = None

    def _on_right_click(self, ev):
        q = self._hit_node(ev.x, ev.y)
        if not q:
            return
        self._selected = ("node", q)
        self._show_node_menu(ev.x_root, ev.y_root, q)
        self._redraw()

    # -------- Menu de contexto --------

    def _show_node_menu(self, xr, yr, q):
        menu = tk.Menu(self, tearoff=0)
        # Inicial (toggle)
        is_start = (self.start == q)
        menu.add_checkbutton(label="Inicial", onvalue=True, offvalue=False,
                             variable=tk.BooleanVar(value=is_start),
                             command=lambda: self._toggle_start(q))
        # Final (toggle)
        is_final = (q in self.accepting)
        menu.add_checkbutton(label="Final", onvalue=True, offvalue=False,
                             variable=tk.BooleanVar(value=is_final),
                             command=lambda: self._toggle_accepting(q))
        # Renomear
        menu.add_command(label="Renomear…", command=lambda: self._rename_state(q))
        # Deletar
        menu.add_separator()
        menu.add_command(label="Deletar estado", command=lambda: self._delete_state(q))
        try:
            menu.tk_popup(xr, yr)
        finally:
            menu.grab_release()

    def _rename_state(self, q):
        novo = simpledialog.askstring("Renomear estado", "Novo rótulo:", initialvalue=q, parent=self)
        if not novo or novo == q:
            return
        if novo in self.states:
            messagebox.showerror("Erro", "Já existe um estado com esse nome.")
            return
        # atualizar estruturas
        idx = self.states.index(q)
        self.states[idx] = novo
        self._node_positions[novo] = self._node_positions.pop(q)
        if q in self.accepting:
            self.accepting.remove(q); self.accepting.add(novo)
        if self.start == q:
            self.start = novo
        # delta: renomear chave src
        if q in self.delta:
            self.delta[novo] = self.delta.pop(q)
        # delta: destinos
        for s in list(self.delta.keys()):
            for a, d in list(self.delta[s].items()):
                if d == q:
                    self.delta[s][a] = novo
        # seleção
        if self._selected and self._selected[0] == "node" and self._selected[1] == q:
            self._selected = ("node", novo)
        self._redraw()

    # -------- Toggle inicial/final --------

    def _toggle_start(self, q):
        # se já é inicial -> desmarca
        if self.start == q:
            self.start = None
        else:
            self.start = q
        self._redraw()

    def _toggle_accepting(self, q):
        if q in self.accepting:
            self.accepting.remove(q)
        else:
            self.accepting.add(q)
        self._redraw()

    # -------- criação de aresta --------

    def _ask_symbols_and_create(self, src, dst):
        dlg = SymbolsDialog(self, existentes=sorted(self.alphabet))
        self.wait_window(dlg)
        if dlg.result is None:
            return
        if src not in self.delta:
            self.delta[src] = {}
        created = []
        for a in dlg.result:
            a = a.strip()
            if not a:
                continue
            # DFA: um destino por (src,a). Se já existe e for diferente, perguntar.
            if a in self.delta[src] and self.delta[src][a] != dst:
                resp = messagebox.askyesno(
                    "Conflito de transição",
                    f"Já existe {src},{a}->{self.delta[src][a]}. Substituir por {dst}?"
                )
                if not resp:
                    continue
            self.delta[src][a] = dst
            self.alphabet.add(a)
            created.append(a)
        if created:
            self._selected = ("edge", (src, dst, set(created)))
        else:
            self._selected = None
        self._redraw()

    # -------- deleção --------

    def _key_delete(self, _ev):
        # atalho teclado
        if not self._selected:
            return
        kind, obj = self._selected
        if kind == "node":
            self._delete_state(obj)
        else:
            src, dst, symbols = obj
            self._delete_edge(src, dst, symbols)

    def _delete_state(self, q):
        if q not in self.states:
            return
        # remove das coleções
        self.states.remove(q)
        self.accepting.discard(q)
        if self.start == q:
            self.start = None
        self._node_positions.pop(q, None)
        # remove como origem/destino
        if q in self.delta:
            del self.delta[q]
        for s in list(self.delta.keys()):
            for a in list(self.delta[s].keys()):
                if self.delta[s][a] == q:
                    del self.delta[s][a]
            if not self.delta[s]:
                del self.delta[s]
        # limpa símbolos órfãos
        for a in list(self.alphabet):
            if all(a not in self.delta.get(s, {}) for s in self.states):
                self.alphabet.remove(a)
        self._selected = None
        self._redraw()

    def _delete_edge(self, src, dst, symbols):
        changed = False
        for a in list(symbols):
            if src in self.delta and a in self.delta[src] and self.delta[src][a] == dst:
                del self.delta[src][a]
                changed = True
            # limpa símbolos órfãos
            if all(a not in self.delta.get(s, {}) for s in self.states):
                self.alphabet.discard(a)
        if changed:
            if not self.delta.get(src):
                self.delta.pop(src, None)
        self._selected = None
        self._redraw()

    # -------- hit-testing --------

    def _hit_node(self, x, y):
        for q, (nx, ny) in self._node_positions.items():
            if math.hypot(x-nx, y-ny) <= self.RADIUS:
                return q
        return None

    def _edge_hit(self, x, y):
        """heurística: aprox. da distância ao segmento; loop próprio simplificado."""
        best = None
        best_d = 16
        for (src, dst), labels in self._edge_labels.items():
            x1, y1 = self._node_positions[src]
            x2, y2 = self._node_positions[dst]
            if abs(x1-x2) < 1e-6 and abs(y1-y2) < 1e-6:
                # laço próprio: focal acima do nó
                cx, cy = x1, y1 - 2*self.RADIUS
                if math.hypot(x-cx, y-cy) < 18:
                    return (src, dst, set(labels))
                continue
            vx, vy = x2-x1, y2-y1
            wx, wy = x-x1, y-y1
            L2 = vx*vx + vy*vy
            t = max(0, min(1, (vx*wx + vy*wy)/L2))
            px, py = x1 + t*vx, y1 + t*vy
            d = math.hypot(x-px, y-py)
            if d < best_d:
                best_d = d
                best = (src, dst, set(labels))
        return best

    # -------- desenho --------

    def _build_edge_labels(self):
        self._edge_labels = {}
        for src, trans in self.delta.items():
            for a, dst in trans.items():
                self._edge_labels.setdefault((src, dst), set()).add(a)

    def _redraw(self):
        self.canvas.delete("all")
        self._build_edge_labels()

        # desenha arestas
        for (src, dst), syms in self._edge_labels.items():
            x1, y1 = self._node_positions.get(src, (0, 0))
            x2, y2 = self._node_positions.get(dst, (0, 0))
            self._draw_edge(x1, y1, x2, y2, ", ".join(sorted(syms)))

        # desenha nós
        for q, (x, y) in self._node_positions.items():
            self._draw_node(q, x, y)

        # triângulo de inicial
        if self.start in self._node_positions:
            x, y = self._node_positions[self.start]
            self._draw_initial_triangle(x, y)

        # realce seleção
        if self._selected:
            kind, obj = self._selected
            if kind == "node":
                q = obj
                x, y = self._node_positions[q]
                self.canvas.create_oval(
                    x-self.RADIUS-4, y-self.RADIUS-4, x+self.RADIUS+4, y+self.RADIUS+4,
                    outline="#2b7cff", width=3
                )
            else:
                src, dst, _ = obj
                self._highlight_edge(src, dst)

        # dica visual do modo
        if self._mode == "add_node":
            self.canvas.create_text(10, 10, text="[Modo] Adicionar estado",
                                    anchor="nw", fill="#9ecbff")
        elif self._mode == "add_edge":
            msg = "[Modo] Criar conexão"
            if self._edge_src:
                msg += f" — origem: {self._edge_src}"
            self.canvas.create_text(10, 10, text=msg, anchor="nw", fill="#9ecbff")

    def _draw_node(self, name, x, y):
        r = self.RADIUS
        self.canvas.create_oval(x-r, y-r, x+r, y+r, fill="#f5f5f5", outline="#aaaaaa", width=2)
        if name in self.accepting:
            self.canvas.create_oval(x-r+6, y-r+6, x+r-6, y+r-6, outline="#aaaaaa", width=2)
        self.canvas.create_text(x, y, text=name, font=("Segoe UI", 10), fill="#111")

    def _draw_edge(self, x1, y1, x2, y2, label):
        # AUTO LOOP
        if abs(x1 - x2) < 1e-6 and abs(y1 - y2) < 1e-6:
            r = self.RADIUS
            self.canvas.create_arc(
                x1 - 2*r, y1 - 2*r, x1 + 2*r, y1 + 2*r,
                style=tk.ARC, start=210, extent=320,
                width=2, outline="#9aa0a6"
            )
            self.canvas.create_text(x1 - 2*r, y1 - 2*r, text=label,
                                    font=("Segoe UI", 9), fill="#c2c7d0")
            return

        # -----------------------------------------------
        # DETECTAR SE EXISTE A ARESTA OPOSTA
        # (vai e volta: q1->q2 E q2->q1)
        # -----------------------------------------------
        has_reverse = ((x2, y2), (x1, y1)) in [
            ((self._node_positions[s], self._node_positions[d]))
            for (s, d) in self._edge_labels.keys()
        ]

        # -----------------------------------------------
        # SE NÃO EXISTE VOLTA -> linha reta normal
        # -----------------------------------------------
        if not has_reverse:
            dx = x2 - x1
            dy = y2 - y1
            L = math.hypot(dx, dy)
            if L == 0:
                return

            ux, uy = dx / L, dy / L
            sx = x1 + ux * self.RADIUS
            sy = y1 + uy * self.RADIUS
            ex = x2 - ux * self.RADIUS
            ey = y2 - uy * self.RADIUS

            self.canvas.create_line(sx, sy, ex, ey, width=2, arrow=tk.LAST, fill="#9aa0a6")

            # label no meio
            mx = (sx + ex) / 2
            my = (sy + ey) / 2 - 10
            self.canvas.create_text(mx, my, text=label,
                                    font=("Segoe UI", 9), fill="#c2c7d0")
            return

        # -----------------------------------------------
        # EXISTE OPOSTA -> DESENHAR CURVA
        # -----------------------------------------------

        dx = x2 - x1
        dy = y2 - y1
        L = math.hypot(dx, dy)
        if L == 0:
            return

        ux, uy = dx / L, dy / L

        # perpendicular
        px, py = -uy, ux

        # quão curvada a linha deve ser
        curvature = 35

        # ponto de controle da curva
        cx = (x1 + x2) / 2 + px * curvature
        cy = (y1 + y2) / 2 + py * curvature

        # desenhar curva (BÉZIER)
        self.canvas.create_line(
            x1, y1, cx, cy, x2, y2,
            width=2, arrow=tk.LAST,
            smooth=True, splinesteps=36,
            fill="#9aa0a6"
        )

        # label na curva
        self.canvas.create_text(cx, cy - 10, text=label,
                                font=("Segoe UI", 9), fill="#c2c7d0")


    def _highlight_edge(self, src, dst):
        x1, y1 = self._node_positions[src]
        x2, y2 = self._node_positions[dst]
        if abs(x1-x2) < 1e-6 and abs(y1-y2) < 1e-6:
            r = self.RADIUS
            self.canvas.create_arc(x1-2*r, y1-2*r, x1+2*r, y1+2*r,
                                   style=tk.ARC, start=210, extent=320,
                                   width=3, outline="#2b7cff")
            return
        vx, vy = x2-x1, y2-y1
        L = math.hypot(vx, vy)
        ux, uy = vx/L, vy/L
        sx, sy = x1 + ux*self.RADIUS, y1 + uy*self.RADIUS
        ex, ey = x2 - ux*self.RADIUS, y2 - uy*self.RADIUS
        self.canvas.create_line(sx, sy, ex, ey, width=3, fill="#2b7cff")

    def _draw_initial_triangle(self, x, y):
        # triângulo pequeno azul acima do estado
        side = 12
        h = side * math.sqrt(3) / 2
        p1 = (x, y - self.RADIUS - h - 4)
        p2 = (x - side/2, y - self.RADIUS - 4)
        p3 = (x + side/2, y - self.RADIUS - 4)
        self.canvas.create_polygon(*p1, *p2, *p3, fill="#2b7cff", outline="")

    # -------- salvar --------

    def _save_file(self):
        if not self.states:
            messagebox.showwarning("Aviso", "Crie ao menos um estado.")
            return

        if self.start is None:
            if not messagebox.askyesno("Sem inicial", "Nenhum estado inicial definido. Deseja salvar assim mesmo?"):
                return

        nome_interno = simpledialog.askstring("Salvar", "Nome interno do autômato:", parent=self)
        if not nome_interno:
            return

        # ✅ completa DFA antes de escrever arquivo
        self._complete_dfa()

        # monta texto no formato do projeto
        txt = []
        txt.append("TYPE: DFA")
        txt.append(f"NAME: {slugify(nome_interno)}")
        txt.append(f"ALPHABET: {','.join(sorted(self.alphabet))}")
        txt.append(f"STATES: {','.join(self.states)}")
        txt.append(f"START: {self.start or ''}")
        txt.append(f"ACCEPTING: {','.join(sorted(self.accepting)) if self.accepting else ''}")
        txt.append("TRANSITIONS:")
        for src in self.states:
            for a, dst in self.delta.get(src, {}).items():
                txt.append(f"{src},{a}->{dst}")


        os.makedirs("data/automata", exist_ok=True)
        path = os.path.join("data", "automata", f"{slugify(nome_interno)}.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(txt) + "\n")

        # callback ao controller para registrar
        try:
            self.on_save(path, nome_interno, self.tipo_var.get().lower())
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao registrar no banco: {e}")
            return

        messagebox.showinfo("Sucesso", f"Autômato salvo em:\n{path}")
        self.destroy()
    
    def _on_double_click(self, ev):
        """Duplo clique: se for uma aresta, abre editor de conexão."""
            # não edita enquanto estiver em modo de criação
        if self._mode in ("add_node", "add_edge"):
            return

        x, y = ev.x, ev.y
            # se clicou num nó, ignore (duplo clique já é usado para mover, etc.)
        if self._hit_node(x, y):
            return

        hit_edge = self._edge_hit(x, y)
        if not hit_edge:
            return

        src, dst, symbols = hit_edge
            # Coletar o SET real de símbolos dessa aresta a partir de self.delta
        current = set()
        for a, d in self.delta.get(src, {}).items():
            if d == dst:
                current.add(a)

        dlg = EdgeEditDialog(self, src, dst, current)
        self.wait_window(dlg)

        if dlg.delete_edge:
            # remover completamente a conexão src->dst (todos símbolos que apontem pra dst)
            self._delete_entire_edge(src, dst)
            self._redraw()
            return

        if dlg.result is not None:
            self._replace_edge_symbols(src, dst, dlg.result)
            self._redraw()

    def _delete_entire_edge(self, src, dst):
        """Remove todos os símbolos que levam de src a dst; limpa alfabeto órfão."""
        if src not in self.delta:
            return
        to_delete = [a for a, d in self.delta[src].items() if d == dst]
        for a in to_delete:
            del self.delta[src][a]
        if not self.delta[src]:
            del self.delta[src]
        # limpar símbolos sem uso
        for a in list(self.alphabet):
            if all(a not in self.delta.get(s, {}) for s in self.states):
                self.alphabet.discard(a)

    def _replace_edge_symbols(self, src, dst, new_symbols: set[str]):
        """
        Substitui a aresta src->dst pelos 'new_symbols':
        - apaga todos os símbolos que levam de src a destinos diferentes de dst
          para os símbolos fornecidos (garante DFA consistente)
        - remove símbolos antigos desta aresta
        - adiciona os novos
        - limpa símbolos órfãos do alfabeto
        """
        # 1) remover transições src,* que iam para dst
        for a in [a for a, d in self.delta.get(src, {}).items() if d == dst]:
            del self.delta[src][a]
        if src in self.delta and not self.delta[src]:
            del self.delta[src]

        # 2) adicionar os novos
        if new_symbols:
            self.delta.setdefault(src, {})
            for a in new_symbols:
                self.delta[src][a] = dst
                self.alphabet.add(a)

        # 3) limpar símbolos que ficaram sem uso
        for a in list(self.alphabet):
            if all(a not in self.delta.get(s, {}) for s in self.states):
                self.alphabet.discard(a)

    def _complete_dfa(self):
        """
        Completa o DFA com estado de erro (poço) q_err.
        Garante que para todo estado e todo símbolo haja transição.
        """
        if not self.alphabet:
            return  # nada a fazer

        # Nome do estado de erro
        q_err = "q_err"
        while q_err in self.states:
            q_err += "_x"

        # Adiciona o estado de erro, mas só se necessário
        add_qerr = False

        # Para cada estado, verificar símbolos faltantes
        for q in list(self.states):
            for a in self.alphabet:
                if a not in self.delta.get(q, {}):
                    # faltou transição -> criar para estado lixo
                    add_qerr = True
                    self.delta.setdefault(q, {})
                    self.delta[q][a] = q_err

        if add_qerr:
            # registrar o estado lixo
            self.states.append(q_err)
            self.delta[q_err] = {}
            for a in self.alphabet:
                self.delta[q_err][a] = q_err
