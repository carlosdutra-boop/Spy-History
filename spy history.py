import os
import random
import unicodedata
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox

try:  # Pillow é opcional (pip install pillow): ajusta as imagens à tela
    from PIL import Image, ImageTk
    TEM_PILLOW = True
except ImportError:
    TEM_PILLOW = False

# ========================================================
# ⚙️ CONFIGURAÇÕES DO JOGO
# ========================================================
MIN_JOGADORES, MAX_JOGADORES = 3, 5
OPCOES_TEMPO = [2, 3, 5]  # tempo da rodada, em minutos

TEMAS = [  # (tema, dica do impostor = ano/período)
    ("Egito Antigo", "3100 a.C. a 30 a.C."),
    ("Roma Antiga", "753 a.C. a 476 d.C."),
    ("Revolução Francesa", "1789 a 1799"),
    ("Segunda Guerra Mundial", "1939 a 1945"),
    ("Descobrimento do Brasil", "22 de abril de 1500"),
    ("Idade Média", "476 a 1453"),
    ("Grécia Antiga", "aproximadamente 800 a.C. a 146 a.C."),
    ("Revolução Industrial", "aproximadamente 1760 a 1840"),
    ("Guerra Fria", "1947 a 1991"),
    ("Império Asteca", "1428 a 1521"),
    ("Independência do Brasil", "7 de setembro de 1822"),
    ("Renascimento", "aproximadamente 1300 a 1600"),
    ("Vikings", "793 a 1066"),
    ("Queda do Muro de Berlim", "9 de novembro de 1989"),
    ("Era Vargas", "1930 a 1945"),
    ("Civilização Maia", "aproximadamente 1500 a.C. a 1530 d.C."),
]

# Cores do menu e do cadastro
COR_FUNDO, COR_TEXTO = "#1a1a1a", "White"

# ========================================================
# 🎨 TELA DO JOGO (textos soltos sobre a imagem, sem caixa preta)
# ========================================================
COR_JOGO_TEXTO = "white"         # texto principal (branco)
COR_JOGO_APOIO = "#ffe3f1"       # texto de apoio (branco rosado, mais discreto)
COR_PERIGO = "#ffe24a"           # alertas (impostor, tempo acabando): amarelo
COR_SOMBRA_TEXTO = "#6a1148"     # sombra atrás das letras (ajuda a ler sobre as estrelas)
COR_FUNDO_JOGO = "#c83c8c"       # fundo usado se a imagem não for encontrada
COR_BOTAO = "white"              # fundo do botão
COR_BOTAO_BORDA = "black"        # borda e texto do botão
COR_BOTAO_HOVER = "#ffe24a"      # cor do botão quando o mouse passa por cima
COR_BOTAO_SOMBRA = "#7a1f55"     # sombra do botão

FATOR_LETRAS = 1.10   # tamanho das letras do jogo (1.0 = original; 1.1 = 10% maior)
TEXTO_X = 0.50        # centro horizontal dos textos/botões (0 = esquerda, 1 = direita)
TEXTO_Y = 0.20        # altura onde o conteúdo começa (0 = topo, 1 = base)

DEBUG = False  # True = mostra no terminal a posição (proporção) de cada clique

# Botões invisíveis: (esquerda, topo, direita, baixo) em PROPORÇÃO da janela
BOTAO_JOGAR_MENU = (0.67, 0.39, 1.00, 0.65)
BOTAO_REGRAS_MENU = (0.67, 0.71, 1.00, 0.96)
BOTAO_INICIAR = (0.72, 0.86, 1.00, 1.00)
BOTAO_VOLTAR_CADASTRO = (0.05, 0.89, 0.17, 1.00)
BOTAO_VOLTAR_REGRAS = (0.00, 0.87, 0.11, 1.00)

BASE_LARGURA, BASE_ALTURA = 1920, 1080   # tamanho em que as imagens foram feitas
LARGURA, ALTURA, ESCALA = BASE_LARGURA, BASE_ALTURA, 1.0  # ajustados ao iniciar
PASTA = os.path.dirname(os.path.abspath(__file__))


