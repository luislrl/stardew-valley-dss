import os
import re
import json
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, XSD

# 1. SETUP DO AMBIENTE E DADOS
SDV = Namespace("http://example.org/stardew#")
g = Graph()

ttl_file = "ontologia/esquema_base.ttl"
if not os.path.exists(ttl_file):
    raise FileNotFoundError(f"Arquivo '{ttl_file}' não encontrado.")

g.parse(ttl_file, format="turtle")

def load_json_data(filepath):
    if not os.path.exists(filepath): return []
    with open(filepath, 'r', encoding='utf-8') as f: return json.load(f)

fish_data = load_json_data('data/fish.json')
dishes_data = load_json_data('data/cooking.json') 
villagers_data = load_json_data('data/villagers.json')

# 2. FUNÇÕES DE HIGIENIZAÇÃO
def sanitize_uri(name: str) -> URIRef:
    return SDV[re.sub(r'[^a-zA-Z0-9]', '', name.title())]

def add_functional_property(subject: URIRef, predicate: URIRef, value, datatype=XSD.integer):
    if value is None or value == "": return
    val = value[0] if isinstance(value, list) and len(value) > 0 else value
    if not isinstance(val, list):
        try:
            g.add((subject, predicate, Literal(int(val) if datatype == XSD.integer else str(val), datatype=datatype)))
        except (ValueError, TypeError): pass

def ensure_entity_stub(uri: URIRef, label: str, entity_type: URIRef, parent_region: URIRef = None):
    if (uri, RDF.type, None) not in g:
        g.add((uri, RDF.type, entity_type))
        g.add((uri, RDFS.label, Literal(label, datatype=XSD.string)))
        if parent_region and entity_type == SDV.FishingSpot:
            g.add((uri, SDV.locatedWithin, parent_region))

# 3. INGESTÃO AUTOMATIZADA
for dish in dishes_data:
    uri = sanitize_uri(dish["name"])
    g.add((uri, RDF.type, SDV.Dish))
    g.add((uri, RDFS.label, Literal(dish["name"], datatype=XSD.string)))
    add_functional_property(uri, SDV.sellPrice, dish.get("sellPrice"))
    add_functional_property(uri, SDV.energyRestore, dish.get("energyHealth", {}).get("energy"))

for fish in fish_data:
    uri = sanitize_uri(fish["name"])
    g.add((uri, RDF.type, SDV.Fish))
    g.add((uri, RDFS.label, Literal(fish["name"], datatype=XSD.string)))
    add_functional_property(uri, SDV.sellPrice, fish.get("sellPrice"))
    add_functional_property(uri, SDV.difficulty, fish.get("difficulty"))
    
    if fish.get("location"):
        for loc in [l.strip() for l in fish.get("location").split(",")]:
            loc_uri = sanitize_uri(loc)
            ensure_entity_stub(loc_uri, loc, SDV.FishingSpot, SDV.StardewValleyRegion)
            g.add((uri, SDV.caughtIn, loc_uri))
            
    for season in fish.get("seasons", []):
        season_uri = sanitize_uri(season)
        if (season_uri, RDF.type, SDV.Season) in g: g.add((uri, SDV.requiresSeason, season_uri))
            
    if fish.get("weather") and fish.get("weather").lower() != "both":
        weather_uri = sanitize_uri(fish.get("weather"))
        if (weather_uri, RDF.type, SDV.Weather) in g: g.add((uri, SDV.requiresWeather, weather_uri))
            
    for dish_name in fish.get("usedIn", []):
        dish_uri = sanitize_uri(dish_name)
        ensure_entity_stub(dish_uri, dish_name, SDV.Dish)
        g.add((uri, SDV.usedInDish, dish_uri))

for villager in villagers_data:
    uri = sanitize_uri(villager["name"])
    g.add((uri, RDF.type, SDV.Villager))
    g.add((uri, RDFS.label, Literal(villager["name"], datatype=XSD.string)))
    for gift in villager.get("loves", []):
        gift_uri = sanitize_uri(gift)
        ensure_entity_stub(gift_uri, gift, SDV.Item)
        g.add((uri, SDV.lovesItem, gift_uri))
        g.add((gift_uri, SDV.lovedBy, uri))

print(f"Ingestão Completa. Triplas em memória: {len(g)}\n")

# Triplas
print("=== PARTE 1: g.triples() ===")

res1 = [p.split('#')[-1] for _, p, _ in g.triples((SDV.Abigail, None, None))]
print(f"▶ Q1 (Sujeito fixo - Abigail): Possui {len(res1)} relações. Ex: {', '.join(res1[:4])}...")

res2 = [f"{s.split('#')[-1]}: {o}" for s, p, o in g.triples((None, SDV.energyRestore, None))]
print(f"▶ Q2 (Predicado fixo - Energia): {len(res2)} pratos encontrados. Ex: {', '.join(res2[:3])}...")

res3 = [s.split('#')[-1] for s, p, o in g.triples((None, None, SDV.Rainy))]
print(f"▶ Q3 (Objeto fixo - Rainy): {len(res3)} entidades. Ex: {', '.join(res3[:4])}...")

