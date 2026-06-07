import streamlit as st
import pandas as pd
import sqlite3
import plotly.express as px
import plotly.graph_objects as go
import os
import importar_dados
import numpy as np
from datetime import datetime, date, timedelta
from fpdf import FPDF
import base64
import locale
import hashlib
import config

# Configura locale para formato brasileiro
try:
    locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')
except:
    try:
        locale.setlocale(locale.LC_ALL, 'Portuguese_Brazil.1252')
    except:
        pass  # Se não conseguir configurar locale, usa formatação manual

def formatar_numero_br(valor, decimais=0):
    """Formata número no padrão brasileiro: 1.000,00 (ponto para milhar, vírgula para decimal)"""
    if pd.isna(valor) or valor is None:
        return "0"
    try:
        valor_float = float(valor)
        # Formata com ponto para milhar e vírgula para decimal
        if decimais == 0:
            return f"{valor_float:,.0f}".replace(",", "X").replace(".", ",").replace("X", ".")
        else:
            formato = f"{{:,.{decimais}f}}"
            return formato.format(valor_float).replace(",", "X").replace(".", ",").replace("X", ".")
    except:
        return "0"

def formatar_moeda_br(valor, decimais=2):
    """Formata valor monetário no padrão brasileiro: R$ 1.000,00"""
    return f"R$ {formatar_numero_br(valor, decimais)}"

