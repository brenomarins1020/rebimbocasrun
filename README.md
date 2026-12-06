# Rebimbocas Run 🦁🏁

Jogo de corrida 3D pra celular nas ruas reais da Unicamp, só com a galera da república Rebimbocas.

- **Pista real**: Ciclo Básico (lado do RU) → FEA → FEM → FEQ → FEC → volta pro CB, montada com o mapa do OpenStreetMap (ruas e prédios).
- **Carros reais da galera**: Fastback do Rod, Polo do Buzz, Nivus Highline do Peta, March do Koba, HB20 rosa do Geraldo e Pajero Dakar do Luizinho. Os modelos 3D foram gerados a partir de fotos.
- **Física de verdade**: modelo de bicicleta com deriva dos pneus, círculo de atrito, transferência de peso, arrasto aerodinâmico e resistência à rolagem. Cada carro usa massa, potência e entre-eixos de fábrica.
- **Salas online**: crie uma sala, chame os amigos e complete com bots. O online usa Supabase Realtime (presença + broadcast) e não tem tabelas no banco.
- **Controles**: ◀ ▶ do lado esquerdo, freio e acelerador do lado direito.

## Rodar local

Qualquer servidor estático serve:

```bash
python3 -m http.server 8000
```

Depois é só abrir http://localhost:8000.

## Arquivos

| Arquivo | O que é |
|---|---|
| `index.html` | o jogo inteiro (Three.js r128) |
| `campus.json` | pista, ruas e prédios da Unicamp (OSM) |
| `cars/*.glb` | modelos 3D dos carros |
| `js/GLTFLoader.js` | carregador de GLB do Three.js r128 |
| `js/supabase.min.js` | supabase-js v2 (salas online) |

Mapa © colaboradores do OpenStreetMap (ODbL).
