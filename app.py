#=========================================================
# PORTAL ANALITICO DE SEGUROS
# APIs | JSON | PANDAS | GRAFICOS
# Rodar gerar_dados.py antes
# Endereço: http://localhost:5000
#=========================================================

import csv
from genericpath import exists
import html
import os 
import json
import time
from tkinter import Menu
from turtle import right

from flask.cli import F
from numpy import record
import requests 
import pandas as pd
from flask import Flask, jsonify

import matplotlib
from seaborn import scatterplot
from urllib3 import Retry
matplotlib.use("Agg") #backend sem janela (necessario para nosso flask)
import matplotlib.pyplot as plt

from gerar_dados import gerar

app = Flask(__name__)
app.json.ensure_ascii = False # acentos corretos no JSON

os.makedirs("static", exist_ok = True)
os.makedirs("exportacoes", exist_ok = True)

# se o csv nao existir (culpa do usuario que nao leu!!!)
# vamos ajudar ele e gerar o csv
if not os.path.exists("clientes.csv"):
    gerar()

df = pd.read_csv("clientes.csv")

colunas_numericas = ["idade", "veiculo", "sinistros", "tempo_habilitacao","premio"]

#=======================================================
# FUNCOES DE APOIO (HTML)
#=======================================================
''' Envelopa qualquer conteudo em uma pagina HTML com bootstrap '''
def pagina(titulo, conteudo):
    return f"""
        <!DOCTYPE html>
    <html lang="pt-br">
    <head>
        <meta charset="utf-8">
        <title>{titulo}</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-light">
        <nav class="navbar navbar-dark bg-dark mb-4">
            <div class="container">
                <a class="navbar-brand" href="/">🛡️ Portal Analítico de Seguros</a>
            </div>
        </nav>
        <div class="container pb-5">
            <h2 class="mb-4">{titulo}</h2>
            {conteudo}
            <p class="mt-4"><a href="/" class="btn btn-outline-dark">← Voltar ao Dashboard</a></p>
        </div>
    </body>
    </html>
"""

def pagina_grafico(titulo, arquivo, descricao):
    """ Pagina padao para exibir um grafico previamentoe salvo na pasta static"""
    v = int(time.time()) # evita o cache do navegador
    return pagina(titulo, f"""
        <p class="text-muted">{descricao}</p>
        <img src="/static/{arquivo}?v={v}" class="img-fluid border rounded shadow-sm">
    """)

#=========================================================
# DASHBOARD (HOME)
#=========================================================

