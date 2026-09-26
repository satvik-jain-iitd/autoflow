# SOP: Run Crawler for Node Library Extraction

> When-to-use, pre-reqs, step-by-step with exact CLI, failure modes, rollback.

---

## When to Use

- Adding a new n8n node type to the node library
- Re-crawling existing nodes after an n8n version upgrade
- Checking node coverage: `find_missing_nodes.py` reports gaps

## Pre-Requisites

- n8n instance accessible (https://n8n.linkright.in)
- Node list in `autoflow_core/crawler/full_node_list_raw.txt`
- Python 3.10+

## Step-by-Step

```bash
cd ~/Documents/Miraya

# 1. Check current coverage
python3 autoflow_core/crawler/find_missing_nodes.py

# 2. Crawl a specific node range (e.g., nodes 1-50)
python3 autoflow_core/crawler/mass_crawler_v3.py 1 50

# 3. Check for missing nodes (crawler marks nodes it can't reach)
python3 autoflow_core/crawler/find_missing_nodes.py

# 4. Verify output in MongoDB
# > use n8n_nodes
# > db.nodes.count()  # Should match crawled range
```

## Flags Reference

| Flag | Purpose | Example |
|---|---|---|
| `--missing` | Show only missing/unreachable nodes | `mass_crawler_v3.py --missing` |
| `<start> <end>` | Crawl a range by index | `mass_crawler_v3.py 50 100` |
| `<name>` | Crawl a single named node | `mass_crawler_v3.py httpRequest` |

## Failure Modes

| Issue | Likely Cause | Fix |
|---|---|---|
| "Connection refused" | n8n not running | `ssh oracle-vm` → `docker ps` → restart n8n |
| "Node not found" | Node name doesn't match | Check `full_node_list_raw.txt` for exact name |
| Crawler hangs | n8n UI navigation changed | Kill process, re-verify UI structure |
| Partial data (shallow fields) | Node has collapsible sections | Deep-crawl mode needed (`bd miraya-f5x`) |

## Rollback

If crawler corrupts node library:
```bash
# Restore last known-good backup
mongodump --db=n8n_nodes --collection=nodes --out=/tmp/nodes_backup_$(date +%Y%m%d)
# Then restore from earlier backup
mongorestore --db=n8n_nodes --collection=nodes /path/to/clean/backup/
```

---

_SOP version: v1.0 | Last updated: 2026-05-19_
