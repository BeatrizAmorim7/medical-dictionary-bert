import json
import os
import re
import unicodedata

from flask import Flask, abort, render_template, request
from markupsafe import Markup, escape

# Caminhos relativos a este ficheiro, para a aplicação funcionar
# seja qual for a pasta a partir da qual é arrancada
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data", "dicionario.json")

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)


def carregar_bd():
    with open(DATA_FILE, encoding="utf-8") as f:
        return json.load(f)


def guardar_bd():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(bd, f, indent=4, ensure_ascii=False)


bd = carregar_bd()

# Mapeia traduções em catalão e sinónimos para o termo principal em português
lookup_traducao_para_termo = {}

for termo, info in bd.items():
    lista_ca = info.get("Traduções", {}).get("ca", [])
    if isinstance(lista_ca, str):
        lista_ca = [lista_ca]
    for traducao in lista_ca:
        lookup_traducao_para_termo[traducao.lower()] = termo

# Os sinónimos só são mapeados se não houver já uma tradução com o mesmo texto
for termo, info in bd.items():
    for sinonimo in info.get("Sinónimos", []):
        lookup_traducao_para_termo.setdefault(sinonimo.lower(), termo)


def dici_categorias():
    """Agrupa os termos por categoria. É calculado a cada pedido para refletir
    os termos adicionados, editados ou apagados."""
    categorias = {}
    for termo, info in bd.items():
        categorias.setdefault(info["Categoria"], {})[termo] = info
    return categorias


def letra_base(termo):
    """Primeira letra do termo, sem acentos, para o índice alfabético."""
    sem_acentos = unicodedata.normalize("NFD", termo)
    sem_acentos = "".join(c for c in sem_acentos if unicodedata.category(c) != "Mn")
    m = re.search(r"[A-Za-z]", sem_acentos)
    return m.group(0).upper() if m else termo[0].upper()


def encontrar_termo(texto, termo_atual):
    """Devolve o termo do dicionário para onde um sinónimo ou remissiva deve apontar,
    ou None se não houver destino (ou se o destino for o próprio termo)."""
    chave = texto.lower()
    if chave == termo_atual.lower():
        return None
    for t in bd:
        if t.lower() == chave:
            return t
    destino = lookup_traducao_para_termo.get(chave)
    if destino and destino.lower() != termo_atual.lower():
        return destino
    return None


def destacar(texto, padrao):
    """Põe a negrito as ocorrências do padrão. O texto é escapado antes,
    para que conteúdo introduzido pelos utilizadores não seja interpretado como HTML."""
    partes, ultimo = [], 0
    for m in re.finditer(padrao, texto, flags=re.IGNORECASE):
        partes.append(escape(texto[ultimo:m.start()]))
        partes.append(Markup("<strong>%s</strong>") % m.group(0))
        ultimo = m.end()
    partes.append(escape(texto[ultimo:]))
    return Markup("").join(partes)


@app.errorhandler(404)
def nao_encontrado(erro):
    return render_template("404.html", title="Não encontrado"), 404


@app.route("/")
def index():
    return render_template("home.html")


@app.route("/termos")
def listar_termos():
    letra = request.args.get("letra")
    termos = sorted(bd.keys())
    letras = sorted({letra_base(t) for t in termos if t})  # só as letras que existem
    if letra:
        termos = [t for t in termos if letra_base(t) == letra.upper()]
    return render_template("termos.html", termos=termos, letras=letras,
                           letra_selecionada=letra, title="Lista de Termos Médicos")


@app.route("/termos/<termo>")
def termo_individual(termo):
    termo_real = next((t for t in bd if t.lower() == termo.lower()), None)
    if termo_real is None:
        abort(404)
    info = bd[termo_real]

    sinonimos_links = [(s, encontrar_termo(s, termo_real)) for s in info.get("Sinónimos", [])]
    remissivas_links = [(r, encontrar_termo(r, termo_real)) for r in info.get("Remissivas", [])]

    entrada_principal = info.get("Entrada Principal")
    entrada_principal_target = encontrar_termo(entrada_principal, termo_real) if entrada_principal else None

    return render_template(
        "termo_individual_bonito.html",
        termo=termo_real,
        info=info,
        sinonimos_links=sinonimos_links,
        entrada_principal=(entrada_principal, entrada_principal_target),
        remissivas_links=remissivas_links,
        title=termo_real,
    )


