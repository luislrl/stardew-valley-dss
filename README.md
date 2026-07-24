# Stardew Valley DSS - Ontologia e Consultas

## Resumo da Base
Este projeto apresenta uma modelagem semântica baseada no universo de **Stardew Valley**. A base de conhecimento modela a economia e os relacionamentos do jogo, conectando elementos como peixes, pratos culinários, aldeões (NPCs), locais de pesca e as condições ambientais para a pesca. Através dessa estrutura, é possível analisar relações econômicas e sociais, como o preço de venda de itens, a dificuldade de pesca em diferentes estações e climas, e as preferências de presentes (itens amados) de cada personagem.

## Principais Entidades e Classes (Taxonomia)
A ontologia foi organizada em uma hierarquia de classes (taxonomia) contendo pelo menos 2 níveis abaixo da raiz:

- **Raiz (Super Classe):**
  - `StardewEntity` (Entidade do Jogo)

- **Nível 1:**
  - `Item` (Itens do jogo em geral)
  - `Person` (Pessoas/Personagens)
  - `Place` (Localizações)
  - `Environment` (Condições ambientais)

- **Nível 2 (Subclasses):**
  - `Fish` (Peixe) e `Dish` (Prato Culinário) — Subclasses de `Item`
  - `Villager` (Aldeão/NPC) — Subclasse de `Person`
  - `FishingSpot` (Local de Pesca) — Subclasse de `Place`
  - `Season` (Estação do Ano) e `Weather` (Clima) — Subclasses de `Environment`

## Instruções de Execução

Siga o passo a passo abaixo para rodar a aplicação, carregar a base `.ttl` através do `rdflib` e realizar as consultas RDF/SPARQL para visualizar a saída no seu terminal:

1. **Pré-requisitos:** Certifique-se de ter o **Python** instalado na sua máquina.
2. **Abra o terminal** na pasta raiz deste repositório.
3. **(Opcional) Ative o ambiente virtual:** Como o projeto já possui a pasta `venv`, você pode ativá-lo:
   - Linux/macOS: `source venv/bin/activate`
   - Windows: `.\venv\Scripts\activate`
4. **Instale as dependências necessárias:** O projeto utiliza o pacote `rdflib`. Instale-o com o comando:
   ```bash
   pip install rdflib
   ```
5. **Execute a aplicação:** Rode o script Python que carrega o modelo `.ttl`, instancia os dados JSON em memória e executa todas as consultas exigidas:
   ```bash
   python ingestao_e_consultas.py
   ```

Após rodar o script, o terminal exibirá todo o processo: desde a confirmação da ingestão das triplas em memória até as consultas utilizando padrões variados do `rdflib` e as queries `SPARQL` (SELECT, ASK, CONSTRUCT e as operações de Update: INSERT, DELETE, DELETE/INSERT).
