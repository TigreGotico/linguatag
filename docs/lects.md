# Lect tags

<!-- agent-hint
covers: the standards table of lects.json, and every tag with a private-use -x- subtag in genealogy.json or lects.json, with the name and the number of places from lects.json, where it has an entry, and the parent.
source: scripts/docs_figures.py:lects, linguatag/data/genealogy.json, linguatag/data/lects.json, linguatag/_lects.py:lect_places, linguatag/_lineage.py:parent
generated: yes, by scripts/docs_figures.py
verify: python scripts/docs_figures.py --check
see: dialects.md, genealogy.md
-->

This page lists the 244 lect tags of linguatag: each tag with a private-use `-x-` subtag in `linguatag/data/genealogy.json` or `linguatag/data/lects.json`. A lect tag names a variety: a dialect, a historical stage or a written form, such as `pt-PT-x-porto`. Pass it to `closest_lang` with the `lects` argument ([Dialects](dialects.md)), or to `lect_places` and `parent` ([Genealogy, place and time](genealogy.md)). The script `scripts/docs_figures.py` writes the table from the data file and the public API. Do not edit the table by hand.

- **Parent** is the result of `parent`.
- **Name** and **Places** come from `lects.json`. **Places** counts the regions, islands, cities and areas of `lect_places`. A dash means that the data lists none, or that `lects.json` has no entry for the tag.

## Standard lects

The `standards` table of `linguatag/data/lects.json` names the standard lects of a language in a region ([Dialects](dialects.md), "The standard lect of a language"). It holds 4 entries:

| Key | Standard lects | Source |
| --- | --- | --- |
| `bn-IN` | `bn-x-central` | Thompson 2012: 7 «The so-called Standard Colloquial Bengali (SCB), based on the educated speech of Kolkata, gradually emerged from it.» |
| `da-DK` | `da-x-copenhag` | Grønnum 1998: 99 «the variety of Danish spoken in the greater Copenhagen area serves well as the standard language» |
| `it-IT` | `it-IT-x-toscana` | Bertinetto & Loporcaro 2005: 131 «Today’s SI is based on the Tuscan (more precisely Florentine) dialect» (SI: Standard Italian) |
| `pt-PT` | `pt-PT-x-lisbon`, `pt-PT-x-coimbra` | Direção-Geral da Educação 2011, Norma e variação, slide 14: «A norma europeia: variedade falada pelas camadas cultas dos centros urbanos de Lisboa e Coimbra» |

## All lect tags