# --- CONFIGURAÇÃO (centralizada em config.py) ---
st.set_page_config(page_title=config.PAGE_TITLE, page_icon=config.PAGE_ICON, layout="wide")
COR_PRIMARIA = config.COR_PRIMARIA
COR_TEXTO_ESCURO = config.COR_TEXTO_ESCURO
COR_FUNDO_PAGINA = config.COR_FUNDO_PAGINA
COR_CARD = config.COR_CARD
COR_VERMELHO = config.COR_VERMELHO
COR_AZUL = config.COR_AZUL
COR_AMARELO = config.COR_AMARELO
COR_CINZA = config.COR_CINZA

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    html, body, [class*="css"] {{ font-family: 'Inter', sans-serif; color: {COR_TEXTO_ESCURO}; background-color: {COR_FUNDO_PAGINA}; }}
    .stApp {{ background-color: {COR_FUNDO_PAGINA}; }}
    div[data-testid="stMetric"] {{ background-color: {COR_CARD}; padding: 12px 16px; border-radius: 6px; border: 1px solid #E2E8F0; box-shadow: 0 1px 2px rgba(0,0,0,0.05); margin-bottom: 8px; }}
    div[data-testid="stMetricLabel"] p {{ font-size: 10px !important; color: #64748B !important; font-weight: 600 !important; text-transform: uppercase; letter-spacing: 0.3px; margin-bottom: 4px !important; }}
    div[data-testid="stMetricValue"] {{ font-size: 20px !important; font-weight: 700 !important; color: {COR_TEXTO_ESCURO} !important; }}
    .stButton>button {{ background-color: {COR_PRIMARIA}; color: #004D40; border-radius: 6px; height: 36px; font-weight: 600; border: none; font-size: 13px; }}
    .stAlert {{ font-weight: 600; font-size: 13px; }}
    .kpi-card {{ background-color: {COR_CARD}; padding: 12px; border-radius: 6px; border-left: 3px solid {COR_PRIMARIA}; box-shadow: 0 1px 2px rgba(0,0,0,0.05); margin-bottom: 8px; }}
    .kpi-title {{ font-size: 9px; color: #64748B; font-weight: 600; text-transform: uppercase; margin-bottom: 4px; }}
    .kpi-value {{ font-size: 18px; font-weight: 700; color: {COR_TEXTO_ESCURO}; }}
    .section-title {{ font-size: 14px; font-weight: 700; color: {COR_TEXTO_ESCURO}; margin-top: 16px; margin-bottom: 12px; padding-bottom: 6px; border-bottom: 2px solid #E2E8F0; }}
    h1 {{ font-size: 24px !important; }}
    h2 {{ font-size: 20px !important; }}
    h3 {{ font-size: 16px !important; }}
    .stDateInput label {{ font-size: 12px !important; }}
    .stSelectbox label, .stMultiselect label {{ font-size: 12px !important; }}
    /* Customiza exibição do date input */
    div[data-baseweb="input"] input {{
        font-size: 13px !important;
    }}
    
    /* Responsividade para Mobile e Tablet */
    @media screen and (max-width: 768px) {{
        /* KPIs em coluna única no mobile */
        div[data-testid="stMetric"] {{
            padding: 10px 12px !important;
            margin-bottom: 6px !important;
        }}
        div[data-testid="stMetricLabel"] p {{
            font-size: 9px !important;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 18px !important;
        }}
        h1 {{ font-size: 20px !important; }}
        h2 {{ font-size: 18px !important; }}
        h3 {{ font-size: 14px !important; }}
        .section-title {{
            font-size: 12px !important;
        }}
        /* Sidebar mais compacta */
        section[data-testid="stSidebar"] {{
            min-width: 200px !important;
        }}
        /* Gráficos responsivos */
        .js-plotly-plot {{
            width: 100% !important;
        }}
        /* Colunas em mobile - stack vertical */
        [data-testid="column"] {{
            width: 100% !important;
        }}
    }}
    
    @media screen and (max-width: 480px) {{
        div[data-testid="stMetric"] {{
            padding: 8px 10px !important;
        }}
        div[data-testid="stMetricLabel"] p {{
            font-size: 8px !important;
        }}
        div[data-testid="stMetricValue"] {{
            font-size: 16px !important;
        }}
        h1 {{ font-size: 18px !important; }}
        h2 {{ font-size: 16px !important; }}
        h3 {{ font-size: 13px !important; }}
        .kpi-title {{
            font-size: 8px !important;
        }}
        .kpi-value {{
            font-size: 16px !important;
        }}
        /* Botões mais compactos */
        .stButton>button {{
            height: 32px !important;
            font-size: 12px !important;
        }}
    }}
</style>
""", unsafe_allow_html=True)

DIRETORIO_ATUAL = config.DIRETORIO_ATUAL
RAIZ_PROJETO = config.RAIZ_PROJETO
CAMINHO_BANCO = config.CAMINHO_BANCO
PASTA_DADOS = config.PASTA_DADOS

# ========== SISTEMA DE AUTENTICAÇÃO ==========

def hash_senha(senha):
    """Gera hash SHA256 da senha"""
    return hashlib.sha256(senha.encode()).hexdigest()

def verificar_login(username, senha):
    """Verifica se o usuário e senha estão corretos"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        senha_hash = hash_senha(senha)
        cursor.execute("""
            SELECT id, username, nome_completo, email, ativo 
            FROM usuarios 
            WHERE username = ? AND senha_hash = ? AND ativo = 1
        """, (username, senha_hash))
        usuario = cursor.fetchone()
        conn.close()
        
        if usuario:
            # Atualiza último acesso
            conn = sqlite3.connect(CAMINHO_BANCO)
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE usuarios 
                SET ultimo_acesso = datetime('now') 
                WHERE id = ?
            """, (usuario[0],))
            conn.commit()
            conn.close()
            return {
                'id': usuario[0],
                'username': usuario[1],
                'nome_completo': usuario[2],
                'email': usuario[3]
            }
        return None
    except:
        return None

def verificar_permissao(usuario_id, permissao):
    """Verifica se o usuário tem uma permissão específica"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM permissoes_usuario
            WHERE usuario_id = ? AND permissao = ?
        """, (usuario_id, permissao))
        resultado = cursor.fetchone()[0]
        conn.close()
        return resultado > 0
    except:
        return False

def obter_permissoes_usuario(usuario_id):
    """Retorna lista de permissões do usuário"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT permissao FROM permissoes_usuario
            WHERE usuario_id = ?
        """, (usuario_id,))
        permissoes = [row[0] for row in cursor.fetchall()]
        conn.close()
        return permissoes
    except:
        return []

def cadastrar_usuario(username, senha, nome_completo, email, permissoes):
    """Cadastra um novo usuário"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        senha_hash = hash_senha(senha)
        cursor.execute("""
            INSERT INTO usuarios (username, senha_hash, nome_completo, email, ativo, data_cadastro)
            VALUES (?, ?, ?, ?, 1, datetime('now'))
        """, (username, senha_hash, nome_completo, email))
        usuario_id = cursor.lastrowid
        
        # Adiciona permissões
        for perm in permissoes:
            cursor.execute("""
                INSERT OR IGNORE INTO permissoes_usuario (usuario_id, permissao)
                VALUES (?, ?)
            """, (usuario_id, perm))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Erro ao cadastrar: {str(e)}")
        return False

def listar_usuarios():
    """Lista todos os usuários"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        df = pd.read_sql("""
            SELECT id, username, nome_completo, email, ativo, data_cadastro, ultimo_acesso
            FROM usuarios
            ORDER BY nome_completo
        """, conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def atualizar_permissoes_usuario(usuario_id, permissoes):
    """Atualiza permissões de um usuário"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        # Remove todas as permissões atuais
        cursor.execute("DELETE FROM permissoes_usuario WHERE usuario_id = ?", (usuario_id,))
        # Adiciona novas permissões
        for perm in permissoes:
            cursor.execute("""
                INSERT INTO permissoes_usuario (usuario_id, permissao)
                VALUES (?, ?)
            """, (usuario_id, perm))
        conn.commit()
        conn.close()
        return True
    except:
        return False

def desativar_usuario(usuario_id):
    """Desativa um usuário"""
    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET ativo = 0 WHERE id = ?", (usuario_id,))
        conn.commit()
        conn.close()
        return True
    except:
        return False

# --- PDF ---
class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, config.PDF_REPORT_TITLE, 0, 1, 'C')
        self.ln(5)
    def footer(self):
        self.set_y(-15)
        self.set_font('Arial', 'I', 8)
        self.cell(0, 10, f'Pagina {self.page_no()}', 0, 0, 'C')

def formatar_data_br(data):
    """Formata data para formato brasileiro (dd/mm/aaaa)"""
    if pd.isna(data) or data is None:
        return "N/A"
    try:
        if isinstance(data, str):
            # Tenta converter string para datetime
            data = pd.to_datetime(data, errors='coerce')
        if isinstance(data, (pd.Timestamp, datetime, date)):
            return data.strftime('%d/%m/%Y')
        return str(data)
    except:
        return "N/A"

def date_input_br(label, value=None, min_value=None, max_value=None, key=None):
    """Wrapper para date_input que exibe data no formato brasileiro"""
    try:
        # Tenta usar o parâmetro format (disponível no Streamlit 1.28+)
        data = st.date_input(label, value=value, min_value=min_value, max_value=max_value, key=key, format="DD/MM/YYYY")
    except TypeError:
        # Fallback para versões antigas do Streamlit
        data = st.date_input(label, value=value, min_value=min_value, max_value=max_value, key=key)
    return data

def gerar_relatorio_pdf(titulo_aba, dados_dict, filtros_aplicados=""):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, f"Relatorio: {titulo_aba}", 0, 1, 'L')
    pdf.set_font("Arial", size=10)
    pdf.cell(0, 10, f"Data de Emissao: {datetime.now().strftime('%d/%m/%Y %H:%M')}", 0, 1, 'L')
    if filtros_aplicados:
        pdf.set_font("Arial", 'I', 9)
        pdf.multi_cell(0, 10, f"Filtros: {filtros_aplicados}")
    pdf.ln(5)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)
    for secao, metricas in dados_dict.items():
        pdf.set_font("Arial", 'B', 12)
        pdf.cell(0, 10, secao, 0, 1, 'L')
        pdf.set_font("Arial", size=11)
        for chave, valor in metricas.items():
            texto = f"  - {chave}: {valor}"
            try: texto = texto.encode('latin-1', 'replace').decode('latin-1')
            except: pass
            pdf.cell(0, 8, texto, 0, 1, 'L')
        pdf.ln(3)
    # FPDF retorna bytes quando dest='S'
    pdf_output = pdf.output(dest='S')
    if isinstance(pdf_output, bytes):
        return pdf_output
    elif isinstance(pdf_output, str):
        return pdf_output.encode('latin-1')
    else:
        # Fallback: converte para string e depois para bytes
        return str(pdf_output).encode('latin-1')

def carregar_dados_banco():
    # Inicializa DataFrames vazios com colunas padrão para evitar KeyError
    df_pag = pd.DataFrame()
    df_custo = pd.DataFrame()
    df_energia = pd.DataFrame()
    df_usinas = pd.DataFrame(columns=['nome_usina', 'concessionaria'])
    df_clientes = pd.DataFrame(columns=['nome_cliente', 'documento'])
    df_ucs = pd.DataFrame(columns=['codigo_uc', 'nome_uc', 'nome_usina_link', 'nome_cliente_link'])
    df_cadastro_usinas = pd.DataFrame()
    df_cadastro_clientes = pd.DataFrame()
    df_despesas = pd.DataFrame()
    df_categorias = pd.DataFrame()
    df_previsao = pd.DataFrame()

    if not os.path.exists(CAMINHO_BANCO): return df_pag, df_custo, df_energia, df_usinas, df_clientes, df_ucs, df_cadastro_usinas, df_cadastro_clientes, df_despesas, df_categorias, df_previsao

    try:
        conn = sqlite3.connect(CAMINHO_BANCO)
        try: df_pag = pd.read_sql("SELECT * FROM fato_pagamentos", conn)
        except: pass
        try: df_custo = pd.read_sql("SELECT * FROM fato_custos_usina", conn)
        except: pass
        try: df_energia = pd.read_sql("SELECT * FROM fato_balanco", conn)
        except: pass
        try: df_usinas = pd.read_sql("SELECT * FROM dim_usinas", conn)
        except: pass
        try: df_clientes = pd.read_sql("SELECT * FROM dim_clientes", conn)
        except: pass
        try: df_ucs = pd.read_sql("SELECT * FROM dim_ucs", conn)
        except: pass
        try: df_cadastro_usinas = pd.read_sql("SELECT * FROM cadastro_usinas", conn)
        except: pass
        try: df_cadastro_clientes = pd.read_sql("SELECT * FROM cadastro_clientes", conn)
        except: pass
        try: df_despesas = pd.read_sql("SELECT * FROM fato_despesas", conn)
        except: pass
        try: df_categorias = pd.read_sql("SELECT * FROM cadastro_categorias WHERE ativa = 1", conn)
        except: pass
        try: df_previsao = pd.read_sql("SELECT * FROM fato_previsao_faturas", conn)
        except: pass
        conn.close()
    except: pass
    
    # --- PADRONIZAÇÃO E PROTEÇÃO DE COLUNAS ---
    
    # 1. UCs (A proteção principal contra o erro)
    cols_ucs_obrig = ['codigo_uc', 'nome_uc', 'nome_usina_link', 'nome_cliente_link']
    for c in cols_ucs_obrig:
        if c not in df_ucs.columns: df_ucs[c] = "" # Cria coluna vazia se não existir
    
    # Proteção para novos DataFrames
    if df_cadastro_usinas.empty:
        df_cadastro_usinas = pd.DataFrame(columns=['id', 'nome_usina', 'concessionaria', 'potencia_instalada_kw', 'capacidade_mensal_estimada_kwh', 'tarifa_usina'])
    if df_cadastro_clientes.empty:
        df_cadastro_clientes = pd.DataFrame(columns=['id', 'nome_cliente', 'documento', 'tipo_documento', 'email', 'telefone'])
    if df_despesas.empty:
        df_despesas = pd.DataFrame(columns=['id', 'data_transacao', 'tipo', 'categoria', 'descricao', 'valor', 'forma_pagamento', 'observacoes'])
    if df_categorias.empty:
        df_categorias = pd.DataFrame(columns=['id', 'nome_categoria', 'tipo_padrao', 'descricao', 'ativa'])
    
    if not df_ucs.empty:
        df_ucs['codigo_uc'] = df_ucs['codigo_uc'].astype(str).str.replace('.0', '', regex=False)
        df_ucs['nome_usina_link'] = df_ucs['nome_usina_link'].astype(str)
        df_ucs['nome_cliente_link'] = df_ucs['nome_cliente_link'].astype(str)
        # Preenche nome_uc vazio
        mask_sem_nome = (df_ucs['nome_uc'] == "") | (df_ucs['nome_uc'].isna())
        if mask_sem_nome.any():
            df_ucs.loc[mask_sem_nome, 'nome_uc'] = "UC " + df_ucs.loc[mask_sem_nome, 'codigo_uc']
        # Comissão
        if 'comissao' in df_ucs.columns:
            df_ucs['comissao'] = pd.to_numeric(df_ucs['comissao'], errors='coerce').fillna(0)

    # 2. Pagamentos
    if not df_pag.empty: 
        df_pag['data_vencimento'] = pd.to_datetime(df_pag['data_vencimento'])
        df_pag['mes_referencia'] = pd.to_datetime(df_pag['mes_referencia'])
        if 'codigo_uc' in df_pag.columns:
            df_pag['codigo_uc'] = df_pag['codigo_uc'].astype(str).str.replace('.0', '', regex=False)
        if 'nome_usina' in df_pag.columns:
            df_pag['nome_usina'] = df_pag['nome_usina'].astype(str)
        
        cols_num = ['valor_fatura_solar', 'valor_pago', 'energia_compensada_gestor', 'kwh_compensado', 
                   'valor_economia', 'kwh_consumido', 'saldo_creditos', 'tarifa_sem_desconto', 'tarifa_com_desconto']
        for c in cols_num:
            if c in df_pag.columns: df_pag[c] = pd.to_numeric(df_pag[c], errors='coerce').fillna(0)
        # Compatibilidade de nomes: mapeia colunas vindas do importador para nomes esperados
        if 'kwh_compensado_gestor' in df_pag.columns and 'energia_compensada_gestor' not in df_pag.columns:
            df_pag.rename(columns={'kwh_compensado_gestor': 'energia_compensada_gestor'}, inplace=True)
        
        # Se não tiver nome_cliente ou nome_usina, faz merge com UCs
        if not df_pag.empty and not df_ucs.empty:
            if 'nome_cliente' not in df_pag.columns:
                df_pag = df_pag.merge(df_ucs[['codigo_uc', 'nome_cliente_link']], on='codigo_uc', how='left')
                df_pag['nome_cliente'] = df_pag['nome_cliente_link']
            if 'nome_usina' not in df_pag.columns:
                if 'nome_usina_link' not in df_pag.columns:
                    df_pag = df_pag.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_pag['nome_usina'] = df_pag['nome_usina_link']
        
    # 3. Custos
    if not df_custo.empty: 
        df_custo['mes_referencia'] = pd.to_datetime(df_custo['mes_referencia']) 
        if 'nome_usina' in df_custo.columns:
            df_custo['nome_usina'] = df_custo['nome_usina'].astype(str)
        # Normaliza nomes de colunas vindas do importador
        if 'energia_gerada' in df_custo.columns and 'energia_gerada_kwh' not in df_custo.columns:
            df_custo.rename(columns={'energia_gerada': 'energia_gerada_kwh'}, inplace=True)
        if 'custo_operacional' in df_custo.columns and 'custo_fatura' not in df_custo.columns:
            df_custo.rename(columns={'custo_operacional': 'custo_fatura'}, inplace=True)
        cols_num_c = ['valor_bruto', 'valor_fatura', 'energia_gerada_kwh', 'custo_fatura', 'tarifa_aplicavel', 'resultado_bruto', 'resultado_liquido']
        for c in cols_num_c:
            if c in df_custo.columns: df_custo[c] = pd.to_numeric(df_custo[c], errors='coerce').fillna(0)
        
    # 4. Energia (Balanço)
    if not df_energia.empty:
        df_energia['mes_referencia'] = pd.to_datetime(df_energia['mes_referencia'])
        if 'codigo_uc' in df_energia.columns:
            df_energia['codigo_uc'] = df_energia['codigo_uc'].astype(str).str.replace('.0', '', regex=False)
        if 'saldo_creditos' in df_energia.columns:
            df_energia['saldo_creditos'] = pd.to_numeric(df_energia['saldo_creditos'], errors='coerce').fillna(0)
        # Compatibiliza nomes: o importador grava 'kwh_compensado' em fato_balanco
        if 'kwh_compensado' in df_energia.columns and 'energia_compensada_balanco' not in df_energia.columns:
            df_energia.rename(columns={'kwh_compensado': 'energia_compensada_balanco'}, inplace=True)
        if 'energia_recebida_kwh' in df_energia.columns:
            df_energia['energia_recebida_kwh'] = pd.to_numeric(df_energia['energia_recebida_kwh'], errors='coerce').fillna(0)
        if 'energia_compensada_balanco' in df_energia.columns:
            df_energia['energia_compensada_balanco'] = pd.to_numeric(df_energia['energia_compensada_balanco'], errors='coerce').fillna(0)
        if 'percentual_suprido' in df_energia.columns:
            df_energia['percentual_suprido'] = pd.to_numeric(df_energia['percentual_suprido'], errors='coerce').fillna(0)

    # 5. Usinas e Clientes
    if not df_usinas.empty:
        if 'nome_usina' in df_usinas.columns:
            df_usinas['nome_usina'] = df_usinas['nome_usina'].astype(str)
        if 'concessionaria' not in df_usinas.columns: df_usinas['concessionaria'] = "Não Inf."
        if 'potencia_instalada' in df_usinas.columns:
            df_usinas['potencia_instalada'] = pd.to_numeric(df_usinas['potencia_instalada'], errors='coerce').fillna(0)

    if not df_clientes.empty:
        if 'nome_cliente' in df_clientes.columns:
            df_clientes['nome_cliente'] = df_clientes['nome_cliente'].astype(str)
        if 'documento' not in df_clientes.columns: df_clientes['documento'] = ''

    return df_pag, df_custo, df_energia, df_usinas, df_clientes, df_ucs, df_cadastro_usinas, df_cadastro_clientes, df_despesas, df_categorias, df_previsao

# --- FUNÇÃO CENTRAL DE FILTROS ---
def aplicar_filtros_padrao(df_pag, df_energia, df_custo, df_ucs, dt_ini, dt_fim, usina_sel, cli_sel, uc_sel):
    df_p_filt = df_pag.copy()
    df_e_filt = df_energia.copy()
    df_c_filt = df_custo.copy()

    # 1. Filtro Data
    if not df_p_filt.empty and 'data_vencimento' in df_p_filt.columns:
        try:
            df_p_filt = df_p_filt[(df_p_filt['data_vencimento'] >= pd.Timestamp(dt_ini)) & (df_p_filt['data_vencimento'] <= pd.Timestamp(dt_fim))]
        except:
            pass
    if not df_e_filt.empty and 'mes_referencia' in df_e_filt.columns:
        try:
            df_e_filt = df_e_filt[(df_e_filt['mes_referencia'] >= pd.Timestamp(dt_ini)) & (df_e_filt['mes_referencia'] <= pd.Timestamp(dt_fim))]
        except:
            pass
    if not df_c_filt.empty and 'mes_referencia' in df_c_filt.columns:
        try:
            df_c_filt = df_c_filt[(df_c_filt['mes_referencia'] >= pd.Timestamp(dt_ini)) & (df_c_filt['mes_referencia'] <= pd.Timestamp(dt_fim))]
        except:
            pass

    # 2. Hierarquia (Usina -> Cliente -> UC) - Normaliza tudo para comparação
    ucs_validas = []
    usinas_validas = []

    # Normaliza seleções (remove espaços, lowercase)
    uc_sel_norm = [str(x).strip().lower() for x in uc_sel] if uc_sel else []
    cli_sel_norm = [str(x).strip().lower() for x in cli_sel] if cli_sel else []
    usina_sel_norm = [str(x).strip().lower() for x in usina_sel] if usina_sel else []

    if uc_sel_norm and not df_ucs.empty:
        # Normaliza df_ucs para comparação
        df_ucs_norm = df_ucs.copy()
        if 'nome_uc' in df_ucs_norm.columns:
            df_ucs_norm['nome_uc_norm'] = df_ucs_norm['nome_uc'].astype(str).str.strip().str.lower()
            mask = df_ucs_norm['nome_uc_norm'].isin(uc_sel_norm)
            ucs_validas = df_ucs_norm[mask]['codigo_uc'].unique().tolist()
            if 'nome_usina_link' in df_ucs_norm.columns:
                usinas_validas = df_ucs_norm[mask]['nome_usina_link'].unique().tolist()
    elif cli_sel_norm and not df_ucs.empty:
        # Normaliza df_ucs para comparação
        df_ucs_norm = df_ucs.copy()
        if 'nome_cliente_link' in df_ucs_norm.columns:
            df_ucs_norm['nome_cliente_norm'] = df_ucs_norm['nome_cliente_link'].astype(str).str.strip().str.lower()
            mask = df_ucs_norm['nome_cliente_norm'].isin(cli_sel_norm)
            ucs_validas = df_ucs_norm[mask]['codigo_uc'].unique().tolist()
            if 'nome_usina_link' in df_ucs_norm.columns:
                usinas_validas = df_ucs_norm[mask]['nome_usina_link'].unique().tolist()
    elif usina_sel_norm and not df_ucs.empty:
        # Normaliza df_ucs para comparação
        df_ucs_norm = df_ucs.copy()
        if 'nome_usina_link' in df_ucs_norm.columns:
            df_ucs_norm['nome_usina_norm'] = df_ucs_norm['nome_usina_link'].astype(str).str.strip().str.lower()
            mask = df_ucs_norm['nome_usina_norm'].isin(usina_sel_norm)
            ucs_validas = df_ucs_norm[mask]['codigo_uc'].unique().tolist()
        usinas_validas = usina_sel_norm
    
    # Aplica filtros de UC
    if ucs_validas:
        if not df_p_filt.empty and 'codigo_uc' in df_p_filt.columns:
            # Normaliza codigo_uc para comparação
            df_p_filt['codigo_uc_norm'] = df_p_filt['codigo_uc'].astype(str).str.strip().str.lower()
            ucs_validas_norm = [str(x).strip().lower() for x in ucs_validas]
            df_p_filt = df_p_filt[df_p_filt['codigo_uc_norm'].isin(ucs_validas_norm)]
            df_p_filt = df_p_filt.drop(columns=['codigo_uc_norm'], errors='ignore')
        
        if not df_e_filt.empty and 'codigo_uc' in df_e_filt.columns:
            df_e_filt['codigo_uc_norm'] = df_e_filt['codigo_uc'].astype(str).str.strip().str.lower()
            ucs_validas_norm = [str(x).strip().lower() for x in ucs_validas]
            df_e_filt = df_e_filt[df_e_filt['codigo_uc_norm'].isin(ucs_validas_norm)]
            df_e_filt = df_e_filt.drop(columns=['codigo_uc_norm'], errors='ignore')
    
    # Aplica filtros de Usina
    if usinas_validas and not df_c_filt.empty and 'nome_usina' in df_c_filt.columns:
        df_c_filt['nome_usina_norm'] = df_c_filt['nome_usina'].astype(str).str.strip().str.lower()
        usinas_validas_norm = [str(x).strip().lower() for x in usinas_validas]
        df_c_filt = df_c_filt[df_c_filt['nome_usina_norm'].isin(usinas_validas_norm)]
        df_c_filt = df_c_filt.drop(columns=['nome_usina_norm'], errors='ignore')
    
    return df_p_filt, df_e_filt, df_c_filt

def inicializar_banco():
    """Garante que o banco de dados existe e tem o usuário admin"""
    try:
        # Verifica se o banco existe
        if not os.path.exists(CAMINHO_BANCO):
            # Cria a estrutura do banco
            importar_dados.resetar_banco()
            return
        
        # Verifica se existe algum usuário
        conn = sqlite3.connect(CAMINHO_BANCO)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        count = cursor.fetchone()[0]
        conn.close()
        
        # Se não houver usuários, cria o admin
        if count == 0:
            importar_dados.resetar_banco()
    except Exception as e:
        # Se houver erro, tenta criar o banco
        try:
            importar_dados.resetar_banco()
        except:
            pass

def pagina_login():
    """Página de login"""
    # Inicializa o banco antes do login
    inicializar_banco()
    
    st.title(config.LOGIN_TITLE)
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        with st.form("login_form"):
            username = st.text_input("Usuário", key="login_user")
            senha = st.text_input("Senha", type="password", key="login_pass")
            submitted = st.form_submit_button("Entrar", use_container_width=True)
            
            if submitted:
                if username and senha:
                    usuario = verificar_login(username, senha)
                    if usuario:
                        st.session_state['usuario_logado'] = usuario
                        st.session_state['usuario_id'] = usuario['id']
                        st.session_state['permissoes'] = obter_permissoes_usuario(usuario['id'])
                        st.success(f"Bem-vindo, {usuario['nome_completo']}!")
                        st.rerun()
                    else:
                        st.error("Usuário ou senha incorretos!")
                else:
                    st.warning("Preencha usuário e senha!")

def main():
    # Verifica se o usuário está logado
    if 'usuario_logado' not in st.session_state:
        pagina_login()
        return
    
    usuario = st.session_state['usuario_logado']
    permissoes = st.session_state.get('permissoes', [])
    
    # Sidebar com informações do usuário
    st.sidebar.image("https://cdn-icons-png.flaticon.com/512/869/869869.png", width=50)
    st.sidebar.markdown(f"**Usuário:** {usuario['nome_completo']}")
    st.sidebar.markdown(f"*@{usuario['username']}*")
    
    if st.sidebar.button("🚪 Sair", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Mapeamento de abas com permissões
    opcoes_abas_disponiveis = {
        "📊 Visão Geral": ("visao_geral", "visao_geral"),
        "💰 Visão Financeira": ("financeiro", "visao_financeira"),
        "🏭 Visão Usina": ("usinas", "visao_usina"),
        "📈 Visão Comercial": ("comercial", "visao_comercial"),
        "🔎 Visão Cliente": ("cliente", "visao_cliente"),
        "📝 Cadastros": ("cadastros", "cadastros"),
        "📄 Dados Brutos": ("dados_brutos", "importar_dados"),
        "👥 Gerenciar Usuários": ("usuarios", "gerenciar_usuarios")
    }
    
    # Filtra abas baseado em permissões
    opcoes_abas = {}
    for nome, (chave, perm) in opcoes_abas_disponiveis.items():
        if perm in permissoes or "gerenciar_usuarios" in permissoes:
            opcoes_abas[nome] = chave
    
    aba_selecionada = st.sidebar.selectbox(
        "**Navegação**",
        options=list(opcoes_abas.keys()),
        key="aba_principal"
    )
    
    aba_atual = opcoes_abas[aba_selecionada]
    
    st.sidebar.markdown("---")
    
    with st.sidebar.expander("📂 UPLOAD DE ARQUIVOS", expanded=False):
        uploaded_files = st.file_uploader("Selecione os Excel", accept_multiple_files=True)
        if uploaded_files:
            if st.button("PROCESSAR DADOS", use_container_width=True):
                os.makedirs(PASTA_DADOS, exist_ok=True)
                with st.spinner("Processando arquivos..."):
                    for file in uploaded_files:
                        with open(os.path.join(PASTA_DADOS, file.name), "wb") as f:
                            f.write(file.getbuffer())
                    importar_dados.rodar_atualizacao_completa(resetar=False)
                st.success("✅ Concluído! Recarregando...")
                st.rerun()
        
        st.markdown("---")
        if st.button("🔄 Atualizar Banco de Dados", use_container_width=True):
            with st.spinner("Atualizando banco de dados..."):
                importar_dados.rodar_atualizacao_completa(resetar=False)
            st.success("✅ Banco atualizado!")
            st.rerun()
    
    # Atualiza banco de dados automaticamente uma vez por sessão
    if 'banco_atualizado' not in st.session_state:
        with st.spinner("🔄 Atualizando banco de dados..."):
            try:
                importar_dados.rodar_atualizacao_completa(resetar=False)
                st.session_state['banco_atualizado'] = True
            except Exception as e:
                # Se houver erro, não bloqueia o app
                pass

    df_pag, df_custo, df_energia, df_usinas, df_clientes, df_ucs, df_cadastro_usinas, df_cadastro_clientes, df_despesas, df_categorias, df_previsao = carregar_dados_banco()
    
    # Mescla cadastros manuais com dados importados
    if not df_cadastro_usinas.empty:
        # Adiciona usinas do cadastro manual às usinas existentes
        for _, row in df_cadastro_usinas.iterrows():
            if row['nome_usina'] not in df_usinas['nome_usina'].values if not df_usinas.empty else True:
                nova_usina = pd.DataFrame([{
                    'nome_usina': row['nome_usina'],
                    'concessionaria': row.get('concessionaria', ''),
                    'potencia_instalada': row.get('potencia_instalada_kw', 0),
                    'capacidade_mensal_estimada_kwh': row.get('capacidade_mensal_estimada_kwh', 0)
                }])
                df_usinas = pd.concat([df_usinas, nova_usina], ignore_index=True)
    
    if not df_cadastro_clientes.empty:
        # Adiciona clientes do cadastro manual aos clientes existentes
        for _, row in df_cadastro_clientes.iterrows():
            if row['nome_cliente'] not in df_clientes['nome_cliente'].values if not df_clientes.empty else True:
                novo_cliente = pd.DataFrame([{
                    'nome_cliente': row['nome_cliente'],
                    'documento': row.get('documento', ''),
                    'email': row.get('email', ''),
                    'telefone': row.get('telefone', '')
                }])
                df_clientes = pd.concat([df_clientes, novo_cliente], ignore_index=True)

    min_date = datetime(2025, 1, 1)
    max_date = datetime(2025, 12, 31)
    if not df_pag.empty:
        try:
            min_date = df_pag['data_vencimento'].min().to_pydatetime()
            max_date = df_pag['data_vencimento'].max().to_pydatetime()
        except: pass
    
    # Converte para date para uso em date_input
    # Usa valores amplos para permitir seleção de qualquer data
    min_date_obj = date(2020, 1, 1)  # Permite selecionar datas desde 2020
    max_date_obj = date(2030, 12, 31)  # Permite selecionar datas até 2030

    st.title(config.PANEL_TITLE)

    # =========================================================================
    # ABA 1: VISÃO GERAL (Painel Executivo)
    # =========================================================================
    if aba_atual == "visao_geral":
        # Verifica permissão
        if "visao_geral" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        
        st.markdown("### 🎯 Visão Geral - Painel Executivo")
        
        # Filtros simplificados
        with st.expander("🔍 FILTROS", expanded=False):
            f1, f2, f3 = st.columns(3)
            
            # Seletor de período - padrão "Anual" na primeira vez
            periodo_default = st.session_state.get('periodo_t1', 'Anual')
            periodo_sel = f1.selectbox("Período", ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"], 
                                      index=["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"].index(periodo_default) if periodo_default in ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"] else 4,
                                      key="periodo_t1")
            
            # Calcula datas baseado no período selecionado
            hoje = date.today()
            dt_fim_t1_base = hoje
            if periodo_sel == "Mensal":
                dt_ini_t1_base = dt_fim_t1_base - timedelta(days=30)
            elif periodo_sel == "Bimestral":
                dt_ini_t1_base = dt_fim_t1_base - timedelta(days=60)
            elif periodo_sel == "Trimestral":
                dt_ini_t1_base = dt_fim_t1_base - timedelta(days=90)
            elif periodo_sel == "Semestral":
                dt_ini_t1_base = dt_fim_t1_base - timedelta(days=180)
            elif periodo_sel == "Anual":
                dt_ini_t1_base = dt_fim_t1_base - timedelta(days=365)
            else:  # Personalizado
                dt_ini_t1_base = date(2020, 1, 1)
                dt_fim_t1_base = hoje
            
            # Garante que início não é maior que fim
            dt_ini_t1_base = min(dt_ini_t1_base, dt_fim_t1_base)  # Início não pode ser maior que fim
            
            # Sempre permite ajustar o período com datas - sem limitações de min/max
            try:
                dt_ini_t1 = f2.date_input("Data Início", dt_ini_t1_base, key="dt_ini_t1", format="DD/MM/YYYY")
                dt_fim_t1 = f3.date_input("Data Fim", dt_fim_t1_base, key="dt_fim_t1", format="DD/MM/YYYY")
            except TypeError:
                dt_ini_t1 = f2.date_input("Data Início", dt_ini_t1_base, key="dt_ini_t1")
                dt_fim_t1 = f3.date_input("Data Fim", dt_fim_t1_base, key="dt_fim_t1")

        # Processamento - sem filtros de usina/cliente/UC
        df_p_t1, df_e_t1, df_c_t1 = aplicar_filtros_padrao(df_pag, df_energia, df_custo, df_ucs, dt_ini_t1, dt_fim_t1, [], [], [])

        # ========== KPIs de Volume ==========
        # Total de kWh comercializados/compensados - Coluna O: Energia Compensada (kWh)
        kwh_total = df_p_t1['kwh_compensado'].sum() if not df_p_t1.empty else 0        
        # kWh acumulado (Banco de energia) - Coluna Q: Saldo de Créditos (kWh)
        banco = df_p_t1['saldo_creditos'].sum() if not df_p_t1.empty else 0
        
        # Taxa de ocupação global - usinas (Dim) + balanço_mensal (Fato)
        # Cruzar "Potência instalada" (Coluna D - Usinas) com soma de "Energia Compensada" (Coluna G - Balanço)
        if not df_usinas.empty and 'potencia_instalada' in df_usinas.columns:
            potencia_total = df_usinas['potencia_instalada'].sum()
        else:
            potencia_total = 0
        
        # Energia Compensada do balanço (Coluna G)
        energia_compensada_balanco = df_e_t1['energia_compensada_balanco'].sum() if not df_e_t1.empty and 'energia_compensada_balanco' in df_e_t1.columns else 0
        
        # Taxa de ocupação = (Energia Compensada / Potência Instalada * fator) * 100
        # Fator de geração estimado (horas médias de sol por mês ~ 150h)
        fator_geracao = 150
        capacidade_estimada_kwh = potencia_total * fator_geracao
        ocupacao = (energia_compensada_balanco / capacidade_estimada_kwh * 100) if capacidade_estimada_kwh > 0 else 0
        
        # ========== KPIs Financeiros de Topo ==========
        # Faturamento Total - Coluna M: Valor devido (R$)
        faturamento = df_p_t1['valor_fatura_solar'].sum() if not df_p_t1.empty else 0
        
        # Margem Média Global (%) - Faturamento Total / Receita Líquida * 100
        # Faturamento Total = Coluna M: Valor devido (R$)
        # Receita Líquida = Coluna Z: Valor pago (R$) - O que realmente entrou no caixa
        receita_liquida = df_p_t1['valor_pago'].sum() if not df_p_t1.empty and 'valor_pago' in df_p_t1.columns else 0
        
        if receita_liquida > 0:
            margem_media_global = (faturamento / receita_liquida) * 100
        else:
            margem_media_global = 0
        # Ticket Médio Global (R$) - Coluna M: Valor devido (R$) - Média desta coluna
        ticket_medio_global = df_p_t1['valor_fatura_solar'].mean() if not df_p_t1.empty else 0
        
        # ========== KPIs de Carteira ==========
        # Total de Clientes Ativos - Coluna C: Cliente - Contar nomes únicos
        # Se não tiver nome_cliente direto, faz merge com UCs
        if not df_p_t1.empty:
            if 'nome_cliente' in df_p_t1.columns:
                total_clientes = df_p_t1['nome_cliente'].nunique()
            elif not df_ucs.empty:
                # Faz merge para pegar nome_cliente_link
                df_p_com_cliente = df_p_t1.merge(df_ucs[['codigo_uc', 'nome_cliente_link']], on='codigo_uc', how='left')
                total_clientes = df_p_com_cliente['nome_cliente_link'].nunique() if 'nome_cliente_link' in df_p_com_cliente.columns else 0
            else:
                total_clientes = 0
        else:
            total_clientes = 0
        
        # Desconto Médio Concedido (%) - (Tarifa sem desconto(Coluna T) - Tarifa com desconto(Coluna U)) / Tarifa sem desconto(Coluna T)
        if not df_p_t1.empty:
            if 'tarifa_sem_desconto' in df_p_t1.columns and 'tarifa_com_desconto' in df_p_t1.columns:
                df_p_t1_copy = df_p_t1.copy()
                df_p_t1_copy['desconto_linha'] = ((df_p_t1_copy['tarifa_sem_desconto'] - df_p_t1_copy['tarifa_com_desconto']) / df_p_t1_copy['tarifa_sem_desconto'] * 100).replace([np.inf, -np.inf], 0)
                desconto_medio_concedido = df_p_t1_copy['desconto_linha'].mean() if not df_p_t1_copy.empty else 0
            else:
                desconto_medio_concedido = 0
        else:
            desconto_medio_concedido = 0
        
        # Concessionárias Atendidas - Planilha usinas (Dim) - Coluna E (Distribuidora)
        concessionarias_unicas = sorted(df_usinas['concessionaria'].unique().tolist()) if not df_usinas.empty and 'concessionaria' in df_usinas.columns else []
        concessionarias_str = ", ".join(concessionarias_unicas) if concessionarias_unicas else "Nenhuma"

        # Layout compacto estilo dashboard - KPIs em 2 linhas (4 por linha)
        st.markdown("---")
        # Primeira linha
        kpi1, kpi2, kpi3, kpi4 = st.columns(4)
        kpi1.metric("Faturamento Total", f"R$ {faturamento/1000:.1f}K" if faturamento >= 1000 else formatar_moeda_br(faturamento, 0))
        kpi2.metric("Margem Média", f"{margem_media_global:.1f}%")
        kpi3.metric("Ticket Médio", f"R$ {ticket_medio_global/1000:.1f}K" if ticket_medio_global >= 1000 else formatar_moeda_br(ticket_medio_global, 0))
        kpi4.metric("kWh Total", f"{kwh_total/1000:.1f}K" if kwh_total >= 1000 else formatar_numero_br(kwh_total, 0))
        
        # Segunda linha
        kpi5, kpi6, kpi7, kpi8 = st.columns(4)
        kpi5.metric("kWh Acumulado", f"{banco/1000:.1f}K" if banco >= 1000 else formatar_numero_br(banco, 0))
        kpi6.metric("Ocupação", f"{ocupacao:.1f}%")
        kpi7.metric("Clientes Ativos", formatar_numero_br(total_clientes, 0))
        kpi8.metric("Desconto Médio", f"{desconto_medio_concedido:.1f}%")
        
        st.markdown("---")
        
        # Gráficos em duas colunas
        col_graf1, col_graf2 = st.columns(2)
        
        with col_graf1:
            # Gráfico de tendência de receita
            if not df_p_t1.empty:
                df_receita_periodo = df_p_t1.groupby('data_vencimento')['valor_fatura_solar'].sum().reset_index()
                df_receita_periodo.columns = ['data', 'receita']
                # Formata data para exibição
                df_receita_periodo['data_str'] = df_receita_periodo['data'].apply(formatar_data_br)
                fig_receita = px.line(df_receita_periodo, x='data', y='receita', 
                                      title="Faturamento por Período",
                                      color_discrete_sequence=[COR_PRIMARIA])
                fig_receita.update_layout(height=280, showlegend=False, font=dict(size=11))
                fig_receita.update_xaxes(title_text="", tickfont=dict(size=10), tickformat='%d/%m/%Y')
                fig_receita.update_yaxes(title_text="", tickfont=dict(size=10))
                st.plotly_chart(fig_receita, use_container_width=True)
        
        with col_graf2:
            # Gráfico de kWh por período
            if not df_p_t1.empty:
                df_kwh_periodo = df_p_t1.groupby('data_vencimento')['kwh_compensado'].sum().reset_index()
                df_kwh_periodo.columns = ['data', 'kwh']
                fig_kwh = px.bar(df_kwh_periodo, x='data', y='kwh', 
                                 title="kWh Compensado por Período",
                                 color_discrete_sequence=[COR_AZUL])
                fig_kwh.update_layout(height=280, showlegend=False, font=dict(size=11))
                fig_kwh.update_xaxes(title_text="", tickfont=dict(size=10), tickformat='%d/%m/%Y')
                fig_kwh.update_yaxes(title_text="", tickfont=dict(size=10))
                st.plotly_chart(fig_kwh, use_container_width=True)
        
        # Informações adicionais
        st.markdown("---")
        info1, info2 = st.columns(2)
        with info1:
            st.markdown(f"**Concessionárias Atendidas:** {concessionarias_str}")
        with info2:
            periodo_str = f"{formatar_data_br(dt_ini_t1)} a {formatar_data_br(dt_fim_t1)}"
            st.markdown(f"**Período:** {periodo_str}")
        
        # Botão de download PDF
        st.markdown("---")
        col_btn1, col_btn2 = st.columns([1, 5])
        with col_btn1:
            dados_pdf = {
                "Volume": {
                    "kWh Comercializado/Compensado": formatar_numero_br(kwh_total, 0),
                    "kWh Acumulados": formatar_numero_br(banco, 0),
                    "Taxa de Ocupação": f"{ocupacao:.1f}%"
                },
                "Financeiro": {
                    "Total Revenue": formatar_moeda_br(faturamento, 2),
                    "Margem Média Global": f"{margem_media_global:.1f}%",
                    "Ticket Médio Global": formatar_moeda_br(ticket_medio_global, 2)
                },
                "Carteira": {
                    "Clientes Ativos": f"{total_clientes:,}",
                    "Desconto Médio": f"{desconto_medio_concedido:.1f}%",
                    "Concessionárias": concessionarias_str
                }
            }
            periodo_str = f"{formatar_data_br(dt_ini_t1)} a {formatar_data_br(dt_fim_t1)}"
            pdf_bytes = gerar_relatorio_pdf("Visão Geral", dados_pdf, periodo_str)
            st.download_button("📥 Baixar PDF", data=pdf_bytes, file_name="visao_geral.pdf", mime="application/pdf")

    # =========================================================================
    # ABA 2: VISÃO FINANCEIRA
    # =========================================================================
    elif aba_atual == "financeiro":
        # Verifica permissão
        if "visao_financeira" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        st.markdown("### 💼 Visão Financeira")
        st.markdown("*Objetivo: Entender a rentabilidade real e fluxo de caixa*")
        
        with st.expander("🔍 FILTROS", expanded=False):
            f1, f2, f3, f4, f5 = st.columns(5)
            
            # Seletor de período - padrão "Anual" na primeira vez
            periodo_default_t2 = st.session_state.get('periodo_t2', 'Anual')
            periodo_sel_t2 = f1.selectbox("Período", ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"], 
                                         index=["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"].index(periodo_default_t2) if periodo_default_t2 in ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"] else 4,
                                         key="periodo_t2")
            
            # Calcula datas baseado no período selecionado
            hoje = date.today()
            dt_fim_t2_base = hoje
            if periodo_sel_t2 == "Mensal":
                dt_ini_t2_base = dt_fim_t2_base - timedelta(days=30)
            elif periodo_sel_t2 == "Bimestral":
                dt_ini_t2_base = dt_fim_t2_base - timedelta(days=60)
            elif periodo_sel_t2 == "Trimestral":
                dt_ini_t2_base = dt_fim_t2_base - timedelta(days=90)
            elif periodo_sel_t2 == "Semestral":
                dt_ini_t2_base = dt_fim_t2_base - timedelta(days=180)
            elif periodo_sel_t2 == "Anual":
                dt_ini_t2_base = dt_fim_t2_base - timedelta(days=365)
            else:  # Personalizado
                dt_ini_t2_base = date(2020, 1, 1)
                dt_fim_t2_base = hoje
            
            # Garante que início não é maior que fim
            dt_ini_t2_base = min(dt_ini_t2_base, dt_fim_t2_base)
            
            # Sempre permite ajustar o período com datas - sem limitações de min/max
            try:
                dt_ini_t2 = f2.date_input("Data Início", dt_ini_t2_base, key="dt_ini_t2", format="DD/MM/YYYY")
                dt_fim_t2 = f3.date_input("Data Fim", dt_fim_t2_base, key="dt_fim_t2", format="DD/MM/YYYY")
            except TypeError:
                dt_ini_t2 = f2.date_input("Data Início", dt_ini_t2_base, key="dt_ini_t2")
                dt_fim_t2 = f3.date_input("Data Fim", dt_fim_t2_base, key="dt_fim_t2")
            
            lista_usinas_t2 = sorted(df_usinas['nome_usina'].unique().tolist()) if not df_usinas.empty else []
            usina_sel_t2 = f4.multiselect("Filtrar Usina", lista_usinas_t2, key="u_t2")
            
            lista_cli_t2 = sorted(df_clientes['nome_cliente'].unique().tolist()) if not df_clientes.empty else []
            if usina_sel_t2 and not df_ucs.empty:
                ucs_filtradas = df_ucs[df_ucs['nome_usina_link'].isin(usina_sel_t2)]
                lista_cli_t2 = sorted(ucs_filtradas['nome_cliente_link'].unique().tolist())
            cli_sel_t2 = f5.multiselect("Filtrar Cliente", lista_cli_t2, key="c_t2")

        # Seletor de Regime (Obrigatório)
        st.markdown("---")
        regime = st.radio("**Regime:**", ["Competência (Receita Faturada)", "Caixa (Dinheiro na Conta)"], horizontal=True, key="regime_t2")

        df_p_t2, _, df_c_t2 = aplicar_filtros_padrao(df_pag, df_energia, df_custo, df_ucs, dt_ini_t2, dt_fim_t2, usina_sel_t2, cli_sel_t2, [])

        # Lógica do Regime: Competência vs Caixa
        if "Caixa" in regime:
            # Caixa: filtra apenas o que já foi pago (valor_pago > 0 ou status = Recebido/Pago)
            if not df_p_t2.empty:
                # Filtra por valor pago > 0 OU status de recebido
                mask_pago = False
                if 'valor_pago' in df_p_t2.columns:
                    mask_pago = df_p_t2['valor_pago'] > 0
                if 'status' in df_p_t2.columns:
                    mask_status = df_p_t2['status'].str.contains('Recebido|Pago|Em dia', case=False, na=False)
                    mask_pago = mask_pago | mask_status if isinstance(mask_pago, pd.Series) else mask_status
                if isinstance(mask_pago, pd.Series):
                    df_p_t2 = df_p_t2[mask_pago]
                else:
                    # Se não tem coluna de pagamento, não filtra (mostra tudo)
                    pass
            # Para custos, não filtra por pagamento (custos são sempre em competência)
            # Os custos já foram filtrados por período de referência no aplicar_filtros_padrao
        else:
            # Competência: mostra tudo, independente de pagamento
            # Não precisa filtrar nada, já mostra todas as receitas faturadas
            pass

        # ========== DRE Gerencial conforme especificações ==========
        # Receita Bruto Total - Coluna M: Valor devido (R$)
        # Competência: soma tudo | Caixa: soma apenas o que foi pago (já filtrado acima)
        rec_bruta = df_p_t2['valor_fatura_solar'].sum() if not df_p_t2.empty else 0
        
        # Receita Líquido - Coluna Y: Valor pago (R$) - O que realmente entrou no caixa
        # Sempre mostra o valor pago, independente do regime
        rec_liq_caixa = df_p_t2['valor_pago'].sum() if not df_p_t2.empty and 'valor_pago' in df_p_t2.columns else 0
        
        # Calcula impostos das despesas antes de usar
        # Filtra despesas pelo período do DRE
        impostos_despesas = 0
        if not df_despesas.empty:
            df_despesas['data_transacao'] = pd.to_datetime(df_despesas['data_transacao'], errors='coerce')
            df_despesas_dre = df_despesas[
                (df_despesas['data_transacao'] >= pd.Timestamp(dt_ini_t2)) &
                (df_despesas['data_transacao'] <= pd.Timestamp(dt_fim_t2))
            ]
            # Impostos: soma todas as saídas com categoria contendo "imposto"
            if not df_despesas_dre.empty:
                impostos_despesas = df_despesas_dre[
                    (df_despesas_dre['tipo'] == 'SAIDA') & 
                    (df_despesas_dre['categoria'].str.contains('imposto', case=False, na=False))
                ]['valor'].sum()
        
        # Impostos: 10% sobre faturamento bruto + impostos cadastrados nas despesas
        impostos_calculados = rec_bruta * 0.10
        impostos = impostos_calculados + impostos_despesas
        rec_liq = rec_bruta - impostos
        
        # Quantidade de faturas emitidas - Contagem de linhas
        qtd_faturas_emitidas = len(df_p_t2) if not df_p_t2.empty else 0
        
        # Status de Inadimplência Geral - Coluna A: Status
        # Filtrar por status diferentes de "Recebido" (ex: "Atrasado", "Pendente")
        if not df_p_t2.empty and 'status' in df_p_t2.columns:
            status_validos = df_p_t2['status'].notna()
            df_status = df_p_t2[status_validos].copy()
            qtd_em_dia = len(df_status[df_status['status'].str.contains('Recebido|Pago|Em dia', case=False, na=False)])
            qtd_atrasado = len(df_status[df_status['status'].str.contains('Atrasado', case=False, na=False)])
            qtd_inadimplente = len(df_status[df_status['status'].str.contains('Inadimplente|Pendente', case=False, na=False)])
            pct_inadimplencia = (qtd_inadimplente / qtd_faturas_emitidas * 100) if qtd_faturas_emitidas > 0 else 0
        else:
            # Fallback: calcula por data de vencimento
            hoje = pd.Timestamp(date.today())
            df_p_t2_copy = df_p_t2.copy()
            df_p_t2_copy['status_calc'] = df_p_t2_copy['data_vencimento'].apply(
                lambda x: 'Em dia' if x >= hoje else ('Atrasado' if (hoje - x).days <= 30 else 'Inadimplente')
            )
            qtd_em_dia = len(df_p_t2_copy[df_p_t2_copy['status_calc'] == 'Em dia'])
            qtd_atrasado = len(df_p_t2_copy[df_p_t2_copy['status_calc'] == 'Atrasado'])
            qtd_inadimplente = len(df_p_t2_copy[df_p_t2_copy['status_calc'] == 'Inadimplente'])
            pct_inadimplencia = (qtd_inadimplente / qtd_faturas_emitidas * 100) if qtd_faturas_emitidas > 0 else 0
        
        # Margem Bruta (R$) - (Valor devido (Coluna M) - (Energia Compensada (Coluna O) x Tarifa Aplicável (Relatório UFV))
        if not df_p_t2.empty and not df_c_t2.empty:
            # Primeiro, precisa ter nome_usina nos pagamentos (faz merge se necessário)
            df_p_com_usina = df_p_t2.copy()
            if 'nome_usina' not in df_p_com_usina.columns and not df_ucs.empty:
                df_p_com_usina = df_p_com_usina.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_p_com_usina['nome_usina'] = df_p_com_usina['nome_usina_link']
            
            # Cria chave de mês para fazer merge correto (formato YYYY-MM)
            df_p_com_usina['chave_mes'] = pd.to_datetime(df_p_com_usina['mes_referencia']).dt.strftime('%Y-%m')
            df_c_t2_copy = df_c_t2.copy()
            df_c_t2_copy['chave_mes'] = pd.to_datetime(df_c_t2_copy['mes_referencia']).dt.strftime('%Y-%m')
            
            # Normaliza nomes de usina para comparação
            df_p_com_usina['nome_usina_norm'] = df_p_com_usina['nome_usina'].astype(str).str.strip().str.lower()
            df_c_t2_copy['nome_usina_norm'] = df_c_t2_copy['nome_usina'].astype(str).str.strip().str.lower()
            
            # Merge pagamentos com custos por usina E mês para pegar tarifa aplicável
            df_p_com_tarifa = df_p_com_usina.merge(
                df_c_t2_copy[['nome_usina_norm', 'chave_mes', 'tarifa_aplicavel']], 
                on=['nome_usina_norm', 'chave_mes'], 
                how='left'
            )
            
            # Se não encontrou por mês, tenta apenas por usina (usa média)
            mask_sem_tarifa = df_p_com_tarifa['tarifa_aplicavel'].isna()
            if mask_sem_tarifa.any():
                # Busca tarifa média por usina
                tarifas_por_usina = df_c_t2_copy.groupby('nome_usina_norm')['tarifa_aplicavel'].mean().reset_index()
                tarifas_por_usina.columns = ['nome_usina_norm', 'tarifa_media']
                df_p_com_tarifa = df_p_com_tarifa.merge(tarifas_por_usina, on='nome_usina_norm', how='left')
                df_p_com_tarifa.loc[mask_sem_tarifa, 'tarifa_aplicavel'] = df_p_com_tarifa.loc[mask_sem_tarifa, 'tarifa_media']
            
            df_p_com_tarifa['custo_energia_linha'] = df_p_com_tarifa['kwh_compensado'] * df_p_com_tarifa['tarifa_aplicavel'].fillna(0)
            df_p_com_tarifa['margem_bruta_linha'] = df_p_com_tarifa['valor_fatura_solar'] - df_p_com_tarifa['custo_energia_linha']
            margem_bruta = df_p_com_tarifa['margem_bruta_linha'].sum()
        else:
            margem_bruta = 0
        
        # Margem Média (%) - (Soma das Margens Brutas / Soma do Valor Devido (Coluna M)) * 100
        margem_media = (margem_bruta / rec_bruta * 100) if rec_bruta > 0 else 0
        
        # ========== Custos Totais (Drill-down) ==========
        # IMPORTANTE: Custos são sempre em COMPETÊNCIA (não dependem de pagamento)
        # Custo de Energia (Repasse) - Relatório UFV - Resultado Líquido
        # O Resultado Líquido é o valor que vai para o dono da usina (custo de energia)
        custo_energia = 0
        if not df_c_t2.empty:
            if 'resultado_liquido' in df_c_t2.columns:
                # Soma todos os valores de resultado_liquido (ignora NaN e zeros negativos)
                custo_energia = df_c_t2['resultado_liquido'].fillna(0).sum()
                # Se ainda estiver zerado, verifica se há valores não-nulos
                if custo_energia == 0:
                    valores_nao_nulos = df_c_t2['resultado_liquido'].notna().sum()
                    valores_maior_zero = (df_c_t2['resultado_liquido'] > 0).sum()
                    if valores_nao_nulos == 0:
                        st.warning("⚠️ Custo de Energia (Resultado Líquido) está zerado. Verifique se os relatórios UFV foram importados corretamente e se o campo 'Resultado Líquido' foi encontrado.")
                    elif valores_maior_zero == 0 and valores_nao_nulos > 0:
                        st.warning(f"⚠️ Custo de Energia: {valores_nao_nulos} registros encontrados, mas todos estão zerados. Verifique os valores nos relatórios UFV.")
            else:
                st.warning("⚠️ Coluna 'resultado_liquido' não encontrada nos dados de custos.")
        else:
            # Verifica se há dados no banco original
            if df_custo.empty:
                st.warning("⚠️ Nenhum dado de custos encontrado no banco. Verifique se os relatórios UFV foram importados.")
            else:
                st.info("ℹ️ Nenhum dado de custos no período selecionado. Ajuste os filtros de data ou usina.")
        
        # Custo Operacional - Relatório UFV - Custo Fatura
        # O Custo Fatura é o custo de conexão/disponibilidade da usina
        custo_op = 0
        if not df_c_t2.empty:
            if 'custo_fatura' in df_c_t2.columns:
                # Soma todos os valores de custo_fatura (ignora NaN)
                custo_op = df_c_t2['custo_fatura'].fillna(0).sum()
                # Se ainda estiver zerado, verifica se há valores não-nulos
                if custo_op == 0:
                    valores_nao_nulos = df_c_t2['custo_fatura'].notna().sum()
                    valores_maior_zero = (df_c_t2['custo_fatura'] > 0).sum()
                    if valores_nao_nulos == 0:
                        st.warning("⚠️ Custo Operacional (Custo Fatura) está zerado. Verifique se o campo 'Custo Fatura' foi encontrado nos relatórios UFV.")
                    elif valores_maior_zero == 0 and valores_nao_nulos > 0:
                        st.warning(f"⚠️ Custo Operacional: {valores_nao_nulos} registros encontrados, mas todos estão zerados. Verifique os valores nos relatórios UFV.")
            else:
                st.warning("⚠️ Coluna 'custo_fatura' não encontrada nos dados de custos.")
        
        # Comercial (Comissões) - Planilha ucs (Dim) - Coluna P: Comissão
        if not df_p_t2.empty and not df_ucs.empty:
            df_p_com_comissao = df_p_t2.merge(df_ucs[['codigo_uc', 'comissao']], on='codigo_uc', how='left')
            custo_com = df_p_com_comissao['comissao'].sum() if 'comissao' in df_p_com_comissao.columns else 0
        else:
            custo_com = 0
        
        total_custos = custo_energia + custo_op + custo_com
        
        # Faturamento Previsto (para fluxo)
        # Regra: Faturamento Previsto (fato_previsao_faturas) - Resultado Líquido - Saídas (despesas)
        # Se houver filtros, usa valores filtrados; se não, usa totais
        
        # 1. Busca Faturamento Previsto da tabela fato_previsao_faturas (soma da coluna valor_previsto)
        faturamento_previsto_bruto = 0
        if not df_previsao.empty and 'valor_previsto' in df_previsao.columns:
            faturamento_previsto_bruto = df_previsao['valor_previsto'].sum()
        
        # Se não há dados de previsão, usa cálculo alternativo (10% sobre receita bruta)
        if faturamento_previsto_bruto == 0:
            faturamento_previsto_bruto = rec_bruta * 1.1
        
        # 2. Calcula Saídas (despesas) do período filtrado
        saidas_periodo = 0
        if not df_despesas.empty:
            df_despesas['data_transacao'] = pd.to_datetime(df_despesas['data_transacao'], errors='coerce')
            df_despesas_periodo = df_despesas[
                (df_despesas['data_transacao'] >= pd.Timestamp(dt_ini_t2)) &
                (df_despesas['data_transacao'] <= pd.Timestamp(dt_fim_t2))
            ]
            if not df_despesas_periodo.empty:
                saidas_periodo = df_despesas_periodo[df_despesas_periodo['tipo'] == 'SAIDA']['valor'].sum()
        
        # 3. Resultado Líquido (valor que vai para a usina) - já calculado como custo_energia
        resultado_liquido_total = custo_energia  # Já está calculado e filtrado
        
        # 4. Calcula Receita Prevista líquida: Faturamento Previsto - Resultado Líquido - Saídas
        faturamento_previsto = faturamento_previsto_bruto - resultado_liquido_total - saidas_periodo
        
        # Calcula saldo_despesas antes de usar nos KPIs
        saldo_despesas = 0
        if not df_despesas.empty:
            df_despesas['data_transacao'] = pd.to_datetime(df_despesas['data_transacao'], errors='coerce')
            df_despesas_periodo_kpi = df_despesas[
                (df_despesas['data_transacao'] >= pd.Timestamp(dt_ini_t2)) &
                (df_despesas['data_transacao'] <= pd.Timestamp(dt_fim_t2))
            ]
            if not df_despesas_periodo_kpi.empty:
                entradas_kpi = df_despesas_periodo_kpi[df_despesas_periodo_kpi['tipo'] == 'ENTRADA']['valor'].sum()
                saidas_kpi = df_despesas_periodo_kpi[df_despesas_periodo_kpi['tipo'] == 'SAIDA']['valor'].sum()
                saldo_despesas = entradas_kpi - saidas_kpi

        # ========== KPIs NO TOPO (2 linhas, 4 KPIs por linha) ==========
        st.markdown("---")
        # Primeira linha
        kpi_fin1, kpi_fin2, kpi_fin3, kpi_fin4 = st.columns(4)
        kpi_fin1.metric("Receita Bruta", formatar_moeda_br(rec_bruta, 2))
        kpi_fin2.metric("Receita Líquida", formatar_moeda_br(rec_liq, 2))
        kpi_fin3.metric("Margem Bruta", formatar_moeda_br(margem_bruta, 2))
        kpi_fin4.metric("Margem Média", f"{margem_media:.1f}%")
        
        # Segunda linha
        kpi_fin5, kpi_fin6, kpi_fin7, kpi_fin8 = st.columns(4)
        kpi_fin5.metric("Faturas", formatar_numero_br(qtd_faturas_emitidas, 0))
        kpi_fin6.metric("Inadimplência", f"{pct_inadimplencia:.1f}%")
        kpi_fin7.metric("Receita Prevista", formatar_moeda_br(faturamento_previsto, 2))
        kpi_fin8.metric("Saldo Despesas", formatar_moeda_br(saldo_despesas, 2))

        st.markdown('<div class="section-title">📋 Demonstrativo de Resultados (DRE Gerencial)</div>', unsafe_allow_html=True)
        
        st.markdown("---")
        with st.expander(f"🔻 (-) Custos Totais: {formatar_moeda_br(total_custos, 2)} (Clique para Detalhar)", expanded=True):
            dc1, dc2, dc3 = st.columns(3)
            dc1.metric("⚡ Custo Energia (Pass-through)", formatar_moeda_br(custo_energia, 2), help="Resultado Líquido do Relatório UFV (valor que vai para o dono da usina)")
            dc2.metric("⚙️ Operacional", formatar_moeda_br(custo_op, 2), help="Custo Fatura do Relatório UFV (custo de conexão/disponibilidade)")
            dc3.metric("🤝 Comercial (Comissões)", formatar_moeda_br(custo_com, 2), help="Comissões da planilha UCs")
            
            # Debug: mostra informações se estiver zerado
            if total_custos == 0:
                with st.expander("🔍 Debug - Por que os custos estão zerados?", expanded=False):
                    st.write(f"**Dados de custos no banco:** {len(df_c_t2)} registros")
                    if not df_c_t2.empty:
                        st.write("**Colunas disponíveis:**", list(df_c_t2.columns))
                        st.write("**Amostra dos dados:**")
                        st.dataframe(df_c_t2[['mes_referencia', 'nome_usina', 'resultado_liquido', 'custo_fatura', 'tarifa_aplicavel']].head(10))
                    else:
                        st.warning("⚠️ Nenhum registro de custos encontrado. Verifique se os relatórios UFV foram importados.")
        
        # ========== DESPESAS EXTRAS (Controle Financeiro Paralelo) ==========
        st.markdown("---")
        st.markdown('<div class="section-title">💳 Controle Financeiro - Despesas Extras</div>', unsafe_allow_html=True)
        
        # Filtro de período para despesas
        col_desp1, col_desp2 = st.columns(2)
        with col_desp1:
            dt_ini_desp = st.date_input("Período Início (Despesas)", dt_ini_t2, key="dt_ini_desp", format="DD/MM/YYYY")
        with col_desp2:
            dt_fim_desp = st.date_input("Período Fim (Despesas)", dt_fim_t2, key="dt_fim_desp", format="DD/MM/YYYY")
        
        # Filtra despesas pelo período
        if not df_despesas.empty:
            df_despesas['data_transacao'] = pd.to_datetime(df_despesas['data_transacao'], errors='coerce')
            df_despesas_filt = df_despesas[
                (df_despesas['data_transacao'] >= pd.Timestamp(dt_ini_desp)) &
                (df_despesas['data_transacao'] <= pd.Timestamp(dt_fim_desp))
            ]
        else:
            df_despesas_filt = pd.DataFrame()
        
        # Calcula totais de despesas
        if not df_despesas_filt.empty:
            entradas = df_despesas_filt[df_despesas_filt['tipo'] == 'ENTRADA']['valor'].sum()
            saidas = df_despesas_filt[df_despesas_filt['tipo'] == 'SAIDA']['valor'].sum()
            # Impostos: soma todas as saídas com categoria contendo "imposto"
            impostos_despesas = df_despesas_filt[
                (df_despesas_filt['tipo'] == 'SAIDA') & 
                (df_despesas_filt['categoria'].str.contains('imposto', case=False, na=False))
            ]['valor'].sum()
            saldo_despesas = entradas - saidas
        else:
            entradas = 0
            saidas = 0
            impostos_despesas = 0
            saldo_despesas = 0
        
        # KPIs de Despesas
        col_kpi_desp1, col_kpi_desp2, col_kpi_desp3, col_kpi_desp4 = st.columns(4)
        col_kpi_desp1.metric("💰 Entradas", formatar_moeda_br(entradas, 2))
        col_kpi_desp2.metric("💸 Saídas", formatar_moeda_br(saidas, 2))
        col_kpi_desp3.metric("⚖️ Saldo", formatar_moeda_br(saldo_despesas, 2), 
                            delta=f"{formatar_moeda_br(saldo_despesas, 2)}", 
                            delta_color="normal" if saldo_despesas >= 0 else "inverse")
        col_kpi_desp4.metric("📊 Total Transações", formatar_numero_br(len(df_despesas_filt), 0))
        
        # Cadastro de Categorias
        with st.expander("📁 Gerenciar Categorias", expanded=False):
            col_cat1, col_cat2 = st.columns([2, 1])
            with col_cat1:
                with st.form("form_nova_categoria", clear_on_submit=True):
                    nova_categoria = st.text_input("Nome da Categoria *", key="nova_cat_nome", help="Ex: Salários, Impostos, Marketing, etc.")
                    tipo_padrao_cat = st.selectbox("Tipo Padrão (Opcional)", ["", "ENTRADA", "SAIDA"], key="nova_cat_tipo", 
                                                   help="Se definido, será aplicado automaticamente ao selecionar esta categoria")
                    desc_cat = st.text_area("Descrição", key="nova_cat_desc")
                    if st.form_submit_button("➕ Adicionar Categoria", use_container_width=True):
                        if nova_categoria:
                            try:
                                conn = sqlite3.connect(CAMINHO_BANCO)
                                cursor = conn.cursor()
                                cursor.execute("""
                                    INSERT INTO cadastro_categorias (nome_categoria, tipo_padrao, descricao, ativa, data_cadastro)
                                    VALUES (?, ?, ?, 1, ?)
                                """, (nova_categoria, tipo_padrao_cat if tipo_padrao_cat else None, desc_cat or "", 
                                      datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                                conn.commit()
                                conn.close()
                                st.success(f"✅ Categoria '{nova_categoria}' cadastrada!")
                                st.rerun()
                            except sqlite3.IntegrityError:
                                st.error("⚠️ Esta categoria já existe!")
                            except Exception as e:
                                st.error(f"❌ Erro: {e}")
                        else:
                            st.warning("⚠️ Preencha o nome da categoria!")
            
            with col_cat2:
                st.markdown("**Categorias Cadastradas:**")
                if not df_categorias.empty:
                    for idx, row in df_categorias.iterrows():
                        st.write(f"• {row['nome_categoria']}")
                        if st.button("🗑️", key=f"del_cat_{row['id']}", help="Excluir categoria"):
                            try:
                                conn = sqlite3.connect(CAMINHO_BANCO)
                                conn.execute("UPDATE cadastro_categorias SET ativa = 0 WHERE id = ?", (row['id'],))
                                conn.commit()
                                conn.close()
                                st.success("✅ Categoria desativada!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Erro: {e}")
                else:
                    st.info("Nenhuma categoria cadastrada ainda.")
        
        # Formulário para cadastrar nova despesa
        with st.expander("➕ Cadastrar Nova Transação", expanded=False):
            with st.form("form_despesa", clear_on_submit=True):
                col_form1, col_form2 = st.columns(2)
                with col_form1:
                    # Busca de categoria com selectbox que permite digitar
                    lista_categorias = []
                    if not df_categorias.empty:
                        lista_categorias = df_categorias['nome_categoria'].unique().tolist()
                    else:
                        # Categorias padrão se não houver cadastradas
                        lista_categorias = ["Salários", "Contas", "Impostos", "Marketing", "Manutenção", "Receitas Diversas", "Outros"]
                    
                    # Campo de busca de categoria
                    categoria_busca = st.text_input("🔍 Buscar Categoria", key="cat_busca", placeholder="Digite para buscar...")
                    if categoria_busca:
                        lista_categorias_filtrada = [c for c in lista_categorias if categoria_busca.lower() in c.lower()]
                        if lista_categorias_filtrada:
                            lista_categorias = lista_categorias_filtrada
                        else:
                            st.info(f"💡 Categoria '{categoria_busca}' não encontrada. Você pode cadastrá-la acima.")
                    
                    categoria = st.selectbox("Categoria *", lista_categorias, key="desp_categoria", 
                                            help="Selecione ou busque digitando acima")
                    
                    # Verifica se é imposto e define tipo automaticamente
                    tipo_trans_default = "SAIDA"
                    is_imposto = categoria and "imposto" in categoria.lower()
                    if is_imposto:
                        tipo_trans_default = "SAIDA"
                        st.info("ℹ️ Categoria de Imposto detectada. Tipo definido automaticamente como SAÍDA e valor será incluído no KPI Impostos.")
                    
                    tipo_trans = st.selectbox("Tipo *", ["ENTRADA", "SAIDA"], 
                                             index=1 if tipo_trans_default == "SAIDA" else 0,
                                             key="desp_tipo",
                                             disabled=is_imposto,
                                             help="Impostos são sempre SAÍDA")
                    
                    data_trans = st.date_input("Data da Transação *", date.today(), key="desp_data", format="DD/MM/YYYY")
                    descricao = st.text_input("Descrição *", key="desp_desc")
                with col_form2:
                    valor = st.number_input("Valor (R$) *", min_value=0.0, value=0.0, step=0.01, key="desp_valor")
                    forma_pag = st.selectbox("Forma de Pagamento", 
                                            ["PIX", "Transferência", "Dinheiro", "Cartão", "Boleto", "Outros"], 
                                            key="desp_forma")
                    observacoes = st.text_area("Observações", key="desp_obs")
                
                submitted = st.form_submit_button("💾 Salvar Transação", use_container_width=True)
                
                if submitted:
                    if descricao and valor > 0:
                        try:
                            conn = sqlite3.connect(CAMINHO_BANCO)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO fato_despesas 
                                (data_transacao, tipo, categoria, descricao, valor, forma_pagamento, observacoes, data_cadastro)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """, (data_trans.strftime('%Y-%m-%d'), tipo_trans, categoria, descricao, valor,
                                  forma_pag, observacoes or "", datetime.now().strftime('%Y-%m-%d %H:%M:%S')))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Transação '{descricao}' cadastrada com sucesso!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Erro ao cadastrar: {e}")
                    else:
                        st.warning("⚠️ Preencha descrição e valor!")
        
        # Tabela de despesas
        st.markdown("---")
        st.markdown("#### 📋 Histórico de Transações")
        
        if not df_despesas_filt.empty:
            # Agrupa por categoria
            st.markdown("**Resumo por Categoria:**")
            resumo_cat = df_despesas_filt.groupby(['categoria', 'tipo'])['valor'].sum().reset_index()
            resumo_cat['valor_formatado'] = resumo_cat['valor'].apply(lambda x: formatar_moeda_br(x, 2))
            st.dataframe(resumo_cat[['categoria', 'tipo', 'valor_formatado']].rename(
                columns={'categoria': 'Categoria', 'tipo': 'Tipo', 'valor_formatado': 'Valor'}
            ), use_container_width=True, hide_index=True)
            
            st.markdown("---")
            st.markdown("**Detalhamento:**")
            # Prepara dados para exibição
            df_exibir = df_despesas_filt.copy()
            df_exibir['data_formatada'] = df_exibir['data_transacao'].apply(formatar_data_br)
            df_exibir['valor_formatado'] = df_exibir['valor'].apply(lambda x: formatar_moeda_br(x, 2))
            df_exibir = df_exibir.sort_values('data_transacao', ascending=False)
            
            # Exibe com opção de excluir
            for idx, row in df_exibir.iterrows():
                cor = COR_PRIMARIA if row['tipo'] == 'ENTRADA' else COR_VERMELHO
                with st.container():
                    col_det1, col_det2, col_det3 = st.columns([3, 2, 1])
                    with col_det1:
                        st.markdown(f"**{row['descricao']}** - {row['categoria']}")
                    with col_det2:
                        st.markdown(f"<span style='color: {cor}'>{row['tipo']}: {row['valor_formatado']}</span>", unsafe_allow_html=True)
                        st.caption(f"{row['data_formatada']} | {row.get('forma_pagamento', 'N/A')}")
                    with col_det3:
                        if st.button("🗑️", key=f"del_desp_{row['id']}"):
                            try:
                                conn = sqlite3.connect(CAMINHO_BANCO)
                                conn.execute("DELETE FROM fato_despesas WHERE id = ?", (row['id'],))
                                conn.commit()
                                conn.close()
                                st.success("✅ Transação excluída!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"❌ Erro: {e}")
                    if row.get('observacoes'):
                        st.caption(f"📝 {row['observacoes']}")
                    st.markdown("---")
        else:
            st.info("Nenhuma transação cadastrada no período selecionado.")
        
        # ========== DRE ATUALIZADA COM DESPESAS ==========
        st.markdown("---")
        st.markdown('<div class="section-title">📊 DRE Completa (Incluindo Despesas Extras)</div>', unsafe_allow_html=True)
        
        # Margem após despesas extras
        margem_final = margem_bruta - saidas + entradas
        
        col_dre_final1, col_dre_final2, col_dre_final3 = st.columns(3)
        col_dre_final1.metric("Margem Bruta (Operacional)", formatar_moeda_br(margem_bruta, 2))
        col_dre_final2.metric("(-) Despesas Extras", formatar_moeda_br(saidas, 2))
        col_dre_final3.metric("(=) Margem Final", formatar_moeda_br(margem_final, 2),
                             delta=f"{formatar_moeda_br(margem_final - margem_bruta, 2)}",
                             delta_color="normal" if margem_final >= margem_bruta else "inverse")
        
        # Margem percentual final
        margem_final_pct = (margem_final / rec_bruta * 100) if rec_bruta > 0 else 0
        st.metric("Margem Final (%)", f"{margem_final_pct:.1f}%")
        
        st.markdown("---")
        col_marg1, col_marg2 = st.columns(2)
        col_marg1.metric("(=) Margem Bruta (R$)", formatar_moeda_br(margem_bruta, 2))
        col_marg2.metric("Margem Média (%)", f"{margem_media:.1f}%")
        
        # Gráfico Waterfall
        if rec_bruta > 0:
            fig = go.Figure(go.Waterfall(
                measure=["relative", "relative", "total", "relative", "relative", "relative", "total"],
                x=["Receita Bruta", "(-) Impostos", "Receita Líquida", "(-) Custo Energia", "(-) Operacional", "(-) Comercial", "Margem Bruta"],
                y=[rec_bruta, -impostos, 0, -custo_energia, -custo_op, -custo_com, 0],
                connector={"line": {"color": "rgb(63, 63, 63)"}},
                textposition="outside",
            ))
            fig.update_layout(title="DRE Gerencial - Waterfall", height=400)
            st.plotly_chart(fig, use_container_width=True)

        st.markdown('<div class="section-title">🔮 Fluxo e Previsibilidade</div>', unsafe_allow_html=True)
        
        # Gráficos em colunas
        col_graf1, col_graf2 = st.columns(2)
        
        with col_graf1:
            # Gráfico de Contas a Receber
            dados_cobranca = {
                'Status': ['Em Dia', 'Atrasado', 'Inadimplente'],
                'Quantidade': [qtd_em_dia, qtd_atrasado, qtd_inadimplente]
            }
            df_cob = pd.DataFrame(dados_cobranca)
            fig_cob = px.bar(df_cob, x='Status', y='Quantidade', 
                           title="Contas a Receber por Status",
                           color='Status', 
                           color_discrete_map={'Em Dia': COR_PRIMARIA, 'Atrasado': COR_AMARELO, 'Inadimplente': COR_VERMELHO})
            fig_cob.update_layout(height=300, showlegend=False)
            st.plotly_chart(fig_cob, use_container_width=True)
        
        with col_graf2:
            # Gráfico de Inadimplência
            fig_inad = go.Figure(go.Indicator(
                mode = "gauge+number",
                value = pct_inadimplencia,
                domain = {'x': [0, 1], 'y': [0, 1]},
                title = {'text': "Taxa de Inadimplência (%)"},
                gauge = {
                    'axis': {'range': [None, 100]},
                    'bar': {'color': COR_VERMELHO if pct_inadimplencia > 10 else COR_AMARELO},
                    'steps': [
                        {'range': [0, 10], 'color': COR_PRIMARIA},
                        {'range': [10, 30], 'color': COR_AMARELO}
                    ],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 30
                    }
                }
            ))
            fig_inad.update_layout(height=300)
            st.plotly_chart(fig_inad, use_container_width=True)
        
        # Botão PDF
        st.markdown("---")
        dados_pdf_t2 = {
            "DRE": {
                "Receita Bruta": formatar_moeda_br(rec_bruta, 2),
                "Receita Líquida": formatar_moeda_br(rec_liq, 2),
                "Margem Bruta": formatar_moeda_br(margem_bruta, 2),
                "Margem Média": f"{margem_media:.1f}%"
            },
            "Fluxo": {
                "Receita Prevista": formatar_moeda_br(faturamento_previsto, 2),
                "Faturas Emitidas": formatar_numero_br(qtd_faturas_emitidas, 0),
                "Inadimplência": f"{pct_inadimplencia:.1f}%"
            }
        }
        st.download_button("📥 Baixar PDF", data=gerar_relatorio_pdf("Visão Financeira", dados_pdf_t2), file_name="financeiro.pdf", mime="application/pdf", key="btn_t2")

    # =========================================================================
    # ABA 3: VISÃO USINA (Gestão de Ativos)
    # =========================================================================
    elif aba_atual == "usinas":
        # Verifica permissão
        if "visao_usina" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        st.markdown("### 🏭 Visão Usina - Gestão de Ativos")
        
        with st.expander("🔍 FILTROS", expanded=False):
            f1, f2, f3, f4, f5 = st.columns(5)
            
            # Seletor de período - padrão "Anual" na primeira vez
            periodo_default_t3 = st.session_state.get('periodo_t3', 'Anual')
            periodo_sel_t3 = f1.selectbox("Período", ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"], 
                                         index=["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"].index(periodo_default_t3) if periodo_default_t3 in ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"] else 4,
                                         key="periodo_t3")
            
            # Calcula datas baseado no período selecionado
            hoje = date.today()
            dt_fim_t3_base = hoje
            if periodo_sel_t3 == "Mensal":
                dt_ini_t3_base = dt_fim_t3_base - timedelta(days=30)
            elif periodo_sel_t3 == "Bimestral":
                dt_ini_t3_base = dt_fim_t3_base - timedelta(days=60)
            elif periodo_sel_t3 == "Trimestral":
                dt_ini_t3_base = dt_fim_t3_base - timedelta(days=90)
            elif periodo_sel_t3 == "Semestral":
                dt_ini_t3_base = dt_fim_t3_base - timedelta(days=180)
            elif periodo_sel_t3 == "Anual":
                dt_ini_t3_base = dt_fim_t3_base - timedelta(days=365)
            else:  # Personalizado
                dt_ini_t3_base = date(2020, 1, 1)
                dt_fim_t3_base = hoje
            
            # Garante que início não é maior que fim
            dt_ini_t3_base = min(dt_ini_t3_base, dt_fim_t3_base)
            
            # Sempre permite ajustar o período com datas - sem limitações de min/max
            try:
                dt_ini_t3 = f2.date_input("Data Início", dt_ini_t3_base, key="d3_1", format="DD/MM/YYYY")
                dt_fim_t3 = f3.date_input("Data Fim", dt_fim_t3_base, key="d3_2", format="DD/MM/YYYY")
            except TypeError:
                dt_ini_t3 = f2.date_input("Data Início", dt_ini_t3_base, key="d3_1")
                dt_fim_t3 = f3.date_input("Data Fim", dt_fim_t3_base, key="d3_2")
            
            lista_conc = sorted(df_usinas['concessionaria'].unique().tolist()) if not df_usinas.empty else []
            conc_sel = f4.multiselect("Concessionária", lista_conc, key="conc_t3")
            
            lista_usinas_t3 = sorted(df_usinas['nome_usina'].unique().tolist()) if not df_usinas.empty else []
            if conc_sel:
                lista_usinas_t3 = sorted(df_usinas[df_usinas['concessionaria'].isin(conc_sel)]['nome_usina'].unique().tolist())
            
            usina_sel_t3 = f4.multiselect("Usina (Proprietário)", lista_usinas_t3, key="u_t3")

        df_c_t3 = df_custo.copy()
        df_p_t3 = df_pag.copy()

        if not df_c_t3.empty: 
            df_c_t3 = df_c_t3[(df_c_t3['mes_referencia'] >= pd.Timestamp(dt_ini_t3)) & (df_c_t3['mes_referencia'] <= pd.Timestamp(dt_fim_t3))]
        if not df_p_t3.empty: 
            df_p_t3 = df_p_t3[(df_p_t3['data_vencimento'] >= pd.Timestamp(dt_ini_t3)) & (df_p_t3['data_vencimento'] <= pd.Timestamp(dt_fim_t3))]

        # Aplica filtros de usina (precisa fazer merge se necessário)
        if usina_sel_t3:
            if not df_c_t3.empty: df_c_t3 = df_c_t3[df_c_t3['nome_usina'].isin(usina_sel_t3)]
            if not df_p_t3.empty:
                if 'nome_usina' in df_p_t3.columns:
                    df_p_t3 = df_p_t3[df_p_t3['nome_usina'].isin(usina_sel_t3)]
                elif not df_ucs.empty:
                    # Faz merge para filtrar por nome_usina_link
                    ucs_usinas = df_ucs[df_ucs['nome_usina_link'].isin(usina_sel_t3)]['codigo_uc'].unique()
                    df_p_t3 = df_p_t3[df_p_t3['codigo_uc'].isin(ucs_usinas)]
        elif conc_sel:
            usinas_da_conc = df_usinas[df_usinas['concessionaria'].isin(conc_sel)]['nome_usina'].unique()
            if not df_c_t3.empty: df_c_t3 = df_c_t3[df_c_t3['nome_usina'].isin(usinas_da_conc)]
            if not df_p_t3.empty:
                if 'nome_usina' in df_p_t3.columns:
                    df_p_t3 = df_p_t3[df_p_t3['nome_usina'].isin(usinas_da_conc)]
                elif not df_ucs.empty:
                    ucs_usinas = df_ucs[df_ucs['nome_usina_link'].isin(usinas_da_conc)]['codigo_uc'].unique()
                    df_p_t3 = df_p_t3[df_p_t3['codigo_uc'].isin(ucs_usinas)]

        # ========== Eficiência da Usina ==========
        # Energia gerada (kWh) - Planilha pagamentos - Coluna N: Energia Consumida
        energia_gerada = df_p_t3['kwh_consumido'].sum() if not df_p_t3.empty else 0
        
        # Energia compensada total (por usina) - Coluna P: Energia Compensada Gestor (kWh) - Somar agrupando por Usina
        # Se não tiver nome_usina direto, faz merge com UCs
        if not df_p_t3.empty:
            if 'nome_usina' in df_p_t3.columns:
                comp_total = df_p_t3.groupby('nome_usina')['energia_compensada_gestor'].sum().sum()
            elif not df_ucs.empty:
                # Faz merge para pegar nome_usina_link
                df_p_com_usina = df_p_t3.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                comp_total = df_p_com_usina.groupby('nome_usina_link')['energia_compensada_gestor'].sum().sum() if 'nome_usina_link' in df_p_com_usina.columns else 0
            else:
                comp_total = df_p_t3['energia_compensada_gestor'].sum()
        else:
            comp_total = 0
        
        # Percentual de uso - Planilhas balanço_mensal - Coluna P: Percentual Suprido
        # Buscar do fato_energia
        df_e_t3 = df_energia.copy()
        if not df_e_t3.empty:
            df_e_t3 = df_e_t3[(df_e_t3['mes_referencia'] >= pd.Timestamp(dt_ini_t3)) & (df_e_t3['mes_referencia'] <= pd.Timestamp(dt_fim_t3))]
            if usina_sel_t3:
                # Filtrar por usinas através das UCs
                ucs_usinas = df_ucs[df_ucs['nome_usina_link'].isin(usina_sel_t3)]['codigo_uc'].unique()
                df_e_t3 = df_e_t3[df_e_t3['codigo_uc'].isin(ucs_usinas)]
            percentual_suprido = df_e_t3['percentual_suprido'].mean() if not df_e_t3.empty and 'percentual_suprido' in df_e_t3.columns else 0
        else:
            percentual_suprido = 0
        
        uso = percentual_suprido if percentual_suprido > 0 else ((comp_total/energia_gerada*100) if energia_gerada > 0 else 0)
        
        # Indicador Crítico: Receita mensal não capturada (Desperdício = Energia disponível * Preço médio não vendido)
        # Capacidade Estimada em kWh (-) Soma da Energia Compensada
        if not df_usinas.empty and usina_sel_t3:
            potencia_usinas = df_usinas[df_usinas['nome_usina'].isin(usina_sel_t3)]['potencia_instalada'].sum()
        elif not df_usinas.empty:
            potencia_usinas = df_usinas['potencia_instalada'].sum()
        else:
            potencia_usinas = 0
        
        fator_geracao = 150
        capacidade_estimada_kwh = potencia_usinas * fator_geracao
        energia_nao_vendida = capacidade_estimada_kwh - comp_total if capacidade_estimada_kwh > comp_total else 0
        
        # Preço médio não vendido (tarifa aplicável do relatório UFV)
        tarifa_media_ufv = df_c_t3['tarifa_aplicavel'].mean() if not df_c_t3.empty and 'tarifa_aplicavel' in df_c_t3.columns else 0
        receita_nao_capturada = energia_nao_vendida * tarifa_media_ufv if tarifa_media_ufv > 0 else 0
        
        # ========== Rentabilidade do Ativo ==========
        # Receita por kWh da usina - Relatório UFV - Coluna: Tarifa Aplicável
        # Mostra todas as tarifas aplicáveis quando houver mais de uma
        receita_por_kwh = 0
        tarifas_aplicaveis = []
        if not df_c_t3.empty and 'tarifa_aplicavel' in df_c_t3.columns:
            # Filtra tarifas válidas (maiores que zero)
            tarifas_validas = df_c_t3[df_c_t3['tarifa_aplicavel'] > 0]['tarifa_aplicavel'].unique()
            tarifas_aplicaveis = sorted(tarifas_validas.tolist())
            # Calcula média para o valor principal
            receita_por_kwh = df_c_t3['tarifa_aplicavel'].mean() if len(tarifas_validas) > 0 else 0
        
        # Margem por Usina - Comparar "Tarifa com desconto" (Pagamentos) com "Tarifa Aplicável" (Relatório UFV)
        if not df_p_t3.empty and not df_c_t3.empty:
            # Primeiro, precisa ter nome_usina nos pagamentos (faz merge se necessário)
            df_p_com_usina = df_p_t3.copy()
            if 'nome_usina' not in df_p_com_usina.columns and not df_ucs.empty:
                df_p_com_usina = df_p_com_usina.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_p_com_usina['nome_usina'] = df_p_com_usina['nome_usina_link']
            
            # Merge para comparar tarifas
            df_p_com_tarifa = df_p_com_usina.merge(df_c_t3[['nome_usina', 'tarifa_aplicavel']], on='nome_usina', how='left')
            if 'tarifa_com_desconto' in df_p_com_tarifa.columns:
                df_p_com_tarifa['margem_linha'] = (df_p_com_tarifa['tarifa_com_desconto'] - df_p_com_tarifa['tarifa_aplicavel'].fillna(0)) * df_p_com_tarifa['kwh_compensado'].fillna(0)
                margem_por_usina = df_p_com_tarifa['margem_linha'].sum()
            else:
                receita_total = df_p_t3['valor_fatura_solar'].sum()
                custo_total = (df_p_t3['kwh_compensado'].sum() * df_c_t3['tarifa_aplicavel'].mean()) if not df_c_t3.empty else 0
                margem_por_usina = receita_total - custo_total
        else:
            margem_por_usina = 0
        
        # ========== Alocação ==========
        # Clientes alocados por usina - Coluna C (Cliente) + Coluna B (Usinas) - Contar clientes únicos dentro de cada Usina
        if not df_p_t3.empty:
            # Se tem nome_usina e nome_cliente direto, usa
            if 'nome_usina' in df_p_t3.columns and 'nome_cliente' in df_p_t3.columns:
                clientes_por_usina = df_p_t3.groupby('nome_usina')['nome_cliente'].nunique()
            elif 'nome_usina' in df_p_t3.columns:
                clientes_por_usina = df_p_t3.groupby('nome_usina')['codigo_uc'].nunique()
            elif not df_ucs.empty:
                # Faz merge para pegar nome_usina_link e nome_cliente_link
                df_p_com_aloc = df_p_t3.merge(df_ucs[['codigo_uc', 'nome_usina_link', 'nome_cliente_link']], on='codigo_uc', how='left')
                if 'nome_usina_link' in df_p_com_aloc.columns and 'nome_cliente_link' in df_p_com_aloc.columns:
                    clientes_por_usina = df_p_com_aloc.groupby('nome_usina_link')['nome_cliente_link'].nunique()
                elif 'nome_usina_link' in df_p_com_aloc.columns:
                    clientes_por_usina = df_p_com_aloc.groupby('nome_usina_link')['codigo_uc'].nunique()
                else:
                    clientes_por_usina = pd.Series()
            else:
                clientes_por_usina = pd.Series()
        else:
            clientes_por_usina = pd.Series()

        # ========== KPIs NO TOPO (2 linhas, 4 KPIs por linha) ==========
        st.markdown("---")
        # Primeira linha
        kpi_us1, kpi_us2, kpi_us3, kpi_us4 = st.columns(4)
        kpi_us1.metric("Energia Gerada", f"{formatar_numero_br(energia_gerada, 0)} kWh")
        kpi_us2.metric("Energia Compensada", f"{formatar_numero_br(comp_total, 0)} kWh")
        kpi_us3.metric("Percentual Uso", f"{uso:.1f}%")
        kpi_us4.metric("Receita Não Capturada", formatar_moeda_br(receita_nao_capturada, 2))
        
        # Segunda linha
        kpi_us5, kpi_us6, kpi_us7, kpi_us8 = st.columns(4)
        kpi_us5.metric("Receita/kWh", formatar_moeda_br(receita_por_kwh, 2))
        kpi_us6.metric("Margem Usina", formatar_moeda_br(margem_por_usina, 2))
        kpi_us7.metric("Energia Ociosa", f"{formatar_numero_br(energia_nao_vendida, 0)} kWh")
        kpi_us8.metric("Clientes Alocados", formatar_numero_br(clientes_por_usina.sum(), 0))

        st.markdown('<div class="section-title">⚡ Eficiência da Usina</div>', unsafe_allow_html=True)
        
        # Gráficos em colunas
        if not df_p_t3.empty:
            st.markdown("---")
            col_graf_us1, col_graf_us2 = st.columns(2)
            
            with col_graf_us1:
                df_g = df_p_t3.groupby('data_vencimento')['kwh_consumido'].sum().reset_index()
                df_c = df_p_t3.groupby('data_vencimento')['energia_compensada_gestor'].sum().reset_index()
                fig = go.Figure()
                fig.add_trace(go.Scatter(x=df_g['data_vencimento'], y=df_g['kwh_consumido'], 
                                        name='Energia Gerada/Consumida', line=dict(color=COR_PRIMARIA, width=2)))
                fig.add_trace(go.Scatter(x=df_c['data_vencimento'], y=df_c['energia_compensada_gestor'], 
                                        name='Energia Compensada', fill='tozeroy', line=dict(color=COR_AZUL, width=2)))
                fig.update_layout(title="Evolução: Gerado vs Compensado", height=300)
                st.plotly_chart(fig, use_container_width=True)
            
            with col_graf_us2:
                # Gráfico de Percentual de Uso
                fig_uso = go.Figure(go.Indicator(
                    mode = "gauge+number",
                    value = uso,
                    domain = {'x': [0, 1], 'y': [0, 1]},
                    title = {'text': "Percentual de Uso (%)"},
                    gauge = {
                        'axis': {'range': [None, 100]},
                        'bar': {'color': COR_PRIMARIA if uso > 70 else COR_AMARELO},
                        'steps': [
                            {'range': [0, 50], 'color': COR_VERMELHO},
                            {'range': [50, 70], 'color': COR_AMARELO},
                            {'range': [70, 100], 'color': COR_PRIMARIA}
                        ]
                    }
                ))
                fig_uso.update_layout(height=300)
                st.plotly_chart(fig_uso, use_container_width=True)
        
        # Ajusta cálculo de ranking se necessário
        if not df_c_t3.empty and not df_p_t3.empty:
            # Garante que tem nome_usina
            df_p_rank = df_p_t3.copy()
            if 'nome_usina' not in df_p_rank.columns and not df_ucs.empty:
                df_p_rank = df_p_rank.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_p_rank['nome_usina'] = df_p_rank['nome_usina_link']

        st.markdown('<div class="section-title">💰 Rentabilidade do Ativo</div>', unsafe_allow_html=True)
        col_rent1, col_rent2 = st.columns(2)
        
        # Receita por kWh da Usina - mostra todas as tarifas se houver mais de uma
        if len(tarifas_aplicaveis) > 1:
            # Se houver múltiplas tarifas, mostra todas
            tarifas_str = " / ".join([formatar_moeda_br(t, 2) for t in tarifas_aplicaveis])
            col_rent1.metric("Receita por kWh da Usina", tarifas_str, 
                            help=f"Relatório UFV: Tarifas Aplicáveis encontradas ({len(tarifas_aplicaveis)} tarifas diferentes)")
        elif len(tarifas_aplicaveis) == 1:
            # Se houver apenas uma tarifa, mostra ela
            col_rent1.metric("Receita por kWh da Usina", formatar_moeda_br(receita_por_kwh, 2), 
                            help="Relatório UFV: Tarifa Aplicável")
        else:
            # Se não houver tarifas, mostra zero
            col_rent1.metric("Receita por kWh da Usina", formatar_moeda_br(receita_por_kwh, 2), 
                            help="Relatório UFV: Tarifa Aplicável (nenhuma tarifa encontrada)")
        
        col_rent2.metric("Margem por Usina", formatar_moeda_br(margem_por_usina, 2), 
                        help="Comparar Tarifa com desconto (Pagamentos) vs Tarifa Aplicável (UFV)")
        
        if not df_c_t3.empty and not df_p_t3.empty:
            st.markdown("---")
            # Ranking de rentabilidade por usina
            df_p_rank = df_p_t3.copy()
            if 'nome_usina' not in df_p_rank.columns and not df_ucs.empty:
                df_p_rank = df_p_rank.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_p_rank['nome_usina'] = df_p_rank['nome_usina_link']
            
            if 'nome_usina' in df_p_rank.columns:
                df_receita_usina = df_p_rank.groupby('nome_usina')['valor_fatura_solar'].sum().reset_index()
                df_custo_usina = df_c_t3.groupby('nome_usina')['valor_fatura'].sum().reset_index()
                df_margem_usina = df_receita_usina.merge(df_custo_usina, on='nome_usina', how='outer').fillna(0)
                df_margem_usina['margem'] = df_margem_usina['valor_fatura_solar'] - df_margem_usina['valor_fatura']
                df_margem_usina = df_margem_usina.sort_values('margem', ascending=False)
                
                fig_margem = px.bar(df_margem_usina, x='nome_usina', y='margem', 
                                   title="Ranking de Rentabilidade por Usina",
                                   color='margem', color_continuous_scale='Greens')
                fig_margem.update_layout(height=400)
                st.plotly_chart(fig_margem, use_container_width=True)

        st.markdown('<div class="section-title">📍 Alocação</div>', unsafe_allow_html=True)
        col_aloc1, col_aloc2 = st.columns(2)
        col_aloc1.metric("Energia Disponível Não Alocada (Ociosa)", f"{formatar_numero_br(energia_nao_vendida, 0)} kWh", 
                        delta=f"{(energia_nao_vendida/capacidade_estimada_kwh*100):.1f}%" if capacidade_estimada_kwh > 0 else "0%",
                        delta_color="inverse",
                        help="Capacidade Estimada - Energia Compensada")
        col_aloc2.metric("Total de Clientes Alocados", formatar_numero_br(clientes_por_usina.sum(), 0), 
                        help="Coluna C (Cliente) + Coluna B (Usinas) - Clientes únicos por Usina")
        
        if not df_p_t3.empty:
            st.markdown("---")
            df_p_aloc = df_p_t3.copy()
            if 'nome_usina' not in df_p_aloc.columns and not df_ucs.empty:
                df_p_aloc = df_p_aloc.merge(df_ucs[['codigo_uc', 'nome_usina_link']], on='codigo_uc', how='left')
                df_p_aloc['nome_usina'] = df_p_aloc['nome_usina_link']
            
            if 'nome_usina' in df_p_aloc.columns:
                aloc = df_p_aloc.groupby('nome_usina')['codigo_uc'].nunique().reset_index()
                aloc.columns = ['Usina', 'Clientes']
                fig_aloc = px.bar(aloc, y='Usina', x='Clientes', orientation='h', 
                                 title="Clientes Alocados por Usina",
                                 color='Clientes', color_continuous_scale='Blues')
                fig_aloc.update_layout(height=400)
                st.plotly_chart(fig_aloc, use_container_width=True)
        
        # Botão PDF
        st.markdown("---")
        dados_pdf_t3 = {
            "Eficiência": {
                "Energia Gerada": f"{formatar_numero_br(energia_gerada, 0)} kWh",
                "Energia Compensada": f"{formatar_numero_br(comp_total, 0)} kWh",
                "Percentual de Uso": f"{uso:.1f}%",
                "Receita Não Capturada": formatar_moeda_br(receita_nao_capturada, 2)
            },
            "Rentabilidade": {
                "Receita por kWh": formatar_moeda_br(receita_por_kwh, 2),
                "Margem Total": formatar_moeda_br(margem_por_usina, 2)
            },
            "Alocação": {
                "Energia Ociosa": f"{formatar_numero_br(energia_nao_vendida, 0)} kWh",
                "Clientes Alocados": formatar_numero_br(clientes_por_usina.sum(), 0)
            }
        }
        st.download_button("📥 Baixar PDF", data=gerar_relatorio_pdf("Visão Usina", dados_pdf_t3), file_name="usinas.pdf", mime="application/pdf", key="btn_t3")

    # =========================================================================
    # ABA 4: VISÃO COMERCIAL
    # =========================================================================
    elif aba_atual == "comercial":
        # Verifica permissão
        if "visao_comercial" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        st.markdown("### 📈 Visão Comercial")
        st.markdown("*Pergunta: Como estamos preenchendo a capacidade ociosa das usinas?*")
        
        with st.expander("🔍 FILTROS", expanded=False):
            f1, f2 = st.columns(2)
            # Filtro por mês
            meses_disponiveis = []
            if not df_pag.empty:
                meses_disponiveis = sorted(df_pag['mes_referencia'].dt.to_period('M').unique().astype(str).tolist())
            mes_sel = f1.selectbox("Filtrar por Mês", ["Todos"] + meses_disponiveis, key="mes_comercial")
            vendedor_sel = f2.selectbox("Filtrar por Vendedor", ["Todos", "João", "Maria", "Pedro"], key="vendedor_comercial")
        
        # Dados comerciais baseados em clientes novos (estimativa)
        # Considerando novos clientes como "vendas convertidas"
        if not df_pag.empty and not df_ucs.empty:
            # Agrupar por mês para identificar novos clientes
            df_p_comercial = df_pag.copy()
            if mes_sel != "Todos":
                mes_periodo = pd.to_datetime(mes_sel)
                df_p_comercial = df_p_comercial[df_p_comercial['mes_referencia'].dt.to_period('M') == mes_periodo.to_period('M')]
            
            # Pipeline (estimado baseado em dados existentes)
            # Assumindo que cada cliente ativo representa uma proposta convertida
            clientes_ativos = df_p_comercial['codigo_uc'].nunique() if not df_p_comercial.empty else 0
            # Estimativa: para cada cliente convertido, há 3 propostas elaboradas
            propostas_elaboradas = clientes_ativos * 3
            propostas_convertidas = clientes_ativos
            taxa_conversao = (propostas_convertidas / propostas_elaboradas * 100) if propostas_elaboradas > 0 else 0
            
            # Total kWh em propostas (volume potencial)
            kwh_em_propostas = df_p_comercial['energia_compensada_gestor'].sum() if not df_p_comercial.empty else 0
            
            # Eficiência de Vendas
            # Tempo médio de conversão (estimado em dias baseado na diferença entre primeira e última fatura)
            if not df_p_comercial.empty:
                df_primeira_fatura = df_p_comercial.groupby('codigo_uc')['data_vencimento'].min().reset_index()
                tempo_medio_conversao = (df_p_comercial['data_vencimento'].max() - df_p_comercial['data_vencimento'].min()).days / max(clientes_ativos, 1)
            else:
                tempo_medio_conversao = 0
            
            # Qualidade da Venda
            ticket_medio_kwh = (df_p_comercial['valor_fatura_solar'].sum() / df_p_comercial['kwh_compensado'].sum()) if not df_p_comercial.empty and df_p_comercial['kwh_compensado'].sum() > 0 else 0
            
            # Desconto médio oferecido (baseado na economia)
            economia_comercial = df_p_comercial['valor_economia'].sum() if not df_p_comercial.empty and 'valor_economia' in df_p_comercial.columns else 0
            receita_comercial = df_p_comercial['valor_fatura_solar'].sum() if not df_p_comercial.empty else 0
            desconto_medio_oferecido = (economia_comercial / (receita_comercial + economia_comercial) * 100) if (receita_comercial + economia_comercial) > 0 else 0
        else:
            propostas_elaboradas = propostas_convertidas = kwh_em_propostas = 0
            taxa_conversao = tempo_medio_conversao = ticket_medio_kwh = desconto_medio_oferecido = 0

        st.markdown('<div class="section-title">📊 Pipeline (Funil)</div>', unsafe_allow_html=True)
        col_pipe1, col_pipe2 = st.columns(2)
        col_pipe1.metric("Quantidade de Propostas Elaboradas", formatar_numero_br(propostas_elaboradas, 0))
        col_pipe2.metric("Total kWh em Propostas (Volume Potencial)", f"{formatar_numero_br(kwh_em_propostas, 0)} kWh")
        
        # Gráfico de funil
        if propostas_elaboradas > 0:
            fig_funil = px.funnel(
                x=[propostas_elaboradas, propostas_convertidas],
                y=["Propostas Elaboradas", "Propostas Convertidas"],
                title="Pipeline de Vendas"
            )
            st.plotly_chart(fig_funil, use_container_width=True)

        st.markdown('<div class="section-title">⚡ Eficiência de Vendas</div>', unsafe_allow_html=True)
        col_eff1, col_eff2, col_eff3 = st.columns(3)
        col_eff1.metric("Quantidade de Propostas Convertidas", f"{propostas_convertidas:,}")
        col_eff2.metric("Taxa de Conversão", f"{taxa_conversao:.1f}%")
        col_eff3.metric("Tempo Médio de Conversão", f"{tempo_medio_conversao:.0f} dias", help="Ciclo de vendas")

        st.markdown('<div class="section-title">🎯 Qualidade da Venda</div>', unsafe_allow_html=True)
        col_qual1, col_qual2 = st.columns(2)
        col_qual1.metric("Ticket Médio de kWh Vendido", f"{formatar_moeda_br(ticket_medio_kwh, 2)}/kWh", 
                        help="Estamos vendendo caro ou barato?")
        col_qual2.metric("Desconto Médio Oferecido no Ponto de Venda", f"{desconto_medio_oferecido:.1f}%")
        
        # Botão PDF
        st.markdown("---")
        dados_pdf_t4 = {
            "Pipeline": {
                "Propostas Elaboradas": formatar_numero_br(propostas_elaboradas, 0),
                "kWh em Propostas": formatar_numero_br(kwh_em_propostas, 0)
            },
            "Eficiência": {
                "Propostas Convertidas": f"{propostas_convertidas:,}",
                "Taxa de Conversão": f"{taxa_conversao:.1f}%",
                "Tempo Médio": f"{tempo_medio_conversao:.0f} dias"
            },
            "Qualidade": {
                "Ticket Médio kWh": formatar_moeda_br(ticket_medio_kwh, 2),
                "Desconto Médio": f"{desconto_medio_oferecido:.1f}%"
            }
        }
        st.download_button("📥 Baixar PDF", data=gerar_relatorio_pdf("Visão Comercial", dados_pdf_t4), file_name="comercial.pdf", mime="application/pdf", key="btn_t4")

    # =========================================================================
    # ABA 5: VISÃO CLIENTE
    # =========================================================================
    elif aba_atual == "cliente":
        # Verifica permissão
        if "visao_cliente" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        st.markdown("### 🔎 Visão Cliente")
        st.markdown("*Análise granular para atendimento, retenção e cobrança*")
        
        with st.expander("🔍 BUSCAR CLIENTE", expanded=True):
            f1, f2, f3, f4 = st.columns([1,1,1,2])
            
            # Seletor de período - padrão "Anual" na primeira vez
            periodo_default_cli = st.session_state.get('periodo_cli', 'Anual')
            periodo_sel_cli = f1.selectbox("Período", ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"], 
                                          index=["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"].index(periodo_default_cli) if periodo_default_cli in ["Mensal", "Bimestral", "Trimestral", "Semestral", "Anual", "Personalizado"] else 4,
                                          key="periodo_cli")
            
            # Calcula datas baseado no período selecionado
            hoje = date.today()
            dcf_base = hoje
            if periodo_sel_cli == "Mensal":
                dci_base = dcf_base - timedelta(days=30)
            elif periodo_sel_cli == "Bimestral":
                dci_base = dcf_base - timedelta(days=60)
            elif periodo_sel_cli == "Trimestral":
                dci_base = dcf_base - timedelta(days=90)
            elif periodo_sel_cli == "Semestral":
                dci_base = dcf_base - timedelta(days=180)
            elif periodo_sel_cli == "Anual":
                dci_base = dcf_base - timedelta(days=365)
            else:  # Personalizado
                dci_base = date(2020, 1, 1)
                dcf_base = hoje
            
            # Garante que início não é maior que fim
            dci_base = min(dci_base, dcf_base)
            
            # Sempre permite ajustar o período com datas - sem limitações de min/max
            try:
                dci = f2.date_input("Data Início", dci_base, key="dc_1", format="DD/MM/YYYY")
                dcf = f3.date_input("Data Fim", dcf_base, key="dc_2", format="DD/MM/YYYY")
            except TypeError:
                dci = f2.date_input("Data Início", dci_base, key="dc_1")
                dcf = f3.date_input("Data Fim", dcf_base, key="dc_2")
            
            # Busca clientes de múltiplas fontes: dim_clientes e dim_ucs
            lista_combo = []
            if not df_clientes.empty and 'nome_cliente' in df_clientes.columns:
                for _, r in df_clientes.iterrows():
                    nome = str(r['nome_cliente']).strip()
                    if nome and nome not in ['', 'nan', 'None']:
                        doc = f" | {r['documento']}" if 'documento' in r and r['documento'] else ""
                        lista_combo.append(f"{nome}{doc}")
            
            # Também busca de dim_ucs (nome_cliente_link)
            if not df_ucs.empty and 'nome_cliente_link' in df_ucs.columns:
                for nome_cli in df_ucs['nome_cliente_link'].unique():
                    nome_cli = str(nome_cli).strip()
                    if nome_cli and nome_cli not in ['', 'nan', 'None']:
                        if nome_cli not in [x.split(" |")[0] for x in lista_combo]:
                            lista_combo.append(nome_cli)
            
            lista_combo = sorted(list(set(lista_combo)))
            
            sel_cli = f3.selectbox("Buscar (Nome ou CNPJ)", ["Selecione..."] + lista_combo, key="sel_cliente")

        if sel_cli != "Selecione...":
            nome_real = sel_cli.split(" |")[0].strip()
            nome_real_norm = nome_real.lower().strip()
            
            # Busca UCs do cliente - normaliza para encontrar mesmo com variações
            ucs_cli = []
            if not df_ucs.empty:
                if 'nome_cliente_link' in df_ucs.columns:
                    # Normaliza para comparação
                    df_ucs_norm = df_ucs.copy()
                    df_ucs_norm['nome_cliente_norm'] = df_ucs_norm['nome_cliente_link'].astype(str).str.strip().str.lower()
                    mask = df_ucs_norm['nome_cliente_norm'] == nome_real_norm
                    ucs_cli = df_ucs_norm[mask]['codigo_uc'].unique().tolist()
                
                # Se não encontrou, tenta buscar também por nome_cliente direto nos pagamentos
                if not ucs_cli and not df_pag.empty and 'nome_cliente' in df_pag.columns:
                    df_pag_norm = df_pag.copy()
                    df_pag_norm['nome_cliente_norm'] = df_pag_norm['nome_cliente'].astype(str).str.strip().str.lower()
                    mask = df_pag_norm['nome_cliente_norm'] == nome_real_norm
                    ucs_cli = df_pag_norm[mask]['codigo_uc'].unique().tolist()
            
            # Busca pagamentos do cliente
            if ucs_cli:
                # Normaliza códigos UC para comparação
                ucs_cli_norm = [str(x).strip().lower() for x in ucs_cli]
                df_p_cli = df_pag.copy()
                if 'codigo_uc' in df_p_cli.columns:
                    df_p_cli['codigo_uc_norm'] = df_p_cli['codigo_uc'].astype(str).str.strip().str.lower()
                    df_p_cli = df_p_cli[df_p_cli['codigo_uc_norm'].isin(ucs_cli_norm)]
                    df_p_cli = df_p_cli.drop(columns=['codigo_uc_norm'], errors='ignore')
            else:
                # Se não encontrou por UC, tenta buscar direto por nome_cliente
                df_p_cli = df_pag.copy()
                if 'nome_cliente' in df_p_cli.columns:
                    df_p_cli['nome_cliente_norm'] = df_p_cli['nome_cliente'].astype(str).str.strip().str.lower()
                    df_p_cli = df_p_cli[df_p_cli['nome_cliente_norm'] == nome_real_norm]
                    df_p_cli = df_p_cli.drop(columns=['nome_cliente_norm'], errors='ignore')
                else:
                    df_p_cli = pd.DataFrame()
            
            # Aplica filtro de data
            if not df_p_cli.empty and 'data_vencimento' in df_p_cli.columns:
                try:
                    df_p_cli = df_p_cli[(df_p_cli['data_vencimento'] >= pd.Timestamp(dci)) & (df_p_cli['data_vencimento'] <= pd.Timestamp(dcf))]
                except:
                    pass
            
            # Debug: mostra quantos registros foram encontrados
            if df_p_cli.empty:
                st.warning(f"⚠️ Nenhum registro encontrado para o cliente '{nome_real}' no período selecionado.")
                st.info(f"💡 Dica: Verifique se o cliente existe e se há dados no período de {dci} a {dcf}")
                
                # Mostra informações de debug
                with st.expander("🔍 Informações de Debug", expanded=False):
                    st.write(f"**Nome buscado:** {nome_real}")
                    st.write(f"**UCs encontradas:** {len(ucs_cli)} - {ucs_cli[:5] if ucs_cli else 'Nenhuma'}")
                    st.write(f"**Total de pagamentos no banco:** {len(df_pag)}")
                    st.write(f"**Total de UCs no banco:** {len(df_ucs)}")
                    if not df_ucs.empty and 'nome_cliente_link' in df_ucs.columns:
                        st.write(f"**Clientes disponíveis em dim_ucs:** {df_ucs['nome_cliente_link'].unique()[:10].tolist()}")
                return
            
            # ========== Financeiro do Cliente ==========
            # Valor devido (R$) - Coluna M: Valor devido (R$)
            val_dev = df_p_cli['valor_fatura_solar'].sum() if not df_p_cli.empty else 0
            
            # Status financeiro - Coluna A: Status
            if not df_p_cli.empty and 'status' in df_p_cli.columns:
                status_validos = df_p_cli['status'].notna()
                df_status_cli = df_p_cli[status_validos].copy()
                if len(df_status_cli) > 0:
                    # Pega o status mais recente ou mais frequente
                    status_geral = df_status_cli['status'].iloc[-1] if len(df_status_cli) > 0 else 'Sem dados'
                else:
                    status_geral = 'Sem dados'
            else:
                # Fallback: calcula por data
                hoje = pd.Timestamp(date.today())
                df_p_cli_copy = df_p_cli.copy()
                df_p_cli_copy['status_calc'] = df_p_cli_copy['data_vencimento'].apply(
                    lambda x: 'Em dia' if x >= hoje else ('Atrasado' if (hoje - x).days <= 30 else 'Inadimplente')
                )
                status_geral = df_p_cli_copy['status_calc'].iloc[-1] if len(df_p_cli_copy) > 0 else 'Sem dados'
            
            # Data de apresentação e Leitura - Coluna V: Data de apresentação da fatura, Coluna I: Próxima leitura
            if not df_p_cli.empty:
                if 'data_apresentacao' in df_p_cli.columns:
                    ultima_apresentacao = df_p_cli['data_apresentacao'].max()
                    # Converte para datetime se necessário
                    if isinstance(ultima_apresentacao, str):
                        ultima_apresentacao = pd.to_datetime(ultima_apresentacao, errors='coerce')
                    ultima_fatura_str = formatar_data_br(ultima_apresentacao)
                else:
                    ultima_fatura = df_p_cli['data_vencimento'].max()
                    ultima_fatura_str = formatar_data_br(ultima_fatura)
                
                if 'proxima_leitura' in df_p_cli.columns:
                    proxima_leitura_dt = df_p_cli['proxima_leitura'].max()
                    # Converte para datetime se necessário
                    if isinstance(proxima_leitura_dt, str):
                        proxima_leitura_dt = pd.to_datetime(proxima_leitura_dt, errors='coerce')
                    proxima_leitura = formatar_data_br(proxima_leitura_dt)
                else:
                    ultima_fatura = df_p_cli['data_vencimento'].max()
                    if pd.notna(ultima_fatura):
                        if isinstance(ultima_fatura, str):
                            ultima_fatura = pd.to_datetime(ultima_fatura, errors='coerce')
                        if isinstance(ultima_fatura, (pd.Timestamp, datetime)):
                            proxima_leitura = formatar_data_br(ultima_fatura + pd.DateOffset(months=1))
                        else:
                            proxima_leitura = "N/A"
                    else:
                        proxima_leitura = "N/A"
            else:
                ultima_fatura_str = "N/A"
                proxima_leitura = "N/A"
            
            # Saldo Acumulado - Coluna Q: Saldo de Créditos (kWh)
            saldo = df_p_cli['saldo_creditos'].sum() if not df_p_cli.empty and 'saldo_creditos' in df_p_cli.columns else 0
            
            # ========== Rentabilidade do Cliente ==========
            # Receita Líquida por Cliente - "Valor devido" (Coluna M) subtraindo "Comissão" (planilha ucs, Coluna P)
            if not df_p_cli.empty and not df_ucs.empty:
                df_p_com_comissao_cli = df_p_cli.merge(df_ucs[['codigo_uc', 'comissao']], on='codigo_uc', how='left')
                comissao_total = df_p_com_comissao_cli['comissao'].sum() if 'comissao' in df_p_com_comissao_cli.columns else 0
                receita_liquida_cliente = val_dev - comissao_total
            else:
                receita_liquida_cliente = val_dev
            
            # Consumo (kWh) - Coluna N: Energia Consumida (kWh)
            consumo_rede = df_p_cli['kwh_consumido'].sum() if not df_p_cli.empty else 0

            # Compatibilidade de nomes locais
            consumo_cliente = consumo_rede
            
            # Margem por cliente (%) - (Margem Líquida / Valor devido) * 100
            # Margem Líquida = Resultado Líquido (da Visão Financeira) = Valor devido - (Energia Compensada * Tarifa Aplicável)
            if not df_p_cli.empty and not df_custo.empty:
                # Buscar tarifa aplicável do relatório UFV
                tarifa_aplicavel_media = df_custo['tarifa_aplicavel'].mean() if 'tarifa_aplicavel' in df_custo.columns else 0
                energia_compensada_cli = df_p_cli['kwh_compensado'].sum() if not df_p_cli.empty else 0
                custo_energia_cli = energia_compensada_cli * tarifa_aplicavel_media
                margem_liquida_cli = val_dev - custo_energia_cli
                margem_cliente_pct = (margem_liquida_cli / val_dev * 100) if val_dev > 0 else 0
            else:
                margem_cliente_pct = 0
            
            # ========== Valor Entregue ao Cliente ==========
            # Economia gerada (R$) - Coluna R: Economia do Consumidor (R$)
            econ_acumulada = df_p_cli['valor_economia'].sum() if not df_p_cli.empty and 'valor_economia' in df_p_cli.columns else 0
            
            # Economia no período (último mês)
            if not df_p_cli.empty:
                ultimo_saldo = df_p_cli.sort_values('mes_referencia').iloc[-1]['saldo_creditos']
            else:
                ultimo_saldo = 0

            # Economia no período (fallback: usa acumulada se não houver período separado)
            econ_periodo = econ_acumulada
            
            # Desconto Efetivo (%) - Somar Valor Pago (Coluna Z) e Economia do Consumidor (Coluna R) para saber o valor total
            # Calcular qual a porcentagem de desconto que em reais é o resultado da Coluna R
            valor_pago_cli = df_p_cli['valor_pago'].sum() if not df_p_cli.empty and 'valor_pago' in df_p_cli.columns else 0
            valor_total_sem_desconto = valor_pago_cli + econ_acumulada
            desconto_efetivo = (econ_acumulada / valor_total_sem_desconto * 100) if valor_total_sem_desconto > 0 else 0
            
            # Tipo de compensação - Coluna F: Modalidade de Compensação
            if not df_p_cli.empty and 'modalidade_compensacao' in df_p_cli.columns:
                tipo_compensacao = df_p_cli['modalidade_compensacao'].iloc[-1] if len(df_p_cli) > 0 else "Não informado"
            else:
                tipo_compensacao = "Não informado"

            st.markdown(f"### Cliente: {nome_real}")
            
            # ========== KPIs NO TOPO (2 linhas, 4 KPIs por linha) ==========
            st.markdown("---")
            # Primeira linha
            kpi_cli1, kpi_cli2, kpi_cli3, kpi_cli4 = st.columns(4)
            kpi_cli1.metric("Valor Devido", formatar_moeda_br(val_dev, 2))
            # Status com cor
            status_color = {"Em dia": "normal", "Atrasado": "off", "Inadimplente": "inverse"}
            kpi_cli2.metric("Status", status_geral, delta_color=status_color.get(status_geral, "normal"))
            kpi_cli3.metric("Saldo Créditos", f"{formatar_numero_br(saldo, 0)} kWh")
            kpi_cli4.metric("Receita Líquida", formatar_moeda_br(receita_liquida_cliente, 2))
            
            # Segunda linha
            kpi_cli5, kpi_cli6, kpi_cli7, kpi_cli8 = st.columns(4)
            kpi_cli5.metric("Margem (%)", f"{margem_cliente_pct:.1f}%")
            kpi_cli6.metric("Consumo", f"{formatar_numero_br(consumo_cliente, 0)} kWh")
            kpi_cli7.metric("Economia Total", formatar_moeda_br(econ_acumulada, 2))
            kpi_cli8.metric("Desconto (%)", f"{desconto_efetivo:.1f}%")
            
            st.markdown('<div class="section-title">💰 Financeiro do Cliente</div>', unsafe_allow_html=True)
            col_fin1, col_fin2 = st.columns(2)
            col_fin1.markdown(f"**Data Apresentação Fatura:** {ultima_fatura_str}")
            col_fin2.markdown(f"**Próxima Leitura:** {proxima_leitura}")
            
            # Gráficos em colunas
            if not df_p_cli.empty:
                st.markdown("---")
                col_graf_cli1, col_graf_cli2 = st.columns(2)
                
                with col_graf_cli1:
                    graf_fin = df_p_cli.groupby('data_vencimento')['valor_fatura_solar'].sum().reset_index()
                    fig_fin = px.bar(graf_fin, x='data_vencimento', y='valor_fatura_solar', 
                                    title="Histórico de Faturas",
                                    color_discrete_sequence=[COR_AZUL])
                    fig_fin.update_layout(height=300)
                    st.plotly_chart(fig_fin, use_container_width=True)
                
                with col_graf_cli2:
                    graf_rent = df_p_cli.groupby('data_vencimento')['valor_fatura_solar'].sum().reset_index()
                    fig_rent = px.line(graf_rent, x='data_vencimento', y='valor_fatura_solar', 
                                       title="Evolução da Receita",
                                       color_discrete_sequence=[COR_PRIMARIA])
                    fig_rent.update_layout(height=300)
                    st.plotly_chart(fig_rent, use_container_width=True)

            st.markdown('<div class="section-title">📊 Rentabilidade do Cliente</div>', unsafe_allow_html=True)

            st.markdown('<div class="section-title">✅ Valor Entregue ao Cliente (Sucesso do Cliente)</div>', unsafe_allow_html=True)
            col_suc1, col_suc2, col_suc3 = st.columns(3)
            col_suc1.metric("Economia Gerada (Acumulada)", formatar_moeda_br(econ_acumulada, 2))
            col_suc2.metric("Economia no Período", formatar_moeda_br(econ_periodo, 2))
            col_suc3.metric("Desconto Efetivo (%)", f"{desconto_efetivo:.1f}%")
            
            col_tipo = st.columns(1)[0]
            col_tipo.markdown(f"**Tipo de Compensação:** {tipo_compensacao} (Remoto vs Compartilhado)")
            
            # Botão PDF
            st.markdown("---")
            dados_pdf_cli = {
                "Financeiro": {
                    "Valor Devido": formatar_moeda_br(val_dev, 2),
                    "Status": status_geral,
                    "Saldo Acumulado": f"{formatar_numero_br(saldo, 0)} kWh"
                },
                "Rentabilidade": {
                    "Receita Líquida": formatar_moeda_br(receita_liquida_cliente, 2),
                    "Margem": f"{margem_cliente_pct:.1f}%",
                    "Consumo": f"{formatar_numero_br(consumo_cliente, 0)} kWh"
                },
                "Sucesso": {
                    "Economia Acumulada": formatar_moeda_br(econ_acumulada, 2),
                    "Desconto Efetivo": f"{desconto_efetivo:.1f}%",
                    "Tipo Compensação": tipo_compensacao
                }
            }
            st.download_button("📥 Ficha PDF", data=gerar_relatorio_pdf(f"Cliente_{nome_real}", dados_pdf_cli), file_name="ficha_cliente.pdf", mime="application/pdf", key="btn_cli")
        else:
            st.info("👆 Selecione um cliente acima para visualizar os detalhes")

    # =========================================================================
    # ABA 6: CADASTROS
    # =========================================================================
    elif aba_atual == "cadastros":
        # Verifica permissão
        if "cadastros" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        st.markdown("### 📝 Cadastros")
        st.markdown("Gerencie o cadastro de usinas e clientes diretamente no sistema.")
        
        tab1, tab2 = st.tabs(["🏭 Cadastro de Usinas", "👥 Cadastro de Clientes"])
        
        with tab1:
            st.markdown("#### 🏭 Cadastrar Nova Usina")
            
            with st.form("form_cadastro_usina", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    nome_usina = st.text_input("Nome da Usina *", key="usina_nome")
                    concessionaria = st.text_input("Concessionária", key="usina_concessionaria")
                    potencia_kw = st.number_input("Potência Instalada (kW)", min_value=0.0, value=0.0, step=0.01, key="usina_potencia")
                    capacidade_kwh = st.number_input("Capacidade Mensal Estimada (kWh)", min_value=0.0, value=0.0, step=0.01, key="usina_capacidade")
                    tarifa_usina = st.number_input("Tarifa da Usina (R$/kWh)", min_value=0.0, value=0.0, step=0.0001, format="%.4f", key="usina_tarifa", 
                                                   help="Tarifa aplicável da usina que pode ser alterada quando necessário")
                with col2:
                    endereco = st.text_input("Endereço", key="usina_endereco")
                    responsavel = st.text_input("Responsável", key="usina_responsavel")
                    telefone = st.text_input("Telefone", key="usina_telefone")
                    email = st.text_input("E-mail", key="usina_email")
                
                observacoes = st.text_area("Observações", key="usina_obs")
                
                submitted = st.form_submit_button("💾 Salvar Usina", use_container_width=True)
                
                if submitted:
                    if nome_usina:
                        try:
                            conn = sqlite3.connect(CAMINHO_BANCO)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO cadastro_usinas 
                                (nome_usina, concessionaria, potencia_instalada_kw, capacidade_mensal_estimada_kwh, tarifa_usina,
                                 endereco, responsavel, telefone, email, data_cadastro, observacoes)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (nome_usina, concessionaria or "", potencia_kw, capacidade_kwh, tarifa_usina,
                                  endereco or "", responsavel or "", telefone or "", email or "",
                                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'), observacoes or ""))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Usina '{nome_usina}' cadastrada com sucesso!")
                            st.rerun()
                        except sqlite3.IntegrityError:
                            st.error("⚠️ Esta usina já está cadastrada!")
                        except Exception as e:
                            st.error(f"❌ Erro ao cadastrar: {e}")
                    else:
                        st.warning("⚠️ Preencha pelo menos o nome da usina!")
            
            st.markdown("---")
            st.markdown("#### 📋 Usinas Cadastradas")
            
            if not df_cadastro_usinas.empty:
                # Permite editar/excluir
                for idx, row in df_cadastro_usinas.iterrows():
                    with st.expander(f"🏭 {row['nome_usina']}"):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.write(f"**Concessionária:** {row.get('concessionaria', 'N/A')}")
                            st.write(f"**Potência:** {row.get('potencia_instalada_kw', 0):.2f} kW")
                            st.write(f"**Capacidade Mensal:** {formatar_numero_br(row.get('capacidade_mensal_estimada_kwh', 0), 0)} kWh")
                            tarifa_atual = row.get('tarifa_usina', 0)
                            st.write(f"**Tarifa Atual:** {formatar_moeda_br(tarifa_atual, 2) if tarifa_atual > 0 else 'Não informada'}")
                            if row.get('telefone'): st.write(f"**Telefone:** {row['telefone']}")
                            if row.get('email'): st.write(f"**E-mail:** {row['email']}")
                        with col2:
                            # Formulário para atualizar tarifa
                            with st.form(f"form_editar_tarifa_{row['id']}", clear_on_submit=False):
                                nova_tarifa = st.number_input("Nova Tarifa (R$/kWh)", min_value=0.0, value=float(tarifa_atual), step=0.0001, format="%.4f", key=f"tarifa_edit_{row['id']}")
                                if st.form_submit_button("💾 Atualizar Tarifa", use_container_width=True):
                                    try:
                                        conn = sqlite3.connect(CAMINHO_BANCO)
                                        conn.execute("UPDATE cadastro_usinas SET tarifa_usina = ? WHERE id = ?", (nova_tarifa, row['id']))
                                        conn.commit()
                                        conn.close()
                                        st.success(f"✅ Tarifa atualizada para {formatar_moeda_br(nova_tarifa, 2)}!")
                                        st.rerun()
                                    except Exception as e:
                                        st.error(f"❌ Erro: {e}")
                            if st.button("🗑️ Excluir", key=f"del_usina_{row['id']}"):
                                try:
                                    conn = sqlite3.connect(CAMINHO_BANCO)
                                    conn.execute("DELETE FROM cadastro_usinas WHERE id = ?", (row['id'],))
                                    conn.commit()
                                    conn.close()
                                    st.success("✅ Usina excluída!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Erro: {e}")
            else:
                st.info("Nenhuma usina cadastrada manualmente ainda.")
        
        with tab2:
            st.markdown("#### 👥 Cadastrar Novo Cliente")
            
            with st.form("form_cadastro_cliente", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    nome_cliente = st.text_input("Nome do Cliente *", key="cli_nome")
                    tipo_doc = st.selectbox("Tipo de Documento", ["CPF", "CNPJ"], key="cli_tipo_doc")
                    documento = st.text_input("Documento", key="cli_documento")
                    email = st.text_input("E-mail", key="cli_email")
                with col2:
                    telefone = st.text_input("Telefone", key="cli_telefone")
                    endereco = st.text_input("Endereço", key="cli_endereco")
                    cidade = st.text_input("Cidade", key="cli_cidade")
                    estado = st.text_input("Estado (UF)", key="cli_estado", max_chars=2)
                    cep = st.text_input("CEP", key="cli_cep")
                
                observacoes = st.text_area("Observações", key="cli_obs")
                
                submitted = st.form_submit_button("💾 Salvar Cliente", use_container_width=True)
                
                if submitted:
                    if nome_cliente:
                        try:
                            conn = sqlite3.connect(CAMINHO_BANCO)
                            cursor = conn.cursor()
                            cursor.execute("""
                                INSERT INTO cadastro_clientes 
                                (nome_cliente, documento, tipo_documento, email, telefone,
                                 endereco, cidade, estado, cep, data_cadastro, observacoes)
                                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """, (nome_cliente, documento or "", tipo_doc, email or "", telefone or "",
                                  endereco or "", cidade or "", estado or "", cep or "",
                                  datetime.now().strftime('%Y-%m-%d %H:%M:%S'), observacoes or ""))
                            conn.commit()
                            conn.close()
                            st.success(f"✅ Cliente '{nome_cliente}' cadastrado com sucesso!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"❌ Erro ao cadastrar: {e}")
                    else:
                        st.warning("⚠️ Preencha pelo menos o nome do cliente!")
            
            st.markdown("---")
            st.markdown("#### 📋 Clientes Cadastrados")
            
            if not df_cadastro_clientes.empty:
                for idx, row in df_cadastro_clientes.iterrows():
                    with st.expander(f"👥 {row['nome_cliente']}"):
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            if row.get('documento'): st.write(f"**{row.get('tipo_documento', 'Documento')}:** {row['documento']}")
                            if row.get('telefone'): st.write(f"**Telefone:** {row['telefone']}")
                            if row.get('email'): st.write(f"**E-mail:** {row['email']}")
                            if row.get('endereco'): st.write(f"**Endereço:** {row['endereco']}")
                            if row.get('cidade'): st.write(f"**Cidade/UF:** {row.get('cidade', '')} - {row.get('estado', '')}")
                        with col2:
                            if st.button("🗑️ Excluir", key=f"del_cli_{row['id']}"):
                                try:
                                    conn = sqlite3.connect(CAMINHO_BANCO)
                                    conn.execute("DELETE FROM cadastro_clientes WHERE id = ?", (row['id'],))
                                    conn.commit()
                                    conn.close()
                                    st.success("✅ Cliente excluído!")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"❌ Erro: {e}")
            else:
                st.info("Nenhum cliente cadastrado manualmente ainda.")

    # =========================================================================
    # ABA 7: GERENCIAR USUÁRIOS
    # =========================================================================
    elif aba_atual == "usuarios":
        # Verifica permissão
        if "gerenciar_usuarios" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        
        st.markdown("### 👥 Gerenciar Usuários e Permissões")
        
        tab_usu1, tab_usu2 = st.tabs(["➕ Cadastrar Usuário", "📋 Usuários Cadastrados"])
        
        with tab_usu1:
            st.markdown("#### ➕ Cadastrar Novo Usuário")
            st.info("🔒 Esta é a forma segura de criar novas contas. Apenas usuários com permissão 'Gerenciar Usuários' podem criar novos usuários no sistema.")
            st.markdown("---")
            with st.form("form_novo_usuario", clear_on_submit=True):
                col_usr1, col_usr2 = st.columns(2)
                with col_usr1:
                    username = st.text_input("Usuário *", key="usr_username", help="Nome de usuário para login")
                    senha = st.text_input("Senha *", type="password", key="usr_senha", 
                                          help="Mínimo 8 caracteres, com letras e números")
                    senha_confirm = st.text_input("Confirmar Senha *", type="password", key="usr_senha_confirm")
                with col_usr2:
                    nome_completo = st.text_input("Nome Completo *", key="usr_nome")
                    email = st.text_input("Email", key="usr_email")
                
                st.markdown("**Permissões:**")
                permissoes_disponiveis = {
                    "Visão Geral": "visao_geral",
                    "Visão Financeira": "visao_financeira",
                    "Visão Usina": "visao_usina",
                    "Visão Comercial": "visao_comercial",
                    "Visão Cliente": "visao_cliente",
                    "Cadastros": "cadastros",
                    "Importar Dados": "importar_dados",
                    "Gerenciar Usuários": "gerenciar_usuarios"
                }
                
                permissoes_selecionadas = []
                cols_perm = st.columns(4)
                for idx, (nome, perm) in enumerate(permissoes_disponiveis.items()):
                    with cols_perm[idx % 4]:
                        if st.checkbox(nome, key=f"perm_{perm}"):
                            permissoes_selecionadas.append(perm)
                
                submitted = st.form_submit_button("💾 Cadastrar Usuário", use_container_width=True)
                
                if submitted:
                    if not username or not senha or not nome_completo:
                        st.warning("⚠️ Preencha todos os campos obrigatórios!")
                    elif senha != senha_confirm:
                        st.warning("⚠️ As senhas não coincidem!")
                    elif len(senha) < 8:
                        st.warning("⚠️ A senha deve ter pelo menos 8 caracteres!")
                    elif not any(c.isdigit() for c in senha):
                        st.warning("⚠️ A senha deve conter pelo menos um número!")
                    elif not any(c.isalpha() for c in senha):
                        st.warning("⚠️ A senha deve conter pelo menos uma letra!")
                    elif not permissoes_selecionadas:
                        st.warning("⚠️ Selecione pelo menos uma permissão!")
                    else:
                        if cadastrar_usuario(username, senha, nome_completo, email, permissoes_selecionadas):
                            st.success(f"✅ Usuário '{username}' cadastrado com sucesso!")
                            st.rerun()
                        else:
                            st.error("❌ Erro ao cadastrar usuário. Verifique se o usuário já existe.")
        
        with tab_usu2:
            st.markdown("#### 📋 Usuários Cadastrados")
            df_usuarios = listar_usuarios()
            
            if not df_usuarios.empty:
                for idx, row in df_usuarios.iterrows():
                    with st.expander(f"👤 {row['nome_completo']} (@{row['username']})", expanded=False):
                        col_usr_info1, col_usr_info2, col_usr_info3 = st.columns(3)
                        col_usr_info1.write(f"**Email:** {row.get('email', 'N/A')}")
                        col_usr_info2.write(f"**Status:** {'✅ Ativo' if row['ativo'] else '❌ Inativo'}")
                        col_usr_info3.write(f"**Cadastrado em:** {row.get('data_cadastro', 'N/A')[:10] if pd.notna(row.get('data_cadastro')) else 'N/A'}")
                        
                        # Permissões do usuário
                        usuario_permissoes = obter_permissoes_usuario(row['id'])
                        st.write("**Permissões Atuais:**")
                        if usuario_permissoes:
                            st.write(", ".join(usuario_permissoes))
                        else:
                            st.write("Nenhuma permissão")
                        
                        st.markdown("---")
                        col_perm1, col_perm2 = st.columns([3, 1])
                        
                        with col_perm1:
                            st.markdown("**Editar Permissões:**")
                            permissoes_edit = st.multiselect(
                                "Selecione as permissões",
                                list(permissoes_disponiveis.values()),
                                default=usuario_permissoes,
                                key=f"edit_perm_{row['id']}"
                            )
                            if st.button("💾 Salvar Permissões", key=f"save_perm_{row['id']}"):
                                if atualizar_permissoes_usuario(row['id'], permissoes_edit):
                                    st.success("✅ Permissões atualizadas!")
                                    st.rerun()
                        
                        with col_perm2:
                            st.markdown("**Ações:**")
                            if row['id'] != st.session_state.get('usuario_id'):
                                if st.button("🗑️ Desativar Usuário", key=f"desativar_{row['id']}"):
                                    if desativar_usuario(row['id']):
                                        st.success("✅ Usuário desativado!")
                                        st.rerun()
                            else:
                                st.info("Você não pode desativar a si mesmo")
            else:
                st.info("Nenhum usuário cadastrado ainda.")
    
    # =========================================================================
    # ABA 8: DADOS BRUTOS
    # =========================================================================
    elif aba_atual == "dados_brutos":
        # Verifica permissão
        if "importar_dados" not in permissoes:
            st.error("⚠️ Você não tem permissão para acessar esta área!")
            return
        
        st.markdown("### 📝 Dados Brutos")
        st.markdown("Visualização dos dados carregados do banco de dados.")
        
        tab_dados1, tab_dados2, tab_dados3, tab_dados4 = st.tabs([
            "Pagamentos", "Custos Usina", "Energia", "Dimensões"
        ])
        
        with tab_dados1:
            st.markdown("**Fato Pagamentos**")
            st.dataframe(df_pag, use_container_width=True)
        
        with tab_dados2:
            st.markdown("**Fato Custos Usina**")
            st.dataframe(df_custo, use_container_width=True)
        
        with tab_dados3:
            st.markdown("**Fato Energia**")
            st.dataframe(df_energia, use_container_width=True)
        
        with tab_dados4:
            col_dim1, col_dim2 = st.columns(2)
            with col_dim1:
                st.markdown("**Dim Usinas**")
                st.dataframe(df_usinas, use_container_width=True)
                st.markdown("**Dim Clientes**")
                st.dataframe(df_clientes, use_container_width=True)
            with col_dim2:
                st.markdown("**Dim UCs**")
                st.dataframe(df_ucs, use_container_width=True)

if __name__ == "__main__":
    main()