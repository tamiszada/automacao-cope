import streamlit as st
import pandas as pd
from datetime import datetime, timedelta, timezone
import os, re, unicodedata, asyncio, time
from io import BytesIO
import matplotlib.pyplot as plt
from telegram import Bot
import textwrap 

# --- 1. CONFIGURAÇÃO E ESTILO ---
st.set_page_config(page_title="Padtec - COPE Dashboard", layout="wide")

st.markdown("""
    <style>
    .block-container { padding-top: 1.5rem; padding-bottom: 0rem; padding-left: 2rem; padding-right: 2rem; max-width: 100%; }
    .stApp { background-color: #f1f3f6; }
    .header-container {
        display: flex; align-items: center; justify-content: space-between;
        background-color: #546e7a; padding: 20px 30px; margin-bottom: 30px; 
        color: white; border-radius: 10px; box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    }
    .logo-text { font-size: 32px; font-weight: bold; letter-spacing: -1px; }
    .header-title { font-size: 24px; border-left: 1px solid #ffffff55; padding-left: 20px; margin-left: 20px; }
    .card { padding: 20px; border-radius: 12px; color: white; margin-bottom: 20px; box-shadow: 0 4px 15px rgba(0,0,0,0.1); }
    .blue-card { background: linear-gradient(135deg, #1c4966 0%, #2c5e7e 100%); }
    .red-card { background: linear-gradient(135deg, #e53935 0%, #ef5350 100%); }
    .purple-card { background: linear-gradient(135deg, #6f42c1 0%, #8e44ad 100%); }
    .orange-card { background: linear-gradient(135deg, #f39c12 0%, #e67e22 100%); }
    .grey-card { background: linear-gradient(135deg, #7f8c8d 0%, #95a5a6 100%); }
    .update-box { background-color: #e3f2fd; padding: 12px; border-radius: 8px; border-left: 5px solid #2196f3; margin-bottom: 20px; font-size: 16px; }
    [data-testid="stDataFrame"] * { font-size: 18px !important; }
    </style>
    """, unsafe_allow_html=True)

ARQUIVO_BANCO = "dados_compartilhados.csv"
ARQUIVO_HORA = "hora_atualizacao.txt"
ARQUIVO_CIDADES_CRITICAS = "cidades_criticas.csv"

if 'processado' not in st.session_state:
    st.session_state.processado = False