res4 = next(g.triples((SDV.Pufferfish, SDV.difficulty, None)))[2]
print(f"▶ Q4 (Sujeito/Predicado fixos): Dificuldade do Pufferfish é {res4}.")

res5 = [s.split('#')[-1] for s, p, o in g.triples((None, SDV.usedInDish, SDV.Sashimi))]
print(f"▶ Q5 (Predicado/Objeto fixos - Usado no Sashimi): {len(res5)} peixes. Ex: {', '.join(res5[:4])}...\n")


# Sparql
print("=== PARTE 2: SPARQL ===")

print("▶ S1 (SELECT+FILTER): Peixes de Verão com Dificuldade > 70")
q1 = g.query("""
    PREFIX sdv: <http://example.org/stardew#>
    SELECT ?name ?diff WHERE {
        ?fish a sdv:Fish ; rdfs:label ?name ; sdv:requiresSeason sdv:Summer ; sdv:difficulty ?diff .
        FILTER (?diff > 70)
    } ORDER BY DESC(?diff) LIMIT 3
""")
print("  " + " | ".join([f"{r.name} ({r.diff})" for r in q1]))

print("▶ S2 (SELECT+AGG+ORDER): Top 3 Locais por diversidade de peixes")
q2 = g.query("""
    PREFIX sdv: <http://example.org/stardew#>
    SELECT ?spotName (COUNT(?fish) as ?total) WHERE {
        ?fish sdv:caughtIn ?spot . ?spot rdfs:label ?spotName .
    } GROUP BY ?spotName ORDER BY DESC(?total) LIMIT 3
""")
print("  " + " | ".join([f"{r.spotName}: {r.total}" for r in q2]))

print("▶ S3 (SELECT Complexo): Custo total dos presentes amados por NPC (Top 3)")
q3 = g.query("""
    PREFIX sdv: <http://example.org/stardew#>
    SELECT ?npcName (SUM(?price) as ?totalCost) WHERE {
        ?npc a sdv:Villager ; rdfs:label ?npcName ; sdv:lovesItem ?item .
        ?item sdv:sellPrice ?price .
    } GROUP BY ?npcName ORDER BY DESC(?totalCost) LIMIT 3
""")
print("  " + " | ".join([f"{r.npcName}: {r.totalCost}g" for r in q3]))

print("▶ S4 (ASK): Há NPCs que amam pratos feitos com peixes de chuva?")
q4 = g.query("""
    PREFIX sdv: <http://example.org/stardew#>
    ASK {
        ?fish sdv:requiresWeather sdv:Rainy ; sdv:usedInDish ?dish .
        ?npc sdv:lovesItem ?dish .
    }
""")
print(f"  Resposta: {'Sim' if bool(q4) else 'Não'}")

print("▶ S5 (CONSTRUCT): Gerando triplas de NPCs recomendando locais de pesca (Exibindo 3)")
q5 = g.query("""
    PREFIX sdv: <http://example.org/stardew#>
    CONSTRUCT { ?npc sdv:recommendsSpot ?spot . }
    WHERE { ?npc sdv:lovesItem ?fish . ?fish a sdv:Fish ; sdv:caughtIn ?spot . }
""")
inferidas = [f"{s.split('#')[-1]}->{o.split('#')[-1]}" for s, p, o in q5]
print("  " + " | ".join(inferidas[:3]))

g.update("""
    PREFIX sdv: <http://example.org/stardew#>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    INSERT {
        ?fish sdv:recommendedTackle "Trap Bobber" .
    }
    WHERE {
        ?fish a sdv:Fish ; sdv:difficulty ?diff .
        FILTER(?diff >= 80)
    }
""")
dificeis = list(g.query("PREFIX sdv: <http://example.org/stardew#> SELECT ?f WHERE { ?f sdv:recommendedTackle ?t }"))
print(f"▶ S6 (INSERT): Injetada recomendação de 'Trap Bobber' para {len(dificeis)} peixes muito difíceis (Diff >= 80).")

g.update("""
    PREFIX sdv: <http://example.org/stardew#>
    DELETE { ?fish sdv:sellPrice ?price . }
    WHERE { 
        ?fish a sdv:Fish ; sdv:sellPrice ?price . 
        FILTER (?price < 75) 
    }
""")
print("▶ S7 (DELETE): Removido o 'sellPrice' de peixes que valem menos de 75g (DSS recomenda transformá-los em Sashimi em vez de vender crus).")

g.update("""
    PREFIX sdv: <http://example.org/stardew#>
    PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
    
    DELETE { ?fish sdv:sellPrice ?oldPrice . }
    INSERT { ?fish sdv:sellPrice ?newPrice . }
    WHERE {
        ?fish a sdv:Fish ; sdv:sellPrice ?oldPrice .
        
        BIND (xsd:integer(ROUND(?oldPrice * 1.25)) AS ?newPrice)
    }
""")

novo_preco_pufferfish = g.value(SDV.Pufferfish, SDV.sellPrice)
print(f"  S8 (DELETE/INSERT): Simulação da Profissão 'Fisher' (nível 5) aplicada! Preço do Pufferfish subiu de 200g para {novo_preco_pufferfish}g.")
print("\n  Fim da execução!")