import pandas as pd
import sqlite3
import os
import glob
import numpy as np
from datetime import datetime

import config

# Caminhos (centralizados em config.py)
DIRETORIO_ATUAL = config.DIRETORIO_ATUAL
RAIZ_PROJETO = config.RAIZ_PROJETO
CAMINHO_DB = config.CAMINHO_BANCO
PASTA_DADOS = config.PASTA_DADOS

def conectar_banco():
    os.makedirs(os.path.dirname(CAMINHO_DB), exist_ok=True)
    return sqlite3.connect(CAMINHO_DB)

def resetar_banco():
    print("🔧 Recriando estrutura do banco de dados...")
    conn = conectar_banco()
    cursor = conn.cursor()
    
    # 1. Apaga tabelas antigas
    tabelas = [
        "fato_pagamentos", "fato_balanco", "dim_ucs", 
        "fato_previsao_faturas", "dim_clientes", 
        "dim_usinas", "dim_custos_usinas", "fato_custos_usina",
        "cadastro_usinas", "cadastro_clientes", "fato_despesas",
        "usuarios", "permissoes_usuario"
    ]
    for tb in tabelas:
        cursor.execute(f"DROP TABLE IF EXISTS {tb}")

    # 2. Recria as Tabelas Principais
    cursor.execute("""
    CREATE TABLE fato_pagamentos (
        data_vencimento TEXT,
        mes_referencia TEXT,
        codigo_uc TEXT,
        nome_cliente TEXT,           -- Coluna C: Cliente
        nome_usina TEXT,              -- Coluna B: Usina
        modalidade_compensacao TEXT,  -- Coluna F: Modalidade de Compensação
        data_apresentacao TEXT,       -- Coluna V: Data de apresentação da fatura
        proxima_leitura TEXT,         -- Coluna I: Próxima leitura
        valor_fatura_solar REAL,
        valor_pago REAL,
        valor_economia REAL,
        kwh_compensado REAL,        -- Coluna O (Original)
        energia_compensada_gestor REAL, -- Coluna P (Energia Compensada Gestor)
        kwh_consumido REAL,
        saldo_creditos REAL,
        status TEXT,
        tarifa_sem_desconto REAL,
        tarifa_com_desconto REAL
    )""")
    
    # ... (O restante das tabelas continua igual ao anterior) ...
    
    cursor.execute("""
    CREATE TABLE fato_balanco (
        mes_referencia TEXT,
        codigo_uc TEXT,
        energia_compensada_balanco REAL,
        percentual_suprido REAL
    )""")
    
    cursor.execute("""
    CREATE TABLE dim_ucs (
        codigo_uc TEXT PRIMARY KEY,
        nome_uc TEXT,
        nome_usina_link TEXT,
        nome_cliente_link TEXT,
        comissao REAL
    )""")
    
    cursor.execute("""
    CREATE TABLE fato_previsao_faturas (
        mes_referencia TEXT,
        valor_previsto REAL,
        observacao TEXT
    )""")

    cursor.execute("""
    CREATE TABLE dim_clientes (
        nome_cliente TEXT,
        documento TEXT,
        email TEXT,
        telefone TEXT
    )""")
    
    cursor.execute("""
    CREATE TABLE dim_usinas (
        nome_usina TEXT,            
        concessionaria TEXT,
        potencia_instalada REAL,
        capacidade_mensal_estimada_kwh REAL
    )""")

    cursor.execute("""
    CREATE TABLE fato_custos_usina (
        mes_referencia TEXT,
        nome_usina TEXT,
        custo_energia REAL,
        energia_gerada_kwh REAL,
        valor_fatura REAL,
        custo_fatura REAL,
        tarifa_aplicavel REAL,
        resultado_bruto REAL,
        resultado_liquido REAL  -- Para Custo de Energia (Repasse)
    )""")

    cursor.execute("""
    CREATE TABLE dim_custos_usinas (
        usina_ref TEXT, 
        tarifa_repasse REAL, 
        custo_operacional_usina REAL
    )""")

    # Tabelas para cadastro manual de usinas e clientes
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cadastro_usinas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome_usina TEXT UNIQUE NOT NULL,
        concessionaria TEXT,
        potencia_instalada_kw REAL,
        capacidade_mensal_estimada_kwh REAL,
        tarifa_usina REAL,
        endereco TEXT,
        responsavel TEXT,
        telefone TEXT,
        email TEXT,
        data_cadastro TEXT,
        observacoes TEXT
    )""")

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cadastro_clientes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome_cliente TEXT NOT NULL,
        documento TEXT,
        tipo_documento TEXT,
        email TEXT,
        telefone TEXT,
        endereco TEXT,
        cidade TEXT,
        estado TEXT,
        cep TEXT,
        data_cadastro TEXT,
        observacoes TEXT
    )""")

    # Tabela para despesas financeiras (entradas e saídas)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fato_despesas (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        data_transacao TEXT NOT NULL,
        tipo TEXT NOT NULL,  -- 'ENTRADA' ou 'SAIDA'
        categoria TEXT,  -- 'Salários', 'Contas', 'Impostos', 'Outros', etc.
        descricao TEXT NOT NULL,
        valor REAL NOT NULL,
        forma_pagamento TEXT,  -- 'Dinheiro', 'PIX', 'Transferência', 'Cartão', etc.
        observacoes TEXT,
        data_cadastro TEXT
    )""")

    # Tabela para cadastro de categorias de despesas
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS cadastro_categorias (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome_categoria TEXT UNIQUE NOT NULL,
        tipo_padrao TEXT,  -- 'ENTRADA' ou 'SAIDA' (opcional, pode ser NULL)
        descricao TEXT,
        ativa INTEGER DEFAULT 1,  -- 1 = ativa, 0 = inativa
        data_cadastro TEXT
    )""")
    
    # Insere categorias padrão se não existirem
    categorias_padrao = [
        ("Salários", "SAIDA", "Pagamento de salários e encargos"),
        ("Contas", "SAIDA", "Pagamento de contas e serviços"),
        ("Impostos", "SAIDA", "Pagamento de impostos e taxas"),
        ("Marketing", "SAIDA", "Gastos com marketing e publicidade"),
        ("Manutenção", "SAIDA", "Gastos com manutenção"),
        ("Receitas Diversas", "ENTRADA", "Receitas diversas não relacionadas ao negócio principal"),
        ("Outros", None, "Outras categorias")
    ]
    
    for cat_nome, cat_tipo, cat_desc in categorias_padrao:
        cursor.execute("""
            INSERT OR IGNORE INTO cadastro_categorias (nome_categoria, tipo_padrao, descricao, ativa, data_cadastro)
            VALUES (?, ?, ?, 1, datetime('now'))
        """, (cat_nome, cat_tipo, cat_desc))
    
    # Tabela de usuários
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        senha_hash TEXT NOT NULL,
        nome_completo TEXT NOT NULL,
        email TEXT,
        ativo INTEGER DEFAULT 1,
        data_cadastro TEXT,
        ultimo_acesso TEXT
    )""")
    
    # Tabela de permissões por usuário
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS permissoes_usuario (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER NOT NULL,
        permissao TEXT NOT NULL,
        FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
        UNIQUE(usuario_id, permissao)
    )""")
    
    # Cria usuário admin padrão se não existir
    import hashlib
    senha_admin_hash = hashlib.sha256(config.ADMIN_PASSWORD.encode()).hexdigest()
    cursor.execute("""
        INSERT OR IGNORE INTO usuarios (username, senha_hash, nome_completo, email, ativo, data_cadastro)
        VALUES (?, ?, ?, ?, 1, datetime('now'))
    """, (config.ADMIN_USERNAME, senha_admin_hash, config.ADMIN_NOME, config.ADMIN_EMAIL))
    
    # Permissões do admin (todas)
    cursor.execute("SELECT id FROM usuarios WHERE username = 'admin'")
    admin_row = cursor.fetchone()
    if admin_row:
        admin_id = admin_row[0]
        permissoes_admin = [
            "visao_geral", "visao_financeira", "visao_usina", "visao_comercial",
            "visao_cliente", "cadastros", "importar_dados", "gerenciar_usuarios"
        ]
        for perm in permissoes_admin:
            cursor.execute("""
                INSERT OR IGNORE INTO permissoes_usuario (usuario_id, permissao)
                VALUES (?, ?)
            """, (admin_id, perm))

    conn.commit()
    conn.close()
    print("✨ Estrutura recriada com sucesso!")