# --- DICIONÁRIOS DE MAPEAMENTO ---
DIC_SIGLAS = {"ACD": "ACAILANDIA", "AIR": "ARAPIRACA", "ALDA": "ARRAIAL D AJUDA", "ALG": "ALEGRETE", "AMA": "ARARUAMA", "ARBU": "ARMACAO DOS BUZIOS", "ARN": "ARAGUAINA", "ARS": "ANGRA DOS REIS", "ATM": "ALTAMIRA", "BES": "BARREIRAS", "BGE": "BAGE", "BLA": "BALSAS", "BLM": "BELEM", "BMA": "BARRA MANSA", "BPI": "BARRA DO PIRAI", "CAH": "CASTANHAL", "CAM": "CAMAQUA", "CBD": "CABEDELO", "CBF": "CABO FRIO", "CCR": "CACHOEIRA DO SUL", "CDA": "CONCORDIA", "CEN": "CANELA", "CIM": "CACHOEIRO DE ITAPEMIRIM", "CIO": "CARAZINHO", "CKJ": "CANAA DOS CARAJAS", "CLB": "CARLOS BARBOSA", "CNZ": "CAPINZAL", "CPN": "CAPANEMA", "CQU": "CHARQUEADAS", "CTO": "CRATO", "CZV": "CAMPO VERDE", "DSR": "DOIS IRMAOS", "DVL": "DIVINOPOLIS", "ERE": "ERECHIM", "ETA": "ESTRELA", "EUS": "EUNAPOLIS", "FCA": "FLORES DA CUNHA", "FGO": "FRAIBURGO", "FRM": "FORMOSA", "GDO": "GRAMADO", "GNB": "GUANAMBI", "GRB": "GAROPABA", "GRD": "GARIBALDI", "GRI": "GUARAPARI", "GUS": "GARANHUNS", "IEI": "ITABERAI", "IGGR": "IGUABA GRANDE", "IIE": "IBIRITE", "IJH": "IGREJINHA", "IJI": "IJUI", "ILH": "ILHEUS", "IMA": "IMBITUBA", "IRA": "ITAPERUNA", "ITB": "ITABUNA", "ITZ": "IMPERATRIZ", "IUS": "INHUMAS", "IVI": "IVOTI", "JEE": "JEQUIE", "JIP": "JI PARANA", "JNE": "JUAZEIRO DO Norte", "JRG": "JARAGUA", "JTI": "JATAI", "KDK": "CAPAO DA CANOA", "LAT": "LAGARTO", "LJO": "LAJEADO", "LRV": "LUCAS DO RIO VERDE", "LVH": "LAGOA VERMELHA", "MFA": "MAFRA", "MGB": "MANGARATIBA", "MIOO": "LUIS EDUARDO MAGALHAES", "MNI": "MINEIROS", "MNS": "MANAUS", "MPA": "MACAPA", "MRO": "MOSSORO", "NLA": "NOVA LIMA", "NMM": "NOVA MUTUM", "NOF": "NOVA FRIBURGO", "NVG": "NAVEGANTES", "NVP": "NOVA PETROPOLIS", "OSR": "OSORIO", "PAT": "PARATY", "PCL": "PACO DO LUMIAR", "PCS": "POCOS DE CALDAS", "PCZ": "PICOS", "PGN": "PARAGOMINAS", "PGU": "PORTO SEGURO", "PMJ": "PALMAS", "PMM": "PALMEIRA DAS MISSOES", "PNA": "PARNAIBA", "POD": "POMERODE", "POS": "PATOS", "PSA": "POUSO ALEGRE", "PTA": "PETROLINA", "PTS": "PETROPOLIS", "PUP": "PARAUAPEBAS", "PVT": "PRIMAVERA DO LESTE", "PWM": "PARNAMIRIM", "RBT": "RIO BONITO", "RDO": "REDENCAO", "RIOS": "RIO DAS OSTRAS", "RNS": "RIBEIRAO DAS NEVES", "RSD": "RESENDE", "RSL": "RIO DO SUL", "SBS": "SAO BENTO DO SUL", "SCS": "SAO MARCOS", "SIS": "SANTA INES", "SIV": "SANT ANA DO LIVRAMENTO", "SJE": "SAO JOSE DE RIBAMAR", "SLA": "SETE LAGOAS", "SLS": "SAO LUIS", "SLU": "SANTA LUZIA", "SMJ": "SANTA MARIA DE JETIBA", "SNJ": "SANTO ANTONIO DE JESUS", "SNO": "SINOP", "SOL": "SOBRAL", "SPA": "SAO PEDRO DA ALDEIA", "SRD": "SARANDI", "SSZ": "SORRISO", "TAF": "TEIXEIRA DE FREITAS", "TCOS": "TRANCOSO", "TCS": "TRES CORACOES", "TES": "TORRES", "TGS": "TANGARA DA SERRA", "TLS": "TRES LAGOAS", "TQR": "TAQUARA", "TRI": "TRAMANDAI", "TRL": "TERESOPOLIS", "TRS": "TRES RIOS", "TSA": "TERESINA", "TTO": "TIMOTEO", "TUN": "TEUTONIA", "TUU": "TUCURUI", "UGN": "URUGUAIANA", "ULA": "UBERLANDIA", "URA": "UBERABA", "VAA": "VACARIA", "VAI": "VENANCIO AIRES", "VCA": "VITORIA DA CONQUISTA", "VIA": "VIANA", "VLC": "VALENCA", "VNS": "VERANPOLIS", "VRD": "VOLTA REDONDA", "XNLA": "XANGRI LA", "ACZ": "ARACRUZ", "CLV": "CALDAS NOVAS", "CTL": "CATALAO", "IUB": "ITUMBIARA", "MIH": "MORRINHOS", "SAR": "SANTA ROSA", "STA": "SANTO ANGELO", "SMT": "SAO MATEUS", "TRM": "TRES DE MAIO", "TPS": "TRES PONTAS", "VGA": "VARGINHA"}
DIC_EPS_SIGLA = {"ACD": "ONDACOM", "AIR": "R2T", "ALDA": "R2T", "ALG": "RAZAOINFO", "AMA": "RADIANTE", "ARBU": "RADIANTE", "ARN": "ONDACOM", "ARS": "RADIANTE", "ATM": "ONDACOM", "BES": "R2T", "BGE": "RAZAOINFO", "BLA": "ONDACOM", "BLM": "ONDACOM", "BMA": "RADIANTE", "BPI": "RADIANTE", "CAH": "ONDACOM", "CAM": "RAZAOINFO", "CBD": "TECNOMULTI", "CBF": "RADIANTE", "CCR": "RAZAOINFO", "CDA": "TLP", "CEN": "RAZAOINFO", "CIM": "FIBRASIL", "CIO": "RAZAOINFO", "CKJ": "ONDACOM", "CLB": "RAZAOINFO", "CNZ": "TLP", "CPN": "ONDACOM", "CQU": "RAZAOINFO", "CTO": "R2T", "CZV": "ONDACOM", "DSR": "RAZAOINFO", "DVL": "RADIANTE", "ERE": "RAZAOINFO", "ETA": "RAZAOINFO", "EUS": "R2T", "FCA": "RAZAOINFO", "FGO": "TLP", "FRM": "ABILITY", "GDO": "RAZAOINFO", "GNB": "R2T", "GRB": "TLP", "GRD": "RAZAOINFO", "GRI": "FIBRASIL", "GUS": "TECNOMULTI", "IEI": "ABILITY", "IGGR": "RADIANTE", "IIE": "RADIANTE", "IJH": "RAZAOINFO", "IJI": "RAZAOINFO", "ILH": "R2T", "IMA": "TLP", "IRA": "RADIANTE", "ITB": "R2T", "ITZ": "ONDACOM", "IUS": "ABILITY", "IVI": "RAZAOINFO", "JEE": "R2T", "JIP": "ABILITY", "JNE": "R2T", "JRG": "ONDACOM", "JTI": "ONDACOM", "KDK": "RAZAOINFO", "LAT": "R2T", "LJO": "RAZAOINFO", "LRV": "ONDACOM", "LVH": "RAZAOINFO", "MFA": "TLP", "MGB": "RADIANTE", "MIOO": "R2T", "MNI": "ONDACOM", "MNS": "ONDACOM", "MPA": "ONDACOM", "MRO": "TECNOMULTI", "NLA": "RADIANTE", "NMM": "ONDACOM", "NOF": "RADIANTE", "NVG": "TLP", "NVP": "RAZAOINFO", "OSR": "RAZAOINFO", "PAT": "RADIANTE", "PCL": "ONDACOM", "PCS": "RADIANTE", "PCZ": "VIRTEX", "PGN": "ONDACOM", "PGU": "R2T", "PMJ": "ONDACOM", "PMM": "RAZAOINFO", "PNA": "R2T", "POD": "TLP", "POS": "TECNOMULTI", "PSA": "RADIANTE", "PTA": "R2T", "PTS": "RADIANTE", "PUP": "ONDACOM", "PVT": "ONDACOM", "PWM": "TECNOMULTI", "RBT": "RADIANTE", "RDO": "ONDACOM", "RIOS": "RADIANTE", "RNS": "RADIANTE", "RSD": "RADIANTE", "RSL": "TLP", "SBS": "TLP", "SCS": "RAZAOINFO", "SIS": "ONDACOM", "SIV": "RAZAOINFO", "SJE": "ONDACOM", "SLA": "RADIANTE", "SLS": "ONDACOM", "SLU": "RADIANTE", "SMJ": "FIBRASIL", "SNJ": "R2T", "SNO": "ONDACOM", "SOL": "R2T", "SPA": "RADIANTE", "SRD": "SARANDI", "SSZ": "ONDACOM", "TAF": "R2T", "TCOS": "R2T", "TCS": "RADIANTE", "TES": "RAZAOINFO", "TGS": "ONDACOM", "TLS": "ONDACOM", "TQR": "RAZAOINFO", "TRI": "RAZAOINFO", "TRL": "RADIANTE", "TRS": "RADIANTE", "TSA": "VIRTEX", "TTO": "RADIANTE", "TUN": "RAZAOINFO", "TUU": "ONDACOM", "UGN": "RAZAOINFO", "ULA": "ONDACOM", "URA": "ONDACOM", "VAA": "RAZAOINFO", "VAI": "RAZAOINFO", "VCA": "R2T", "VIA": "FIBRASIL", "VLC": "RADIANTE", "VNS": "RAZAOINFO", "VRD": "RADIANTE", "XNLA": "RAZAOINFO", "ACZ": "FIBRASIL", "CLV": "ONDACOM", "CTL": "ONDACOM", "IUB": "ONDACOM", "MIH": "ONDACOM", "SAR": "RAZAOINFO", "STA": "RAZAOINFO", "SMT": "FIBRASIL", "TRM": "RAZAOINFO", "TPS": "RADIANTE", "VGA": "RADIANTE"}
DIC_EPS_UF = {"AL": "R2T", "AM": "ONDACOM", "AP": "ONDACOM", "BA": "R2T", "CE": "R2T", "ES": "FIBRASIL", "GO": "ABILITY", "MA": "ONDACOM", "MG": "RADIANTE", "MS": "ONDACOM", "MT": "ONDACOM", "PA": "ONDACOM", "PB": "TECNOMULTI", "PE": "TECNOMULTI", "PI": "VIRTEX", "RJ": "RADIANTE", "RN": "TECNOMULTI", "RO": "ABILITY", "RS": "RAZAOINFO", "SC": "TLP", "SE": "R2T", "TO": "ONDACOM"}