# ================= FUNÇÕES AUXILIARES =================
def normalizar(texto):
    """Minúsculo e sem acentos."""
    texto = unicodedata.normalize("NFD", texto.lower().strip())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def dentro_da_area(event, area):
    """True se o mouse está dentro da área (proporção da janela)."""
    w, h = event.widget.winfo_width(), event.widget.winfo_height()
    if w <= 1 or h <= 1:
        return False
    x1, y1, x2, y2 = area
    return x1 <= event.x / w <= x2 and y1 <= event.y / h <= y2


def mostrar_posicao(nome, event):
    """Ajuda a calibrar os botões (só com DEBUG = True)."""
    w, h = event.widget.winfo_width(), event.widget.winfo_height()
    if DEBUG and w > 1 and h > 1:
        print(f"{nome}: {event.x / w:.2f}, {event.y / h:.2f}")


def fonte(tamanho, estilo=""):
    """Helvetica ajustada ao tamanho da tela."""
    t = max(8, int(tamanho * ESCALA))
    return ("Helvetica", t, estilo) if estilo else ("Helvetica", t)


def retangulo_arredondado(canvas, x1, y1, x2, y2, r, **kw):
    """Desenha um retângulo de cantos arredondados (ou uma pílula) no canvas."""
    pontos = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
              x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
              x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pontos, smooth=True, **kw)


# ================= PARTE 1 — MODELO (LÓGICA) =================
class Tema:
    """Um tema histórico: nome e dica (ano/período) dada ao impostor."""

    def __init__(self, nome, dica):
        self.nome = nome
        self.dica = dica


class Jogador:
    """Um jogador, com nome e pontuação."""

    def __init__(self, nome):
        self.nome = nome
        self.pontos = 0

    def adicionar_pontos(self, quantidade):
        self.pontos += quantidade

    def __str__(self):
        return self.nome


class BancoDeTemas:
    """Guarda os temas (composição com Tema) e sorteia sem repetir até acabarem."""

    def __init__(self, lista_de_temas):
        self.temas = [Tema(nome, dica) for nome, dica in lista_de_temas]
        self.usados = []

    def sortear(self):
        disponiveis = [t for t in self.temas if t not in self.usados]
        if not disponiveis:  # todos já foram usados: recomeça
            self.usados, disponiveis = [], self.temas[:]
        escolhido = random.choice(disponiveis)
        self.usados.append(escolhido)
        return escolhido


class Jogo:
    """Regras da partida: sorteios, votação, palpite e pontuação.
    Agrega Jogador, é dono do BancoDeTemas e se associa a Tema/Jogador."""

    def __init__(self, jogadores):
        self.jogadores = jogadores
        self.banco = BancoDeTemas(TEMAS)
        self.tema = self.impostor = self.acusado = None
        self.votos = {}  # {eleitor: candidato}

    def nova_partida(self):
        """Sorteia tema e impostor (o impostor nunca repete da partida anterior)."""
        self.tema = self.banco.sortear()
        candidatos = [j for j in self.jogadores if j is not self.impostor] or self.jogadores
        self.impostor = random.choice(candidatos)
        self.votos, self.acusado = {}, None

    def sortear_primeiro(self):
        """Sorteia quem começa falando."""
        return random.choice(self.jogadores)

    def registrar_voto(self, eleitor, candidato):
        self.votos[eleitor] = candidato

    def apurar_votos(self):
        """Conta os votos e define o acusado (None se empate)."""
        contagem = {j: 0 for j in self.jogadores}
        for escolhido in self.votos.values():
            contagem[escolhido] += 1
        maximo = max(contagem.values())
        lideres = [j for j, c in contagem.items() if c == maximo]
        self.acusado = lideres[0] if len(lideres) == 1 else None
        return contagem

    def impostor_acertou(self, palpite_digitado):
        """Compara o palpite com o tema (ignora acentos e maiúsculas)."""
        palpite, tema = normalizar(palpite_digitado), normalizar(self.tema.nome)
        return palpite == tema or (len(palpite) >= 4 and (palpite in tema or tema in palpite))

    def finalizar_partida(self, impostor_venceu):
        """Impostor ganha 2 pontos; se perder, cada agente ganha 1."""
        if impostor_venceu:
            self.impostor.adicionar_pontos(2)
        else:
            for j in self.jogadores:
                if j is not self.impostor:
                    j.adicionar_pontos(1)

    def placar(self):
        return sorted(self.jogadores, key=lambda j: -j.pontos)


