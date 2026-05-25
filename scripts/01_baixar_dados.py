import os
import urllib.request

# Cria a pasta destino automaticamente se ela não existir
pasta_projeto = os.getcwd()
pasta_sih = os.path.join(pasta_projeto, "dados", "sih_dbc")
os.makedirs(pasta_sih, exist_ok=True)

print(f" Pasta de destino criada/verificada: {pasta_sih}")
print(" Iniciando download dos arquivos SIH (Internações) do Rio Grande do Sul (2020-2025)...")

# Configuração de anos (20 a 25) e meses (01 a 12)
anos = [20, 21, 22, 23, 24, 25]
meses = [f"{m:02d}" for m in range(1, 13)]

# URL raiz do FTP oficial do DATASUS para o grupo RD (Internações)
ftp_base_url = "ftp://ftp.datasus.gov.br/dissemin/publicos/SIHSUS/200801_/Dados/"

total_baixados = 0

for ano in anos:
    for mes in meses:
        nome_arquivo = f"RDRS{ano}{mes}.dbc"
        url = f"{ftp_base_url}{nome_arquivo}"
        caminho_salvar = os.path.join(pasta_sih, nome_arquivo)

        # Se o arquivo já estiver na pasta, ele pula (ótimo se a internet cair e você precisar rodar de novo)
        if os.path.exists(caminho_salvar):
            print(f" {nome_arquivo} já existe na pasta. Pulando...")
            continue
        
        try:
            print(f" Baixando {nome_arquivo}...")
            urllib.request.urlretrieve(url, caminho_salvar)
            total_baixados += 1
        except Exception as e:
            # É normal falhar em meses futuros que o governo ainda não publicou
            print(f"{nome_arquivo} indisponível no servidor (pode não ter sido fechado/liberado ainda).")

print("\n" + "="*50)
print(f" DOWNLOAD CONCLUÍDO! {total_baixados} novos arquivos baixados.")
print("="*50)