def identificar_tipo_arquivo(nome_arquivo):
    nome = os.path.basename(nome_arquivo).lower() # Garante que pega só o nome do arquivo
    
    if "pagamentos" in nome:
        return "pagamentos"
    elif "balanço" in nome or "balanco" in nome:
        return "balanco"
    # Adicionando verificação mais robusta para UCs
    elif "ucs" in nome or "unidades consumidoras" in nome:
        return "ucs"
    elif "usinas" in nome:
        return "usinas"
    elif "consumidores" in nome:
        return "consumidores"
    elif "relatório ufv" in nome or "ufv" in nome:
        return "ufv"
    elif "faturas" in nome:
        return "faturas"
    
    return "desconhecido"

def limpar_numero(valor):
    if pd.isna(valor) or str(valor).strip() in ['-', '', 'nan', 'None']:
        return 0.0
    try:
        s = str(valor).replace('R$', '').replace(' ', '').strip()
        # Lógica para detectar milhar/decimal (BR vs US)
        if ',' in s and '.' in s: 
            s = s.replace('.', '').replace(',', '.') # 1.000,00 -> 1000.00
        elif ',' in s: 
            s = s.replace(',', '.') # 200,50 -> 200.50
        return float(s)
    except:
        return 0.0

def normalizar_texto(texto):
    if pd.isna(texto): return ""
    return str(texto).strip()

