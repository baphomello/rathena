# Memorial Ant Hell: plano da Maya no Hard

Plano aprovado e implementado no lab local de rAthena para testar o Smarter
Safety Wall. As seções de evidência e planejamento abaixo registram a análise
original e suas incertezas; os parâmetros usados são os descritos no estado
da implementação a seguir.

## Estado da implementação

- A entrada, seleção do Hard, percurso a pé pelos cinco pontos, aparecimento
  da Maya, baú e saída foram implementados. O mapa é uma instância por grupo;
  a experiência foi desativada nessa instância para preservar a build de teste.
- A Maya tem 2,2 milhões de HP no lab e usa silêncio em área e Grande Cruz
  Sombria. O dano da Grande Cruz foi calibrado provisoriamente a partir do
  vídeo do bruxo: uma redução de 90% é aplicada apenas nessa instância.
  Esses valores não estabelecem a fórmula ou os atributos do Global.
- Foram distribuídos 24 monstros comuns, sem respawn; quantidades, posição,
  auras e recompensas continuam sendo aproximações ajustáveis do lab. O servidor
  atribui e envia os efeitos verdes e azuis, mas a aparência no cliente ainda
  não foi confirmada como equivalente à dos vídeos.
- O perfil do OpenKore mantém Amplificação Mística e Energy Coat, usa Heal,
  Quagmire 5 e Meteor Storm 10 e aproveita o intervalo com Napalm Vulcan 5.
  O Smarter Safety Wall usa `around` e `hits 20` contra a Maya neste perfil:
  é uma estimativa manual para facilitar a gravação das trocas, não uma
  afirmação sobre a quantidade de golpes que a parede suporta no servidor.
- Foram verificadas a criação e o isolamento das instâncias, a reconexão, os
  eventos, a rota a pé, o aparecimento do chefe, a recompensa e a saída. O
  dano da Grande Cruz, as magias de suporte e as trocas da Safety Wall também
  foram observados no cliente em XKore 1. Na luta concluída, o Wizard permaneceu
  no nível 70, com 380 de Flee, derrotou a Maya, pegou o baú e voltou ao campo.

## Evidência e limites

As três gravações foram percorridas por quadros espaçados em cinco segundos, com revisão de trechos importantes em intervalos de 0,5 a 1 segundo. Isso **não equivale a assistir continuamente** aos três vídeos: ações curtas e detalhes encobertos podem ter passado despercebidos.

