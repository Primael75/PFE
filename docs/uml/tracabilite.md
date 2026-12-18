# Livrable 2 - Conception UML et traçabilité

Ce document complète le cahier des charges v4.1 (Livrable 1) pour le
Livrable 2 : il relie les cas d'utilisation (CU) et les classes des
diagrammes UML aux besoins (BU), exigences (EF, ENF) et critères
d'acceptation (CA) du cahier des charges. Il est rédigé en français, comme
le cahier des charges qu'il met à jour.

Sources, par ordre de priorité : le dépôt (`pre-integration` et PR ouvertes
au 1er décembre 2026), le projet Jira PFE, puis le cahier des charges v4.1.
Les identifiants BU, EF, ENF, CA, OS et H sont ceux du cahier des charges
v4.1 ; les CU sont créés par ce livrable.
`tests/docs/test_uml_traceability.py` vérifie que ces identifiants
restent cohérents entre les diagrammes, ce document et le code.

## 1. Diagrammes

| Fichier source | Contenu |
| --- | --- |
| `cas-utilisation-1-conversation-semis.puml` | CU-01 à CU-10 : conversation, garde-fous, axe 1 |
| `cas-utilisation-2-diagnostic-marches.puml` | CU-11 à CU-16 : axes 2 et 3 |
| `cas-utilisation-3-socle-embarque.puml` | CU-17 à CU-23 : socle générique, pilotage, axe 4 |
| `classes-1-domaine.puml` | Profil de zone, lieux, observations, interventions, format de sortie commun |
| `classes-2-agents.puml` | Agents, conversation, passerelle de modèle, journal des appels |
| `classes-3-outils-mcp.puml` | Serveurs d'outils MCP et adaptateurs |

Chaque diagramme est exporté en PNG et en PDF dans `export/`.

Statuts utilisés dans les diagrammes et les tableaux :

- **implémenté** : fusionné dans `pre-integration` ;
- **en revue** : PR ouverte ;
- **prévu** : carte Jira ou exigence du cahier des charges, pas encore de code ;
- **repli, non déployé** : solution de repli retenue par un ADR, pas prévue
  tant que sa condition n'est pas remplie ;
- **exploratoire** : axe 4, hors des trois axes de l'ADR-0001 ;
- **externe** : composant réutilisé tel quel ;
- **hors périmètre** : retiré par une décision écrite (compte rendu J1).

Visibilité des membres : `+` public, `-` privé (attribut préfixé `_` dans le
code), `#` protégé (attribut d'une classe abstraite, hérité par ses
spécialisations).

## 2. Acteurs

| Acteur | Type | Origine dans le cahier des charges |
| --- | --- | --- |
| Utilisateur de la coopérative | primaire, abstrait | Généralisation des deux personas primaires |
| Président de coopérative (Bio) | primaire | Persona primaire, section 2.2 |
| Conseiller agricole (Aïcha) | primaire | Persona primaire, section 2.2 |
| Chargé d'études (Mathieu) | primaire | Persona secondaire, utilisateur de l'API (section 1.4) |
| Équipe projet | primaire | Section 3.7 : administration, chargement des fiches, essais du drone |
| Fournisseur de modèle de langage (Mistral, appelé directement par Fred) | secondaire | ADR-0002 |
| Pluie et climat (CHIRPS, indices océans) | secondaire | Section 3.3, sources [14] |
| Sols (iSDAsoil) | secondaire | Source [15] |
| Météo (Open-Meteo) | secondaire | Source [23] |
| Prix publiés (PAM, FEWS NET) | secondaire | Sources [19] [20] |
| Pages web consultées | secondaire | EF-05, EF-23, ENF-06 |
| Drone simulé (PX4 SITL, MAVLink) | secondaire | OS-7, section 3.3 |

## 3. Catalogue des cas d'utilisation