class Temporizador:
    """Cronômetro regressivo (usa o 'after' do tkinter) que avisa a tela por callbacks."""

    def __init__(self, janela, ao_atualizar, ao_terminar):
        self.janela = janela
        self.ao_atualizar = ao_atualizar   # chamada a cada segundo
        self.ao_terminar = ao_terminar     # chamada quando chega a zero
        self.segundos_restantes = 0
        self.timer_id = None

    def iniciar(self, minutos):
        self.parar()
        self.segundos_restantes = minutos * 60
        self._tick()

    def _tick(self):
        self.ao_atualizar(self.segundos_restantes)
        if self.segundos_restantes <= 0:
            self.timer_id = None
            self.ao_terminar()
            return
        self.segundos_restantes -= 1
        self.timer_id = self.janela.after(1000, self._tick)

    def parar(self):
        if self.timer_id is not None:
            self.janela.after_cancel(self.timer_id)
            self.timer_id = None

    @staticmethod
    def formatar(segundos):
        return f"{segundos // 60:02d}:{segundos % 60:02d}"


# ================= PARTE 2 — VISÃO (TELAS) =================
class Tela:
    """Classe-mãe das telas: guarda o app, a janela e carrega imagens."""

    def __init__(self, app):
        self.app = app
        self.janela = None

    def carregar_imagem(self, arquivo, descricao):
        """Carrega a imagem (ajustada à janela se houver Pillow); None se falhar."""
        caminho = os.path.join(PASTA, arquivo)
        try:
            if TEM_PILLOW:
                img = Image.open(caminho).convert("RGBA").resize((LARGURA, ALTURA), Image.LANCZOS)
                return ImageTk.PhotoImage(img)
            return tk.PhotoImage(file=caminho)
        except Exception as e:
            print(f"Erro ao carregar {descricao} ({caminho}): {e}")
            return None

    def criar_janela(self, titulo):
        janela = tk.Toplevel()
        janela.title(titulo)
        janela.geometry(f"{LARGURA}x{ALTURA}+0+0")
        janela.protocol("WM_DELETE_WINDOW", self.app.root.quit)
        return janela

    def fechar(self):
        self.janela.destroy()


class TelaMenu(Tela):
    """Tela inicial com os botões invisíveis JOGAR e REGRAS (usa a janela principal)."""

    def __init__(self, app):
        super().__init__(app)
        self.janela = app.root
        self.imagem_fundo = self.carregar_imagem(app.arquivo_fundo1, "imagem do menu")
        if self.imagem_fundo:
            self.label_fundo = tk.Label(self.janela, image=self.imagem_fundo, bd=0)
        else:
            self.janela.configure(bg=COR_FUNDO)
            self.label_fundo = tk.Label(
                self.janela, bg=COR_FUNDO, fg=COR_TEXTO, font=fonte(28, "bold"),
                text="SPY HISTORY\n\n(JOGAR.png não encontrada)\n\n"
                     "Clique à direita: JOGAR (cima) / REGRAS (baixo)")
        self.label_fundo.place(x=0, y=0, relwidth=1, relheight=1)
        self.label_fundo.bind("<Button-1>", self.detectar_clique)
        self.label_fundo.bind("<Motion>", self.detectar_movimento)

    def detectar_movimento(self, event):
        sobre = dentro_da_area(event, BOTAO_JOGAR_MENU) or dentro_da_area(event, BOTAO_REGRAS_MENU)
        self.label_fundo.config(cursor="hand2" if sobre else "")

    def detectar_clique(self, event):
        mostrar_posicao("menu", event)
        if dentro_da_area(event, BOTAO_JOGAR_MENU):
            self.app.abrir_cadastro()
        elif dentro_da_area(event, BOTAO_REGRAS_MENU):
            self.app.abrir_regras()

    def fechar(self):
        self.janela.withdraw()  # o menu só é escondido, não destruído


