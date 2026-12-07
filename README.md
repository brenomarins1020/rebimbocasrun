# Rebimbocas Run

Corrida arcade nas ruas da Unicamp com seis carros da república Rebimbocas. Todos compartilham a mesma física de corrida. A roleta da garagem funciona por arraste e por setas.

- **Pista** de 1,1 km, adaptada da rede viária da Unicamp. O cenário inclui nove modelos feitos no Blender a partir de referências da arquitetura local.
- **Controles** WASD ou setas. C alterna entre a câmera de perseguição e o cockpit. No celular, use os botões da tela.
- **Salas online** usam presença e broadcast no Supabase Realtime. O modo de treino pode ser jogado com bots.
- **Versões** aparecem na abertura. A cada publicação, avance um décimo em `GAME_VERSION` no `index.html` (1.0, 1.1, 1.2).

## Desenvolvimento

Sirva o diretório com um servidor estático, por exemplo `python -m http.server 8000`, e abra `http://localhost:8000`.

`build-campus.py` gera os modelos GLB no Blender. `node build-layout.cjs` calcula a implantação e a folga junto ao meio-fio. `build-course.py` monta a cena editável com o circuito, os carros, a vegetação e a câmera animada. Execute os scripts Python pelo Blender em modo background. Os scripts gravam as cenas e imagens na pasta de entrega deste projeto.

Traçado e plantas de fundo © [colaboradores do OpenStreetMap](https://www.openstreetmap.org/copyright). Mapa de referência da [Unicamp](https://www2.unicamp.br/unicamp/mapas/). As fotos serviram de referência para modelar a geometria e os materiais.

O ranking guarda o melhor tempo por piloto e quantidade de voltas neste navegador. Para ativar o ranking compartilhado, execute `supabase/ranking-v1.1.sql` no SQL Editor do Supabase. As RPCs expõem apenas os melhores tempos e aceitam resultados do cliente identificados pelo nome do piloto.

Na v1.2, a corrida começa direto após a contagem sonora e o voo sobre o grid. É possível usar as ruas laterais e sair do asfalto. A calçada e a grama aplicam resistências diferentes, e as voltas são validadas pelos pontos do circuito em sequência.

A v1.3 usa o mapa recortado ao redor do circuito. No teclado, Espaço ou Shift ativa o drift; no celular, segure Drift acima do acelerador enquanto vira. O pavimento é gerado por `uv run --no-project --with shapely python build-pavement.py`.

Para ativar contas e o placar de pontos, execute `supabase/contas-v1.3.sql` no SQL Editor do projeto. A conta usa nome, senha com hash e sessão. O placar social recebe a colocação do cliente, guarda um resultado por conta e corrida e atribui 5, 3 ou 1 ponto ao pódio. Treino e corridas online entram na contagem de corridas concluídas.

A abertura da v1.4 usa as fotos dos mascotes do guia da casa. O Leão já tinha transparência no arquivo original. Os fundos do lutador Charles e do tigre Bimbo foram removidos com ImageGen, mantendo as poses e os detalhes das fotos e orientando o Bimbo na vertical. Na v1.5, cada balão fica visível por cinco segundos. BIMBOCO, Charles e Leão têm prioridade nas vagas de bots.

O piso agora usa uma malha única de asfalto. O gerador filtra traços curtos e acessos sem continuidade antes de desenhar ruas laterais, calçadas e ciclovia.
