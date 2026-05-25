import os
import pandas as pd
import datasus_dbc
from dbfread import DBF

# -------------------------------------------------------------------
# CONFIGURAÇÕES GERAIS
# -------------------------------------------------------------------
MUN_PASSO_FUNDO = "431410"
ANOS_ALVO = ["20", "21", "22", "23", "24", "25"] # 2020 a 2025

# Mapeamento de pastas
pasta_script_atual = os.path.dirname(os.path.abspath(__file__))
pasta_projeto = os.path.abspath(os.path.join(pasta_script_atual, ".."))
pasta_sia = os.path.join(pasta_projeto, "dados", "sia_dbc")
arquivo_temp_dbf = os.path.join(pasta_projeto, "temp_sia_lote.dbf")

print("="*80)
print("INICIANDO PROCESSAMENTO EM LOTE: SIA (AMBULATÓRIO) 2020-2025 ")
print("="*80)

if not os.path.exists(pasta_sia):
    print(f"Erro Crítico: A pasta '{pasta_sia}' não foi encontrada.")
    exit()

# Dicionário para armazenar a contagem agregada ano a ano
dados_consolidados = {f"20{ano}": {"Residente": 0, "Não Residente (Atração)": 0} for ano in ANOS_ALVO}

# -------------------------------------------------------------------
# PROCESSAMENTO DOS ARQUIVOS (BUSCA EM SUBPASTAS)
# -------------------------------------------------------------------
for ano_sigla in ANOS_ALVO:
    ano_completo = f"20{ano_sigla}"
    prefixo_ano = f"PARS{ano_sigla}"
    
    print(f"\n Iniciando varredura do ano: {ano_completo}...")
    
    # Coleta os arquivos de forma inteligente (entra em subpastas automaticamente)
    arquivos_do_ano = []
    caminhos_completos = {}
    
    for pasta_raiz, _, arquivos in os.walk(pasta_sia):
        for f in arquivos:
            if f.lower().endswith('.dbc') and f.upper().startswith(prefixo_ano):
                arquivos_do_ano.append(f)
                caminhos_completos[f] = os.path.join(pasta_raiz, f)
                
    arquivos_do_ano.sort()
    
    if not arquivos_do_ano:
        print(f"Nenhum arquivo localizado para {ano_completo}.")
        continue

    # Processa os meses encontrados
    for arquivo in arquivos_do_ano:
        print(f"  ↳ Processando mês: {arquivo}", end="\r")
        caminho_dbc = caminhos_completos[arquivo]
        
        try:
            datasus_dbc.decompress(caminho_dbc, arquivo_temp_dbf)
            tabela_dbf = DBF(arquivo_temp_dbf, encoding='iso-8859-1', load=False)
            
            for registro in tabela_dbf:
                # 1. Filtra procedimentos que OCORRERAM em Passo Fundo (PA_UFMUN)
                mun_org = str(registro.get('PA_UFMUN', '')).strip()
                
                if mun_org.startswith(MUN_PASSO_FUNDO):
                    # 2. Identifica residência do paciente (PA_MUNPCN)
                    mun_pcn = str(registro.get('PA_MUNPCN', '')).strip()
                    
                    if mun_pcn.startswith(MUN_PASSO_FUNDO):
                        dados_consolidados[ano_completo]["Residente"] += 1
                    else:
                        dados_consolidados[ano_completo]["Não Residente (Atração)"] += 1
                        
            if os.path.exists(arquivo_temp_dbf):
                os.remove(arquivo_temp_dbf)
                
        except Exception as e:
            # Proteção contra arquivos corrompidos (Ex: Meses 09 e 10 que falharam antes)
            print(f"\n  [!] Aviso: O arquivo {arquivo} foi ignorado por erro de leitura. Detalhe: {e}")
            if os.path.exists(arquivo_temp_dbf):
                os.remove(arquivo_temp_dbf)
                
    print(f"  ✓ {ano_completo} concluído com sucesso!{' '*30}")

# -------------------------------------------------------------------
# GERAÇÃO DA PLANILHA EXCEL FINAL
# -------------------------------------------------------------------
print("\n" + "="*80)
print(" ESTRUTURANDO DADOS E GERANDO PLANILHA FINAL ")
print("="*80)

# Converte o dicionário em DataFrame
df_final = pd.DataFrame.from_dict(dados_consolidados, orient='index')
df_final.index.name = 'Ano'

# Garante a existência das colunas
for col in ["Residente", "Não Residente (Atração)"]:
    if col not in df_final.columns:
        df_final[col] = 0

# Cálculos Estatísticos
df_final['Total Procedimentos'] = df_final['Residente'] + df_final['Não Residente (Atração)']
df_final['% Residentes'] = df_final.apply(lambda row: (row['Residente'] / row['Total Procedimentos'] * 100) if row['Total Procedimentos'] > 0 else 0, axis=1).round(2)
df_final['% Não Residentes (Atração)'] = df_final.apply(lambda row: (row['Não Residente (Atração)'] / row['Total Procedimentos'] * 100) if row['Total Procedimentos'] > 0 else 0, axis=1).round(2)

# Ordenação visual de colunas
colunas_ordem = ['Total Procedimentos', 'Residente', '% Residentes', 'Não Residente (Atração)', '% Não Residentes (Atração)']
df_final = df_final[colunas_ordem]

# Salva o arquivo final
nome_saida = "Serie_Historica_SIA_PassoFundo_2020_2025.xlsx"
caminho_saida = os.path.join(pasta_projeto, nome_saida)
df_final.to_excel(caminho_saida)

print(f" ✓ SUCESSO ABSOLUTO! Planilha salva em: {caminho_saida}")
print("="*80)