class TelaCadastro(Tela):
    """Tela onde se digitam os nomes dos jogadores (3 a 5)."""

    def __init__(self, app):
        super().__init__(app)
        self.janela = self.criar_janela("SPY HISTORY - CADASTRO")
        self.imagem_fundo2 = self.carregar_imagem(app.arquivo_fundo2, "a imagem de cadastro")
        if not self.imagem_fundo2:
            self.janela.configure(bg=COR_FUNDO)

        self.canvas = tk.Canvas(self.janela, highlightthickness=0, bg=COR_FUNDO)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        if self.imagem_fundo2:
            self.canvas.create_image(0, 0, image=self.imagem_fundo2, anchor="nw")

        self.entradas = []
        self.mostrar_proximo_campo()
        self.canvas.bind("<Button-1>", self.clique_cadastro)
        self.canvas.bind("<Motion>", self.movimento_cadastro)

    def clique_cadastro(self, event):
        mostrar_posicao("cadastro", event)
        if dentro_da_area(event, BOTAO_INICIAR):
            self.iniciar()
        elif dentro_da_area(event, BOTAO_VOLTAR_CADASTRO):
            self.app.voltar_ao_menu(self)

    def movimento_cadastro(self, event):
        sobre = dentro_da_area(event, BOTAO_INICIAR) or dentro_da_area(event, BOTAO_VOLTAR_CADASTRO)
        self.canvas.config(cursor="hand2" if sobre else "")

    def mostrar_proximo_campo(self):
        i = len(self.entradas)
        if i >= MAX_JOGADORES:
            return
        sx, sy = LARGURA / BASE_LARGURA, ALTURA / BASE_ALTURA

        # Posição (na base 1920x1080) - ajuste aqui se quiser mover
        centro_x = 1290          # centro horizontal da caixa (maior = mais à direita)
        y = (420 + i * 90) * sy  # 420 = altura do 1º campo, 90 = espaço entre campos
        largura_caixa = 500

        x1 = (centro_x - largura_caixa / 2) * sx
        x2 = (centro_x + largura_caixa / 2) * sx

        self.canvas.create_text(x1 - 20 * sx, y, text=f"JOGADOR {i + 1}",
                                font=fonte(22, "bold"), fill=COR_TEXTO, anchor="e")
        retangulo_arredondado(self.canvas, x1, y - 30 * sy, x2, y + 30 * sy,
                              25 * sy, fill="white", outline="")
        entrada = tk.Entry(self.janela, font=fonte(24, "bold"), justify="center",
                           bg="white", fg="black", insertbackground="black",
                           bd=0, highlightthickness=0)
        self.canvas.create_window(centro_x * sx, y, window=entrada,
                                  width=int((largura_caixa - 60) * sx), height=int(44 * sy))
        entrada.bind("<Return>", lambda e, n=i: self.proximo_jogador(n))
        entrada.focus()
        self.entradas.append(entrada)

    def proximo_jogador(self, indice):
        """ENTER abre o próximo campo se este for o último e tiver nome."""
        if indice == len(self.entradas) - 1 and self.entradas[indice].get().strip():
            self.mostrar_proximo_campo()

    def iniciar(self):
        nomes = [e.get().strip() for e in self.entradas if e.get().strip()]
        if len(nomes) < MIN_JOGADORES:
            messagebox.showwarning("SPY HISTORY", f"São necessários pelo menos {MIN_JOGADORES} jogadores!")
        elif len({normalizar(n) for n in nomes}) != len(nomes):
            messagebox.showwarning("SPY HISTORY", "Dois jogadores estão com o mesmo nome!")
        else:
            self.app.iniciar_jogo(nomes)


