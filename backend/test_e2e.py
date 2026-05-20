"""
End-to-end test for the EntityChronicle backend.
Uses FastAPI TestClient (no server needed).
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

# Remove old test DB
test_db = os.path.join(os.path.dirname(__file__), "entity_chronicle.db")
if os.path.exists(test_db):
    os.remove(test_db)

# Ensure tables are created before any test request hits the DB
import asyncio
from database import init_db
asyncio.run(init_db())

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

# ── 1. Health check ────────────────────────────────────────────────
print("=" * 60)
print("STEP 1: Health check")
r = client.get("/health")
assert r.status_code == 200, f"Health check failed: {r.status_code}"
print(f"  ✓ Health OK — {r.json()}")

# ── 2. Create entity ───────────────────────────────────────────────
print("\nSTEP 2: Create entity 'Nvidia'")
r = client.post("/api/entities", json={"name": "Nvidia", "aliases": "NVDA"})
assert r.status_code == 201, f"Create entity failed: {r.status_code}"
nvidia = r.json()
nvidia_id = nvidia["id"]
print(f"  ✓ Entity created: {nvidia['name']} (id: {nvidia_id[:8]}...)")

# ── 3. Create entities for indirect detection test ─────────────────
print("\nSTEP 3: Create entity 'Taiwan Semiconductor'")
r = client.post("/api/entities", json={"name": "Taiwan Semiconductor", "aliases": "TSMC"})
assert r.status_code == 201
tsmc = r.json()
tsmc_id = tsmc["id"]
print(f"  ✓ Entity created: {tsmc['name']} (id: {tsmc_id[:8]}...)")

# ── 4. List entities ───────────────────────────────────────────────
print("\nSTEP 4: List entities")
r = client.get("/api/entities")
assert r.status_code == 200
entities = r.json()
assert len(entities) >= 2, f"Expected >=2 entities, got {len(entities)}"
print(f"  ✓ {len(entities)} entities found")

# ── 5. Create aspects for Nvidia ───────────────────────────────────
print("\nSTEP 5: Add aspects to Nvidia")

aspects_data = [
    {"label": "Supply Chain Risks", "description": "Risks related to supply chain disruptions, shortages, manufacturing delays",
     "keywords": "supply chain, shortage, factory, production, disruption, delay, chip"},
    {"label": "Innovation & R&D", "description": "Research, new products, AI advancements, technology breakthroughs",
     "keywords": "innovation, research, AI, chip, GPU, breakthrough, new product"},
    {"label": "Regulatory & Compliance", "description": "Government regulations, legal issues, trade restrictions, compliance",
     "keywords": "regulation, compliance, legal, trade, restriction, government, sanction"},
]

aspect_ids = []
for ad in aspects_data:
    r = client.post(f"/api/entities/{nvidia_id}/aspects", json=ad)
    assert r.status_code == 201, f"Create aspect failed: {r.status_code}"
    aspect = r.json()
    aspect_ids.append(aspect["id"])
    print(f"  ✓ Aspect created: '{aspect['label']}' (id: {aspect['id'][:8]}...)")

# ── 6. Create aspects for TSMC ─────────────────────────────────────
print("\nSTEP 6: Add aspects to Taiwan Semiconductor")
r = client.post(f"/api/entities/{tsmc_id}/aspects", json={
    "label": "Supply Chain Risks",
    "description": "Production capacity, geopolitics, fab operations",
    "keywords": "fab, production, chip, Taiwan, geopolitics, capacity"
})
assert r.status_code == 201
tsmc_aspect_id = r.json()["id"]
print(f"  ✓ Aspect created for TSMC")

# ── 7. List aspects for Nvidia ─────────────────────────────────────
print("\nSTEP 7: List aspects for Nvidia")
r = client.get(f"/api/entities/{nvidia_id}/aspects")
assert r.status_code == 200
aspects = r.json()
assert len(aspects) == 3
print(f"  ✓ {len(aspects)} aspects found for Nvidia")

# ── 8. Analyze article (direct mention — Nvidia) ───────────────────
print("\nSTEP 8: Analyze article directly mentioning Nvidia")
article = """Nvidia announced a breakthrough in next-generation AI chips today at their annual GTC conference. The new Blackwell Ultra GPU delivers 2x performance improvement over the previous generation, solidifying Nvidia's dominance in the AI hardware market. The company also announced partnerships with several cloud providers to deploy these chips in data centers worldwide."""

