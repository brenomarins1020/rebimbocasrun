# Carros no Blender

`pip install bpy` (Blender 5.3 como módulo Python) e depois, para cada carro de `specs.json`:

    python remodel.py <malha_meshy.glb> <carro>.glb '<spec json>'
    python texture.py <carro>.glb ../../cars/<carro>.glb 2048

`remodel.py` recorta as rodas pintadas da malha da Meshy, coloca rodas modeladas
(pneu com medida real, aro de liga, disco e pinça) nos nós `wheel_FL/FR/RL/RR`,
suaviza a carroceria e exporta. `texture.py` recomprime a textura 2048 com nitidez.
O jogo encontra os nós `wheel_*` e gira/esterça as rodas.
