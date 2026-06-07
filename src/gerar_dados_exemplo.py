"""Gerador de dados de exemplo (anonimizados) para o SolarIntelligence.

Cria planilhas fictícias em `dados_brutos/` compatíveis com o importador
(`importar_dados.py`), permitindo demonstrar o dashboard sem qualquer dado real.

Uso:
    python gerar_dados_exemplo.py
"""

import os
import numpy as np
import pandas as pd

import config

SEED = 42
PASTA_SAIDA = config.PASTA_DADOS

# Usinas fictícias
USINAS = [
    {"nome": "Usina Solar Aurora", "distribuidora": "Distribuidora Norte", "potencia": 1200.0},
    {"nome": "Usina Solar Horizonte", "distribuidora": "Distribuidora Sul", "potencia": 850.0},
]

# Clientes fictícios (anonimizados) vinculados a UCs e usinas
CLIENTES = [
    {"nome": "Padaria Pão Dourado",      "doc": "12.345.678/0001-01", "uc": "10010001", "usina": "Usina Solar Aurora",   "comissao": 5.0},
    {"nome": "Mercado Bom Preço",        "doc": "23.456.789/0001-02", "uc": "10010002", "usina": "Usina Solar Aurora",   "comissao": 4.5},
    {"nome": "Oficina Mecânica Veloz",   "doc": "34.567.890/0001-03", "uc": "10010003", "usina": "Usina Solar Aurora",   "comissao": 6.0},
    {"nome": "Clínica Vida Saudável",    "doc": "45.678.901/0001-04", "uc": "10010004", "usina": "Usina Solar Horizonte", "comissao": 5.5},
    {"nome": "Escola Futuro Brilhante",  "doc": "56.789.012/0001-05", "uc": "10010005", "usina": "Usina Solar Horizonte", "comissao": 4.0},
    {"nome": "Restaurante Sabor & Arte", "doc": "67.890.123/0001-06", "uc": "10010006", "usina": "Usina Solar Horizonte", "comissao": 5.0},
]

MESES = ["2025-08-01", "2025-09-01", "2025-10-01", "2025-11-01"]


def _salvar_com_cabecalho(df, caminho, startrow):
    """Salva um DataFrame deixando `startrow` linhas em branco no topo.

    O importador lê algumas planilhas com `skiprows=3`, então o cabeçalho
    precisa ficar na 4ª linha (startrow=3)."""
    with pd.ExcelWriter(caminho, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, startrow=startrow)


def gerar_pagamentos(rng):
    linhas = []
    for mes in MESES:
        for cli in CLIENTES:
            consumo = rng.integers(800, 3500)
            compensado = int(consumo * rng.uniform(0.85, 0.98))
            tarifa_cheia = round(rng.uniform(0.85, 1.05), 4)
            tarifa_desc = round(tarifa_cheia * rng.uniform(0.80, 0.90), 4)
            valor_devido = round(compensado * tarifa_desc, 2)
            economia = round(compensado * (tarifa_cheia - tarifa_desc), 2)
            pago = valor_devido if rng.random() > 0.15 else 0.0
            status = "Pago" if pago > 0 else "Em Aberto"
            data_venc = pd.Timestamp(mes) + pd.Timedelta(days=20)
            linhas.append({
                "Data de vencimento": data_venc.strftime("%d/%m/%Y"),
                "Mês de referência": pd.Timestamp(mes).strftime("%d/%m/%Y"),
                "Número da UC": cli["uc"],
                "Cliente": cli["nome"],
                "Usina": cli["usina"],
                "Modalidade de Compensação": "Autoconsumo Remoto",
                "Próxima leitura": (data_venc + pd.Timedelta(days=10)).strftime("%d/%m/%Y"),
                "Data de apresentação da fatura": (pd.Timestamp(mes) + pd.Timedelta(days=5)).strftime("%d/%m/%Y"),
                "Energia Consumida (kWh)": consumo,
                "Energia Compensada (kWh)": compensado,
                "Energia Compensada Gestor (kWh)": compensado,
                "Saldo de Créditos (kWh)": int(consumo * rng.uniform(0.0, 0.1)),
                "Tarifa sem desconto (R$)": tarifa_cheia,
                "Tarifa com desconto (R$)": tarifa_desc,
                "Valor Devido (R$)": valor_devido,
                "Valor Pago (R$)": pago,
                "Economia do Consumidor (R$)": economia,
                "Status": status,
            })
    df = pd.DataFrame(linhas)
    _salvar_com_cabecalho(df, os.path.join(PASTA_SAIDA, "exemplo_pagamentos.xlsx"), startrow=3)
    return len(df)


def gerar_usinas():
    df = pd.DataFrame([
        {"Nome da Usina": u["nome"], "Distribuidora": u["distribuidora"], "Potência instalada": u["potencia"]}
        for u in USINAS
    ])
    _salvar_com_cabecalho(df, os.path.join(PASTA_SAIDA, "exemplo_usinas.xlsx"), startrow=3)
    return len(df)


def gerar_consumidores():
    df = pd.DataFrame([
        {"Nome": c["nome"], "CPF/CNPJ": c["doc"]}
        for c in CLIENTES
    ])
    _salvar_com_cabecalho(df, os.path.join(PASTA_SAIDA, "exemplo_consumidores.xlsx"), startrow=3)
    return len(df)


def gerar_ucs():
    df = pd.DataFrame([
        {
            "Número da UC": c["uc"],
            "Cliente": c["nome"],
            "Usina Geradora": c["usina"],
            "Comissão (%)": c["comissao"],
        }
        for c in CLIENTES
    ])
    # O importador de UCs lê com cabeçalho na primeira linha (skiprows=0)
    _salvar_com_cabecalho(df, os.path.join(PASTA_SAIDA, "exemplo_ucs.xlsx"), startrow=0)
    return len(df)


def main():
    rng = np.random.default_rng(SEED)
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    print("Gerando dados de exemplo anonimizados...")
    print(f"  - Usinas:        {gerar_usinas()} registros")
    print(f"  - Consumidores:  {gerar_consumidores()} registros")
    print(f"  - UCs:           {gerar_ucs()} registros")
    print(f"  - Pagamentos:    {gerar_pagamentos(rng)} registros")
    print(f"Arquivos salvos em: {PASTA_SAIDA}")


if __name__ == "__main__":
    main()