@app.route("/categorias")
def listar_categorias():
    categorias = sorted(dici_categorias().keys())
    return render_template("categorias.html", categorias=categorias, title="Lista de Categorias")


@app.route("/categorias/<categoria>")
def listar_termos_categoria(categoria):
    categorias = dici_categorias()
    if categoria not in categorias:
        abort(404)
    return render_template("termos_categoria.html", termos=categorias[categoria],
                           categoria=categoria, title=f"Termos da Categoria: {categoria}")


@app.route("/pesquisa")
def pesquisa():
    categorias = dici_categorias()
    termo_pesquisa = request.args.get("pesquisa")
    so_termos = request.args.get("search_area") == "on"          # pesquisar só nos termos
    palavras_completas = request.args.get("word_boundary") == "on"
    categoria = request.args.get("categoria")

    if not termo_pesquisa:
        return render_template("menu_pesquisa.html", categorias=list(categorias), title="Pesquisa")

    padrao = re.escape(termo_pesquisa)
    if palavras_completas:
        padrao = rf"\b{padrao}\b"

    bd_cat = categorias.get(categoria, {}) if categoria else bd
    resultados = {}

    for termo, info in bd_cat.items():
        resumo = info.get("termo_popular") or info.get("Descrição", [])

        if re.search(padrao, termo, flags=re.IGNORECASE):
            resultados[destacar(termo, padrao)] = resumo

        if so_termos:
            continue

        # Pesquisa também na descrição e nos termos populares (basta uma ocorrência)
        for campo in ("Descrição", "termo_popular"):
            for texto in info.get(campo, []):
                if re.search(padrao, texto, flags=re.IGNORECASE):
                    resultados[destacar(termo, padrao)] = [destacar(texto, padrao)]
                    break

    return render_template("menu_pesquisa.html", categorias=list(categorias), resultados=resultados,
                           pesquisa=termo_pesquisa, search_area=request.args.get("search_area"),
                           word_boundary=request.args.get("word_boundary"), categoria=categoria,
                           title="Resultados da Pesquisa")


@app.route("/novo_termo")
def menu_adicao():
    return render_template("adicionar_termo.html", title="Adicionar Termo")


@app.post("/novo_termo")
def adicionar_termo():
    termo = request.form.get("termo")
    descricao = request.form.get("descricao")
    categoria = request.form.get("categoria")

    # Só adiciona termos novos: alterar um termo existente faz-se na página de edição
    if termo and descricao and categoria and termo not in bd:
        bd[termo] = {"Descrição": [descricao], "Categoria": categoria}
        guardar_bd()
        return render_template("adicionar_termo.html", termo=termo, descricao=descricao,
                               categoria=categoria, title="Adicionar Termo")

    return render_template("adicionar_termo.html", termo=termo, title="Adicionar Termo")


@app.route("/editar/<termo>")
def menu_edicao(termo):
    if termo not in bd:
        abort(404)
    return render_template("editar_termo.html", termo=termo, info=bd[termo], title="Editar Termo")


@app.post("/editar/<termo>")
def editar_conceito(termo):
    if termo not in bd:
        abort(404)
    descricao = request.form.get("descricao")
    categoria = request.form.get("categoria")

    if descricao:
        bd[termo]["Descrição"] = [descricao]
    if categoria:
        bd[termo]["Categoria"] = categoria
    guardar_bd()

    return render_template("editar_termo.html", info=bd[termo], termo=termo, descricao=descricao,
                           categoria=categoria, title="Editar Termo")


@app.delete("/termos/<termo>")
def delete_termo(termo):
    if termo not in bd:
        return {"success": False, "message": "O termo não existe", "data": termo}, 404
    del bd[termo]
    guardar_bd()
    return {"success": True, "message": "Termo apagado com sucesso", "redirect_url": "/termos", "data": termo}


if __name__ == "__main__":
    app.run(host="localhost", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