class TelaRegras(Tela):
    """Mostra a imagem das regras e o botão invisível VOLTAR."""

    def __init__(self, app):
        super().__init__(app)
        self.janela = self.criar_janela("SPY HISTORY - REGRAS")
        self.imagem_regras = self.carregar_imagem(app.arquivo_fundo_regras, "imagem das regras")
        if self.imagem_regras:
            self.label_regras = tk.Label(self.janela, image=self.imagem_regras, bd=0)
        else:
            self.janela.configure(bg=COR_FUNDO)
            self.label_regras = tk.Label(self.janela, bg=COR_FUNDO, fg=COR_TEXTO,
                                         text="REGRAS.png não encontrada", font=fonte(28, "bold"))
        self.label_regras.place(x=0, y=0, relwidth=1, relheight=1)
        self.label_regras.bind("<Button-1>", self.clique_regras)
        self.label_regras.bind("<Motion>", self.movimento_regras)

    def clique_regras(self, event):
        mostrar_posicao("regras", event)
        if dentro_da_area(event, BOTAO_VOLTAR_REGRAS):
            self.app.voltar_ao_menu(self)

    def movimento_regras(self, event):
        self.label_regras.config(cursor="hand2" if dentro_da_area(event, BOTAO_VOLTAR_REGRAS) else "")


