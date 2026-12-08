# Random Fuzzy

Een watchface voor de Pebble 2 Duo: **tussen twee en drie**, elk kwartier in een
andere stijl (36 stijlen), met een liniaal voor de minuten. Van 13:30 telt hij
af naar 1337. In de instellingen zet je een stijl een paar uur (of altijd) vast.

De letters komen uit `tools/gen.py`: eigen lijnletters en OFL-lettertypes
(Archivo Black, Anton, Comic Relief, Crimson Text, DM Sans, Anonymous Pro), als
plaatjes met effecten. Na een wijziging: `python3 tools/gen.py` en de resultaten
committen. Test van het uitpakken: `sh tests/run.sh`.
