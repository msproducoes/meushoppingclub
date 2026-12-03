import urllib.request
import csv
import json
import io
import random

# Lista com as URLs dos seus Datafeeds da Shopee
DATAFEED_URLS = [
    "https://affiliate.shopee.com.br/api/v1/datafeed/download?id=YWJjZGVmZ2hpamtsbW5vcPNcbnfdFhhQkoz1FtnUm6DtED25ejObtofpYLqHBC0h",
    "https://affiliate.shopee.com.br/api/v1/datafeed/download?id=YWJjZGVmZ2hpamtsbW5vcFMjz35zY_7hscVJ_4QLIFiIR3DQ9hsrLcX6rgIVVFkb"
]

# Dicionário de tradução das categorias da Shopee para Português do Brasil
MAPA_CATEGORIAS = {
    "Home & Living": "Casa e Decoração",
    "Beauty": "Beleza e Cuidado Pessoal",
    "Spare Parts and Accessories for Vehicles": "Automotivo",
    "Home Appliances": "Eletrodomésticos",
    "Mobile & Gadgets": "Celulares e Acessórios",
    "Fashion Accessories": "Acessórios de Moda",
    "Mom & Baby": "Bebês e Maternidade",
    "Food & Beverages": "Alimentos e Bebidas",
    "Sports & Outdoors": "Esportes e Lazer",
    "Watches": "Relógios",
    "Women Shoes": "Calçados Femininos",
    "Men Shoes": "Calçados Masculinos",
    "Women Clothes": "Moda Feminina",
    "Men Clothes": "Moda Masculina",
    "Computers & Accessories": "Informática",
    "Health": "Saúde",
    "Pets": "Pet Shop",
    "Games & Consoles": "Games e Consoles",
    "Stationery": "Papelaria e Escritório",
    "Toys": "Brinquedos"
}

def baixar_e_processar():
    produtos_validos = []
    ids_vistos = set() # Evita produtos duplicados caso existam nos dois feeds

    for i, url in enumerate(DATAFEED_URLS, start=1):
        print(f"Iniciando download do CSV da Shopee (Link {i})...")
        req = urllib.request.Request(
            url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        
        try:
            with urllib.request.urlopen(req) as response:
                conteudo_raw = response.read().decode('utf-8', errors='ignore')
        except Exception as e:
            print(f"Erro ao baixar CSV da URL {i}: {e}")
            continue

        reader = csv.DictReader(io.StringIO(conteudo_raw))
        
        for row in reader:
            item_id = (row.get('itemid') or '').strip()
            link = (row.get('product_short link') or row.get('product_short_link') or '').strip()
            imagem = (row.get('image_link') or '').strip()
            titulo = (row.get('title') or '').strip()
            
            # Filtra registros incompletos ou duplicados
            if not link or not imagem or not titulo:
                continue
            
            # Se já foi adicionado pelo outro link, pula
            chave_unica = item_id if item_id else link
            if chave_unica in ids_vistos:
                continue
            ids_vistos.add(chave_unica)
                
            try:
                preco_orig = float(row.get('price') or 0.0)
                preco_desc = float(row.get('sale_price') or preco_orig)
                desconto = int(float(row.get('discount_percentage') or 0))
                rating = float(row.get('item_rating') or 0.0)
                likes = int(float(row.get('like') or 0))
            except ValueError:
                continue

            cat_en = (row.get('global_category1') or 'Outros').strip()
            cat_pt = MAPA_CATEGORIAS.get(cat_en, cat_en)

            # Métrica de popularidade calculada para selecionar os mais quentes do dia
            pontuacao = (likes * 2) + (rating * 100)

            produtos_validos.append({
                "id": item_id,
                "titulo": titulo,
                "imagem": imagem,
                "preco_original": preco_orig,
                "preco_promocional": preco_desc,
                "desconto": desconto,
                "avaliacao": round(rating, 1),
                "likes": likes,
                "loja": (row.get('shop_name') or 'Loja Oficial Shopee').strip(),
                "categoria": cat_pt,
                "link": link,
                "pontuacao": pontuacao,
                "destaque": False
            })

    print(f"Total de produtos únicos e válidos processados: {len(produtos_validos)}")
    if len(produtos_validos) == 0:
        print("Nenhum produto válido encontrado.")
        return

    # Ordena por popularidade para selecionar os 6 destaques principais (1ª linha completa no desktop)
    produtos_validos.sort(key=lambda x: x['pontuacao'], reverse=True)
    
    destaques = produtos_validos[:6]
    for p in destaques:
        p["destaque"] = True

    restantes = produtos_validos[6:]
    
    # Seleciona até 234 produtos aleatórios do restante (totalizando 240 itens = 4 páginas de 60 produtos)
    quantidade_restante = min(len(restantes), 234)
    outros_selecionados = random.sample(restantes, quantidade_restante)
    
    # Embaralha o lote restante
    random.shuffle(outros_selecionados)

    catalogo_final = destaques + outros_selecionados

    # Limpa a chave temporária de pontuação antes de salvar
    for item in catalogo_final:
        item.pop("pontuacao", None)

    with open("produtos.json", "w", encoding="utf-8") as f:
        json.dump(catalogo_final, f, ensure_ascii=False, separators=(',', ':'))

    print(f"Sucesso! produtos.json gerado com {len(catalogo_final)} produtos (6 destaques + {len(outros_selecionados)} vitrine).")

if __name__ == "__main__":
    baixar_e_processar()