# --- 2. FUNÇÕES DE APOIO ---
def obter_agora_br(): 
    return datetime.now(timezone(timedelta(hours=-3)))

def normalizar_cidade(texto):
    if not texto: return ""
    texto = str(texto).upper().strip().lstrip('-').strip()
    texto = re.sub(r'\(.*?\)', '', texto)
    texto = unicodedata.normalize('NFD', texto).encode('ascii', 'ignore').decode("utf-8")
    return re.sub(r'[^A-Z0-9]', '', texto)

@st.cache_data(ttl=60)
def ler_dados():
    if os.path.exists(ARQUIVO_BANCO): 
        return pd.read_csv(ARQUIVO_BANCO).fillna("")
    return None

def ler_hora_atualizacao():
    if os.path.exists(ARQUIVO_HORA):
        with open(ARQUIVO_HORA, "r") as f: return f.read()
    return "Nenhuma atualização registrada"

# --- 3. LÓGICA TELEGRAM (DISTRIBUIÇÃO DE ESPAÇO) ---
def gerar_imagem_tabela(df_sub):
    num_rows = len(df_sub)
    fig_height = max(4, 0.7 * num_rows + 2) 
    # Largura de 30 para dar mais ar às primeiras colunas
    fig, ax = plt.subplots(figsize=(30, fig_height))
    ax.axis("off")
    
    cols = ['UF', 'Cidade', 'TTK', 'Data Início', 'Data Alvo', 'Nº IDs', 'Equipe Responsável', 
            'Status', 'STATUS CAMPO', 'Categoria', 'Tempo de vida', 'Status vencimento', 'Cidades Críticas', 'Disp. CSA', 'Coordenador', 'EPS']
    df_plot = df_sub[cols].copy()
    
    # STATUS CAMPO com wrap para não alargar demais, Equipe sem wrap
    df_plot['STATUS CAMPO'] = df_plot['STATUS CAMPO'].apply(lambda x: textwrap.fill(str(x), width=45))
    df_plot['Status'] = df_plot['Status'].apply(lambda x: textwrap.fill(str(x), width=15))

    tab = ax.table(cellText=df_plot.values, colLabels=df_plot.columns, loc="center", cellLoc="center")
    tab.auto_set_font_size(False)
    tab.set_fontsize(9)
    tab.scale(1.0, 4.3)
    
    # --- AJUSTE FINO DE LARGURAS ---
    larguras_map = {
        0: 0.03, # UF (pequena)
        1: 0.08, # Cidade (espaçosa)
        2: 0.06, # TTK
        3: 0.07, # Data Início
        4: 0.07, # Data Alvo
        5: 0.04, # Nº IDs (REDUZIDA)
        6: 0.16, # Equipe (sem wrap, bem larga)
        8: 0.18, # Status Campo
        9: 0.06, # Categoria
    }
    
    for row_idx in range(len(df_plot) + 1):
        for col_idx, width in larguras_map.items():
            tab[row_idx, col_idx].set_width(width)

    for (row, col), cell in tab.get_celld().items():
        if row == 0:
            cell.set_facecolor("#1c4966") 
            cell.set_text_props(color="white", weight="bold")
        elif row > 0:
            row_data = df_plot.iloc[row-1]
            status_v = str(row_data['Status vencimento'])
            crit_val = str(row_data['Cidades Críticas'])
            categoria = str(row_data['Categoria']).upper()
            
            # Célula de Categoria pintada se for Massiva
            if col == 9 and categoria == "MASSIVA":
                cell.set_facecolor("#ff0000")
                cell.set_text_props(color="#ffff00", weight="bold")
            
            if col in [10, 11]: 
                if "Vencido" in status_v or "SLA Crítico" in status_v:
                    cell.set_facecolor("#ff4d4d")
                    cell.set_text_props(color="yellow", weight="bold")
                elif "SLA dentro" in status_v:
                    cell.set_facecolor("#89C34B")
            if col == 12: 
                if crit_val == "Cidade Crítica":
                    cell.set_facecolor("#ff0000")
                    cell.set_text_props(color="yellow", weight="bold")
                elif crit_val == "Atenção":
                    cell.set_facecolor("#ffff00")
                    cell.set_text_props(color="black", weight="bold")
    
    buf = BytesIO()
    plt.savefig(buf, format="png", bbox_inches="tight", dpi=160, facecolor="#f1f3f6")
    plt.close(fig)
    buf.seek(0)
    return buf

