# Rapport d'extraction — SNTS-FY2025-FR

Date : 2026-12-06 — outil : `pipeline/extract.py` — **taux : 100% (11/11)**

| Concept | Valeur extraite | Unité | Page | Verdict |
|---|---|---|---|---|
| revenue | `1923122` | M XOF | p.20 | ✅ |
| operating_result | `669792` | M XOF | p.20 | ✅ |
| net_income_consolidated | `413588` | M XOF | p.20 | ✅ |
| net_income_parent | `341963` | M XOF | p.20 | ✅ |
| earnings_per_share_basic | `3420` | XOF/share | p.20 | ✅ |
| equity_total | `1399263` | M XOF | p.23 | ✅ |
| equity_parent | `1160715` | M XOF | p.23 | ✅ |
| total_assets | `3270175` | M XOF | p.23 | ✅ |
| share_capital | `50000` | M XOF | p.23 | ✅ |
| dividend_per_share_gross_proposed | `1933` | XOF/share | p.27 | ✅ |
| dividend_per_share_net_proposed | `1740` | XOF/share | p.27 | ✅ |

## Vérification humaine

✅ **Effectuée le 2026-12-06 par le propriétaire** : les 11 valeurs ont été comparées au PDF original (sonatel.sn, empreinte dans `data/documents/SNTS-FY2025-FR.json`) — toutes conformes. Réserve `agent_extracted` levée.

### Convention de pagination

« Page » = position dans la visionneuse PDF (base 1). Le numéro imprimé en pied de page du document Sonatel est décalé de −1 (couverture non numérotée) : notre p.20 affiche « 19 » dans le document. Se référer à la position visionneuse.