@app.route("/")
def home():
    cards = f"""
    <div class="row g-3 mb-4">
        <div class="col-md-3">
            <div class="card text-center shadow-sm">
                <div class="card-body">
                    <h6 class="text-muted">Clientes</h6>
                    <h3>{len(df)}</h3>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-center shadow-sm">
                <div class="card-body">
                    <h6 class="text-muted">Prêmio Médio</h6>
                    <h3>R$ {df['premio'].mean():,.2f}</h3>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-center shadow-sm">
                <div class="card-body">
                    <h6 class="text-muted">Prêmio Máximo</h6>
                    <h3>R$ {df['premio'].max():,.2f}</h3>
                </div>
            </div>
        </div>
        <div class="col-md-3">
            <div class="card text-center shadow-sm">
                <div class="card-body">
                    <h6 class="text-muted">Sinistros Totais</h6>
                    <h3>{int(df['sinistros'].sum())}</h3>
                </div>
            </div>
        </div>
    </div>
"""
    menu = """
<div class="row g-4">
        <div class="col-md-4">
            <h5>📋 Dados</h5>
            <div class="list-group">
                <a class="list-group-item" href="/clientes">/clientes — todos em JSON</a>
                <a class="list-group-item" href="/cliente/Cliente_15">/cliente/&lt;nome&gt; — busca individual</a>
                <a class="list-group-item" href="/tabela">/tabela — tabela HTML</a>
            </div>
        </div>
        <div class="col-md-4">
            <h5>📊 Análises</h5>
            <div class="list-group">
                <a class="list-group-item" href="/estatisticas">/estatisticas — resumo geral</a>
                <a class="list-group-item" href="/ranking">/ranking — top 20 prêmios</a>
                <a class="list-group-item" href="/alto-risco">/alto-risco — 3+ sinistros</a>
                <a class="list-group-item" href="/premium">/premium — prêmio &gt; 7000</a>
                <a class="list-group-item" href="/faixas">/faixas — por faixa etária</a>
            </div>
        </div>
        <div class="col-md-4">
            <h5>📈 Gráficos</h5>
            <div class="list-group">
                <a class="list-group-item" href="/grafico-histograma">Histograma de prêmios</a>
                <a class="list-group-item" href="/grafico-scatter">Scatter: veículo × prêmio</a>
                <a class="list-group-item" href="/grafico-boxplot">Boxplot: prêmio × sinistros</a>
                <a class="list-group-item" href="/grafico-sinistros">Distribuição de sinistros</a>
                <a class="list-group-item" href="/grafico-correlacao">Matriz de correlação</a>
            </div>
        </div>
        <div class="col-md-4">
            <h5>🌐 APIs Externas</h5>
            <div class="list-group">
                <a class="list-group-item" href="/cep/01001000">/cep/&lt;cep&gt; — ViaCEP</a>
                <a class="list-group-item" href="/ibge/maria">/ibge/&lt;nome&gt; — Censo IBGE</a>
            </div>
        </div>
        <div class="col-md-4">
            <h5>💾 Exportação</h5>
            <div class="list-group">
                <a class="list-group-item" href="/exportar-json">/exportar-json</a>
                <a class="list-group-item" href="/exportar-csv">/exportar-csv</a>
            </div>
        </div>
        <div class="col-md-4">
            <h5>🧮 Simulador Atuarial</h5>
            <div class="list-group">
                <a class="list-group-item" href="/simular/45/2/100000">/simular/&lt;idade&gt;/&lt;sinistros&gt;/&lt;veículo&gt;</a>
            </div>
        </div>
    </div>
    """

    return pagina("Dashboard de Pricing e Atuaria", cards + menu)

#=========================================================
# DADOS 
#=========================================================

@app.route("/clientes")
def clientes():
    return jsonify(df.to_dict(orient='records'))

@app.route("/cliente/<nome>")
def cliente(nome):
    # Busca um cliente pelo nome EX: '/cliente/Cliente_15'
    resultado = df[df['cliente'] == nome]
    if resultado.empty:
        return json({"erro":f"Cliente'{nome}' não foi encontrado"}), 404
    return jsonify(resultado.to_dict(orient="records")[0])

@app.route("/tabela")
def tabela():
    # mostra os 100 primeiros clientes em uma tabela HTML.
    html = df.head(100).to_html(
        classes = "table table-striped tablle-hover table-sm",
        index=False
    )
    return jsonify('Primeiros 100 clientes:', html)

#=========================================================
# ANALISES (PANDAS)
#=========================================================

@app.route("/estatisticas")
def estatisticas():
    return jsonify({
        "quantidade_clientes": int(len(df)),
        "idade_media": round(float(df["idade"].mean()), 1),
        "premio_medio": round(float(df["premio"].mean()),2),
        "premio_maximo": round(float(df["premio"].max()),2),
        "premio_minimo": round(float(df["premio"].min()),2),
        "sinistros_totais": int(df["sinistros"].sum()),
        "media_sinistros_por_cliente": round(float(df["sinistros"].mean()),2)
    })

@app.route("/ranking")
def ranking():
    # Top 20 clientes por premio (ordencao) 
    top = df.sort_values(by="premio", ascending = False).head(20)
    return jsonify(top.to_dict(orient="records"))

@app.route("/alto-risco")
def alto_risco():
    # Clientes com 3 ou mais sinistros (filtro booleano)
    grupo = df[df["sinistros"] >= 3]
    return jsonify({
        "quantidade":int(len(grupo)),
        "percentual_da_carteira":round(len(grupo) / len(df) * 100, 1),
        "premio_medio_do_grupo": round(float(grupo["premio"].mean()),2),
        "clientes": grupo.to_dict(orient="records")
    })