| Tag | Name | Parent | Places |
| --- | --- | --- | --- |
| `aeb-x-judeo` | - | `aeb-TN` | - |
| `afb-SA-x-dawasir` | Dawāsir Arabic (Dammam, Eastern Province) | `afb-SA-x-sharqiya` | - |
| `afb-SA-x-sharqiya` | Eastern Saudi (Sharqiyya) Arabic | `afb` | - |
| `an-x-ansotano` | Ansotano Aragonese (Ansó valley) | `an` | - |
| `an-x-belsetan` | Belsetán Aragonese (Bielsa valley) | `an` | - |
| `an-x-benasque` | Benasquese (patués, Benasque valley) | `an` | - |
| `an-x-cheso` | Cheso Aragonese (Hecho/Echo valley) | `an` | - |
| `an-x-chistau` | Chistabín Aragonese (Gistaín/Chistau valley) | `an` | - |
| `an-x-occident` | Western Aragonese | `an` | - |
| `an-x-oriental` | Eastern Aragonese (Ribagorçan) | `an` | - |
| `an-x-tensino` | Tensino Aragonese (Valle de Tena / Panticosa) | `an` | - |
| `apc-TR-x-cukurova` | Çukurova Arabic (Cilician) | `apc-SY` | - |
| `ar-IQ-x-qeltu` | Iraqi Arabic (Northern / qəltu) | `ayp` | - |
| `ar-Latn-x-buckwalt` | Arabic (Buckwalter transliteration) | `ar` | - |
| `ar-SA-x-janubi` | Janūbi Arabic (southern Saudi) | `ar-x-peninsul` | - |
| `ar-SA-x-rijal-alma` | Rijāl Almaʿ Arabic | `ar-x-peninsul` | - |
| `ar-SA-x-tihama-qahtan` | Tihāmi Qaḥtāni Arabic | `ar-x-peninsul` | - |
| `ar-TR-x-kinderib` | Kinderib Arabic (Anatolian qəltu) | `ayp` | - |
| `ar-x-maghrebi` | Proto-Maghrebi Arabic | `arb` | - |
| `ar-x-mashriqi` | Proto-Mashriqi Arabic | `arb` | - |
| `ar-x-peninsul` | Proto-Peninsular Arabic | `arb` | - |
| `ars-SA-x-qassim` | Qassimi Arabic | `ars-SA` | - |
| `ars-SA-x-shamali` | Northern Najdi Arabic (Shamali) | `ars-SA` | - |
| `arz-EG-x-fayyum` | Eastern Fayyum Arabic | `arz-EG` | - |
| `ast-ES-x-leon` | Leonese | `ast-x-leon` | - |
| `ast-PT-x-guadrami` | Guadramilese | `ast-PT-x-medieval` | - |
| `ast-PT-x-medieval` | Medieval Asturian-Leonese of Portugal | `ast-x-leon` | - |
| `ast-PT-x-rionor` | Rionorese | `ast-PT-x-medieval` | - |
| `ast-x-cantabri` | Cantabrian | `ast` | - |
| `ast-x-leon` | Leonese | `ast` | - |
| `ast-x-occident` | Western Asturian-Leonese | `ast` | - |
| `ast-x-oriental` | Eastern Asturian-Leonese | `ast` | - |
| `ast-x-pasiego` | Pasiegu (Pasiego, Montes de Pas) | `ast-x-cantabri` | - |
| `ast-x-sanabria` | Sanabrese | `ast-x-leon` | - |
| `ayn-YE-x-highland` | Central Highland Yemeni Arabic | `ayn-YE` | - |
| `ayn-YE-x-manakha` | Manākhi Arabic | `ayn-YE` | - |
| `ber-x-kabyle-atlas` | Kabyle-Atlas Berber | `ber` | - |
| `bn-x-central` | Central or Standard Bengali | `bn-x-occident` | 1 |
| `bn-x-eastern` | Eastern Bengali (Standard Eastern, Dacca) | `bn-x-oriental` | 5 |
| `bn-x-eastern-central` | East-Central Bengali | `bn-x-eastern` | 3 |
| `bn-x-northern` | Northern Bengali | `bn-x-occident` | - |
| `bn-x-occident` | Western branch of Bengali | `bn` | - |
| `bn-x-oriental` | Eastern branch of Bengali | `bn` | 1 |
| `bn-x-south-eastern` | South-Eastern Bengali (eastern littoral) | `bn-x-oriental` | 1 |
| `bn-x-south-western` | South-Western Bengali | `bn-x-occident` | - |
| `bn-x-western` | Western Bengali | `bn-x-occident` | 2 |
| `brx-x-proto-boro-garo` | Proto-Boro-Garo (reconstructed) | `sit` | - |
| `ca-x-alguer` | Alguerese (l'alguerès, Catalan of Alghero, Sardinia) | `ca` | - |
| `ca-x-balear` | Balearic Catalan | `ca-x-medieval` | - |
| `ca-x-medieval` | Old Catalan | `la-x-hispania` | - |
| `ca-x-nord` | Northern Catalan (Rossellonès) | `ca-x-medieval` | - |
| `ca-x-occident` | North-Western Catalan | `ca-x-medieval` | - |
| `ca-x-valencia` | Valencian | `ca-x-medieval` | - |
| `cbk-PH-x-cavite` | Chavacano (Caviteño / Chabacano de Cavite) | `cbk-PH` | - |
| `cbk-PH-x-ternate` | Chavacano (Ternateño / Bahra) | `cbk-PH` | - |
| `cdo-Latn-x-buc` | Eastern Min (Fuzhou) — Bàng-uâ-cê | `cdo` | - |
| `cel-x-brittoni` | - | `x-clade-bryt1239` | - |
| `cel-x-gallaeci` | Gallaecian Celtic | `cel` | - |
| `cel-x-goidelic` | Proto-Goidelic (reconstructed) | `cel` | - |
| `da-x-copenhag` | Danish (Copenhagen / Rigsdansk) | `da` | 1 |
| `de-x-alemanni` | Alemannic German | `de-CH` | 2 |
| `en-GB-x-scotland` | Scottish English | `en-GB` | - |
| `enm-x-yola` | - | `enm` | - |
| `es-AR-x-cordoba` | Cordobés Spanish | `es-AR` | 2 |
| `es-AR-x-cuyo` | Cuyano Spanish | `es-AR` | 3 |
| `es-AR-x-nordeste` | Northeastern (Guaranitic) Argentine Spanish | `es-AR` | 2 |
| `es-AR-x-norte` | Northwest Argentine Spanish | `es-AR` | 2 |
| `es-AR-x-patagoni` | Patagonian Spanish | `es-AR` | 3 |
| `es-BO-x-andino` | Andean Bolivian Spanish | `es-BO` | 3 |
| `es-BO-x-camba` | Camba (Lowland) Bolivian Spanish | `es-BO` | 1 |
| `es-CL-x-chilote` | Chilote Spanish | `es-CL` | 1 |
| `es-CL-x-norte` | Northern Chilean Spanish | `es-CL` | 5 |
| `es-CO-x-costa` | Colombian Spanish (Coastal) | `es-CO` | 9 |
| `es-CO-x-llanero` | Llanero (Eastern Plains) Spanish | `es-CO` | 3 |
| `es-CO-x-pacifico` | Pacific Colombian Spanish | `es-CO` | 3 |
| `es-CO-x-paisa` | Colombian Spanish (Paisa/Medellín) | `es-CO` | 2 |
| `es-CO-x-santande` | Santandereano Spanish | `es-CO` | 1 |
| `es-CO-x-valluno` | Valluno (Valle del Cauca) Spanish | `es-CO` | 1 |
| `es-EC-x-andino` | Andean Ecuadorian Spanish | `es-EC` | 1 |
| `es-EC-x-costa` | Coastal Ecuadorian Spanish | `es-EC` | 4 |
| `es-ES-x-andalusi-e` | Eastern Andalusian Spanish | `es-ES` | 2 |
| `es-ES-x-andalusi-w` | Western Andalusian Spanish | `es-ES` | 4 |
| `es-ES-x-canarias` | Canarian Spanish | `es-ES` | 8 |
| `es-ES-x-cantabri` | Cantabrian Spanish (Montañés) | `es-ES` | 1 |
| `es-ES-x-extremad` | Extremaduran Spanish (Extremeño) | `es-ES` | 3 |
| `es-ES-x-medieval` | Castilian | `x-clade-iberrom` | - |
| `es-ES-x-murcia` | Murcian Spanish (Panocho) | `es-ES` | 1 |
| `es-MX-x-costa` | Mexican Spanish (Coastal) | `es-MX` | 3 |
| `es-MX-x-norte` | Northern Mexican Spanish | `es-MX` | 8 |
| `es-MX-x-yucatan` | Yucatec Mexican Spanish | `es-MX` | 1 |
| `es-PE-x-amazonia` | Amazonic Peruvian Spanish | `es-PE` | 4 |
| `es-PE-x-andino` | Andean Peruvian Spanish | `es-PE` | 1 |
| `es-PE-x-lima` | Peruvian Spanish (Lima) | `es-ES` | 1 |
| `es-VE-x-andino` | Andean Venezuelan Spanish | `es-VE` | 3 |
| `es-VE-x-llanero` | Venezuelan Llanero Spanish | `es-VE` | 10 |
| `es-VE-x-zulia` | Maracucho (Zuliano) Spanish | `es-VE` | 2 |
| `eu-x-gipuzkoa` | Gipuzkoan Basque (Gipuzkera) | `eu` | - |
| `eu-x-lapurdi` | Lapurdian Basque (Lapurtera) | `eu` | - |
| `eu-x-nafarra-beherea` | Lower Navarrese Basque | `eu` | - |
| `eu-x-nafarra-garaia` | Upper Navarrese Basque | `eu` | - |
| `eu-x-roncal` | Roncalese Basque (Erronkariera) | `eu` | - |
| `eu-x-zuberera` | Souletin Basque (Zuberera) | `eu` | - |
| `ext-PT-x-barranco` | Barranquenho | - | - |
| `fa-x-early` | Early New Persian (Classical Persian) | `pal` | - |
| `fa-x-enp` | Early New Persian (Perso-Arabic reading) | `fa` | - |
| `fa-x-isfahani` | Isfahani Persian | `fa` | - |
| `fa-x-kermani` | Kermani Persian | `fa` | - |
| `fa-x-khorasan` | Khorasani Persian | `fa` | - |
| `fa-x-mashhadi` | Mashhadi Persian | `fa-x-khorasan` | - |
| `fa-x-shirazi` | Shirazi Persian | `fa` | - |
| `fa-x-tehran` | Tehran Persian (Standard Iranian) | `fa` | - |
| `fa-x-yazdi` | Yazdi Persian | `fa-x-tehran` | - |
| `fr-FR-x-midi` | Southern French (Midi) | `fr-FR` | 1 |
| `gem-x-ingvaeon` | Proto-Ingvaeonic (North Sea Germanic) | `gem-x-west` | - |
| `gem-x-north` | Proto-North Germanic (Proto-Norse) | `gem-x-north-west` | - |
| `gem-x-north-west` | Proto-Northwest Germanic | `gem` | - |
| `gem-x-suebi` | Suebi (Germanic) | `gem-x-west` | - |
| `gem-x-west` | - | `gem-x-north-west` | - |
| `gl-ES-x-central` | Central Galician | `gl-ES` | - |
| `gl-ES-x-eonavia` | Eonavian (Galician-Asturian, gallego-asturiano) | `gl-ES` | - |
| `gl-ES-x-occident` | Western Galician | `gl-ES` | - |
| `gl-ES-x-oriental` | Eastern Galician | `gl-ES` | - |
| `gl-ES-x-reintegr` | Galician (reintegrationist orthography) | `gl-ES` | - |
| `gmh-x-wikt` | Middle High German (Wiktionary title-form spelling) | `gmh` | - |
| `hak-Latn-x-phak-fa-su` | Hakka Chinese — Phák-fa-sṳ | `hak` | - |
| `hi-x-hindosta` | Hindōstānī (Western Hindi) | `hi` | 3 |
| `inc-x-avantya` | - | `x-clade-guja1255` | - |
| `inc-x-gaurjara` | - | `x-clade-guja1255` | - |
| `inc-x-magadhi` | - | `sa` | - |
| `inc-x-magadhi-apabhram` | - | `inc-x-magadhi` | - |
| `inc-x-nagara` | - | `psu` | - |
| `inc-x-owr` | - | `psu-x-apabhram` | - |
| `inc-x-takka` | - | `sa` | - |
| `ine-x-italic` | Proto-Italic | `ine` | - |
| `it-IT-x-abruzzo` | Abruzzese | `x-clade-italorom` | 1 |
| `it-IT-x-calabria` | Calabrian | `x-clade-italorom` | 1 |
| `it-IT-x-marche` | Marchigiano | `it-IT` | 3 |
| `it-IT-x-puglia` | Apulian | `x-clade-italorom` | 2 |
| `it-IT-x-roma` | Romanesco | `it-IT` | 1 |
| `it-IT-x-toscana` | Tuscan | `it-IT` | 5 |
| `it-IT-x-umbria` | Umbrian dialect | `it-IT` | 2 |
| `kab-x-ext-occident` | Extreme Western Kabyle (EOC) | `kab` | 3 |
| `kab-x-ext-oriental` | Extreme Eastern Kabyle (EOR) | `kab` | 3 |
| `kab-x-occident` | Western Kabyle (OC) | `kab` | 4 |
| `kab-x-oriental` | Eastern Kabyle (OR) | `kab` | - |
| `kab-x-oriental-centre` | Eastern Kabyle, Centre (OR-Centre) | `kab-x-oriental` | 3 |
| `kab-x-oriental-est` | Eastern Kabyle, East (OR-Est) | `kab-x-oriental` | 1 |
| `kab-x-oriental-ouest` | Eastern Kabyle, West (OR-Ouest) | `kab-x-oriental` | 3 |
| `kha-x-proto-mon-khmer` | Proto-Mon-Khmer (reconstructed) | `x-clade-aust1305` | - |
| `la-x-archaic` | Old Latin | `ine-x-italic` | - |
| `la-x-balkans` | Balkan Romance Vulgar Latin | `x-clade-roma1334` | - |
| `la-x-gallia` | Gallo-Romance Vulgar Latin | `x-clade-west2813` | - |
| `la-x-gallo-italic` | Gallo-Italic Vulgar Latin | `x-clade-italorom` | - |
| `la-x-hispania` | Hispanic Vulgar Latin | `x-clade-west2813` | - |
| `la-x-italia` | Italo-Romance Vulgar Latin | `x-clade-ital1285` | - |
| `la-x-late` | Late Latin | `la` | - |
| `li-x-rheindok` | Limburgish (Rheinische Dokumenta notation) | `li` | - |
| `lmo-x-milanese` | Lombard (classical Milanese orthography) | `lmo` | - |
| `mni-x-proto-kuki-chin` | Proto-Kuki-Chin (reconstructed) | `sit` | - |
| `mwl-x-ifanes` | Ifanês (Mirandese septentrional) | `mwl` | 1 |
| `mwl-x-sendim` | Sendinês (Mirandese meridional) | `mwl` | 1 |
| `mwr-x-northern` | Northern Marwari | `mwr` | 3 |
| `mwr-x-southern` | Southern Marwari | `mwr` | 3 |
| `mwr-x-standard` | Standard Marwari | `mwr` | 1 |
| `mwr-x-western` | Western Marwari | `mwr` | 3 |
| `nl-BE-x-antwerp` | Antwerp Standard Dutch (Belgium) | `nl-BE` | 2 |
| `nl-NL-x-groninge` | Groningen Standard Dutch (Netherlands) | `nl-NL` | 2 |
| `nl-NL-x-limburg` | Limburg Standard Dutch (Netherlands) | `nl-NL` | 1 |
| `nl-NL-x-polder` | Polder Dutch (Netherlands) | `nl-NL` | - |
| `nrf-x-normand` | Normand | `nrf` | 5 |
| `oc-x-aranes` | Aranese (Gascon Occitan) | `oc` | - |
| `pcd-x-picard` | Picard | `pcd` | 11 |
| `psu-x-apabhram` | - | `inc-x-nagara` | - |
| `pt-BR-x-bahia` | Bahian Portuguese | `pt-BR` | 3 |
| `pt-BR-x-caipira` | Caipira Portuguese | `pt-BR` | 1 |
| `pt-BR-x-ce` | Cearense Portuguese | `pt-BR` | 2 |
| `pt-BR-x-cuiaba` | Cuiabano Portuguese | `pt-BR` | 1 |
| `pt-BR-x-floripa` | Florianópolis Portuguese (manezinho) | `pt-BR` | 2 |
| `pt-BR-x-fluminen` | Fluminense Portuguese | `pt-BR` | 2 |
| `pt-BR-x-mg` | Mineiro Portuguese | `pt-BR` | 2 |
| `pt-BR-x-norte` | Nortista/Amazônico Portuguese | `pt-BR` | 4 |
| `pt-BR-x-paraiba` | Paraibano Portuguese | `pt-BR` | 27 |
| `pt-BR-x-pr` | Curitibano/Paranaense Portuguese | `pt-BR` | 2 |
| `pt-BR-x-recife` | Pernambucano Portuguese | `pt-BR` | 2 |
| `pt-BR-x-rj` | Carioca Portuguese | `pt-BR` | 1 |
| `pt-BR-x-sp` | Paulistano Portuguese | `pt-BR` | 1 |
| `pt-BR-x-sul` | Sulista/Gaúcho Portuguese | `pt-BR` | 2 |
| `pt-PT-x-acores` | Azorean Portuguese | `pt-PT` | 1 |
| `pt-PT-x-alentejo` | Beira Baixa and Alto Alentejo Portuguese | `pt-PT` | 2 |
| `pt-PT-x-alfena` | Alfena Portuguese (vowel-breaking) | `pt-PT` | - |
| `pt-PT-x-algarve` | Algarvio Portuguese | `pt-PT` | 1 |
| `pt-PT-x-aveiro` | Beira Litoral Portuguese | `pt-PT` | - |
| `pt-PT-x-beira` | Beirão (Beira Portuguese) | `pt-PT` | 2 |
| `pt-PT-x-braga` | Bracarense Portuguese | `pt-PT-x-minho` | 1 |
| `pt-PT-x-coimbra` | Conimbricense Portuguese | `pt-PT` | 1 |
| `pt-PT-x-lisbon` | Lisbon Portuguese | `pt-PT` | 1 |
| `pt-PT-x-madeira` | Madeiran Portuguese | `pt-PT` | 3 |
| `pt-PT-x-medieval` | Old Portuguese | `roa-x-galaico-pt` | - |
| `pt-PT-x-minho` | Minhoto Portuguese | `pt-PT` | 1 |
| `pt-PT-x-porto` | Portuense Portuguese | `pt-PT-x-minho` | 1 |
| `pt-PT-x-sao-miguel` | Micaelense Portuguese | `pt-PT` | 2 |
| `pt-PT-x-terceira` | Terceirense Portuguese | `pt-PT` | 2 |
| `pt-PT-x-tras-os-montes` | Transmontano Portuguese | `pt-PT` | 1 |
| `pt-PT-x-viana` | Alto-Minhoto Portuguese | `pt-PT` | 1 |
| `pt-US-x-calif` | California Azorean Portuguese | `pt-PT-x-acores` | - |
| `pt-US-x-micaelen` | New England Azorean Portuguese (Micaelense) | `pt-PT-x-sao-miguel` | 1 |
| `pt-US-x-mineiro` | Brazilian Portuguese of Massachusetts | `pt-BR-x-mg` | 1 |
| `roa-x-angevin` | Angevin | `x-clade-cent2283` | 3 |
| `roa-x-berricho` | Berrichon | `x-clade-cent2283` | 2 |
| `roa-x-bourbonn` | Bourbonnais | `x-clade-cent2283` | 3 |
| `roa-x-bourguig` | Bourguignon | `x-clade-cent2283` | 5 |
| `roa-x-champen` | Champenois | `x-clade-cent2283` | 13 |
| `roa-x-comtois` | Comtois d'oïl | `x-clade-cent2283` | 4 |
| `roa-x-francien` | Francien | `x-clade-cent2283` | 9 |
| `roa-x-galaico-pt` | Galaico-Portuguese | `x-clade-iberrom` | - |
| `roa-x-gallo` | Gallo | `x-clade-cent2283` | 4 |
| `roa-x-lorrain` | Lorrain | `x-clade-oila1234` | 7 |
| `roa-x-manceau` | Manceau | `x-clade-cent2283` | 2 |
| `roa-x-orleanai` | Orléanais | `x-clade-cent2283` | 3 |
| `roa-x-percher` | Percheron | `x-clade-cent2283` | 3 |
| `roa-x-poitevin` | Poitevin | `x-clade-cent2283` | 3 |
| `roa-x-saintong` | Saintongeais | `x-clade-cent2283` | 3 |
| `roa-x-tourange` | Tourangeau | `x-clade-cent2283` | 1 |
| `ru-x-arkhange` | Arkhangelsk Russian | `ru-x-northern` | - |
| `ru-x-don` | Don Cossack Russian | `ru-x-southern` | - |
| `ru-x-kursk-orel` | Kursk-Orel Russian | `ru-x-southern` | - |
| `ru-x-moscow` | Moscow Russian | `ru` | - |
| `ru-x-northern` | Northern Russian | `ru` | - |
| `ru-x-pskov` | Pskov Russian | `ru` | - |
| `ru-x-siberian` | Siberian Russian | `ru` | - |
| `ru-x-southern` | Southern Russian | `ru` | - |
| `ru-x-ural` | Ural Russian | `ru` | - |
| `ru-x-vologda` | Vologda Russian | `ru-x-northern` | - |
| `sat-x-proto-munda` | Proto-Munda (reconstructed) | `x-clade-aust1305` | - |
| `sc-x-campidan` | Campidanese Sardinian | `sc` | - |
| `sc-x-logudoro` | Logudorese Sardinian | `sc` | - |
| `sem-x-central` | Proto-Central-Semitic | `sem-x-west` | - |
| `sem-x-ethiopic` | Proto-Ethiopian-Semitic (family node) | `sem-x-west` | - |
| `sem-x-west` | Proto-West-Semitic | `sem` | - |
| `sv-x-rikssven` | Swedish (Rikssvenska) | `sv` | - |
| `sv-x-skanska` | Swedish (Scanian / Skånska) | `sv` | - |
| `ta-x-proto-dravidia` | Proto-Dravidian | `x-clade-drav1251` | - |
| `tet-x-terik` | Tetun Terik (conservative rural Tetun) | `tet` | - |
| `wa-x-wallon` | Walloon | `wa` | 5 |

---
[← Dialects](dialects.md) · [Home](index.md) · [Genealogy, place and time →](genealogy.md)