- [Knight, Hard, Global](https://www.youtube.com/watch?v=exAzbfFgWps): mostra a entrada, os cinco pontos do percurso, a aparição e a derrota da Maya. O vídeo termina após a recompensa.
- [Sage, Global](https://www.youtube.com/watch?v=S3y0_KsfM7Y&t=3s): uma revisão mais detalhada mostra **Normal selecionado e confirmado**. Serve para comparar ambiente, percurso e saída, não como prova dos atributos do Hard.
- [Bruxo, Hard](https://www.youtube.com/watch?v=Ny2gPXOhfaw): mostra a escolha de Hard, percurso, combate com Safety Wall, recompensa e saída. O título identifica Zero e Hard; o servidor não deve ser presumido apenas pelo título.

O Zero Compass identifica o NPC da entrada a partir das informações do cliente Global, mas avisa que a maior parte da descrição da dungeon usa dados da Coreia não verificados no Global. As fichas e HP de referência abaixo também não provam os valores do Hard Global. [Zero Compass](https://zerocompass.net/en/memorial-dungeons/ant-hell/) · [Divine Pride: MD_MAYA](https://www.divine-pride.net/database/monster/20076)

## Estado atual do lab

- A arena `@zarena maya` instancia `1@ant01` e cria imediatamente a Maya de campo, ID `1147`; não possui o percurso da Memorial. O HP sobrescrito é 35.851.640, e a IA herdada da Maya clássica inclui habilidades que não foram confirmadas nessa Memorial. Arquivos: `npc/zero/arenas.txt`, `db/zero/import/instance_db.yml` e `db/zero/import/mob_db.yml` no checkout do lab.
- O arquivo de mapa do cliente Zero está disponível. Seus dados incluem modelos do cenário, efeitos estáticos e emissores de gás; a rotina atual gera o cache do servidor e o campo do OpenKore a partir do mesmo mapa.
- O cliente Zero local contém as definições de visual `20076` a `20080` e os pares `.spr`/`.act` para Maya, Deniro, Vitata, Andre e Piere. A tabela do cliente mapeia os visuais da Memorial para esses sprites. Sua exibição pelo cliente do lab ainda precisa de validação.
- A leitura do mapa pelo lab encontrou 300 × 300 células, 24.343 caminháveis e nenhuma célula de água. Essas contagens dizem respeito à representação atual do lab.

## Entrada e ciclo da instância

1. Disponibilizar a entrada no campo leste de Prontera, `prt_fild06`, com o membro da associação perto de **37,197** e o transportador/portal observado nos vídeos. Reutilizar os recursos locais e conferir a aparência do NPC no cliente.
2. Reservar uma instância isolada para o grupo; permitir grupo de uma pessoa e usar nível base 70 como requisito inicial, conforme a referência coreana. A criação, a entrada de outros integrantes e a reintegração após desconexão devem respeitar a mesma instância.
3. Posicionar o jogador em **35,263 de `1@ant01`**. Essa coordenada está visível ao entrar tanto no vídeo do Knight quanto no do Bruxo. A seleção de **Hard ocorre dentro da instância**, como nas gravações. [Knight na entrada](https://www.youtube.com/watch?v=exAzbfFgWps&t=103s) · [Bruxo escolhendo Hard](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=11s).
4. Preservar a placa visível perto da entrada e a janela de prazo. O prazo de uma hora já usado no lab é o valor inicial **provisório**; o tempo e a regra de espera para reentrada no Global precisam de confirmação. Um reset próprio do lab permitirá repetir os testes sem depender de um dia real.
5. Armazenar progresso e temporizadores por instância, com limpeza em saída, expiração ou destruição; não compartilhar a contagem entre grupos.

## Cinco pontos e percurso a pé

Mapa gerado a partir do terreno do lab: [mapa do percurso](maya-hard-map.png). As linhas mostram caminhos caminháveis calculados para ligar as paradas; elas não afirmam reproduzir o trajeto exato percorrido nos vídeos.

As posições seguintes são **centros gráficos candidatos** obtidos cruzando a localização dos efeitos de gás do RSW com as imagens. São aproximadas e não provam a célula do NPC ou a regra de ativação do servidor oficial. As posições do jogador são as exibidas no vídeo do Bruxo no momento da observação.

| Ordem observada | Centro gráfico candidato | Posição caminhável observada | Referência do Bruxo |
|---|---:|---:|---|
| 1 | ~104,259 | 100,248 | [0:49](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=49s) |
| 2 | ~78,100 | 85,102 | [1:19](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=79s) |
| 3 | ~180,28 | 177,32 | [1:59](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=119s) |
| 4 | ~263,235 | 256,230 | [2:42](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=162s) |
| 5 | ~239,32 | 250,40 | [4:00](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=240s) |

O Knight percorre os mesmos setores na mesma ordem. Verifiquei com busca no terreno do lab que a entrada e as cinco posições observadas são conectadas a pé; os centros dos buracos são bloqueados, de modo que o personagem não deve tentar pisar neles. A ligação geométrica entre emissor e evento ainda deve ser conferida visualmente no cliente.

Nos quadros examinados aparece um pequeno balão e um efeito roxo; não aparece uma janela de diálogo persistente em cada ponto. Em alguns trechos o jogador faz outra ação enquanto o efeito inicia. Isso sugere ativação por proximidade, mas não prova o gatilho. **Proposta inicial:** cinco objetivos distintos ativados por aproximação, alcance ajustável começando em 12 células, sem obrigar uma ordem; cada um conta uma única vez. A rota do OpenKore seguirá a ordem dos vídeos. O alcance, a ordem obrigatória e eventual clique explícito ficam marcados como hipóteses para validação.

Como verificação de coerência, simulei esse raio de 12 células na rota calculada: os cinco pontos entram no alcance na ordem 1–5. Isso não valida que o servidor oficial use esse raio ou essa regra.

O gás amarelo é um efeito presente no próprio mapa, enquanto o efeito roxo observado deve ser validado como evento separado. Não pressupor que o servidor consiga apagar um efeito estático do mapa para cada instância.

## Monstros e Maya

Usar uma ficha própria da Memorial, inicialmente com o identificador `20076` para a Maya e `20077`–`20080` para Deniro, Vitata, Andre e Piere, sem substituir a Maya de campo ou a arena anterior. Esses números estão no cliente, mas sua presença ali não comprova a ficha de combate do servidor Global. Se o cliente do lab só reconhecer IDs visuais clássicos, manter a identidade no servidor e configurar o visual aceito; verificar qual ID chega ao OpenKore antes de configurar alvos e Safety Wall.

O mapa já contém modelos decorativos de ovos. Não transformá-los automaticamente em ovos atacáveis como os da Cisterna: as gravações não demonstram que sejam o objetivo desta Memorial.

Distribuir os insetos pelas regiões do percurso e confrontar sua densidade e deslocamento com as gravações. Existem efeitos verdes e azuis nas formigas; validar no cliente os efeitos que acompanham cada monstro em movimento e não presumir que uma cor, sozinha, prove agressividade. **A quantidade total, o respawn e a relação entre cor e comportamento não são recuperáveis com confiança das imagens disponíveis.** Manter esses dados em tabela ajustável e registrar o número usado no lab como estimativa.

Fichas iniciais de referência, todas sujeitas a correção:

| Entidade | Valores iniciais propostos | Evidência |
|---|---|---|
| Maya da Memorial | nível 70; inseto; grande; Terra 4; DEF 183; MDEF 50; **2.200.000 HP provisórios** | DEF, MDEF, espécie e tabela elemental aparecem na [inspeção no vídeo](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=420s). O HP de 2,2 milhões vem de [outras versões Zero](https://www.divine-pride.net/database/monster/20076), não de confirmação do Hard Global. |
| Deniro, Vitata e Andre da Memorial | 5.000 HP cada, provisórios | [Referência coreana traduzida](https://criatura-academy.com/news/update/10/); pode haver diferença no Hard Global. |
| Piere da Memorial | 500 HP, provisórios | Mesma referência coreana; confirmar antes de chamar de valor Global. |

O número **642.375** visível no Sense surge durante a luta e não comprova o HP máximo. O `Req. Flee 241` e as faixas de ataque da base de outra versão podem orientar uma primeira calibração, mas não serão descritos como dados confirmados do Global.

Após o quinto evento, propor uma espera inicial de aproximadamente **10 segundos** e uma única aparição junto ao buraco maior. O centro do modelo é bloqueado; **254,31** é uma célula caminhável próxima, conectada à posição de combate, e será o ponto inicial candidato, sujeito à comparação no cliente. Não é a coordenada do servidor oficial confirmada.

Para a IA, partir de perseguição e ataques corpo a corpo. O nome **Demonic Mass Silence** aparece durante a luta, e a base de outra versão associa `NPC_WIDESILENCE2` (ID 757) à Maya da Memorial. A sobreposição dos personagens no vídeo não prova todos os detalhes da conjuração. Proposta inicial: essa habilidade com nível e intervalo configuráveis, começando em nível 5 e 20 segundos como aproximação, a validar no cliente. Outros ataques e invocações listados pela base são candidatos, com condições, níveis e intervalos ainda desconhecidos; não tratá-los como confirmados para o Global.

O aviso de enfraquecimento menciona cerca de **10 segundos**. Como aproximação inicial para dar efeito mecânico ao evento, propor ciclo configurável de 45 segundos e redução temporária de 20% do ataque físico. **O intervalo, o atributo afetado e o percentual são escolhas do lab, não valores comprovados.** Ajustá-los se aparecer evidência melhor.

## Vitória, recompensa e saída

- A derrota cria o baú e o NPC de retorno na área da luta; o NPC oferece permanecer ou sair, e a saída retorna ao campo de entrada. A gravação do Bruxo mostra essa sequência: [baú/recompensa](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=500s) · [NPC e saída](https://www.youtube.com/watch?v=Ny2gPXOhfaw&t=550s).
- A gravação mostra, nessa tentativa, itens como Rough Oridecon, Crystal Blue e Elunium. Uma ocorrência não revela probabilidades, quantidade garantida ou regra para grupos; qualquer tabela de recompensas do lab será identificada como provisória.
- Garantir um único chefe, uma única recompensa por conclusão e limpeza de temporizadores ao sair ou encerrar a instância.

## OpenKore, plugin e validação

- Preparar um perfil separado no OpenKore para reserva, entrada, seleção do Hard e caminhada pelos cinco pontos. Ataque, prioridades, Heal, Energy Coat e Amplificação Mística permanecem no OpenKore; o plugin controla a Safety Wall.
- Reaproveitar o Wizard do lab e conferir a build anterior e a Flee efetiva, com meta inicial de 380 se o equipamento continuar disponível. Usar Napalm Vulcan 5 nos monstros menores e avaliar Meteor Storm para a Maya, como no vídeo, **somente se estiver disponível na build**. A tabela elemental inspecionada mostra fogo a 200%; Water Ball depende de água, ausente no mapa atual do lab.
- Preparar perfil próprio do plugin, sem `footing water` e sem `preferWater`; começar com `around`, ajustar `guard` às magias escolhidas e usar o orçamento padrão de `hits` até haver observações da Maya, em vez de copiar os 100 golpes estimados para o GTB.
- Testar criação e isolamento das instâncias, rota, cada um dos cinco eventos, repetição de evento, aparecimento único, falha/reconexão, morte da Maya, recompensa única e saída. Testar visualmente NPCs, sprites, efeitos e aggro no cliente.
- Na luta de validação, registrar a solicitação e confirmação de cada Safety Wall, entrada na nova célula e tempo até o primeiro ataque subsequente, além de tratamento de silêncio e troca de alvo. Comparar as cenas com os vídeos e anotar as diferenças.
- **Somente após a aprovação do plano e a preparação:** anunciar antes de iniciar a luta para gravação; deixar Ragnarok em XKore 1 e OpenKore visíveis lado a lado, com fonte pequena e colorida no OpenKore.

## Decisões provisórias para aprovação

O plano propõe cinco ativações por proximidade, raio inicial 12, objetivos em qualquer ordem, espera de 10 segundos para a Maya, spawn candidato em 254,31, Maya com 2,2 milhões de HP, enfraquecimento de 10 segundos a cada 45 segundos com -20% de ataque físico e silêncio em área inicialmente em nível 5/20 segundos. Esses números são parâmetros de partida, não uma afirmação sobre os dados exatos do Global. O total e o respawn de monstros comuns, as chances do baú e o cooldown oficial continuam desconhecidos.