r = client.post("/api/analyze/article", json={"text": article})
assert r.status_code == 200, f"Analyze failed: {r.status_code}"
result = r.json()
print(f"  ✓ Direct classifications: {len(result['aspects_classified'])}")

assert len(result["aspects_classified"]) > 0, "Expected at least one classification!"
classified_labels = [c["label"] for c in result["aspects_classified"]]
print(f"  ✓ Classified under: {classified_labels}")
for c in result["aspects_classified"]:
    print(f"     - {c['label']}: relevance={c['relevance_score']:.2f}, confidence={c['confidence']:.2f}")
    assert c["is_direct"] == True, "Expected direct classification"
    assert c["relevance_score"] > 0.4, f"Relevance too low: {c['relevance_score']}"

# ── 9. Persist analysis for entity ─────────────────────────────────
print("\nSTEP 9: Persist analysis for Nvidia entity")
r = client.post(f"/api/entities/{nvidia_id}/analyze", json={"text": article})
assert r.status_code == 200, f"Persist analysis failed: {r.status_code}"
persist = r.json()
print(f"  ✓ Persisted: {persist['analyses_count']} analyses + alerts")
assert persist["analyses_count"] > 0

# ── 10. Analyze article (indirect — Taiwan factory fire) ────────────
print("\nSTEP 10: Analyze article about Taiwan factory fire (indirect)")
fire_article = """A major fire broke out at a semiconductor fabrication plant in Hsinchu, Taiwan today, forcing an evacuation of over 2,000 workers. The facility, one of the largest in the region, produces advanced chips used in consumer electronics. Production has been halted indefinitely while safety investigations are underway. Industry analysts warn this could exacerbate the global chip shortage."""

r = client.post("/api/analyze/article", json={"text": fire_article})
assert r.status_code == 200
result2 = r.json()
print(f"  ✓ Indirect connections flagged: {len(result2['indirect_connections'])}")
indirect_labels = [c["label"] for c in result2["indirect_connections"]]
print(f"  ✓ Entities indirectly connected via: {indirect_labels}")
for c in result2["indirect_connections"]:
    print(f"     - {c['entity_name']} / {c['label']}: relevance={c['relevance_score']:.2f}")
    assert c["is_direct"] == False, "Expected indirect flag"

# ── 11. Fetch analyzed news ────────────────────────────────────────
print("\nSTEP 11: Fetch analyzed news for Nvidia")
r = client.get(f"/api/entities/{nvidia_id}/news")
assert r.status_code == 200
news = r.json()
print(f"  ✓ {len(news)} news items found")
if news:
    print(f"  ✓ First item: '{news[0]['news_item']['title'][:60]}...'")

# ── 12. Fetch alerts ───────────────────────────────────────────────
print("\nSTEP 12: Fetch alerts for Nvidia")
r = client.get(f"/api/entities/{nvidia_id}/alerts")
assert r.status_code == 200
alerts = r.json()
print(f"  ✓ {len(alerts)} alerts found")
for a in alerts:
    print(f"     [{a['severity']}] {a['title'][:80]}...")

# ── 13. Mark alert as read ─────────────────────────────────────────
if alerts:
    print(f"\nSTEP 13: Mark alert as read")
    r = client.patch(f"/api/alerts/{alerts[0]['id']}/read")
    assert r.status_code == 200
    print(f"  ✓ Alert marked as read")

# ── 14. Delete entity (cleanup) ────────────────────────────────────
print(f"\nSTEP 14: Cleanup — delete entities")
r = client.delete(f"/api/entities/{nvidia_id}")
assert r.status_code == 204
r = client.delete(f"/api/entities/{tsmc_id}")
assert r.status_code == 204
print(f"  ✓ Entities deleted")

# ── Summary ───────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("ALL TESTS PASSED ✓")
print("=" * 60)
