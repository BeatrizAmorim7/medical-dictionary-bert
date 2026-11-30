# O glossário é carregado dinamicamente com JavaScript, por isso não está no HTML da página.
# Os dados são pedidos diretamente à API interna do site, que devolve um JSON.
# Nota: na altura, a API exigia os cookies e o token de verificação de uma sessão aberta no browser.
# Esses valores não estão incluídos aqui, porque são pessoais e expiram.

from bs4 import BeautifulSoup
import requests
import json

# url = "https://www.hospitaldaluz.pt/pt/saude-e-bem-estar/glossario-para-covid-19"
# não dá para ir pelo url do site, tem se ser pela API que tem o JSON com o glossário
url = "https://www.hospitaldaluz.pt/pt/API/Service/Article/SiteArticle?id=glossario-para-covid-19"

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Referer": "https://www.hospitaldaluz.pt/pt/saude-e-bem-estar/glossario-para-covid-19",
    "X-Requested-With": "XMLHttpRequest"
}


response = requests.get(url, headers=headers)
print("Status code:", response.status_code)

if response.status_code == 200:
    try:
        data = response.json()
        print("JSON keys:", data.keys())  # Verifica as chaves do JSON

        # Aceder ao texto do glossário
        modules = data['Result']['Modules']
        glossario_html = ""
        for module in modules:
            for content in module.get('Content', []):
                glossario_html += content.get('Text', '')

        print("HTML content length:", len(glossario_html))
        print("HTML content preview:", glossario_html[:500])

        soup = BeautifulSoup(glossario_html, 'html.parser')
        print("Soup text:", soup.get_text())

        # extrair os termos e definições
        dici = {} 
        termos_definicoes = []
        for li in soup.find_all('li'):
            dici_termo = {}
            strong = li.find('strong')
            if strong:
                termo = strong.text.strip()
                # Remove o termo em <strong> do texto do <li>
                # definicao = li.get_text(separator=" ", strip=True).replace(termo, "", 1).strip(" -–—:;")
                definicao = li.text.replace(termo, "", 1).strip(" - -–—:;").strip()
                termos_definicoes.append((termo, definicao))
                dici_termo["Definição"] = definicao
                dici[termo] = dici_termo

        # Exemplo: imprimir os primeiros 5 termos e definições
        for termo, definicao in termos_definicoes[:5]:
            print(f"Termo: {termo}\nDefinição: {definicao}\n")

        # guardar o dicionário
        f_out = open("dici_covid_hluz.json", "w", encoding="utf-8")
        json.dump(dici, f_out, indent = 4, ensure_ascii = False)
        f_out.close()

    except Exception as e:
        print("Erro ao decodificar JSON:", e)
else:
    print("Erro ao aceder ao recurso.")