class TelaJogo(Tela):
    """
    Todas as fases da partida (interface). As regras ficam no objeto Jogo;
    o Temporizador pertence a esta tela (composição).
    Tudo é desenhado num Canvas por cima da imagem de fundo, então os textos
    ficam soltos sobre a imagem (sem caixa preta) e os botões são desenhados.
    """

    def __init__(self, app, jogo):
        super().__init__(app)
        self.jogo = jogo
        self.janela = self.criar_janela("SPY HISTORY - MISSÃO")

        # Canvas ocupa a janela toda; a imagem de fundo fica por baixo de tudo
        self.imagem_fundo_jogo = self.carregar_imagem(app.arquivo_fundo_jogo, "imagem do jogo")
        self.canvas = tk.Canvas(self.janela, highlightthickness=0, bg=COR_FUNDO_JOGO)
        self.canvas.place(x=0, y=0, relwidth=1, relheight=1)
        if self.imagem_fundo_jogo:
            self.canvas.create_image(0, 0, image=self.imagem_fundo_jogo, anchor="nw")

        self.temporizador = Temporizador(self.janela, self.atualizar_label_tempo, self.tempo_esgotado)
        self.y = 0               # altura onde o próximo item será desenhado
        self.n_botoes = 0        # contador para dar nome único a cada botão
        self.widgets = []        # campos de texto (Entry) a destruir ao limpar
        self.indice_revelacao = self.indice_voto = 0
        self.item_tempo = self.entrada_palpite = None
        self.limpar()

    def fechar(self):
        self.temporizador.parar()
        super().fechar()

    # ---------- ajudantes de desenho ----------
    def limpar(self):
        """Apaga o conteúdo da tela (mantém só a imagem de fundo)."""
        self.canvas.delete("conteudo")   # tudo que desenhamos tem a tag "conteudo"
        for w in self.widgets:
            w.destroy()
        self.widgets = []
        self.canvas.config(cursor="")
        self.y = TEXTO_Y * ALTURA

    def texto(self, texto, cor=COR_JOGO_TEXTO, tamanho=28, negrito=False):
        """
        Escreve um texto centralizado (com sombra para facilitar a leitura)
        e deixa o próximo item logo abaixo. Devolve (sombra, texto).
        """
        x = TEXTO_X * LARGURA
        fnt = fonte(tamanho * FATOR_LETRAS, "bold" if negrito else "")
        largura = int(LARGURA * 0.6)
        d = max(2, 2 * ESCALA)  # deslocamento da sombra
        sombra = self.canvas.create_text(x + d, self.y + d, text=texto, fill=COR_SOMBRA_TEXTO,
                                         font=fnt, anchor="n", justify="center",
                                         width=largura, tags="conteudo")
        item = self.canvas.create_text(x, self.y, text=texto, fill=cor, font=fnt,
                                       anchor="n", justify="center",
                                       width=largura, tags="conteudo")
        self.y = self.canvas.bbox(item)[3] + 14 * ESCALA
        return sombra, item

    def titulo(self, texto, cor=COR_JOGO_TEXTO):
        return self.texto(texto, cor, 42, True)

    def botao(self, texto, comando):
        """Botão bonito: pílula branca, borda preta, sombra e brilho amarelo ao passar o mouse."""
        self.n_botoes += 1
        tag = f"btn{self.n_botoes}"
        fnt = fonte(26 * FATOR_LETRAS, "bold")
        largura = max(540 * ESCALA, tkfont.Font(font=fnt).measure(texto) + 120 * ESCALA)
        altura = 82 * ESCALA
        cx = TEXTO_X * LARGURA
        x1, x2, y1, y2 = cx - largura / 2, cx + largura / 2, self.y, self.y + altura
        d = 6 * ESCALA  # deslocamento da sombra

        retangulo_arredondado(self.canvas, x1 + d, y1 + d, x2 + d, y2 + d, altura / 2,
                              fill=COR_BOTAO_SOMBRA, outline="", tags="conteudo")
        fundo = retangulo_arredondado(self.canvas, x1, y1, x2, y2, altura / 2,
                                      fill=COR_BOTAO, outline=COR_BOTAO_BORDA, width=4,
                                      tags=("conteudo", tag))
        self.canvas.create_text(cx, (y1 + y2) / 2, text=texto, font=fnt,
                                fill=COR_BOTAO_BORDA, tags=("conteudo", tag))

        def entrar(_):
            self.canvas.itemconfig(fundo, fill=COR_BOTAO_HOVER)
            self.canvas.config(cursor="hand2")

        def sair(_):
            self.canvas.itemconfig(fundo, fill=COR_BOTAO)
            self.canvas.config(cursor="")

        self.canvas.tag_bind(tag, "<Enter>", entrar)
        self.canvas.tag_bind(tag, "<Leave>", sair)
        self.canvas.tag_bind(tag, "<Button-1>", lambda e: comando())
        self.y = y2 + 22 * ESCALA

    def campo_texto(self, ao_dar_enter):
        """Campo para digitar (usado no palpite do impostor)."""
        entrada = tk.Entry(self.canvas, font=fonte(28, "bold"), justify="center",
                           bg="white", fg="black", insertbackground="black", bd=0,
                           highlightthickness=3, highlightbackground="black",
                           highlightcolor="black")
        altura = 64 * ESCALA
        self.canvas.create_window(TEXTO_X * LARGURA, self.y + altura / 2, window=entrada,
                                  width=int(640 * ESCALA), height=int(altura), tags="conteudo")
        self.y += altura + 24 * ESCALA
        entrada.bind("<Return>", lambda e: ao_dar_enter())
        entrada.focus()
        self.widgets.append(entrada)
        return entrada

    # ---------- nova partida e fase 1: revelação secreta ----------
    def nova_partida(self):
        self.temporizador.parar()
        self.jogo.nova_partida()
        self.indice_revelacao = 0
        self.mostrar_passar_revelacao()

    def mostrar_passar_revelacao(self):
        if self.indice_revelacao >= len(self.jogo.jogadores):
            self.mostrar_escolha_tempo()
            return
        jogador = self.jogo.jogadores[self.indice_revelacao]
        self.limpar()
        self.titulo("FASE SECRETA")
        self.texto(f"Passe o computador para\n{jogador.nome.upper()}", tamanho=36)
        self.texto("Os outros jogadores não podem olhar a tela!", cor=COR_JOGO_APOIO)
        self.botao("VER MEU PAPEL", self.mostrar_papel)

    def mostrar_papel(self):
        jogador = self.jogo.jogadores[self.indice_revelacao]
        self.limpar()
        self.texto(f"Agente {jogador.nome}", tamanho=30)
        if jogador is self.jogo.impostor:
            self.titulo("VOCÊ É O IMPOSTOR!", cor=COR_PERIGO)
            self.texto("Você não sabe o tema, mas recebeu uma dica:")
            self.texto(f"ANO / PERÍODO: {self.jogo.tema.dica}", tamanho=36, negrito=True)
            self.texto("Use a dica para descobrir o tema sem se entregar!")
        else:
            self.titulo(f"TEMA: {self.jogo.tema.nome}")
            self.texto("Dê dicas sobre o tema, mas sem entregar demais.\nHá um impostor entre vocês!")
        self.botao("ESCONDER E PASSAR", self.proximo_da_revelacao)

    def proximo_da_revelacao(self):
        self.indice_revelacao += 1
        self.mostrar_passar_revelacao()

    # ---------- fase 2: rodada com tempo ----------
    def mostrar_escolha_tempo(self):
        primeiro = self.jogo.sortear_primeiro()
        self.limpar()
        self.titulo("ESCOLHAM O TEMPO DA RODADA")
        self.texto("Todos conversam e dão dicas sobre o tema.\n"
                   f"Quem começa falando: {primeiro.nome.upper()}")
        for minutos in OPCOES_TEMPO:
            self.botao(f"{minutos} MINUTOS", lambda m=minutos: self.iniciar_rodada(m))

    def iniciar_rodada(self, minutos):
        self.limpar()
        self.texto("RODADA EM ANDAMENTO", cor=COR_JOGO_APOIO)
        self.titulo("DISCUTAM E DÊEM DICAS!")
        self.item_tempo = self.texto("00:00", tamanho=100, negrito=True)  # atualizado a cada segundo
        self.texto("Falem palavras e frases relacionadas ao tema.\nO impostor tenta descobrir sem se entregar!")
        self.botao("IR PARA A VOTAÇÃO", self.encerrar_rodada)
        self.temporizador.iniciar(minutos)

    def atualizar_label_tempo(self, segundos):
        """Chamada pelo Temporizador a cada segundo (fica amarelo nos últimos 10s)."""
        sombra, item = self.item_tempo
        texto = Temporizador.formatar(segundos)
        self.canvas.itemconfig(sombra, text=texto)
        self.canvas.itemconfig(item, text=texto,
                               fill=COR_PERIGO if segundos <= 10 else COR_JOGO_TEXTO)

    def tempo_esgotado(self):
        self.janela.bell()
        self.limpar()
        self.titulo("TEMPO ESGOTADO!", cor=COR_PERIGO)
        self.texto("Hora de decidir quem é o impostor.")
        self.botao("IR PARA A VOTAÇÃO", self.iniciar_votacao)

    def encerrar_rodada(self):
        self.temporizador.parar()
        self.iniciar_votacao()

    # ---------- fase 3: votação secreta ----------
    def iniciar_votacao(self):
        self.jogo.votos = {}
        self.indice_voto = 0
        self.mostrar_voto()

    def mostrar_voto(self):
        if self.indice_voto >= len(self.jogo.jogadores):
            self.apurar_votos()
            return
        eleitor = self.jogo.jogadores[self.indice_voto]
        self.limpar()
        self.texto("VOTAÇÃO SECRETA", cor=COR_JOGO_APOIO)
        self.titulo(f"{eleitor.nome.upper()}, quem é o impostor?")
        for candidato in self.jogo.jogadores:
            if candidato is not eleitor:  # ninguém vota em si mesmo
                self.botao(candidato.nome, lambda c=candidato, e=eleitor: self.registrar_voto(e, c))

    def registrar_voto(self, eleitor, candidato):
        self.jogo.registrar_voto(eleitor, candidato)
        self.indice_voto += 1
        self.mostrar_voto()

    def apurar_votos(self):
        contagem = self.jogo.apurar_votos()
        acusado = self.jogo.acusado
        self.limpar()
        self.titulo("RESULTADO DA VOTAÇÃO")
        linhas = "\n".join(f"{j.nome}: {v} voto(s)"
                           for j, v in sorted(contagem.items(), key=lambda x: -x[1]))
        self.texto(linhas)
        if acusado:
            self.texto(f"O mais votado foi {acusado.nome.upper()}!", tamanho=32, negrito=True)
        else:
            self.texto("Empate! Ninguém foi acusado.", tamanho=32, negrito=True)
        self.botao("REVELAR", self.verificar_acusado)

    def verificar_acusado(self):
        acusado = self.jogo.acusado
        if acusado is self.jogo.impostor:
            self.mostrar_chance_impostor()
        elif acusado is None:
            self.fim_da_partida(False, "A votação empatou e o impostor escapou!")
        else:
            self.fim_da_partida(False, f"{acusado.nome} era inocente! O impostor enganou todo mundo.")

    # ---------- fase 4: última chance do impostor ----------
    def mostrar_chance_impostor(self):
        self.limpar()
        self.titulo("IMPOSTOR DESCOBERTO!", cor=COR_PERIGO)
        self.texto(f"{self.jogo.impostor.nome}, ainda dá tempo!\nSe adivinhar o tema, você vence.", tamanho=30)
        self.entrada_palpite = self.campo_texto(self.verificar_palpite)
        self.botao("CONFIRMAR PALPITE", self.verificar_palpite)

    def verificar_palpite(self):
        digitado = self.entrada_palpite.get()
        if not normalizar(digitado):
            messagebox.showwarning("SPY HISTORY", "Digite um palpite!")
        elif self.jogo.impostor_acertou(digitado):
            self.fim_da_partida(True, f"O impostor foi descoberto, mas acertou o tema ({self.jogo.tema.nome})!")
        else:
            self.fim_da_partida(False, f"O impostor errou o palpite: \"{digitado.strip()}\".")

    # ---------- fim da partida e placar ----------
    def fim_da_partida(self, impostor_venceu, motivo):
        self.jogo.finalizar_partida(impostor_venceu)
        self.limpar()
        if impostor_venceu:
            self.titulo("O IMPOSTOR VENCEU!", cor=COR_PERIGO)
        else:
            self.titulo("OS AGENTES VENCERAM!")
        self.texto(motivo)
        self.texto(f"O impostor era: {self.jogo.impostor.nome}    |    Tema: {self.jogo.tema.nome}")
        placar = "\n".join(f"{j.nome}: {j.pontos} pts" for j in self.jogo.placar())
        self.texto(f"PLACAR\n{placar}", tamanho=26, negrito=True)
        self.botao("JOGAR NOVAMENTE", self.nova_partida)
        self.botao("VOLTAR AO MENU", lambda: self.app.voltar_ao_menu(self))