@app.route("/premium")
def premium():
    # clientes com premio acima de 7000
    grupo = df[df['premio'] > 7000]
    return jsonify({
        "quantidade": len(grupo),
        "clientes": grupo.to_dict(orient='records')
    })

@app.route("/faixas")
def faixas(): 
    #segmentação da carteira por faixa etaria (uusaremos o cut).
    grupo = pd.cut(
        #coluna possui as idades dos clientes
        df['idade'],
        #define os intervalos das faixas etarias
        bins= [17, 30, 40, 50, 60, 120],
        #define os nomes que serão exibidos para cada faixa (etiquetas)
        labels= ["18-30", "31-40","41-50","51-60", "60+"]
    )
    #agrupamos os dados pelas faixas e calculamos duas metricas
    contagem = df.groupby(grupo, observed=True)["premio"].agg(["count","mean"])
    resultado = {
        str(faixas):{
            "clientes": int(linha['count']),
            "premio_medio": round(float(linha['mean']),2)
        }
        # percorre todas as linhas do agrupamento
        for faixas, linha in contagem.iterrows()
            }
    return jsonify(resultado)

#=========================================================
# APIs EXTERNAS (REQUESTS)
#=========================================================

@app.route("/cep/<cep>")
def consulta_cep(cep):
    # consuta o endereçop na api publica ViaCEP. Ex> /cep/01001000
    url = f"http://viacep.com.br/ws/{cep}/json/"
    resposta = requests.get(url, timeout=10)
    return jsonify(resposta.json())
    
@app.route("/ibge/<nome>")
def consulta_ibge(nome):
    # frequencia de um nome no censo do ibge
    url = f"https://servicodados.ibge.gov.br/api/v2/censos/nomes/{nome}"
    resposta = requests.get(url, timeout=10)
    return jsonify(resposta.json())

#=========================================================
# EXPORTACAO
#=========================================================

@app.route("/exportar-json")
def exportar_json():
    caminho = "exportacoes/clientes.json"
    # cada linha vira um registro json
    dados = df.to_dict(orient="records")
    # abre o arquuivo em modo de escirta "w"
    # o utf permite usar caracteres especiais, como acentos etc. (Patrão PT-BR)
    with open(caminho, "w", encoding="utf-8") as arquivo:
# SALVA OS DADOS EM JSON, O INDENT-4 DEIXA O ARQUIVO ORGANIZADO
# JA O ENSURE_ASCII=FALSE PRESERVA OS ACENTOS
        json.dump(dados, arquivo, indent=4, ensure_ascii=False)
    return jsonify({"Mensagem":f"{caminho} gerado com {len(dados)} registros"})

@app.route("/exportar-csv")
def exportar_csv():
    caminho = "exportacoes/clientes_exportados.csv"
    df.to_csv(caminho, index=False, encoding="utf-8-sig")
    return jsonify({"mensagem":f"{caminho} gerado com {len(df)} registros"})

#=========================================================
# GRAFICOS (MATPLOTLIB)
#=========================================================

@app.route("/grafico-histograma")
def grafico_histograma():
    plt.figure(figsize=(10,5))
    plt.hist(
        df["premio"], 
        bins=20, 
        color="#1F77B4", 
        edgecolor="white"
    )
    plt.title("Distribuição do prêmio ")
    plt.xlabel("Valor do premio (R$)")
    plt.ylabel("Quantidade de clientes")
    plt.tight_layout()
    plt.savefig("static/histograma.png", dpi=110)
    plt.close()
    return pagina_grafico(
        "Histograma de Premios",
        "histograma.png",
        "Onde está concentrada a carteira?"
    )

