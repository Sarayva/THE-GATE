# THE GATE

**Open the Gate. Enter Your Story.**

THE GATE ("O Portal") é uma plataforma de RPG de mesa online: a porta de entrada para jogadores criarem personagens, mestres organizarem campanhas e todos explorarem mundos juntos. Cada campanha é um novo mundo, cada personagem uma nova jornada.

## O que já existe

Fichas de **D&D 5.5 (regras de 2024)** compartilhadas pela mesa:

- **Entrada com login** (`app/abertura.js`): anel de runas e um d20 em 3D; a pessoa entra com a conta Google e o dado rola sozinho até o 20 natural, revelando a ficha. Quem já está logado vê a animação uma vez por visita; um clique pula.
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
app/                 a aplicação (index.html), a entrada (abertura.js), a ponte com o Firebase (nuvem.js) e os dados
  base.json          nomes, números e páginas do Livro do Jogador (sem texto do livro)
  resumos.json       resumos próprios (gerados de compendio/resumos)
compendio/
  extract.py         lê o PDF do Livro do Jogador 2024 → compendio.json + base.json
  build_resumos.py   junta compendio/resumos/*.txt → resumos.json
  resumos/*.txt      resumos escritos à mão, um por linha: CHAVE :: texto
```

## Opções dos outros livros

`compendio/opcoes.py` tira subclasses, espécies, talentos e magias dos outros livros (Unearthed Arcana, Raças e Talentos, Guia de Xanathar, Valda's Spire 2024 e 2014). O `app/extras.json` publicado leva só nomes, números e páginas; o texto vai para o `compendio.json` local. O conteúdo de 2014 é adaptado às regras de 2024 (subclasse no nível 3, espécie sem aumento de atributo) e o que já existe no Livro do Jogador 2024 fica de fora (quando dois livros trazem o mesmo nome, vale o que vem antes na lista). O Xanathar (PDF escaneado) e o Valda 2014 são lidos direto do PDF, que precisa estar na pasta. No painel do Mestre, **Livros da mesa** liga e desliga cada livro para os jogadores.

## Conteúdo dos livros

Os PDFs e o `compendio/compendio.json` (texto completo extraído) **não vão para o repositório**: ficam só no computador de quem tem os livros. Na ficha, o botão **Carregar compêndio local** lê esse arquivo direto do PC, e o texto nunca é enviado para a mesa.

## Atualizar os dados

```bash
python -I compendio/extract.py        # depois de trocar/atualizar o PDF
python -I compendio/build_resumos.py  # depois de editar compendio/resumos/*.txt
cp compendio/base.json compendio/resumos.json app/
python -I compendio/opcoes.py        # opções dos outros livros → app/extras.json (depois do biblioteca.py)
```
