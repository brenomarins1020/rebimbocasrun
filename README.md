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