async def enviar_telegram_async(chat_id, texto, img_buf):
    bot = Bot(token=st.secrets["telegram"]["bot_token"])
    await bot.send_photo(chat_id=chat_id, photo=img_buf, caption=texto, parse_mode="Markdown", write_timeout=60)

# --- 4. CABEÇALHO ---
st.markdown("""<div class="header-container"><div style="display: flex; align-items: center;"><div class="logo-text">padtec</div><div class="header-title">COPE - Gestão de Parciais</div></div><div style="opacity: 0.8; font-size: 18px;">Dashboard Operacional</div></div>""", unsafe_allow_html=True)

# --- 5. SIDEBAR ---
with st.sidebar:
    st.markdown("### 🔑 Área Restrita")
    senha_input = st.text_input("Senha", type="password")
    try: senha_mestra = st.secrets["credentials"]["admin_password"]
    except: senha_mestra = "admcope"

    if senha_input == senha_mestra:
        st.success("Acesso Admin")
        
        st.subheader("1. Cidades Críticas (BI)")
        up_crit = st.file_uploader("Upload Lista BI", type=["xlsx", "csv"], key="crit")
        if up_crit:
            try:
                df_c = pd.read_csv(up_crit) if up_crit.name.endswith('.csv') else pd.read_excel(up_crit, engine='openpyxl')
                df_c.to_csv(ARQUIVO_CIDADES_CRITICAS, index=False)
                st.success("Lista BI salva!")
            except Exception as e: st.error(f"Erro BI: {e}")
        
        if st.button("🗑️ Limpar Lista BI"):
            if os.path.exists(ARQUIVO_CIDADES_CRITICAS):
                os.remove(ARQUIVO_CIDADES_CRITICAS)
                st.warning("Ficheiro BI removido.")
                st.rerun()
        
        st.divider()
        st.subheader("2. Arquivo SIGO")
        up_sigo = st.file_uploader("Upload SIGO", type=["xlsx", "csv"], key="sigo")
        
        if up_sigo and not st.session_state.processado:
            try:
                prog = st.progress(0)
                st_text = st.empty()
                st_text.info("🔄 Etapa 1/4: Lendo arquivo...")
                df_raw = pd.read_csv(up_sigo, sep=None, engine='python', on_bad_lines='skip') if up_sigo.name.endswith('.csv') else pd.read_excel(up_sigo, engine='openpyxl')
                prog.progress(25)
                
                def find_c(df_t, t):
                    for c in df_t.columns:
                        if t.upper() in str(c).upper().strip(): return c
                    return None
                
                c_uf, c_orig_cid, c_ttk, c_ini = find_c(df_raw, 'UF'), find_c(df_raw, 'Área Rede') or find_c(df_raw, 'Cidade'), find_c(df_raw, 'Referência'), find_c(df_raw, 'Data Início')
                c_sla_col, c_tag, c_alt, c_hist = find_c(df_raw, 'SLA'), find_c(df_raw, 'TAG'), find_c(df_raw, 'Data Alteração'), find_c(df_raw, 'Histórico')
                c_equipe, c_ids, c_alvo, c_status = find_c(df_raw, 'Equipe Responsável') or find_c(df_raw, 'Equipe'), find_c(df_raw, 'Nº IDs') or find_c(df_raw, 'SERVIÇO'), find_c(df_raw, 'Data Alvo'), find_c(df_raw, 'Status')
                c_ids_servico = "IDs Serviço" if "IDs Serviço" in df_raw.columns else find_c(df_raw, 'IDs serviço') or find_c(df_raw, 'ID SERVICO')

                st_text.info("🧹 Etapa 2/4: Limpando hífens...")
                df_raw['Cidade'] = df_raw[c_orig_cid].astype(str).str.strip().str.lstrip('-').str.strip().replace(['nan', 'NaN', 'None', ''], None)
                prog.progress(50)

                st_text.info("🔍 Etapa 3/4: Preenchendo cidades por ID...")
                if df_raw['Cidade'].isnull().any() and c_ids_servico:
                    siglas = df_raw[c_ids_servico].astype(str).str.extract(r'\|([^|^-]+)\-')[0].str.upper().str.strip()
                    df_raw['Cidade'] = df_raw['Cidade'].fillna(siglas.map(DIC_SIGLAS))
                df_raw['Cidade'] = df_raw['Cidade'].fillna("").astype(str).str.lstrip('-').str.strip()
                prog.progress(75)

                st_text.info("⚙️ Etapa 4/4: Calculando SLAs...")
                agora_calc = obter_agora_br().replace(tzinfo=None)
                dict_disp = {}
                if os.path.exists(ARQUIVO_CIDADES_CRITICAS):
                    df_cf = pd.read_csv(ARQUIVO_CIDADES_CRITICAS)
                    col_cid2, col_val_disp = find_c(df_cf, 'Cidade2'), find_c(df_cf, 'Disp. CSA')
                    if col_cid2 and col_val_disp:
                        for _, r_crit in df_cf.iterrows():
                            c_key = normalizar_cidade(r_crit[col_cid2])
                            val = r_crit[col_val_disp]
                            if isinstance(val, (int, float)): val = val * 100 if val <= 1 else val
                            if c_key: dict_disp[c_key] = float(val)

                def analisar_cidade(c_raw):
                    cn = normalizar_cidade(c_raw)
                    v_csa = dict_disp.get(cn, None)
                    if v_csa is None: return "Não", ""
                    if v_csa < 99.70: return f"{v_csa:.2f}%", "Cidade Crítica"
                    elif 99.70 <= v_csa <= 99.80: return f"{v_csa:.2f}%", "Atenção"
                    return f"{v_csa:.2f}%", ""

                def calc_sla(row):
                    tag = str(row.get(c_tag, '')).upper()
                    cat = "AGG" if "AGG" in tag else "B2B" if "B2B" in tag else "Massiva" if "MASSIVA" in tag else "Pendência técnica"
                    try:
                        di = pd.to_datetime(row.get(c_ini), dayfirst=True, errors='coerce')
                        diff = agora_calc - di.replace(tzinfo=None)
                        tv = f"{diff.days}d, {int((diff.total_seconds() // 3600) % 24):02d}h"
                        if cat in ["B2B", "AGG"]: return tv, "SLA Crítico", cat
                        sn = float(re.sub(r'[^0-9.]', '', str(row.get(c_sla_col)).replace(':','.')))
                        sh = sn * 24 if sn <= 1 else sn
                        sv = "Vencido" if diff.total_seconds() > (sh * 3600) else "SLA dentro"
                        return tv, sv, cat
                    except: return "Erro", "Erro", cat

                res_an = df_raw['Cidade'].apply(analisar_cidade)
                df_raw['Disp. CSA'], df_raw['Cidades Críticas'] = [x[0] for x in res_an], [x[1] for x in res_an]
                res_s = df_raw.apply(calc_sla, axis=1)
                df_raw['Tempo de vida'], df_raw['Status vencimento'], df_raw['Categoria'] = [x[0] for x in res_s], [x[1] for x in res_s], [x[2] for x in res_s]
                df_raw['STATUS CAMPO'] = df_raw.apply(lambda r: f"[{r.get(c_alt, '')}] {r.get(c_hist, '')}" if pd.notnull(r.get(c_alt)) else str(r.get(c_hist, '')), axis=1)

                CIDADES_ALCIDES = ["Arapiraca", "Arraial D'Ajuda", "Barreiras", "Eunapolis", "Guanambi", "Ilheus", "Itabuna", "Jequie", "Lagarto", "Luis Eduardo Magalhaes", "Porto Seguro", "Santo Antonio de Jesus", "Teixeira de Freitas", "Trancoso", "Vitoria da Conquista", "Crato", "Juazeiro do Norte", "Sobral", "Cabedelo", "Patos", "Petrolina", "Garanhuns", "Parnaiba", "Picos", "Teresina", "Mossoro", "Parnamirim"]
                CIDADES_ANDERSON = ["Cachoeiro de Itapemirim", "Guarapari", "Santa Maria de Jetiba", "Viana", "Aracruz", "Sao Mateus", "Araruama", "Armacao dos Buzios", "Cabo Frio", "Iguaba Grande", "Itaperuna", "Petropolis", "Rio Bonito", "Rio das Ostras", "Angra dos Reis", "Barra Mansa", "Barra do Pirai", "Mangaratiba", "Nova Friburgo", "Paraty", "Resende", "Volta Redonda", "Sao Pedro da Aldeia", "Teresopolis", "Tres Rios", "Valenca"]
                CIDADES_CARLOS = ["Uberlandia", "Uberaba", "Ibirite", "Divinopolis", "Ribeirao das Neves", "Sete Lagoas", "Santa Luzia", "Tres Coracoes", "Timoteo", "Tres Pontas", "Varginha", "Pocos de Caldas", "Pouso Alegre", "Nova Lima", "Concordia", "Capinzal", "Fraiburgo", "Garopaba", "Imbituba", "Mafra", "Navegantes", "Pomerode", "Rio do Sul", "Sao Bento do Sul"]
                CIDADES_JOSE = ["Manaus", "Macapa", "Acailandia", "Balsas", "Imperatriz", "Paco do Lumiar", "Santa Ines", "Sao Jose de Ribamar", "Sao Luis", "Altamira", "Belem", "Castanhal", "Canaa dos Carajas", "Capanema", "Paragominas", "Parauapebas", "Redencao", "Tucurui"]
                CIDADES_THIAGO = ["Jaragua", "Jatai", "Mineiros", "Caldas Novas", "Catalao", "Itumbiara", "Morrinhos", "Formosa", "Itaberai", "Inhumas", "Tres Lagoas", "Campo Verde", "Primavera do Leste", "Tangara da Serra", "Lucas do Rio Verde", "Nova Mutum", "Sorriso", "Sinop", "Ji-Parana", "Carlos Barbosa", "Dois Irmaos", "Erechim", "Flores da Cunha", "Garibaldi", "Ivoti", "Capao da Canoa", "Nova Petropolis", "Osorio", "Sao Marcos", "Torres", "Taquara", "Tramandai", "Veranopolis", "Xangri-la", "Santa Rosa", "Santo Angelo", "Tres de Maio", "Alegrete", "Bage", "Camaqua", "Cachoeira do Sul", "Canela", "Carazinho", "Charqueadas", "Estrela", "Gramado", "Igrejinha", "Ijui", "Lajeado", "Lagoa Vermelha", "Palmeira das Missoes", "Sant'Ana do Livramento", "Sarandi", "Teutonia", "Uruguaiana", "Vacaria", "Venancio Aires", "Araguaina", "Palmas"]
                mapa_coord = {}
                for l, n in [(CIDADES_ALCIDES, "Alcides"), (CIDADES_ANDERSON, "Anderson"), (CIDADES_CARLOS, "Carlos"), (CIDADES_JOSE, "José"), (CIDADES_THIAGO, "Thiago")]:
                    for c in l: mapa_coord[normalizar_cidade(c)] = n
                mapa_uf_coord = {"AL": "Alcides", "BA": "Alcides", "SE": "Alcides", "CE": "Alcides", "PB": "Alcides", "PE": "Alcides", "PI": "Alcides", "RN": "Alcides", "ES": "Anderson", "RJ": "Anderson", "MG": "Carlos", "SC": "Carlos", "AM": "José", "AP": "José", "MA": "José", "PA": "José", "GO": "Thiago", "MS": "Thiago", "MT": "Thiago", "RO": "Thiago", "RS": "Thiago", "TO": "Thiago"}

                def get_coord(r):
                    cidn = normalizar_cidade(r['Cidade'])
                    if cidn in mapa_coord: return mapa_coord[cidn]
                    return mapa_uf_coord.get(str(r[c_uf]).upper().strip(), "Outros")

                def get_eps(row):
                    me = re.search(r"\|([^|^-]+)\-", str(row.get(c_ids_servico, "")))
                    if me:
                        sig = me.group(1).strip().upper()
                        if sig in DIC_EPS_SIGLA: return DIC_EPS_SIGLA[sig]
                    return DIC_EPS_UF.get(str(row[c_uf]).upper().strip(), "Outros")

                df_raw['Coordenador'] = df_raw.apply(get_coord, axis=1)
                df_raw['EPS'] = df_raw.apply(get_eps, axis=1)

                df_raw.rename(columns={c_uf: 'UF', c_ttk: 'TTK', c_ini: 'Data Início', c_alvo: 'Data Alvo', c_ids: 'Nº IDs', c_equipe: 'Equipe Responsável', c_status: 'Status'}, inplace=True)
                cols_f = ['UF', 'Cidade', 'TTK', 'Data Início', 'Data Alvo', 'Nº IDs', 'Equipe Responsável', 'Status', 'STATUS CAMPO', 'Categoria', 'Tempo de vida', 'Status vencimento', 'Cidades Críticas', 'Disp. CSA', 'Coordenador', 'EPS']
                df_raw[cols_f].sort_values(by='Equipe Responsável').to_csv(ARQUIVO_BANCO, index=False)
                
                prog.progress(100)
                st_text.success("✅ Dashboard Atualizado!")
                time.sleep(1)
                st_text.empty()
                prog.empty()
                
                st.session_state.processado = True
                with open(ARQUIVO_HORA, "w") as f: f.write(obter_agora_br().strftime('%d/%m/%Y %H:%M'))
                st.cache_data.clear()
                st.rerun()
            except Exception as e: st.error(f"Erro: {e}")

        if not up_sigo and st.session_state.processado:
            st.session_state.processado = False

        if st.button("🗑️ Limpar SIGO"):
            for f in [ARQUIVO_BANCO, ARQUIVO_HORA]: 
                if os.path.exists(f): os.remove(f)
            st.session_state.processado = False
            st.cache_data.clear()
            st.rerun()

        st.divider()
        st.subheader("3. Disparos Inteligentes")
        df_tg = ler_dados()
        MAPA_CANAIS_INTELIGENTES = [
            {"label": "VIRTEX - PI2", "pattern": r"PI\s?2", "uf": "PI", "chat_id": -5179334506},
            {"label": "TLP - SC", "pattern": r"SC", "uf": "SC", "chat_id": -5073430637},
            {"label": "TECNOMULTI - RN", "pattern": r"RN", "uf": "RN", "chat_id": -5021246092},
            {"label": "TECNOMULTI - PE 2", "pattern": r"PE\s?2", "uf": "PE", "chat_id": -5213603665},
            {"label": "TECNOMULTI - PB", "pattern": r"PB$", "uf": "PB", "chat_id": -5005540581},
            {"label": "RADIANTE - MG (2,3,4,5)", "pattern": r"MG\s?[2345]", "uf": "MG", "chat_id": -5285004390},
            {"label": "RADIANTE - RJ 1", "pattern": r"RJ\s?1", "uf": "RJ", "chat_id": -5017907217},
            {"label": "RADIANTE - RJ 2", "pattern": r"RJ\s?2", "uf": "RJ", "chat_id": -5284244894},
            {"label": "R2 - PI", "pattern": r"\bPI\b", "uf": "PI", "chat_id": -5271067542},
            {"label": "R2 - PE1", "pattern": r"PE\s?1|\bPE\b", "uf": "PE", "chat_id": -5280719353},
            {"label": "R2 - CE", "pattern": r"CE", "uf": "CE", "chat_id": -5160765961},
            {"label": "R2 - BA", "pattern": r"BA", "uf": "BA", "chat_id": -5292164456},
            {"label": "R2 - AL", "pattern": r"AL", "uf": "AL", "chat_id": -5210964668},
            {"label": "ONDACOM - TO", "pattern": r"TO", "uf": "TO", "chat_id": -5039378675},
            {"label": "ONDACOM - PA", "pattern": r"PA", "uf": "PA", "chat_id": -5146770229},
            {"label": "ONDACOM - MT1 - MT2", "pattern": r"MT\s?[12]", "uf": "MT", "chat_id": -5140964809},
            {"label": "ONDACOM - MS", "pattern": r"MS", "uf": "MS", "chat_id": -5268537358},
            {"label": "ONDACOM - MG1", "pattern": r"MG\s?1", "uf": "MG", "chat_id": -5286706516},
            {"label": "ONDACOM - MA", "pattern": r"MA", "uf": "MA", "chat_id": -5285145406},
            {"label": "ONDACOM - GO2", "pattern": r"GO\s?2", "uf": "GO", "chat_id": -5065900669},
            {"label": "ONDACOM - AP", "pattern": r"AP", "uf": "AP", "chat_id": -5249394174},
            {"label": "ONDACOM - AM", "pattern": r"AM", "uf": "AM", "chat_id": -5195964022},
            {"label": "FIBRASIL - ES", "pattern": r"ES", "uf": "ES", "chat_id": -5220636272},
            {"label": "ABILITY - RO", "pattern": r"RO", "uf": "RO", "chat_id": -5212996304},
            {"label": "ABILITY - GO3 IUS/IEI", "pattern": r"GO\s?3", "uf": "GO", "cidades": ["INHUMAS", "ITABERAI"], "chat_id": -5071402133},
            {"label": "ABILITY - GO3 FRM", "pattern": r"GO\s?3", "uf": "GO", "cidades": ["FORMOSA"], "chat_id": -5037799772},
            {"label": "RAZAOINFO - RS1 - RS2", "pattern": r"RS\s?[12]", "uf": "RS", "chat_id": -5197952620}
        ]

        if df_tg is not None:
            H_AT = ler_hora_atualizacao()
            if st.button("🚀 DISPARO EM MASSA (TODOS)"):
                with st.spinner("Enviando relatórios..."):
                    count = 0
                    for grupo in MAPA_CANAIS_INTELIGENTES:
                        mask = df_tg['Equipe Responsável'].str.contains(grupo['pattern'], case=False, na=False)
                        df_sub = df_tg[mask]
                        if "uf" in grupo: df_sub = df_sub[df_sub['UF'].astype(str).str.upper() == grupo['uf']]
                        if "cidades" in grupo: df_sub = df_sub[df_sub['Cidade'].str.upper().isin(grupo['cidades'])]
                        if not df_sub.empty:
                            img = gerar_imagem_tabela(df_sub)
                            msg = f"📊 *Volumetria SIGO*\n⏱️ _Exportado em: {H_AT}_\n👥 *Grupo:* {grupo['label']}\n🔢 *Total tickets:* {len(df_sub)}\n\n⚠️ *Peço atenção com o SLA*"
                            try: 
                                asyncio.run(enviar_telegram_async(grupo['chat_id'], msg, img))
                                st.toast(f"✅ Enviado: {grupo['label']}")
                                count += 1
                            except: pass
                    st.success(f"Finalizado! {count} enviados.")

            st.divider()
            label_lista = [g['label'] for g in MAPA_CANAIS_INTELIGENTES]
            grupo_sel_label = st.selectbox("Escolha o Grupo Individual:", options=label_lista)
            if st.button("🚀 Enviar este Grupo agora"):
                with st.spinner("Enviando..."):
                    g_cfg = next(item for item in MAPA_CANAIS_INTELIGENTES if item["label"] == grupo_sel_label)
                    mask = df_tg['Equipe Responsável'].str.contains(g_cfg['pattern'], case=False, na=False)
                    df_ind = df_tg[mask]
                    if "uf" in g_cfg: df_ind = df_ind[df_ind['UF'].astype(str).str.upper() == g_cfg['uf']]
                    if "cidades" in g_cfg: df_ind = df_ind[df_ind['Cidade'].str.upper().isin(g_cfg['cidades'])]
                    if not df_ind.empty:
                        img = gerar_imagem_tabela(df_ind)
                        msg = f"📊 *Volumetria SIGO*\n⏱️ _Exportado em: {H_AT}_\n👥 *Grupo:* {g_cfg['label']}\n🔢 *Total tickets:* {len(df_ind)}\n\n⚠️ *Peço atenção com o SLA*"
                        asyncio.run(enviar_telegram_async(g_cfg['chat_id'], msg, img))
                        st.toast(f"✅ Enviado!")
                        st.success("Enviado!")

