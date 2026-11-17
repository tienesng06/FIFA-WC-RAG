# Corpus audit: v1.1

1370 chunks; reference: `benchmark/annotations/reference_facts.json`.

## Coverage of the checks

| Check | Items |
|---|---:|
| A. scores compared with listed goals | 609 |
| A. winner clauses checked | 22 |
| B. standings rows checked | 1059 |
| C/F. final match lines found | 22 |
| D. award lines checked | 24 |
| D. infobox award fields checked | 40 |
| E. scorer lists summed | 21 |
| F. tournaments compared with reference | 22 |
| match lines | 661 |
| match lines parsed | 660 |

## Open issues

None.

## Acknowledged (checked by hand, not conversion errors)

- E. scorer list total ≠ tournament goals: 1966: goal-scorer lines sum to 90, reference total 89 — acknowledged: Source inconsistency in Wikipedia: the 1966 scorer list credits Anatoliy Banishevskiy (Soviet Union) with 2 goals while the match boxes give him 1; the 32 match boxes sum to the official 89. Left as in the source.
- G. residue: duplicated word: 2006_FIFA_World_Cup_chunk_027: 'Lang Lang' | Although Germany failed to win the Cup, the tournament was considered a great success for Germany in general. Germany al — acknowledged: Real name (pianist Lang Lang).
- G. residue: duplicated word: 2010_FIFA_World_Cup_chunk_063: 'Waka Waka' | The official song of the 2010 World Cup "Waka Waka (This Time for Africa)", was performed by the Colombian singer Shakir — acknowledged: Real song title.
- G. residue: duplicated word: 2022_FIFA_World_Cup_chunk_074: 'Hayya Hayya' | For the first time, a multi-song FIFA World Cup official soundtrack has been released, instead of one official song. The — acknowledged: Real song title.