def processar_pagamentos(arquivo):
    print(f"📄 Processando Pagamentos: {os.path.basename(arquivo)}")
    try:
        try: df = pd.read_csv(arquivo, skiprows=3, encoding='utf-8', sep=',')
        except:
            try: df = pd.read_csv(arquivo, skiprows=3, encoding='latin1', sep=';')
            except: df = pd.read_excel(arquivo, skiprows=3)
        
        # Debug: mostra as primeiras colunas encontradas
        print(f"   🔍 Colunas encontradas ({len(df.columns)}): {list(df.columns)[:15]}")
        
        df_db = pd.DataFrame()
        
        # --- Mapeamento de Datas e Texto ---
        if 'Data de vencimento' in df.columns: 
            df_db['data_vencimento'] = pd.to_datetime(df['Data de vencimento'], dayfirst=True, errors='coerce')
        if 'Mês de referência' in df.columns: 
            df_db['mes_referencia'] = pd.to_datetime(df['Mês de referência'], dayfirst=True, errors='coerce')
        if 'Número da UC' in df.columns: 
            df_db['codigo_uc'] = df['Número da UC'].astype(str).str.replace('.0', '', regex=False).str.strip()
        
        # --- Mapeamento de Texto (Colunas C, B, F, V, I) ---
        # Coluna C: Cliente - Busca flexível por variações do nome
        col_cliente = next((c for c in df.columns if 'cliente' in c.lower() and 'nome' not in c.lower()), None)
        if not col_cliente:
            col_cliente = next((c for c in df.columns if 'cliente' in c.lower()), None)
        if col_cliente:
            df_db['nome_cliente'] = df[col_cliente].astype(str).str.strip()
        else:
            df_db['nome_cliente'] = ""
            print(f"   ⚠️ Coluna 'Cliente' não encontrada. Colunas disponíveis: {list(df.columns)[:10]}")
        
        # Coluna B: Usina - Busca flexível por variações do nome
        col_usina = next((c for c in df.columns if 'usina' in c.lower() and 'geradora' not in c.lower()), None)
        if not col_usina:
            col_usina = next((c for c in df.columns if 'usina' in c.lower() or 'geradora' in c.lower()), None)
        if col_usina:
            df_db['nome_usina'] = df[col_usina].astype(str).str.strip()
        else:
            df_db['nome_usina'] = ""
            print(f"   ⚠️ Coluna 'Usina' não encontrada. Colunas disponíveis: {list(df.columns)[:10]}")
        
        # Modalidade de Compensação (Coluna F) - Busca flexível
        col_modalidade = next((c for c in df.columns if 'modalidade' in c.lower() and 'compensação' in c.lower()), None)
        if not col_modalidade:
            col_modalidade = next((c for c in df.columns if 'modalidade' in c.lower()), None)
        if col_modalidade:
            df_db['modalidade_compensacao'] = df[col_modalidade].astype(str).str.strip()
        else:
            df_db['modalidade_compensacao'] = ""
        
        # Data de apresentação da fatura (Coluna V) - Busca flexível
        col_apres = next((c for c in df.columns if 'data' in c.lower() and 'apresentação' in c.lower()), None)
        if not col_apres:
            col_apres = next((c for c in df.columns if 'apresentação' in c.lower() or 'apresentacao' in c.lower()), None)
        if col_apres:
            df_db['data_apresentacao'] = pd.to_datetime(df[col_apres], dayfirst=True, errors='coerce')
        else:
            df_db['data_apresentacao'] = pd.NaT
        
        # Próxima leitura (Coluna I) - Busca flexível
        col_prox_leitura = next((c for c in df.columns if 'próxima leitura' in c.lower() or 'proxima leitura' in c.lower()), None)
        if not col_prox_leitura:
            col_prox_leitura = next((c for c in df.columns if 'próxima' in c.lower() and 'leitura' in c.lower()), None)
        if col_prox_leitura:
            df_db['proxima_leitura'] = pd.to_datetime(df[col_prox_leitura], dayfirst=True, errors='coerce')
        else:
            df_db['proxima_leitura'] = pd.NaT
        
        # --- Mapeamento de Valores (Incluindo a Coluna P) ---
        # Mapeamento flexível que busca por palavras-chave nas colunas
        cols_val_map = {
            'valor_fatura_solar': ['valor devido', 'valor devido (r$)', 'valor devido r$'],
            'valor_pago': ['valor pago', 'valor pago (r$)', 'valor pago r$'],
            'valor_economia': ['economia do consumidor', 'economia do consumidor (r$)', 'economia'],
            'kwh_consumido': ['energia consumida', 'energia consumida (kwh)', 'energia consumida kwh'],
            'kwh_compensado': ['energia compensada (kwh)', 'energia compensada kwh'],  # Coluna O
            'energia_compensada_gestor': ['energia compensada gestor', 'energia compensada gestor (kwh)'],  # Coluna P
            'saldo_creditos': ['saldo de créditos', 'saldo de créditos (kwh)', 'saldo créditos'],
            'tarifa_sem_desconto': ['tarifa sem desconto', 'tarifa sem desconto (r$)'],
            'tarifa_com_desconto': ['tarifa com desconto', 'tarifa com desconto (r$)']
        }
        
        for dest, palavras_chave in cols_val_map.items():
            col_encontrada = None
            for palavra in palavras_chave:
                col_encontrada = next((c for c in df.columns if palavra.lower() in c.lower()), None)
                if col_encontrada:
                    break
            
            if col_encontrada:
                df_db[dest] = df[col_encontrada].apply(limpar_numero)
            else:
                df_db[dest] = 0.0
                if dest in ['valor_fatura_solar', 'valor_pago', 'kwh_compensado']:  # Colunas críticas
                    print(f"   ⚠️ Coluna '{palavras_chave[0]}' não encontrada para {dest}")

        # Status - Busca flexível
        col_status = next((c for c in df.columns if 'status' in c.lower()), None)
        if col_status:
            df_db['status'] = df[col_status].astype(str).str.strip()
        else:
            df_db['status'] = 'Desconhecido'

        # --- Inserção no Banco ---
        if not df_db.empty:
            conn = conectar_banco()
            meses_presentes = df_db['mes_referencia'].dropna().unique()
            for mes in meses_presentes:
                 try:
                    mes_str = pd.to_datetime(mes).strftime('%Y-%m-%d %H:%M:%S')
                    conn.execute(f"DELETE FROM fato_pagamentos WHERE mes_referencia = ?", (mes_str,))
                 except: pass
            
            df_db.to_sql('fato_pagamentos', conn, if_exists='append', index=False)
            
            # Debug: mostra estatísticas dos dados importados
            total_valor = df_db['valor_fatura_solar'].sum() if 'valor_fatura_solar' in df_db.columns else 0
            total_pago = df_db['valor_pago'].sum() if 'valor_pago' in df_db.columns else 0
            total_kwh = df_db['kwh_compensado'].sum() if 'kwh_compensado' in df_db.columns else 0
            print(f"   -> {len(df_db)} faturas importadas com sucesso.")
            print(f"      💰 Total Valor Devido: R$ {total_valor:,.2f}")
            print(f"      💵 Total Valor Pago: R$ {total_pago:,.2f}")
            print(f"      ⚡ Total kWh Compensado: {total_kwh:,.0f}")
            conn.close()
            
    except Exception as e:
        print(f"   ❌ Erro Pagamentos: {e}")

def processar_balanco(arquivo):
    print(f"📄 Processando Balanço: {os.path.basename(arquivo)}")
    try:
        # CORREÇÃO DE LEITURA (CSV vs Excel)
        try:
            df = pd.read_csv(arquivo, skiprows=3, encoding='utf-8', sep=',')
        except:
            try:
                df = pd.read_csv(arquivo, skiprows=3, encoding='latin1', sep=';')
            except:
                df = pd.read_excel(arquivo, skiprows=3)

        df_db = pd.DataFrame()
        
        # --- Mapeamento Básico ---
        col_mes = next((c for c in df.columns if 'Mês de' in c and 'Ref' in c), 'Mês de Referência')
        if col_mes in df.columns:
            df_db['mes_referencia'] = pd.to_datetime(df[col_mes], dayfirst=True, errors='coerce')
            
        if 'Número da UC' in df.columns:
            df_db['codigo_uc'] = df['Número da UC'].astype(str).str.replace('.0', '', regex=False).str.strip()

        # --- Mapeamento dos KPIs de Balanço ---
        # Percentual Suprido (Geralmente vem com (%) no nome)
        col_perc = next((c for c in df.columns if 'Percentual Suprido' in c), None)
        if col_perc:
            df_db['percentual_suprido'] = df[col_perc].apply(limpar_numero)
        else:
            df_db['percentual_suprido'] = 0.0

        # Energia Compensada (Para cruzar dados se necessário) -> grava com nome final 'energia_compensada_balanco'
        col_comp = next((c for c in df.columns if 'Energia Compensada' in c and 'kWh' in c), None)
        if col_comp:
            df_db['energia_compensada_balanco'] = df[col_comp].apply(limpar_numero)
        else:
            df_db['energia_compensada_balanco'] = 0.0

        if not df_db.empty:
            conn = conectar_banco()
            # Limpeza preventiva para evitar duplicação
            meses_presentes = df_db['mes_referencia'].dropna().unique()
            for mes in meses_presentes:
                 try:
                    mes_str = pd.to_datetime(mes).strftime('%Y-%m-%d %H:%M:%S')
                    conn.execute(f"DELETE FROM fato_balanco WHERE mes_referencia = ?", (mes_str,))
                 except: pass

            df_db.to_sql('fato_balanco', conn, if_exists='append', index=False)
            print(f"   -> {len(df_db)} registros de balanço importados.")
            conn.close()
            
    except Exception as e:
        print(f"   ❌ Erro Balanço: {e}")