| CU | Nom | Acteur principal | Relations | BU | Exigences | CA | Statut dans le dépôt |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CU-01 | Poser une question en langage courant | Utilisateur de la coopérative | inclut CU-02, CU-03 | BU-10 | EF-03, EF-07, ENF-02, ENF-04 | CA-09, CA-11 | prévu : agents vides (`src/agritech/agents/`) |
| CU-02 | Orienter la question vers les agents des axes | (inclus) | inclus par CU-01 | BU-10 | EF-03 | CA-11 | prévu : agent Graph de l'ADR-0002 |
| CU-03 | Citer les sources et le niveau de confiance | (inclus) | inclus par CU-01 ; étendu par CU-04 | BU-08 | EF-04, EF-05, ENF-05 | CA-09 | implémenté côté outils : `SourcedValue` |
| CU-04 | Signaler une donnée manquante ou une incertitude | (extension) | étend CU-03 [donnée absente ou confiance sous le seuil] | BU-09 | EF-16, ENF-03, ENF-05 | CA-05, CA-09, CA-13 | implémenté côté outils : `missing_data`, étiquette `uncertain` |
| CU-05 | Connaître la date de démarrage de la saison | (inclus) | inclus par CU-06 | BU-01 | EF-08, ENF-01 | CA-02 | implémenté : `onset_date` (PFE-26) |
| CU-06 | Connaître la fenêtre de semis et son risque | Utilisateur de la coopérative | inclut CU-05 ; étendu par CU-07 | BU-01 | EF-09, EF-10 | CA-02, CA-03 | prévu : `sowing_window` (PFE-27) |
| CU-07 | Évaluer une date de semis proposée | (extension) | étend CU-06 [date proposée par l'utilisateur] | BU-01 | EF-10 | CA-02 | prévu |
| CU-08 | Connaître la tendance de la saison | (inclus) | inclus par CU-09 | BU-02 | EF-11 | CA-03 | prévu, sans carte Jira |
| CU-09 | Classer les cultures adaptées à la parcelle | Utilisateur de la coopérative | inclut CU-08, CU-10, CU-13 | BU-03 | EF-12, EF-13 | CA-04 | prévu : paramètres EcoCrop (PFE-14) ; client iSDAsoil implémenté |
| CU-10 | Consulter la météo à 14 jours | (inclus) | inclus par CU-09 | BU-03 | EF-14, ENF-01 | CA-04 | en revue : `weather_forecast` (PFE-35) |
| CU-11 | Diagnostiquer une photo | Conseiller agricole | étendu par CU-12 | BU-04, BU-09 | EF-15, EF-16, EF-17, ENF-01 | CA-05 | implémenté : `diagnose_photo` ; calibration en revue (PFE-29) ; hors sujet en cours (PFE-30) |
| CU-12 | Obtenir la conduite à tenir sourcée | (extension) | étend CU-11 [une maladie est suspectée] | BU-05 | EF-18 | CA-06 | fiches implémentées (`docs/plant-health/`) ; agent prévu |
| CU-13 | Consulter les prix et leur prévision | Président de coopérative | inclus par CU-09, CU-14, CU-15 | BU-06, BU-07 | EF-19, EF-20 | CA-07 | en revue : `market_prices` (PFE-19) ; prévision prévue |
| CU-14 | Comparer les options de vente au prix net | Président de coopérative | inclut CU-13 | BU-07 | EF-21, EF-22 | CA-07 | prévu : `net_price` (PFE-20) |
| CU-15 | Vérifier un prix proposé | Président de coopérative | inclut CU-13, CU-16 | BU-06 | EF-24 | CA-08 | prévu |
| CU-16 | Rechercher des prix récents en ligne | (inclus) | inclus par CU-15 | BU-06 | EF-05, EF-23, ENF-06 | CA-08, CA-10 | prévu : pages piégées (PFE-36) |
| CU-17 | Ajouter une zone par son seul profil | Chargé d'études | - | BU-11 | EF-01 | CA-01 | implémenté : `config/zones/zone-a.yaml`, `ZoneProfile` ; zone B non décidée |
| CU-18 | Comparer un modèle à sa méthode de référence | Chargé d'études | - | BU-12 | EF-02, ENF-12 | CA-03, CA-07, CA-14 | prévu |
| CU-19 | Appeler un outil MCP sans agent | Chargé d'études | - | BU-12 | EF-06, ENF-08 | CA-13 | implémenté : `scripts/call_onset_date.py` |
| CU-20 | Configurer le fournisseur de modèle et le plafond | Équipe projet | - | - | ENF-07, ENF-08 | CA-12 | repli de l'ADR-0002, non déployé : passerelle LiteLLM (PFE-21) |
| CU-21 | Consulter le journal des appels | Chargé d'études, Équipe projet | - | BU-08 | ENF-13 | CA-12 | prévu : journal des appels (PFE-22) |
| CU-22 | Charger les fiches phytosanitaires | Équipe projet | - | BU-05 | EF-18 | CA-06 | prévu : chargement dans Fred (PFE-34) |
| CU-23 | Lire l'état du drone simulé | Équipe projet | - | - | OS-7, ENF-01, ENF-11 | - | essai validé (PFE-40) ; ADR-0004 en cours (PFE-41) |

## 4. Matrice besoins, exigences, cas d'utilisation et critères

Extension de l'annexe A du cahier des charges : la colonne CU est ajoutée.

| Besoin | Exigences | Cas d'utilisation | Critères d'acceptation |
| --- | --- | --- | --- |
| BU-01 | EF-08, EF-09, EF-10 | CU-05, CU-06, CU-07 | CA-02, CA-03 |
| BU-02 | EF-11 | CU-08 | CA-03 |
| BU-03 | EF-12, EF-13, EF-14 | CU-09, CU-10 | CA-04 |
| BU-04 | EF-15, EF-17 | CU-11 | CA-05 |
| BU-05 | EF-18 | CU-12, CU-22 | CA-06 |
| BU-06 | EF-19, EF-23, EF-24 | CU-13, CU-15, CU-16 | CA-07, CA-08 |
| BU-07 | EF-20, EF-21, EF-22 | CU-13, CU-14 | CA-07 |
| BU-08 | EF-04, EF-05, ENF-05, ENF-13 | CU-03, CU-21 | CA-09, CA-12 |
| BU-09 | EF-16, ENF-03, ENF-05 | CU-04, CU-11 | CA-05, CA-09 |
| BU-10 | EF-03, EF-07 | CU-01, CU-02 | CA-11 |
| BU-11 | EF-01 | CU-17 | CA-01 |
| BU-12 | EF-02, EF-06 | CU-18, CU-19 | CA-03, CA-07, CA-14 |

## 5. Matrice exigences fonctionnelles, cas d'utilisation et classes

Chaque exigence fonctionnelle de la v4.1 est couverte par au moins un cas
d'utilisation et au moins une classe ou un outil.

| Exigence | Cas d'utilisation | Classes et outils MCP |
| --- | --- | --- |
| EF-01 | CU-17 | ZoneProfile, OnsetCriterion, Crop, PriceSettings, Commune |
| EF-02 | CU-18 | (méthode de référence de chaque outil d'IA, non modélisée) |
| EF-03 | CU-01, CU-02 | Agent, CoordinatorAgent |
| EF-04 | CU-03 | SourcedValue, Answer |
| EF-05 | CU-03, CU-16 | Source |
| EF-06 | CU-19 | McpServer, SourcedValue, Interval |
| EF-07 | CU-01 | (interface `app/`, hors des diagrammes de classes) |
| EF-08 | CU-05 | `onset_date`, OnsetCriterion, OnsetDay, CommuneDay |
| EF-09 | CU-06 | `sowing_window`, CommuneDay |
| EF-10 | CU-06, CU-07 | SowingAgent, Crop |
| EF-11 | CU-08 | `season_forecast` |
| EF-12 | CU-09 | `crop_suitability`, Crop, SoilValue, IsdaSoilClient |
| EF-13 | CU-09 | SowingAgent |
| EF-14 | CU-10 | `weather_forecast`, OpenMeteoClient, ForecastValue |
| EF-15 | CU-11 | `diagnose_photo`, Classifier, TorchClassifier, PhotoSource, Photo |
| EF-16 | CU-04, CU-11 | Classifier, TorchClassifier |
| EF-17 | CU-11 | TorchClassifier (hors périmètre depuis J1, voir section 8) |
| EF-18 | CU-12, CU-22 | DiagnosisAgent, PlantHealthSheet |
| EF-19 | CU-13 | `market_prices`, PriceRow, PriceSettings, Market |
| EF-20 | CU-13 | `price_forecast` |
| EF-21 | CU-14 | `net_price`, Sale |
| EF-22 | CU-14 | MarketsAgent |
| EF-23 | CU-16 | MarketsAgent, Source |
| EF-24 | CU-15 | `check_price` |

Exigences non fonctionnelles portées par une classe :

| Exigence | Classes |
| --- | --- |
| ENF-03 | SourcedValue (erreur explicite `missing_data`) |
| ENF-07 | ModelGateway |
| ENF-08 | ModelGateway, McpServer |
| ENF-13 | ToolCallLog |
| OS-7 | EmbeddedAgent, MavlinkMcpServer, WaterSpraying |

## 6. Classes et code

| Classe | Diagramme | Emplacement dans le dépôt | Statut |
| --- | --- | --- | --- |
| SourcedValue | 1 | `src/agritech/core/tool_output.py` | implémenté |
| Source | 1 | `src/agritech/core/tool_output.py` | implémenté |
| Interval | 1 | `src/agritech/core/tool_output.py` | implémenté |
| ForecastValue | 1 | `src/agritech/sowing/weather.py` | en revue |
| ZoneProfile | 1 | `src/agritech/sowing/zone_profile.py` | implémenté |
| OnsetCriterion | 1 | `src/agritech/sowing/onset.py` | implémenté |
| OnsetDay | 1 | `src/agritech/sowing/onset.py` | implémenté |
| Crop | 1 | `config/zones/zone-a.yaml` (clé `crops`) | prévu |
| PriceSettings | 1 | `src/agritech/markets/prices.py` | en revue |
| Place, Commune, Market, Point | 1 | `src/agritech/core/` | prévu |
| Observation, Photo | 1 | `src/agritech/core/` | prévu |
| CommuneDay | 1 | `src/agritech/data/chirps.py` | implémenté |
| PriceRow | 1 | `src/agritech/markets/wfp.py` | implémenté |
| SoilValue | 1 | `src/agritech/data/isdasoil.py` | implémenté |
| Intervention, Sowing, Sale | 1 | `src/agritech/core/` | prévu |
| WaterSpraying | 1 | `src/agritech/embedded/` | exploratoire |
| Agent, CoordinatorAgent, SowingAgent, DiagnosisAgent, MarketsAgent | 2 | `src/agritech/agents/` | prévu |
| EmbeddedAgent | 2 | `src/agritech/embedded/` | exploratoire |
| Question, Answer | 2 | conversations de Fred | prévu |
| ToolCallLog | 2 | `src/agritech/core/` | prévu |
| ModelGateway | 2 | passerelle LiteLLM | repli de l'ADR-0002, non déployé |
| PlantHealthSheet | 2 | `docs/plant-health/*.md` (en-tête YAML) | implémenté |
| McpServer | 3 | `FastMCP` dans chaque `mcp_server.py` | implémenté |
| SowingServer | 3 | `src/agritech/sowing/mcp_server.py` | implémenté |
| WeatherServer | 3 | `src/agritech/sowing/weather_mcp_server.py` | en revue |
| DiagnosisServer | 3 | `src/agritech/diagnosis/mcp_server.py` | implémenté |
| MarketsServer | 3 | `src/agritech/markets/mcp_server.py` | en revue |
| MavlinkMcpServer | 3 | `hieutachi/mavlink-mcp` (MIT), hors du dépôt | externe |
| Classifier | 3 | `src/agritech/diagnosis/diagnosis.py` | implémenté |
| TorchClassifier | 3 | `src/agritech/diagnosis/classifier.py` | implémenté |
| PhotoSource | 3 | `src/agritech/example/photo_source.py` | implémenté |
| KnowledgeFlowPhotoSource | 3 | `src/agritech/example/photo_source.py` | implémenté |
| DirectoryPhotoSource | 3 | `src/agritech/example/photo_source.py` | implémenté |
| OpenMeteoClient | 3 | `src/agritech/sowing/weather.py` | en revue |
| IsdaSoilClient | 3 | `src/agritech/data/isdasoil.py` | implémenté |

Les données actuelles (`CommuneDay`, `PriceRow`, `SoilValue`) ne dérivent
pas encore d'`Observation` : le socle `core` ne contient aujourd'hui que le
format de sortie. Le diagramme 1 montre le modèle cible annoncé par le
README de `core` (lieux, observations avec provenance, interventions).

## 7. Outils MCP

| Outil | Serveur | Statut | Exigence | Jira |
| --- | --- | --- | --- | --- |
| `onset_date` | SowingServer | implémenté | EF-08 | PFE-26 |
| `sowing_window` | SowingServer | prévu | EF-09 | PFE-27 |
| `season_forecast` | SowingServer | prévu | EF-11 | - |
| `crop_suitability` | SowingServer | prévu | EF-12 | PFE-14 |
| `weather_forecast` | WeatherServer | en revue | EF-14 | PFE-35 |
| `diagnose_photo` | DiagnosisServer | implémenté | EF-15 | PFE-29, PFE-30 |
| `market_prices` | MarketsServer | en revue | EF-19 | PFE-19 |
| `price_forecast` | MarketsServer | prévu | EF-20 | - |
| `net_price` | MarketsServer | prévu | EF-21 | PFE-20 |
| `check_price` | MarketsServer | prévu | EF-24 | - |
| `get_telemetry` | MavlinkMcpServer | externe | OS-7 | PFE-40 |
| `get_flight_mode` | MavlinkMcpServer | externe | OS-7 | PFE-40 |
| `get_connection_status` | MavlinkMcpServer | externe | OS-7 | PFE-40 |

Les noms des outils prévus sont des propositions ; l'équipe qui les
développe peut les changer, ce tableau suit alors.

## 8. Écarts relevés entre le cahier des charges v4.1 et le dépôt

À trancher par l'équipe pour que les identifiants restent cohérents dans
tous les documents (consigne du Livrable 2).

| # | Écart | Où | Proposition |
| --- | --- | --- | --- |
| 1 | EF-17 est indispensable dans la v4.1, mais le compte rendu J1 (décision 3) le sort du périmètre et retire de CA-05 « les résultats des autres pays sont rapportés » | `docs/sprints/s1/compte-rendu-j1.md` | Marquer EF-17 « hors périmètre (J1, décision 3) » et réécrire CA-05 dans la v4.2 |
| 2 | EF-07 et l'ADR-0001 (décision 5) prévoient une application Fred par axe ; le J1 (décision 1) choisit une interface propre, Fred tournant en arrière-plan | compte rendu J1 ; `app/README.md` | Reformuler EF-07 dans la v4.2 et écrire l'ADR qui remplace la décision 5 |
| 3 | EF-15 vise le manioc et le maïs ; le modèle couvre les 4 cultures de CCMT, 22 classes (J1, décision 7) | `src/agritech/diagnosis/` | Étendre EF-15 aux quatre cultures de CCMT |
| 4 | La v4.1 exclut les langues autres que le français ; le J1 (décision 8) et Jira (PFE-23, PFE-37) introduisent le fon | Jira PFE-23, PFE-37 | Mettre à jour le hors périmètre (section 3.4) une fois l'ADR de langue écrit |
| 5 | `config/zones/zone-a.yaml` cite EF-10 pour les identifiants de culture ; dans la v4.1, EF-10 décrit l'agent Semis, la fin de saison utile venant de `cycle_days` | `config/zones/zone-a.yaml` | Citer EF-10 pour `cycle_days` seulement et EF-12 pour la liste des cultures |
| 6 | L'axe 4 n'a que l'objectif OS-7, aucune exigence fonctionnelle | cahier des charges, section 4.2 | Ajouter une exigence fonctionnelle (lecture de l'état du drone, sans commande) après l'ADR-0004 |
| 7 | Le dépôt cite le « deliverable v4.0 » (EF-01 à EF-21, ENF-01 à ENF-11) ; la v4.1 va jusqu'à EF-24, ENF-13 et CA-14 | ADR-0001, ADR-0002 | Citer la v4.2 dans les prochains documents ; les ADR acceptés ne sont pas réécrits |
| 8 | Le J1 (décision 2) élargit les ventes aux autres zones du Bénin puis à la sous-région ; EF-21 se limite aux marchés du profil | compte rendu J1 | Préciser dans EF-21 que le profil de zone peut lister des marchés hors zone |