# --- 6. DASHBOARD ---
df = ler_dados()
if df is not None:
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1: st.markdown(f'<div class="card blue-card">Total TTKs<div style="font-size:30px; font-weight:bold;">{len(df)}</div></div>', unsafe_allow_html=True)
    with c2: 
        v_c = len(df[df["Status vencimento"].isin(["Vencido", "SLA Crítico"])])
        st.markdown(f'<div class="card red-card">Críticos/Vencidos<div style="font-size:30px; font-weight:bold;">{v_c}</div></div>', unsafe_allow_html=True)
    with c3: 
        p_c = len(df[df["Categoria"].isin(["B2B", "AGG"])])
        st.markdown(f'<div class="card purple-card">B2B / AGG<div style="font-size:30px; font-weight:bold;">{p_c}</div></div>', unsafe_allow_html=True)
    with c4:
        qtd_m = len(df[df["Categoria"] == "Massiva"])
        st.markdown(f'<div class="card orange-card">Massivas<div style="font-size:30px; font-weight:bold;">{qtd_m}</div></div>', unsafe_allow_html=True)
    with c5: 
        cr_c = len(df[df["Cidades Críticas"] == "Cidade Crítica"])
        st.markdown(f'<div class="card grey-card">Cidades Críticas<div style="font-size:30px; font-weight:bold;">{cr_c}</div></div>', unsafe_allow_html=True)

    st.markdown(f'<div class="update-box">⏱️ <b>Última atualização:</b> {ler_hora_atualizacao()}</div>', unsafe_allow_html=True)

    fc1, fc2, fc3, fc4 = st.columns(4)
    with fc1: f_coord = st.multiselect("Coordenador", options=sorted(df['Coordenador'].unique()) if 'Coordenador' in df.columns else [])
    with fc2: f_equipe = st.multiselect("Equipe Responsável", options=sorted(df['Equipe Responsável'].unique()))
    with fc3: f_status = st.multiselect("Status Vencimento", options=sorted(df['Status vencimento'].unique()))
    with fc4: f_eps = st.multiselect("EPS", options=sorted(df['EPS'].unique()) if 'EPS' in df.columns else [])

    if f_coord: df = df[df['Coordenador'].isin(f_coord)]
    if f_equipe: df = df[df['Equipe Responsável'].isin(f_equipe)]
    if f_status: df = df[df['Status vencimento'].isin(f_status)]
    if f_eps: df = df[df['EPS'].isin(f_eps)]

    def colorir(row):
        styles = ['' for _ in row.index]
        v, cat, crit = str(row.get('Status vencimento', '')), str(row.get('Categoria', '')).upper(), str(row.get('Cidades Críticas', ''))
        for i, col in enumerate(row.index):
            if col == 'Categoria':
                if cat == "AGG": styles[i] = 'background-color: #000000; color: #ffffff; font-weight: bold'
                elif cat == "MASSIVA": styles[i] = 'background-color: #ff0000; color: #ffff00; font-weight: bold'
                elif cat == "B2B": styles[i] = 'background-color: #6f42c1; color: white; font-weight: bold'
            elif col == 'Cidades Críticas':
                if crit == "Cidade Crítica": styles[i] = 'background-color: #ff0000; color: #ffff00; font-weight: bold'
                elif crit == "Atenção": styles[i] = 'background-color: #ffff00; color: #000000; font-weight: bold'
            elif col in ['Tempo de vida', 'Status vencimento']:
                if v in ["Vencido", "SLA Crítico"]: styles[i] = 'background-color: #ff0000; color: #ffff00; font-weight: bold'
                elif v == "SLA dentro": styles[i] = 'background-color: #89C34B; color: black;'
        return styles

    st.dataframe(df.style.apply(colorir, axis=1), use_container_width=True, height=800)
else:
    st.info("💡 Carregue os arquivos na lateral.")