def processar_ucs(arquivo):
    print(f"📄 Processando Cadastro UCs: {os.path.basename(arquivo)}")
    try:
        df = pd.read_excel(arquivo, skiprows=0) # Geralmente cabeçalho na linha 1
        
        # Debug: mostra colunas originais antes da normalização
        print(f"   🔍 Colunas originais encontradas ({len(df.columns)}): {list(df.columns)[:20]}")
        
        # Normaliza nomes de colunas
        df.columns = [c.strip().lower() for c in df.columns]
        
        # Debug: mostra colunas normalizadas
        print(f"   🔍 Colunas normalizadas: {list(df.columns)[:20]}")
        
        # Tenta mapear as colunas (Flexibilidade de nomes)
        # Primeiro tenta encontrar coluna com "uc" e "instala"
        col_uc = next((c for c in df.columns if 'uc' in c and 'instala' in c), None) # Ex: N° da Instalação/UC
        if not col_uc: 
            # Tenta encontrar qualquer coluna com "uc"
            col_uc = next((c for c in df.columns if 'uc' in c), None)
        if not col_uc:
            # Tenta variações: "número", "codigo", "código"
            col_uc = next((c for c in df.columns if ('numero' in c or 'número' in c or 'codigo' in c or 'código' in c) and ('instala' in c or 'uc' in c)), None)
        if not col_uc:
            # Tenta apenas "instalação" ou "instalacao"
            col_uc = next((c for c in df.columns if 'instala' in c), None)
        
        col_nome = next((c for c in df.columns if 'cliente' in c or 'nome' in c), None)
        
        # Procura coluna de Usina/Geração
        col_usina = next((c for c in df.columns if 'usina' in c or 'geradora' in c), None)
        
        col_comissao = next((c for c in df.columns if 'comiss' in c), None)

        if not col_uc:
            print("   ⚠️ Coluna UC não encontrada.")
            print(f"   🔍 Tentativas de busca:")
            print(f"      - Colunas com 'uc' e 'instala': {[c for c in df.columns if 'uc' in c and 'instala' in c]}")
            print(f"      - Colunas com 'uc': {[c for c in df.columns if 'uc' in c]}")
            print(f"      - Colunas com 'numero'/'número'/'codigo'/'código' e 'instala'/'uc': {[c for c in df.columns if ('numero' in c or 'número' in c or 'codigo' in c or 'código' in c) and ('instala' in c or 'uc' in c)]}")
            print(f"      - Colunas com 'instala': {[c for c in df.columns if 'instala' in c]}")
            print(f"   📋 Todas as colunas disponíveis: {list(df.columns)}")
            return
        
        print(f"   ✅ Coluna UC encontrada: '{col_uc}'")

        df_db = pd.DataFrame()
        # Limpa UC (tira pontos e espaços)
        df_db['codigo_uc'] = df[col_uc].astype(str).str.replace('.0', '', regex=False).str.strip()
        
        if col_nome: df_db['nome_uc'] = df[col_nome].astype(str).str.upper().str.strip()
        else: df_db['nome_uc'] = "DESCONHECIDO"

        # --- PADRONIZAÇÃO DO NOME DA USINA ---
        # Normaliza apenas espaços/caixa; o nome real vem do próprio arquivo.
        if col_usina:
            def normalizar_usina(texto):
                if pd.isna(texto):
                    return "Sem Vinculo"
                return str(texto).strip()

            df_db['nome_usina_link'] = df[col_usina].apply(normalizar_usina)
        else:
            df_db['nome_usina_link'] = "Sem Vinculo"
        
        # Link com cliente (pode ser o mesmo nome da UC)
        df_db['nome_cliente_link'] = df_db['nome_uc'] 
        
        if col_comissao:
            df_db['comissao'] = df[col_comissao].apply(limpar_numero)
        else:
            df_db['comissao'] = 0.0

        if not df_db.empty:
            conn = conectar_banco()
            # Insert or Replace para atualizar se já existir
            for _, row in df_db.iterrows():
                conn.execute("""
                    INSERT OR REPLACE INTO dim_ucs 
                    (codigo_uc, nome_uc, nome_usina_link, nome_cliente_link, comissao) 
                    VALUES (?, ?, ?, ?, ?)
                """, (row['codigo_uc'], row['nome_uc'], row['nome_usina_link'], row['nome_cliente_link'], row['comissao']))
                
        conn.commit()
        conn.close()
        print(f"   -> {len(df_db)} UCs/Clientes atualizados.")

    except Exception as e:
        print(f"   ❌ Erro UCs: {e}")

def processar_usinas(arquivo):
    print(f"📄 Processando Cadastro Usinas: {os.path.basename(arquivo)}")
    try:
        df = pd.read_excel(arquivo, skiprows=3)
        conn = conectar_banco()
        if 'Nome da Usina' in df.columns:
            for _, row in df.iterrows():
                nome = normalizar_texto(row['Nome da Usina'])
                conc = normalizar_texto(row.get('Distribuidora', ''))  # Coluna E
                # Potência instalada conforme especificação (Coluna D)
                potencia = limpar_numero(row.get('Potência instalada', 0))
                conn.execute("""
                    INSERT OR REPLACE INTO dim_usinas 
                    (nome_usina, concessionaria, potencia_instalada) 
                    VALUES (?, ?, ?)
                """, (nome, conc, potencia))
        conn.commit()
        conn.close()
        print(f"   -> Usinas atualizadas.")
    except Exception as e:
        print(f"   ❌ Erro Usinas: {e}")
        import traceback
        traceback.print_exc()

def processar_consumidores(arquivo):
    print(f"📄 Processando Consumidores: {os.path.basename(arquivo)}")
    try:
        df = pd.read_excel(arquivo, skiprows=3)
        conn = conectar_banco()
        if 'Nome' in df.columns:
            for _, row in df.iterrows():
                nome = normalizar_texto(row['Nome'])
                doc = str(row.get('CPF/CNPJ', '')).strip()
                conn.execute("INSERT OR REPLACE INTO dim_clientes (nome_cliente, documento) VALUES (?, ?)", (nome, doc))
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"   ❌ Erro Consumidores: {e}")

