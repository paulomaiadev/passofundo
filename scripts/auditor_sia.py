import os
import datasus_dbc
from dbfread import DBF
from collections import Counter, defaultdict

# Identificadores Oficiais (IBGE)
MUN_PASSO_FUNDO = "431410"
ARQUIVO_ALVO = "PARS2001.dbc"  # SIA: Janeiro de 2020

pasta_script_atual = os.path.dirname(os.path.abspath(__file__))
pasta_projeto = os.path.abspath(os.path.join(pasta_script_atual, ".."))
pasta_sia = os.path.join(pasta_projeto, "dados", "sia_dbc")
arquivo_temp_dbf = os.path.join(pasta_projeto, "temp_sia_sanidade.dbf")

print("="*80)
print(f"TESTE DE SANIDADE MÁXIMA SIA: ARQUIVO {ARQUIVO_ALVO} ")
print("="*80)

# 1. Varredura e Localização do Arquivo
caminho_dbc = None
for pasta_raiz, _, arquivos in os.walk(pasta_sia):
    if any(f.upper() == ARQUIVO_ALVO.upper() for f in arquivos):
        caminho_dbc = os.path.join(pasta_raiz, ARQUIVO_ALVO.upper() if ARQUIVO_ALVO.upper() in arquivos else ARQUIVO_ALVO.lower())
        break

if not caminho_dbc:
    print(f"ALERTA CRÍTICO: O arquivo {ARQUIVO_ALVO} não foi localizado na pasta {pasta_sia}.")
else:
    print(f"✓ Arquivo base localizado: {caminho_dbc}")
    print("Iniciando descompressão e cruzamento de dados clínicos e financeiros...\n")
    print("Aviso: O SIA tem milhões de linhas. Isso pode levar alguns segundos a mais que o SIH...")
    
    try:
        datasus_dbc.decompress(caminho_dbc, arquivo_temp_dbf)
        tabela_dbf = DBF(arquivo_temp_dbf, encoding='iso-8859-1', load=False)
        
        # Estruturas de armazenamento para o Teste de Sanidade
        total_rs_atendimentos = 0
        total_pf_atendimentos = 0
        
        # Dicionário avançado para agrupar CNES, quantidade e valor financeiro aprovado
        dados_estabelecimentos = defaultdict(lambda: {'qtd': 0, 'valor': 0.0})
        fluxo_pacientes = Counter()
        
        # 2. Leitura e Filtragem Rigorosa
        for registro in tabela_dbf:
            total_rs_atendimentos += 1
            
            # COLUNA CHAVE 1: Município do Atendimento (PA_UFMUN no SIA)
            mun_org = str(registro.get('PA_UFMUN', '')).strip()
            
            if mun_org.startswith(MUN_PASSO_FUNDO):
                total_pf_atendimentos += 1
                
                # COLUNA CHAVE 2: CNES do Estabelecimento
                cnes = str(registro.get('PA_CODUNI', 'DESCONHECIDO')).strip()
                
                # COLUNA CHAVE 3: Valor Aprovado do Procedimento
                valor_str = registro.get('PA_VALAPR', 0)
                try:
                    valor = float(valor_str) if valor_str else 0.0
                except ValueError:
                    valor = 0.0
                    
                dados_estabelecimentos[cnes]['qtd'] += 1
                dados_estabelecimentos[cnes]['valor'] += valor
                
                # COLUNA CHAVE 4: Município de Residência do Paciente (PA_MUNPCN no SIA)
                mun_pcn = str(registro.get('PA_MUNPCN', '')).strip()
                if mun_pcn.startswith(MUN_PASSO_FUNDO):
                    fluxo_pacientes['Moradores de Passo Fundo (Residentes)'] += 1
                else:
                    fluxo_pacientes['Pacientes de Outras Cidades (Atração Regional)'] += 1

        if os.path.exists(arquivo_temp_dbf):
            os.remove(arquivo_temp_dbf)
            
        # 3. Geração do Relatório de Auditoria
        print("\n" + "-"*80)
        print(" RELATÓRIO DE VALIDAÇÃO ESTRUTURAL (SIA) ".center(80))
        print("-"*80)
        
        print(f"\n[1] VOLUMETRIA GERAL (Filtro Geográfico)")
        print(f"  • Atendimentos totais processados no arquivo (Rio Grande do Sul): {total_rs_atendimentos}")
        print(f"  • Atendimentos filtrados estritamente em PASSO FUNDO: {total_pf_atendimentos}")
        
        if total_pf_atendimentos == 0:
            print("\n FALHA NO TESTE: Nenhum atendimento encontrado. Verifique se o arquivo tem dados válidos.")
        else:
            print(f"\n[2] INDICADORES DE FLUXO E ATRAÇÃO REGIONAL (Filtro de Moradia)")
            for tipo, qtd in fluxo_pacientes.items():
                percentual = (qtd / total_pf_atendimentos) * 100
                print(f"  • {tipo}: {qtd} procedimentos ({percentual:.1f}%)")
                
            print(f"\n[3] AUDITORIA DE ESTABELECIMENTOS (Top 10 Clínicas/Hospitais/UPAs)")
            print(f"  {'Código CNES':<15} | {'Nº de Procedimentos':<20} | {'Faturamento Aprovado (R$)'}")
            print("  " + "-"*65)
            
            # Ordena os estabelecimentos do maior para o menor volume
            estabelecimentos_ordenados = sorted(dados_estabelecimentos.items(), key=lambda x: x[1]['qtd'], reverse=True)
            
            # Mostramos apenas os Top 10 para não poluir a tela, já que o SIA tem dezenas de postos de saúde
            for cnes_cod, metricas in estabelecimentos_ordenados[:10]:
                valor_formatado = f"R$ {metricas['valor']:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                print(f"  {cnes_cod:<15} | {metricas['qtd']:<20} | {valor_formatado}")
                
        print("\n"+"="*80)
        print(" ✓ TESTE CONCLUÍDO. ANALISE OS DADOS IMPRESSOS ACIMA. ")
        print("="*80)

    except Exception as e:
        print(f"❌ Ocorreu um erro crítico durante a descompressão ou leitura: {e}")
        if os.path.exists(arquivo_temp_dbf):
            os.remove(arquivo_temp_dbf)