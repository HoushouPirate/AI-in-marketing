# M4c Themes

Method: lsa trained on the 100 gold labels, applied to 23,380 Train/Validation reviews with text.
Sizes are model estimates; quotes are from gold-set items, so a human confirmed each one.

## L: Late / not received

*Definition:* The customer's main point is that the order is late, not yet received, or took too long.

*Size:* 3,452 reviews (14.8%); mean stars 2.43; share of these orders actually delivered late: 29.1%.

- "Não tenho como avaliar se ainda não estou de posse do produto. Qual a previsão de chegada?" (review_id `c63fde3b651a1b706ed056c1fb8f4aca`)
- "Kd o rôdo?" (review_id `ada327898b508738fab836be801ae35b`)
- "O meu pedido ainda não chegou" (review_id `4066a28eefe9e750aa01ad19ab2fe494`)

## P: Product problem

*Definition:* Something is wrong with the item itself: defective, damaged, wrong, missing parts, not as described.

*Size:* 3,854 reviews (16.5%); mean stars 2.95; share of these orders actually delivered late: 8.3%.

- "Infelizmente minha avaliaçao e negativa pq o controle veio com defeito, ele funciona mas a tampa da caixa das pilhas nao fecha, esta sem pressao de modo que dificulta o manuseio, espero a troca" (review_id `28053bd1553ef05656854c1c6309b60e`)
- "Entrei em contato com empresa que entregou o produto que veio faltando 1 toner. Pois tentei contactar no dia que chegou a encomenda para Lojas lannister porém não tem canal para fazer reclamação." (review_id `670f77a2c95febd86430842c82a7e85e`)
- "produto bom forte mais tem hora que funciona tem hora que não com poblema na tomada mais fora isso muito boa maquina" (review_id `4e8ec5e3b092cb15bca7f7e5f9135412`)

## O: Other complaint

*Definition:* A complaint that is not lateness or the item: refunds, returns, cancellations, fees, pick-up point, no reply.

*Size:* 3,150 reviews (13.5%); mean stars 3.01; share of these orders actually delivered late: 16.1%.

- "Boa tarde, o correio retornou com o meu produto para o fornecedor. Como faço para que seja enviado novamente?" (review_id `4a028d1cd4e952654c0f77e39e08d80f`)
- "O produto veio sem a embalagem" (review_id `7dc413fa659b6a02a3a4d275972d458c`)
- "O produto foi entregue com defeito. O prazo de 48 horas já passou e não recebi nenhuma ligação." (review_id `1d1ec149388b600d4f97f5796412e6e4`)

## A: Appreciation

*Definition:* Praise for the product, the store or the speed of delivery.

*Size:* 9,468 reviews (40.5%); mean stars 4.68; share of these orders actually delivered late: 2.2%.

- "Produto de otima qualidade e o melhor chegou muito antes do prazo. Satisfeitissima." (review_id `e725b931286dffb6e551e20b56b49c1f`)
- "bom" (review_id `3a36f699ff17d318607904fc7ac9099d`)
- "recebi antes do prazo; o produto original otimo" (review_id `e13e0bbc9acb96d3ac85911509d22504`)

## N: Neutral

*Definition:* No clear point: 'ok', 'received', 'yes', or not tested yet.

*Size:* 3,456 reviews (14.8%); mean stars 4.22; share of these orders actually delivered late: 5.1%.

- "show" (review_id `fd3d03c6a501c1b3de0bf420354ab595`)
- "s" (review_id `40539aeb639ac485cafd6ae2c1fa8800`)
- "tudo certo recebi o produto" (review_id `e408a4e4d994f6a92c6f052c8390b488`)

## Tie to the D2 decision

Reviews about lateness (L) come from orders that really were late 29% of the time, against 2% for praise. Lateness is the complaint the D2 delay message targets; product problems (P, 16% of reviews) would not be fixed by a delay message, so they set a ceiling on what D2 can improve.