def processar_custos_ufv(arquivo):
    print(f"📄 Processando Custo UFV: {os.path.basename(arquivo)}")
    try:
        # Carrega o arquivo Excel
        xls = pd.ExcelFile(arquivo)
        
        # 1. IDENTIFICAÇÃO DA USINA
        # Primeiro tenta extrair da célula A3 (linha 2, coluna 0) da primeira aba
        nome_usina = None
        try:
            df_a3 = pd.read_excel(xls, sheet_name=xls.sheet_names[0], header=None, nrows=3)
            if df_a3.shape[0] > 2 and df_a3.shape[1] > 0:
                celula_a3 = df_a3.iloc[2, 0]  # Linha 2 (índice 2) = linha 3, Coluna 0 = A
                if pd.notna(celula_a3) and str(celula_a3).strip():
                    nome_usina = str(celula_a3).strip()
                    print(f"   🏭 Usina identificada na célula A3: {nome_usina}")
        except:
            pass
        
        # Se não encontrou na A3, usa o nome do arquivo como referência
        if not nome_usina or nome_usina == "Desconhecida":
            base = os.path.splitext(os.path.basename(arquivo))[0]
            nome_usina = base.strip() or "Desconhecida"
            print(f"   🏭 Usina identificada pelo nome do arquivo: {nome_usina}")
        print(f"   📊 Processando {len(xls.sheet_names)} abas...")
        
        conn = conectar_banco()
        abas_processadas = 0
        
        # 2. PROCESSAR TODAS AS ABAS
        for aba in xls.sheet_names:
            try:
                # Ignora abas com nome "faturas" ou relacionado (são resumos)
                aba_lower = aba.lower().strip()
                if any(palavra in aba_lower for palavra in ["fatura", "resumo", "summary"]):
                    print(f"   ⏭️ Aba '{aba}' ignorada (é um resumo de faturas)")
                    continue
                
                # Lê apenas o cabeçalho primeiro para pegar a data em H1
                df_header = pd.read_excel(xls, sheet_name=aba, header=None, nrows=3)
                
                # Verifica se existe a célula H1 (Linha 0, Coluna 7 = índice 7)
                if df_header.shape[1] <= 7:
                    print(f"   ⚠️ Aba '{aba}' não tem coluna H. Pulando...")
                    continue
                
                celula_h1 = df_header.iloc[0, 7]
                
                # Tenta converter para data
                data_h1 = None
                if isinstance(celula_h1, (datetime, pd.Timestamp)):
                    data_h1 = celula_h1
                elif isinstance(celula_h1, str) and celula_h1.strip():
                    try:
                        data_h1 = pd.to_datetime(celula_h1, dayfirst=True, errors='coerce')
                    except:
                        pass
                elif pd.notna(celula_h1):
                    try:
                        data_h1 = pd.to_datetime(celula_h1, errors='coerce')
                    except:
                        pass
                
                if data_h1 is None or pd.isna(data_h1):
                    print(f"   ⚠️ Aba '{aba}': Data não encontrada ou inválida em H1. Pulando...")
                    continue

                # CALCULA MÊS DE REFERÊNCIA: Se H1 tem 01/11/2025, o mês de referência é outubro (01/10/2025 até 31/10/2025)
                # Ou seja, subtrai 1 mês da data encontrada
                mes_referencia = data_h1 - pd.DateOffset(months=1)
                mes_ref_str = mes_referencia.strftime('%Y-%m-01')
                
                print(f"   📅 Aba '{aba}': Data H1 = {data_h1.strftime('%d/%m/%Y')} → Mês Referência = {mes_ref_str}")
                
                # 3. LEITURA COMPLETA DOS DADOS DA ABA
                df = pd.read_excel(xls, sheet_name=aba, header=None)
                
                # Debug: mostra estrutura da aba
                print(f"      📋 Estrutura da aba: {df.shape[0]} linhas x {df.shape[1]} colunas")
                
                # Inicializa variáveis
                custo_fatura = 0.0
                tarifa_aplicavel = 0.0
                resultado_bruto = 0.0
                resultado_liquido = 0.0
                energia_gerada = 0.0
                valor_fatura = 0.0
                
                # Debug: mostra algumas linhas para identificar onde estão os títulos
                print(f"      🔍 Procurando títulos nas linhas...")
                
                # 4. BUSCA OS VALORES COM TÍTULOS FIXOS E COLUNAS FIXAS
                # PADRÃO: Quando o título está na coluna X, o valor está na coluna X+1 (uma coluna à direita)
                # As linhas variam entre relatórios, então buscamos em múltiplas linhas abaixo (1-4 linhas)
                # As colunas são fixas: A=0, B=1, C=2, D=3, E=4, F=5, G=6, H=7, I=8
                
                # Primeiro, identifica as linhas E COLUNAS onde estão os títulos
                # O valor está na MESMA coluna do título, linha abaixo
                linha_col_resultado_bruto = None  # (linha, coluna)
                linha_col_custo_fatura = None
                linha_col_resultado_liquido = None
                linha_col_tarifa_aplicavel = None
                linha_col_diario = None

                for i, row in df.iterrows():
                    # Converte toda a linha para texto minúsculo para busca
                    linha_texto = " ".join([str(x).lower().strip() for x in row.values if pd.notna(x) and str(x).strip() != ''])
                    linha_texto_clean = linha_texto.replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
                    linha_texto_clean = linha_texto_clean.replace('ã', 'a').replace('õ', 'o').replace('ç', 'c')
                    
                    # Identifica linha E coluna onde está cada título
                    # Resultado Bruto - geralmente na Coluna A (índice 0)
                    if any(palavra in linha_texto_clean for palavra in ["resultado bruto", "total bruto"]) and linha_col_resultado_bruto is None:
                        for col_idx in range(min(3, len(row))):  # Verifica colunas A, B, C
                            if pd.notna(row.iloc[col_idx]) and any(palavra in str(row.iloc[col_idx]).lower() for palavra in ["resultado bruto", "total bruto"]):
                                linha_col_resultado_bruto = (i, col_idx)
                                print(f"      🔍 Título 'Resultado Bruto' encontrado na linha {i+1}, Coluna {chr(65+col_idx)}")
                                break
                    
                    # Custo Fatura - geralmente na Coluna D (índice 3)
                    if any(palavra in linha_texto_clean for palavra in ["custo fatura", "custo de disponibilidade", "custo disponibilidade"]) and linha_col_custo_fatura is None:
                        for col_idx in range(3, min(6, len(row))):  # Verifica colunas D, E, F
                            if pd.notna(row.iloc[col_idx]) and any(palavra in str(row.iloc[col_idx]).lower() for palavra in ["custo fatura", "custo de disponibilidade", "custo disponibilidade"]):
                                linha_col_custo_fatura = (i, col_idx)
                                print(f"      🔍 Título 'Custo Fatura' encontrado na linha {i+1}, Coluna {chr(65+col_idx)}")
                                break
                    
                    # Resultado Líquido - geralmente na Coluna G (índice 6)
                    if any(palavra in linha_texto_clean for palavra in ["resultado liquido", "resultado líquido"]) and linha_col_resultado_liquido is None:
                        for col_idx in range(6, min(9, len(row))):  # Verifica colunas G, H, I
                            if pd.notna(row.iloc[col_idx]) and any(palavra in str(row.iloc[col_idx]).lower() for palavra in ["resultado liquido", "resultado líquido"]):
                                linha_col_resultado_liquido = (i, col_idx)
                                print(f"      🔍 Título 'Resultado Líquido' encontrado na linha {i+1}, Coluna {chr(65+col_idx)}")
                                break
                    
                    # Tarifa Aplicável - geralmente na Coluna G (índice 6)
                    if any(palavra in linha_texto_clean for palavra in ["tarifa aplicavel", "tarifa aplicável"]) and linha_col_tarifa_aplicavel is None:
                        for col_idx in range(6, min(9, len(row))):  # Verifica colunas G, H, I
                            if pd.notna(row.iloc[col_idx]) and any(palavra in str(row.iloc[col_idx]).lower() for palavra in ["tarifa aplicavel", "tarifa aplicável"]):
                                linha_col_tarifa_aplicavel = (i, col_idx)
                                print(f"      🔍 Título 'Tarifa Aplicável' encontrado na linha {i+1}, Coluna {chr(65+col_idx)}")
                                break
                    
                    # Diário - geralmente na Coluna G (índice 6)
                    if ("diario" in linha_texto_clean or "diário" in linha_texto_clean) and linha_col_diario is None:
                        for col_idx in range(6, min(9, len(row))):  # Verifica colunas G, H, I
                            if pd.notna(row.iloc[col_idx]) and ("diario" in str(row.iloc[col_idx]).lower() or "diário" in str(row.iloc[col_idx]).lower()):
                                linha_col_diario = (i, col_idx)
                                print(f"      🔍 Título 'Diário' encontrado na linha {i+1}, Coluna {chr(65+col_idx)}")
                                break
                
                # Debug: mostra quais títulos foram encontrados
                if linha_col_resultado_bruto is None:
                    print(f"      ⚠️ Título 'Resultado Bruto' NÃO encontrado na aba")
                if linha_col_custo_fatura is None:
                    print(f"      ⚠️ Título 'Custo Fatura' NÃO encontrado na aba")
                if linha_col_resultado_liquido is None:
                    print(f"      ⚠️ Título 'Resultado Líquido' NÃO encontrado na aba")
                if linha_col_tarifa_aplicavel is None:
                    print(f"      ⚠️ Título 'Tarifa Aplicável' NÃO encontrado na aba")
                
                # BUSCA: Resultado Bruto - Valor na MESMA coluna do título (1-4 linhas abaixo)
                if linha_col_resultado_bruto is not None and resultado_bruto == 0:
                    try:
                        linha_titulo, col_titulo = linha_col_resultado_bruto
                        for offset in [1, 2, 3, 4]:
                            linha_idx = linha_titulo + offset
                            if linha_idx < len(df):
                                linha_valor = df.iloc[linha_idx]
                                if len(linha_valor) > col_titulo:
                                    valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                                    if abs(valor_col) > 100:
                                        resultado_bruto = valor_col
                                        print(f"      ✅ Resultado Bruto encontrado (título linha {linha_titulo+1} Col {chr(65+col_titulo)}, valor linha {linha_idx+1} Col {chr(65+col_titulo)}): R$ {resultado_bruto:,.2f}")
                                        break
                        if resultado_bruto == 0:
                            print(f"      ⚠️ Resultado Bruto: título encontrado na linha {linha_titulo+1} Col {chr(65+col_titulo)}, mas valor não encontrado na mesma coluna (linhas {linha_titulo+2} a {min(linha_titulo+5, len(df))})")
                    except Exception as e:
                        print(f"      ⚠️ Erro ao buscar Resultado Bruto: {e}")
                
                # BUSCA: Custo Fatura - Valor na MESMA coluna do título (1-4 linhas abaixo)
                if linha_col_custo_fatura is not None and custo_fatura == 0:
                    try:
                        linha_titulo, col_titulo = linha_col_custo_fatura
                        for offset in [1, 2, 3, 4]:
                            linha_idx = linha_titulo + offset
                            if linha_idx < len(df):
                                linha_valor = df.iloc[linha_idx]
                                if len(linha_valor) > col_titulo:
                                    valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                                    if valor_col > 0:
                                        custo_fatura = valor_col
                                        print(f"      ✅ Custo Fatura encontrado (título linha {linha_titulo+1} Col {chr(65+col_titulo)}, valor linha {linha_idx+1} Col {chr(65+col_titulo)}): R$ {custo_fatura:,.2f}")
                                        break
                        if custo_fatura == 0:
                            print(f"      ⚠️ Custo Fatura: título encontrado na linha {linha_titulo+1} Col {chr(65+col_titulo)}, mas valor não encontrado na mesma coluna (linhas {linha_titulo+2} a {min(linha_titulo+5, len(df))})")
                            # Debug: mostra o que tem na coluna das linhas abaixo
                            for offset in [1, 2, 3, 4]:
                                linha_idx = linha_titulo + offset
                                if linha_idx < len(df):
                                    linha_valor = df.iloc[linha_idx]
                                    if len(linha_valor) > col_titulo:
                                        valor_debug = linha_valor.iloc[col_titulo] if pd.notna(linha_valor.iloc[col_titulo]) else "vazio"
                                        print(f"         Linha {linha_idx+1} Col {chr(65+col_titulo)}: {valor_debug}")
                    except Exception as e:
                        print(f"      ⚠️ Erro ao buscar Custo Fatura: {e}")
                
                # BUSCA: Tarifa Aplicável - Valor na MESMA coluna do título (1-4 linhas abaixo)
                # Se houver duas tarifas, podem estar em colunas diferentes (G e H), mas cada uma na mesma coluna do seu título
                if linha_col_tarifa_aplicavel is not None and tarifa_aplicavel == 0:
                    try:
                        linha_titulo, col_titulo = linha_col_tarifa_aplicavel
                        # Primeiro tenta na mesma coluna do título
                        for offset in [1, 2, 3, 4]:
                            linha_idx = linha_titulo + offset
                            if linha_idx < len(df):
                                linha_valor = df.iloc[linha_idx]
                                if len(linha_valor) > col_titulo:
                                    valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                                    if 0.1 < valor_col < 2.0:
                                        tarifa_aplicavel = valor_col
                                        print(f"      ✅ Tarifa Aplicável encontrada (título linha {linha_titulo+1} Col {chr(65+col_titulo)}, valor linha {linha_idx+1} Col {chr(65+col_titulo)}): {tarifa_aplicavel:.4f}")
                                        break
                        # Se não encontrou na mesma coluna e o título está em G, tenta H (pode haver duas tarifas)
                        if tarifa_aplicavel == 0 and col_titulo == 6:  # Se título está em G (índice 6)
                            for offset in [1, 2, 3, 4]:
                                linha_idx = linha_titulo + offset
                                if linha_idx < len(df):
                                    linha_valor = df.iloc[linha_idx]
                                    if len(linha_valor) > 7:  # Tenta Coluna H (índice 7)
                                        valor_col_h = limpar_numero(linha_valor.iloc[7]) if pd.notna(linha_valor.iloc[7]) else 0
                                        if 0.1 < valor_col_h < 2.0:
                                            tarifa_aplicavel = valor_col_h
                                            print(f"      ✅ Tarifa Aplicável encontrada (título linha {linha_titulo+1} Col G, valor linha {linha_idx+1} Col H - segunda tarifa): {tarifa_aplicavel:.4f}")
                                            break
                    except Exception as e:
                        print(f"      ⚠️ Erro ao buscar Tarifa Aplicável: {e}")
                
                # BUSCA: Resultado Líquido - Valor na MESMA coluna do título (1-4 linhas abaixo)
                # Pode ter um "R$" na linha intermediária, então buscamos em todas as linhas abaixo
                if linha_col_resultado_liquido is not None and resultado_liquido == 0:
                    try:
                        linha_titulo, col_titulo = linha_col_resultado_liquido
                        for offset in [1, 2, 3, 4]:
                            linha_idx = linha_titulo + offset
                            if linha_idx < len(df):
                                linha_valor = df.iloc[linha_idx]
                                if len(linha_valor) > col_titulo:
                                    valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                                    if abs(valor_col) > 10:
                                        resultado_liquido = valor_col
                                        print(f"      ✅ Resultado Líquido encontrado (título linha {linha_titulo+1} Col {chr(65+col_titulo)}, valor linha {linha_idx+1} Col {chr(65+col_titulo)}): R$ {resultado_liquido:,.2f}")
                                        break
                        if resultado_liquido == 0:
                            print(f"      ⚠️ Resultado Líquido: título encontrado na linha {linha_titulo+1} Col {chr(65+col_titulo)}, mas valor não encontrado na mesma coluna (linhas {linha_titulo+2} a {min(linha_titulo+5, len(df))})")
                            # Debug: mostra o que tem na coluna das linhas abaixo
                            for offset in [1, 2, 3, 4]:
                                linha_idx = linha_titulo + offset
                                if linha_idx < len(df):
                                    linha_valor = df.iloc[linha_idx]
                                    if len(linha_valor) > col_titulo:
                                        valor_debug = linha_valor.iloc[col_titulo] if pd.notna(linha_valor.iloc[col_titulo]) else "vazio"
                                        print(f"         Linha {linha_idx+1} Col {chr(65+col_titulo)}: {valor_debug}")
                    except Exception as e:
                        print(f"      ⚠️ Erro ao buscar Resultado Líquido: {e}")
                
                # BUSCA: Valor Diário - Valor na MESMA coluna do título (mesma linha ou 1-3 linhas abaixo)
                if linha_col_diario is not None and valor_fatura == 0:
                    try:
                        linha_titulo, col_titulo = linha_col_diario
                        # Tenta primeiro na mesma linha
                        linha_valor = df.iloc[linha_titulo]
                        if len(linha_valor) > col_titulo:
                            valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                            if valor_col > 0:
                                valor_fatura = valor_col
                                print(f"      ✅ Valor Diário encontrado (linha {linha_titulo+1}, Coluna {chr(65+col_titulo)}): R$ {valor_fatura:,.2f}")
                        # Se não encontrou, tenta linhas abaixo
                        if valor_fatura == 0:
                            for offset in [1, 2, 3]:
                                linha_idx = linha_titulo + offset
                                if linha_idx < len(df):
                                    linha_valor = df.iloc[linha_idx]
                                    if len(linha_valor) > col_titulo:
                                        valor_col = limpar_numero(linha_valor.iloc[col_titulo]) if pd.notna(linha_valor.iloc[col_titulo]) else 0
                                        if valor_col > 0:
                                            valor_fatura = valor_col
                                            print(f"      ✅ Valor Diário encontrado (título linha {linha_titulo+1} Col {chr(65+col_titulo)}, valor linha {linha_idx+1} Col {chr(65+col_titulo)}): R$ {valor_fatura:,.2f}")
                                            break
                    except Exception as e:
                        print(f"      ⚠️ Erro ao buscar Valor Diário: {e}")
                
                # BUSCA: Energia Gerada (opcional) - busca em todas as linhas
                for i, row in df.iterrows():
                    linha_texto = " ".join([str(x).lower().strip() for x in row.values if pd.notna(x) and str(x).strip() != ''])
                    linha_texto_clean = linha_texto.replace('á', 'a').replace('é', 'e').replace('í', 'i').replace('ó', 'o').replace('ú', 'u')
                    linha_texto_clean = linha_texto_clean.replace('ã', 'a').replace('õ', 'o').replace('ç', 'c')
                    if "energia compensada" in linha_texto_clean and "kwh" not in linha_texto_clean:
                        valores = [limpar_numero(x) for x in row if limpar_numero(x) > 1000]
                        if valores:
                            energia_gerada = max(valores)
                            break
                
                # Verifica se encontrou os valores críticos e mostra debug
                if resultado_liquido == 0:
                    print(f"      ⚠️ ATENÇÃO: Resultado Líquido NÃO encontrado na aba '{aba}'")
                    print(f"         → Buscar título 'Resultado Líquido' e pegar valor da Coluna G (índice 6) da linha DEBAIXO")
                if custo_fatura == 0:
                    print(f"      ⚠️ ATENÇÃO: Custo Fatura NÃO encontrado na aba '{aba}'")
                    print(f"         → Buscar título 'Custo Fatura' ou 'Custo de Disponibilidade' e pegar valor da Coluna D (índice 3)")
                if tarifa_aplicavel == 0:
                    print(f"      ⚠️ ATENÇÃO: Tarifa Aplicável NÃO encontrada na aba '{aba}'")
                    print(f"         → Buscar título 'Tarifa Aplicável' e pegar valor da Coluna G (índice 6) ou H (índice 7)")
                
                # 5. GRAVAÇÃO NO BANCO (uma linha por aba/mês)
                # Deleta registro anterior para evitar duplicidade
                conn.execute("DELETE FROM fato_custos_usina WHERE mes_referencia = ? AND nome_usina = ?", (mes_ref_str, nome_usina))
                
                conn.execute("""
                    INSERT INTO fato_custos_usina 
                    (mes_referencia, nome_usina, custo_energia, energia_gerada_kwh, valor_fatura, custo_fatura, tarifa_aplicavel, resultado_bruto, resultado_liquido)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    mes_ref_str, nome_usina, 0.0, energia_gerada, valor_fatura, custo_fatura, tarifa_aplicavel, resultado_bruto, resultado_liquido
                ))
                
                abas_processadas += 1
                print(f"   ✅ Aba '{aba}' processada e gravada (Mês: {mes_ref_str})")
                
            except Exception as e:
                print(f"   ⚠️ Erro ao processar aba '{aba}': {e}")
                import traceback
                traceback.print_exc()
                continue
        
        conn.commit()
        conn.close()
        print(f"   ✅ Total: {abas_processadas} abas processadas para {nome_usina}")
        
    except Exception as e:
        print(f"   ❌ Erro UFV ({os.path.basename(arquivo)}): {e}")
        import traceback
        traceback.print_exc()

def identificar_tipo_arquivo(nome_arquivo):
    nome = os.path.basename(nome_arquivo).lower() # Garante que pega só o nome do arquivo
    
    if "pagamentos" in nome:
        return "pagamentos"
    elif "balanço" in nome or "balanco" in nome:
        return "balanco"
    # Adicionando verificação mais robusta para UCs
    elif "ucs" in nome or "unidades consumidoras" in nome:
        return "ucs"
    elif "usinas" in nome:
        return "usinas"
    elif "consumidores" in nome:
        return "consumidores"
    elif "relatório ufv" in nome or "ufv" in nome:
        return "ufv"
    elif "faturas" in nome:
        return "faturas"
    
    return "desconhecido"

def processar_faturas(arquivo):
    print(f"📄 Processando Previsão (Faturas): {os.path.basename(arquivo)}")
    try:
        df = pd.read_csv(arquivo, skiprows=3, encoding='latin1', sep=',')
    except:
        try: df = pd.read_excel(arquivo, skiprows=3)
        except: return

    df_db = pd.DataFrame()
    if 'Valor (R$)' in df.columns:
        df_db['valor_previsto'] = df['Valor (R$)'].apply(limpar_numero)
    if 'Mes de referência' in df.columns:
        df_db['mes_referencia'] = pd.to_datetime(df['Mes de referência'], dayfirst=True, errors='coerce')
    if 'Observação' in df.columns:
        df_db['observacao'] = df['Observação'].astype(str)

    if not df_db.empty:
        conn = conectar_banco()
        df_db.to_sql('fato_previsao_faturas', conn, if_exists='append', index=False)
        conn.close()

def rodar_atualizacao_completa(resetar=False):
    """
    Processa arquivos da pasta dados_brutos e atualiza o banco.
    """
    # Só reseta se for explicitamente solicitado
    if resetar:
        if 'resetar_banco' in globals():
            resetar_banco()
        else:
            print("⚠️ Função resetar_banco não encontrada. Pulando reset.")

    print(f"\n📂 Processando arquivos da pasta: {PASTA_DADOS}")
    
    # Busca TODOS os arquivos (Excel e CSV) para evitar erros de extensão
    arquivos = glob.glob(os.path.join(PASTA_DADOS, "*"))
    
    if not arquivos:
        print("⚠️ Nenhum arquivo encontrado na pasta dados_brutos.")
        return
    
    # DICIONÁRIO CORRIGIDO (Com a chave 'faturas')
    processados = {
        "pagamentos": 0, "balanco": 0, "ucs": 0, "usinas": 0, 
        "consumidores": 0, "ufv": 0, "faturas": 0, "ignorados": 0
    }
    
    for arq in arquivos:
        nome = os.path.basename(arq)
        nome_lower = nome.lower()
        
        # Ignora arquivos temporários ou de sistema
        if nome.startswith("~$") or any(x in nome_lower for x in ["faturamento", "utilitários", "utilitarios"]):
            processados["ignorados"] += 1
            continue
        
        # Identifica e processa
        tipo = identificar_tipo_arquivo(nome)
        
        try:
            if tipo == "pagamentos":
                processar_pagamentos(arq)
                processados["pagamentos"] += 1
            elif tipo == "balanco":
                processar_balanco(arq)
                processados["balanco"] += 1
            elif tipo == "ucs":
                if 'processar_ucs' in globals(): processar_ucs(arq)
                processados["ucs"] += 1
            elif tipo == "usinas":
                if 'processar_usinas' in globals(): processar_usinas(arq)
                processados["usinas"] += 1
            elif tipo == "consumidores":
                if 'processar_consumidores' in globals(): processar_consumidores(arq)
                processados["consumidores"] += 1
            elif tipo == "ufv":
                if 'processar_custos_ufv' in globals(): processar_custos_ufv(arq)
                processados["ufv"] += 1
            elif tipo == "faturas":       # <--- AQUI ESTÁ A CORREÇÃO CRÍTICA
                processar_faturas(arq)
                processados["faturas"] += 1
            else:
                # print(f"⚠️ Tipo não identificado: {nome}") # Opcional: descomente para ver arquivos ignorados
                processados["ignorados"] += 1
        except Exception as e:
            print(f"❌ Erro crítico ao processar {nome}: {e}")

    print(f"\n✅ Processamento concluído!")
    print(f"   - Pagamentos: {processados['pagamentos']}")
    print(f"   - Balanço: {processados['balanco']}")
    print(f"   - UCs: {processados['ucs']}")
    print(f"   - Usinas: {processados['usinas']}")
    print(f"   - Consumidores: {processados['consumidores']}")
    print(f"   - UFV: {processados['ufv']}")
    print(f"   - Faturas (Previsão): {processados['faturas']}") # Mostra no resumo
    print(f"   - Ignorados: {processados['ignorados']}")

if __name__ == "__main__":
    # Na primeira vez, deixamos True para garantir que as tabelas novas sejam criadas
    rodar_atualizacao_completa(resetar=True)