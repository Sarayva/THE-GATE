# THE GATE

**Open the Gate. Enter Your Story.**

THE GATE ("O Portal") é uma plataforma de RPG de mesa online: a porta de entrada para jogadores criarem personagens, mestres organizarem campanhas e todos explorarem mundos juntos. Cada campanha é um novo mundo, cada personagem uma nova jornada.

## O que já existe

Fichas de **D&D 5.5 (regras de 2024)** compartilhadas pela mesa:

- **Abertura animada** (`app/abertura.html`): um dragão ouroboros forma o portal em volta de um d20; ao clicar em *Abrir o portal* o dado rola, cai no 20 natural e a ficha aparece. Mostrada uma vez por visita, com botão *Pular*.
- **Jogador ou Mestre** na entrada; o modo Mestre pede senha.
- **Ficha com as regras do Livro do Jogador**: atributos por matriz padrão, compra de pontos ou rolagem; perícias, talentos, magias e armas limitados por classe e nível; pendências listadas no topo.
- **Listas do livro**: 391 magias, 48 subclasses, 74 talentos, 16 antecedentes, 10 espécies, 38 armas e 13 armaduras, com CA e ataques calculados.
- **Resumos (ⓘ)** de 599 características, traços, talentos e antecedentes.
- **Dados** com vantagem/desvantagem; as rolagens aparecem para a mesa ao vivo.
- **Painel do Mestre**: PV, CA, condições e rolagens de todos os personagens.
- **Edição livre**: o mestre libera exceções (homebrew, itens) com a senha.

A aplicação roda como artefato no claude.ai (banco de dados e sala ao vivo da plataforma).

## Estrutura

```
app/                 a aplicação (index.html), a abertura (abertura.html) e os dados que ela carrega
  base.json          nomes, números e páginas do Livro do Jogador (sem texto do livro)
  resumos.json       resumos próprios (gerados de compendio/resumos)
compendio/
  extract.py         lê o PDF do Livro do Jogador 2024 → compendio.json + base.json
  build_resumos.py   junta compendio/resumos/*.txt → resumos.json
  resumos/*.txt      resumos escritos à mão, um por linha: CHAVE :: texto
```

## Conteúdo dos livros

Os PDFs e o `compendio/compendio.json` (texto completo extraído) **não vão para o repositório**: ficam só no computador de quem tem os livros. Na ficha, o botão **Carregar compêndio local** lê esse arquivo direto do PC, e o texto nunca é enviado para a mesa.

## Atualizar os dados

```bash
python -I compendio/extract.py        # depois de trocar/atualizar o PDF
python -I compendio/build_resumos.py  # depois de editar compendio/resumos/*.txt
cp compendio/base.json compendio/resumos.json app/
```