# ================= PARTE 3 — CONTROLE (APLICATIVO) =================
class SpyHistory:
    """Classe principal: cria o menu e coordena as telas e o jogo."""

    def __init__(self, root):
        global LARGURA, ALTURA, ESCALA
        self.root = root
        self.root.title("SPY HISTORY")

        # Ajusta ao tamanho real da tela (descontando barra de título e de tarefas)
        LARGURA = min(BASE_LARGURA, root.winfo_screenwidth())
        ALTURA = min(BASE_ALTURA, root.winfo_screenheight() - 110)
        ESCALA = min(LARGURA / BASE_LARGURA, ALTURA / BASE_ALTURA)
        root.geometry(f"{LARGURA}x{ALTURA}+0+0")

        # Imagens (na MESMA PASTA deste arquivo .py)
        self.arquivo_fundo1 = "JOGAR.png"
        self.arquivo_fundo2 = "JOGADORES.png"
        self.arquivo_fundo_regras = "REGRAS.png"
        self.arquivo_fundo_jogo = "PAPEL.png"

        if not TEM_PILLOW:
            print("Aviso: Pillow não instalado. Instale com: pip install pillow")

        self.jogo = self.tela_cadastro = self.tela_regras = self.tela_jogo = None
        self.tela_menu = TelaMenu(self)

    def abrir_cadastro(self):
        self.tela_menu.fechar()
        self.tela_cadastro = TelaCadastro(self)

    def abrir_regras(self):
        self.tela_menu.fechar()
        self.tela_regras = TelaRegras(self)

    def voltar_ao_menu(self, tela_atual):
        tela_atual.fechar()  # polimorfismo: cada tela fecha do seu jeito
        self.root.deiconify()

    def iniciar_jogo(self, nomes):
        self.jogo = Jogo([Jogador(nome) for nome in nomes])
        self.tela_cadastro.fechar()
        self.tela_jogo = TelaJogo(self, self.jogo)
        self.tela_jogo.nova_partida()


if __name__ == "__main__":
    root = tk.Tk()
    app = SpyHistory(root)
    root.mainloop()