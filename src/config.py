"""Configuração central do SolarIntelligence.

Centraliza identidade visual, títulos, caminhos e credenciais padrão.
Ajuste estes valores para personalizar a aplicação (white-label).
"""

import os
import sys

# Garante saída UTF-8 no console (evita UnicodeEncodeError no Windows/cp1252)
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

# --- Identidade da Aplicação ---
APP_NAME = "SolarIntelligence"
APP_TAGLINE = "Dashboard de Gestão de Energia Solar"

PAGE_TITLE = f"{APP_NAME} | Dashboard"
PAGE_ICON = "⚡"

LOGIN_TITLE = f"🔐 {APP_NAME} - Login"
PANEL_TITLE = f"{APP_NAME} | Painel de Controle"
PDF_REPORT_TITLE = f"{APP_NAME} - Relatorio Gerencial"

# --- Paleta de Cores ---
COR_PRIMARIA = "#00D689"      # Verde principal (destaque/seleção)
COR_TEXTO_ESCURO = "#2D3748"
COR_FUNDO_PAGINA = "#F7FAFC"
COR_CARD = "#FFFFFF"
COR_VERMELHO = "#E53E3E"
COR_AZUL = "#3182CE"
COR_AMARELO = "#D69E2E"
COR_CINZA = "#718096"

# --- Caminhos ---
DIRETORIO_ATUAL = os.path.dirname(os.path.abspath(__file__))
RAIZ_PROJETO = os.path.dirname(DIRETORIO_ATUAL)  # Sobe de src/ para a raiz
NOME_BANCO = "sistema_solar.db"
CAMINHO_BANCO = os.path.join(RAIZ_PROJETO, "banco_dados", NOME_BANCO)
PASTA_DADOS = os.path.join(RAIZ_PROJETO, "dados_brutos")

# Carrega variáveis de um arquivo .env, se existir e a lib estiver disponível.
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(RAIZ_PROJETO, ".env"))
except Exception:
    pass

# --- Credenciais padrão do administrador ---
# Criadas automaticamente na primeira execução (banco vazio).
# Para produção, defina as variáveis de ambiente (ou um arquivo .env) abaixo.
# Os valores padrão servem apenas para a demonstração de portfólio.
ADMIN_USERNAME = os.getenv("SOLAR_ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("SOLAR_ADMIN_PASSWORD", "admin123")
ADMIN_NOME = os.getenv("SOLAR_ADMIN_NOME", "Administrador")
ADMIN_EMAIL = os.getenv("SOLAR_ADMIN_EMAIL", "admin@solarintelligence.local")