@app.route("/grafico-scatter")
def grafico_scatter():
    plt.figure(figsize=(10,5))
    dispersao = plt.scatter(
        df["veiculo"], 
        df["premio"],
        c = df["sinistros"], 
        cmap="RdYlGn_r",
        alpha= 0.7
    )
    plt.colorbar(dispersao, label="sinistros")
    plt.title("Valor do veiculo x Prêmio")
    plt.xlabel("Valor do veiculo (R$)")
    plt.ylabel("Premio (R$)")
    plt.tight_layout()
    plt.savefig("static/scatter.png", dpi=120)
    plt.close()

    return pagina_grafico(
        "ScatterPlot: Veiculo x Premio",
        "scatter.png",
        "Relação quase linear entre valor do veiculo e prêmio, a cor mostra o efeito dos sinistros deslocando o preço para cima"
    )

@app.route("/grafico-boxplot")
def grafico_boxplot():
    plt.figure(figsize=(10,5))
    df.boxplot(column="premio", by="sinistros", grid=False)
    plt.suptitle("")
    plt.title("Prêmio por quantidade de sinistros")
    plt.xlabel("Sinistros")
    plt.ylabel("Prêmio (R$)")
    plt.tight_layout()
    plt.savefig("static/boxplot.png", dpi=110)
    plt.close()
    return pagina_grafico(
        "Boxplot: Premio x Sinistros",
        "boxplot.png",
        "Cada sinistro adicional desloca a mediana do prêmio"
    )

@app.route("/grafico-sinistros")
def grafico_sinistros():
    contagem = df["sinistros"].value_counts().sort_index()
    plt.figure(figsize=(10,5))
    plt.bar(contagem.index, contagem.values, color="#d62728", edgecolor="white")
    plt.title("Distribuição da quantidade de sinistros")
    plt.xlabel("Número de Sinistros")
    plt.ylabel("Número de clientes")
    plt.tight_layout()
    plt.savefig("static/sinistros.png", dpi=110)
    plt.close()
    return pagina_grafico(
        "Distribuição de sinistros"
        "sinistros.png"
        "Distribuição de poisson(modelo classico de frequencia de sinistros em atuaria)"
    )

@app.route("/grafico-correlacao")
def grafico_correlacao():
    # calcula correlação entre todas as colunas numericas
    corr = df[colunas_numericas].corr()
    plt.figure(figsize=(8,7))
    #exibe a matriz com mapa de calor
    # cmap define as cores
    #Vermelho: Negativa / Amarelo: Neutro / Verde: Positiva
    plt.imshow(corr, cmap="RdYlGn", vmin=1, vmax=1)
    plt.colorbar(label="Correlação")
    # define os rotulos dos eixos
    plt.xticks(range(len(corr)), corr.columns, rotation=45, ha="right")
    plt.yticks(range(len(corr)), corr.columns)
    #percorre todas as posções da matriz
    for i in range(len(corr)):
        #percorre todas as colunas da matriz
        for j in range(len(corr)):
            #escreve o valor da correçao dentro de cada celular!
            plt.text(j, i, f"{corr.iloc[i, j]:.2f}", ha="center", va="center")
    plt.title("Matriz de Correlação")
    #ajusta automaticamente os espaçamentos do grafico
    plt.tight_layout()
    plt.savefig("static/correlacao.png", dpi=110)
    # fecha a figura para liberar memoria
    plt.close()
    return pagina_grafico(
        "Matriz de correlação",
        "correlacao.png"
        "Quais variaveis mais influenciam o premio?"
    )

#=========================================================
# SIMULADOR ATUARIAL
#=========================================================

@app.route("/simular/<int:idade>/<int:sinistros>/<int:veiculo>")
def simular(idade, sinistros, veiculo):
    premio = 500 + idade * 15 + sinistros * 500 + veiculo * 0.02
    return jsonify({
    "idade": idade,
    "sinistros": sinistros,
    "valor_veiculo": veiculo,
    "premio_estimado": round(premio, 2)
    })
#=========================================================
# MAIN
#=========================================================

if __name__ == "__main__" :
    app.run(host="0.0.0.0", port=5000, debug=True)


