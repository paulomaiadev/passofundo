import os
import datasus_dbc
from dbfread import DBF
from collections import Counter, defaultdict

# Identificadores Oficiais (IBGE)
MUN_PASSO_FUNDO = "431410"
ARQUIVO_ALVO = "RDRS2001.dbc"  # SIH: Janeiro de 2020

pasta_script_atual = os.path.dirname(os.path.abspath(__file__))
pasta_projeto = os.path.abspath(os.path.join(pasta_script_atual, ".."))
pasta_sih = os.path.join(pasta_projeto, "dados", "sih_dbc")
arquivo_temp_dbf = os.path.join(pasta_projeto, "temp_sih_sanidade.dbf")

print("="*80)
print(f"TESTE DE SANIDADE MÁXIMA SIH: ARQUIVO {ARQUIVO_ALVO} ")
print("="*80)

# 1. Varredura e Localização do Arquivo
caminho_dbc = None
for pasta_raiz, _, arquivos in os.walk(pasta_sih):
    if any(f.upper() == ARQUIVO_ALVO.upper() for f in arquivos):
        caminho_dbc = os.path.join(pasta_raiz, ARQUIVO_ALVO.upper() if ARQUIVO_ALVO.upper() in arquivos else ARQUIVO_ALVO.lower())
        break

if not caminho_dbc:
    print(f"ALERTA CRÍTICO: O arquivo {ARQUIVO_ALVO} não foi localizado na pasta {pasta_sih}.")
else:
    print(f"✓ Arquivo base localizado: {caminho_dbc}")
    print("Iniciando descompressão e cruzamento de dados clínicos e financeiros...\n")
    
    try:
        datasus_dbc.decompress(caminho_dbc, arquivo_temp_dbf)
        tabela_dbf = DBF(arquivo_temp_dbf, encoding='iso-8859-1', load=False)
        
        # Estruturas de armazenamento para o Teste de Sanidade
        total_rs_internacoes = 0
        total_pf_internacoes = 0
        
        # Dicionário avançado para agrupar CNES, quantidade e valor financeiro
        dados_hospitais = defaultdict(lambda: {'qtd': 0, 'valor': 0.0})
        fluxo_pacientes = Counter()
        
        # 2. Leitura e Filtragem Rigorosa
        for registro in tabela_dbf:
            total_rs_internacoes += 1
            
            # COLUNA CHAVE 1: Município do Hospital (MUNIC_MOV no SIH)
            mun_mov = str(registro.get('MUNIC_MOV', '')).strip()
            
            if mun_mov.startswith(MUN_PASSO_FUNDO):
                total_pf_internacoes += 1
                
                # COLUNA CHAVE 2: CNES do Hospital
                cnes = str(registro.get('CNES', 'DESCONHECIDO')).strip()
                
                # COLUNA CHAVE 3: Valor Total da Internação (Faturamento)
                valor_str = registro.get('VAL_TOT', 0)
                try:
                    valor = float(valor_str) if valor_str else 0.0
                except ValueError:
                    valor = 0.0
                    
                dados_hospitais[cnes]['qtd'] += 1
                dados_hospitais[cnes]['valor'] += valor
                
                # COLUNA CHAVE 4: Município de Residência do Paciente (MUNIC_RES no SIH)
                mun_res = str(registro.get('MUNIC_RES', '')).strip()
                if mun_res.startswith(MUN_PASSO_FUNDO):
                    fluxo_pacientes['Moradores de Passo Fundo (Residentes)'] += 1
                else:
                    fluxo_pacientes['Pacientes de Outras Cidades (Atração Regional)'] += 1

        if os.path.exists(arquivo_temp_dbf):
            os.remove(arquivo_temp_dbf)
            
        # 3. Geração do Relatório de Auditoria
        print("\n" + "-"*80)
        print("RELATÓRIO DE VALIDAÇÃO ESTRUTURAL (SIH) ".center(80))
        print("-"*80)
        
        print(f"\n[1] VOLUMETRIA GERAL (Filtro Geográfico)")
        print(f"  • Internações totais processadas no arquivo (Rio Grande do Sul): {total_rs_internacoes}")
        print(f"  • Internações filtradas estritamente em PASSO FUNDO: {total_pf_internacoes}")
        
        if total_pf_internacoes == 0:
            print("\nFALHA NO TESTE: Nenhuma internação encontrada. Verifique se o arquivo tem dados válidos.")
        else:
            print(f"\n[2] INDICADORES DE FLUXO E ATRAÇÃO REGIONAL (Filtro de Moradia)")
            for tipo, qtd in fluxo_pacientes.items():
                percentual = (qtd / total_pf_internacoes) * 100
                print(f"  • {tipo}: {qtd} internações ({percentual:.1f}%)")
                
            print(f"\n[3] AUDITORIA DE ESTABELECIMENTOS (Hospitais que faturaram no mês)")
            print(f"  {'Código CNES':<15} | {'Nº de Internações':<20} | {'Faturamento Aprovado (R$)'}")
            print("  " + "-"*65)
            
            # Ordena os hospitais do maior para o menor volume de internações
            hospitais_ordenados = sorted(dados_hospitais.items(), key=lambda x: x[1]['qtd'], reverse=True)
            
            for cnes_cod, metricas in hospitais_ordenados:
                valor_formatado = f"R$ {metricas['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                print(f"  {cnes_cod:<15} | {metricas['qtd']:<20} | {valor_formatado}")
                
        print("\n"+"="*80)
        print(" ✓ TESTE CONCLUÍDO. ANALISE OS DADOS IMPRESSOS ACIMA. ")
        print("="*80)

    except Exception as e:
        print(f"Ocorreu um erro crítico durante a descompressão ou leitura: {e}")
        if os.path.exists(arquivo_temp_dbf):
            os.remove(arquivo_temp_dbf)