import urllib.request
import csv
import json
import io
import random

# URL do datafeed CSV público da Shopee
DATAFEED_URL = "https://affiliate.shopee.com.br/api/v1/datafeed/download?id=YWJjZGVmZ2hpamtsbW5vcPNcbnfdFhhQkoz1FtnUm6DtED25ejObtofpYLqHBC0h"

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
    print("Iniciando download do CSV da Shopee...")
    req = urllib.request.Request(
        DATAFEED_URL, 
        headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            conteudo_raw = response.read().decode('utf-8', errors='ignore')
    except Exception as e:
        print(f"Erro ao baixar CSV: {e}")
        return

    reader = csv.DictReader(io.StringIO(conteudo_raw))
    produtos_validos = []

    for row in reader:
        # Tratamento de segurança contra campos vazios ou nulos
        link = (row.get('product_short link') or row.get('product_short_link') or '').strip()
        imagem = (row.get('image_link') or '').strip()
        titulo = (row.get('title') or '').strip()
        
        # Filtra registros incompletos
        if not link or not imagem or not titulo:
            continue
            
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
            "id": row.get('itemid', '').strip(),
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

    print(f"Total de produtos válidos processados: {len(produtos_validos)}")
    if len(produtos_validos) == 0:
        print("Nenhum produto válido encontrado.")
        return

    # Ordena por popularidade para selecionar os 6 destaques principais (1ª linha completa no desktop)
    produtos_validos.sort(key=lambda x: x['pontuacao'], reverse=True)
    
    destaques = produtos_validos[:6]
    for p in destaques:
        p["destaque"] = True

    restantes = produtos_validos[6:]
    
    # Seleciona 234 produtos aleatórios do restante (totalizando 240 itens = 4 páginas de 60 produtos)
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
