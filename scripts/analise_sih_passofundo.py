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
pasta_sih = os.path.join(pasta_projeto, "dados", "sih_dbc")
arquivo_temp_dbf = os.path.join(pasta_projeto, "temp_sih_lote.dbf")

print("="*80)
print("INICIANDO PROCESSAMENTO EM LOTE: SIH (INTERNAÇÕES) 2020-2025 ")
print("="*80)

if not os.path.exists(pasta_sih):
    print(f"Erro Crítico: A pasta '{pasta_sih}' não foi encontrada.")
    exit()

# Dicionário para armazenar a contagem agregada ano a ano
# Estrutura: {"2020": {"Residente": X, "Não Residente (Atração)": Y}, ...}
dados_consolidados = {f"20{ano}": {"Residente": 0, "Não Residente (Atração)": 0} for ano in ANOS_ALVO}

# -------------------------------------------------------------------
# PROCESSAMENTO DOS ARQUIVOS
# -------------------------------------------------------------------
for ano_sigla in ANOS_ALVO:
    ano_completo = f"20{ano_sigla}"
    prefixo_ano = f"RDRS{ano_sigla}"
    
    print(f"\n Iniciando varredura do ano: {ano_completo}...")
    
    # Busca os arquivos deste ano específico
    arquivos_do_ano = []
    caminhos_completos = {}
    
    for pasta_raiz, _, arquivos in os.walk(pasta_sih):
        for f in arquivos:
            if f.lower().endswith('.dbc') and f.upper().startswith(prefixo_ano):
                arquivos_do_ano.append(f)
                caminhos_completos[f] = os.path.join(pasta_raiz, f)
                
    arquivos_do_ano.sort()
    
    if not arquivos_do_ano:
        print(f" Nenhum arquivo localizado para {ano_completo}.")
        continue

    # Processa os meses encontrados
    for arquivo in arquivos_do_ano:
        print(f"  ↳ Processando mês: {arquivo}", end="\r") # O \r sobrescreve a linha (fica mais limpo na tela)
        caminho_dbc = caminhos_completos[arquivo]
        
        try:
            datasus_dbc.decompress(caminho_dbc, arquivo_temp_dbf)
            tabela_dbf = DBF(arquivo_temp_dbf, encoding='iso-8859-1', load=False)
            
            for registro in tabela_dbf:
                # 1. Filtra internações que OCORRERAM em Passo Fundo
                mun_mov = str(registro.get('MUNIC_MOV', '')).strip()
                
                if mun_mov.startswith(MUN_PASSO_FUNDO):
                    # 2. Identifica residência do paciente (Fluxo)
                    mun_res = str(registro.get('MUNIC_RES', '')).strip()
                    
                    if mun_res.startswith(MUN_PASSO_FUNDO):
                        dados_consolidados[ano_completo]["Residente"] += 1
                    else:
                        dados_consolidados[ano_completo]["Não Residente (Atração)"] += 1
                        
            if os.path.exists(arquivo_temp_dbf):
                os.remove(arquivo_temp_dbf)
                
        except Exception as e:
            print(f"\n  [!] Aviso: O arquivo {arquivo} foi ignorado por erro de leitura. Detalhe: {e}")
            if os.path.exists(arquivo_temp_dbf):
                os.remove(arquivo_temp_dbf)
                
    print(f"  ✓ {ano_completo} concluído com sucesso!{' '*30}")

# -------------------------------------------------------------------
# GERAÇÃO DA PLANILHA EXCEL
# -------------------------------------------------------------------
print("\n" + "="*80)
print(" ESTRUTURANDO DADOS E GERANDO PLANILHA FINAL ")
print("="*80)

# Converte o dicionário em um DataFrame do Pandas
df_final = pd.DataFrame.from_dict(dados_consolidados, orient='index')
df_final.index.name = 'Ano'

# Garante a ordem das colunas e que existam mesmo se zeradas
for col in ["Residente", "Não Residente (Atração)"]:
    if col not in df_final.columns:
        df_final[col] = 0

# Cálculos Matemáticos Finais
df_final['Total Internações'] = df_final['Residente'] + df_final['Não Residente (Atração)']

# Evita divisão por zero caso algum ano não tenha dados
df_final['% Residentes'] = df_final.apply(lambda row: (row['Residente'] / row['Total Internações'] * 100) if row['Total Internações'] > 0 else 0, axis=1).round(2)
df_final['% Não Residentes (Atração)'] = df_final.apply(lambda row: (row['Não Residente (Atração)'] / row['Total Internações'] * 100) if row['Total Internações'] > 0 else 0, axis=1).round(2)

# Reordena as colunas para ficar visualmente bonito no Excel
colunas_ordem = ['Total Internações', 'Residente', '% Residentes', 'Não Residente (Atração)', '% Não Residentes (Atração)']
df_final = df_final[colunas_ordem]

# Salva o arquivo
nome_saida = "Serie_Historica_SIH_PassoFundo_2020_2025.xlsx"
caminho_saida = os.path.join(pasta_projeto, nome_saida)
df_final.to_excel(caminho_saida)

print(f" ✓ SUCESSO ABSOLUTO! Planilha salva em: {caminho_saida}")
print("="*80)