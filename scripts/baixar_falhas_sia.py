import os
import ftplib

# -------------------------------------------------------------------
# CONFIGURAÇÕES
# -------------------------------------------------------------------
# Ficheiros que queremos descarregar
FICHEIROS_ALVO = ["PARS2509.dbc", "PARS2510.dbc"]

# Caminhos locais
pasta_script_atual = os.path.dirname(os.path.abspath(__file__))
pasta_projeto = os.path.abspath(os.path.join(pasta_script_atual, ".."))
pasta_destino = os.path.join(pasta_projeto, "dados", "sia_dbc", "2025")

# Dados do Servidor FTP do DATASUS
FTP_HOST = "ftp.datasus.gov.br"
FTP_DIR = "/dissemin/publicos/SIASUS/200801_/Dados/"

print("="*80)
print(" INICIANDO DOWNLOAD DO DATASUS (SIA - RS - SET/OUT 2025) ")
print("="*80)

# Garante que a pasta de destino existe
os.makedirs(pasta_destino, exist_ok=True)

try:
    print(f"A ligar ao servidor FTP: {FTP_HOST}...")
    ftp = ftplib.FTP(FTP_HOST)
    ftp.login() # Login anónimo
    print("✓ Ligação estabelecida com sucesso!")
    
    print(f"A navegar para o diretório: {FTP_DIR}")
    ftp.cwd(FTP_DIR)
    
    for ficheiro in FICHEIROS_ALVO:
        caminho_local = os.path.join(pasta_destino, ficheiro.lower()) # Guardar em minúsculas como no seu padrão
        
        print(f"\nA descarregar {ficheiro}...")
        try:
            # Abre o ficheiro local para escrita binária (wb)
            with open(caminho_local, 'wb') as f_local:
                # O comando RETR diz ao FTP para enviar o ficheiro
                ftp.retrbinary(f"RETR {ficheiro}", f_local.write)
            
            tamanho = os.path.getsize(caminho_local)
            if tamanho > 0:
                print(f"  ✓ {ficheiro} guardado com sucesso em: {caminho_local} ({tamanho / 1024 / 1024:.2f} MB)")
            else:
                print(f"Aviso: O ficheiro {ficheiro} foi descarregado, mas tem 0 bytes. O DATASUS ainda não o disponibilizou corretamente.")
                
        except Exception as e_file:
            print(f"Erro ao descarregar {ficheiro}: {e_file}")
            # Se deu erro, apaga o ficheiro vazio que possa ter sido criado
            if os.path.exists(caminho_local):
                os.remove(caminho_local)

    ftp.quit()
    print("\n" + "="*80)
    print(" ✓ PROCESSO DE DOWNLOAD CONCLUÍDO! ")
    print("="*80)
    
except Exception as e:
    print(f"\nErro crítico ao tentar aceder ao FTP do DATASUS: {e}")