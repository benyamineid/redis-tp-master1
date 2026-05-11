# 🔴 TP Redis — TechStore

> **Plateforme e-commerce temps réel avec Redis**  
> Master 1 NoSQL | 2025-2026 | Durée : 4 heures

---

## 📋 Description

Ce TP implémente les fonctionnalités critiques de la plateforme **TechStore** en utilisant **Redis** comme couche de données hautes performances. Il couvre 5 exercices progressifs allant du stockage de produits jusqu'au traitement d'événements temps réel via Redis Streams.

---

## 🗂️ Structure du projet

```
redis-tp-master1/
├── solutions/
│   ├── ex1_products.py          # Catalogue produits (Hash, Set, Sorted Set)
│   ├── ex2_sessions.py          # Gestion de sessions (Hash + TTL)
│   ├── ex3_recommendations.py   # Moteur de recommandations (Sorted Sets)
│   ├── ex4_ratelimit.py         # Rate limiting (Sliding Window + Token Bucket)
│   └── ex5_leaderboard.py       # Leaderboard & Analytics (Streams)
└── tests/
    └── test_performance.py      # Suite de 33 tests pytest
```

---

## ⚙️ Prérequis

| Outil | Version |
|-------|---------|
| Python | 3.8+ |
| Redis | 7.x (via Docker) |
| pip | 24+ |

---

## 🚀 Installation

### 1. Lancer Redis avec Docker

```bash
docker run -d --name redis-tp -p 6379:6379 redis:alpine
```

### 2. Installer les dépendances Python

```bash
pip install redis pytest
```

### 3. Vérifier la connexion Redis

```bash
docker exec -it redis-tp redis-cli PING
# → PONG
```

---

## 📦 Exercices

### Exercice 1 — Catalogue Produits

**Structures Redis :** `Hash` · `Set` · `Sorted Set`

| Fonction | Description |
|----------|-------------|
| `create_product(product_dict)` | Crée un produit avec indexation multi-structures |
| `update_stock(product_id, quantity)` | Met à jour le stock (refuse les valeurs négatives) |
| `get_products_by_category(category, offset, limit)` | Liste paginée des produits par catégorie |

**Commandes Redis clés :**
```bash
HSET product:p1001 id p1001 name "iPhone 15 Pro" price 1299.99 stock 50 category electronics
HGETALL product:p1001
HINCRBY product:p1001 stock -1
SADD category:electronics p1001
ZADD products_by_price 1299.99 p1001
EXPIRE product:p1001 86400   # Promotion 24h
TTL product:p1001             # → 86392
```

---

### Exercice 2 — Gestion de Sessions

**Structures Redis :** `Hash` · `TTL` · `Sorted Set`

| Fonction | Description |
|----------|-------------|
| `create_session(user_id)` | Crée une session avec TTL 30 min, max 5 par user |
| `add_to_cart(session_id, product_id, quantity)` | Ajoute un produit au panier (JSON) |
| `update_activity(session_id)` | Renouvelle le TTL (sliding expiration) |
| `destroy_session(session_id)` | Supprime la session et nettoie l'index |

**Points clés :**
- TTL automatique de **1800 secondes** (30 minutes)
- Maximum **5 sessions actives** par utilisateur
- Panier sérialisé en **JSON** dans un champ Hash

---

### Exercice 3 — Moteur de Recommandations

**Structures Redis :** `Sorted Sets` (multiples)

**Formule de score :**
```
score_final = popularité × 0.6 + similarité × 0.4
```

| Clé Redis | Rôle |
|-----------|------|
| `user_ratings:{user_id}` | Notes de l'utilisateur (score = étoiles) |
| `product_ratings` | Scores moyens de tous les produits |
| `correlation:{product_id}` | Co-occurrences produit-produit |
| `product_views` | Compteur de consultations |

**Résultats obtenus :**
```
Top produits : p1001 (4.50) > p2001 (4.00) > p1002 (3.50)
Reco user1   : p2001 → score 3.20
Reco user3   : p1001 → score 3.50
```

---

### Exercice 4 — Rate Limiting

**Structures Redis :** `Sorted Set` (Sliding Window) · `Hash` (Token Bucket)

#### Sliding Window
```python
# Limite précise : X requêtes par fenêtre de N secondes
limiter.sliding_window("ip:192.168.1.1", limit=5, window_seconds=10)
```

#### Token Bucket
```python
# Autorise les bursts : capacité C, rechargement R tokens/seconde
limiter.token_bucket("user:42", capacity=3, refill_rate=1)
```

#### Multi-niveaux
```python
# Vérifie 3 niveaux en cascade : IP + user + endpoint
limiter.multi_level_limit(ip, user_id, endpoint)
```

**Résultats :**
```
Sliding Window (5 req/10s) : req 1-5 ✅ | req 6-7 ❌
Token Bucket (capacité 3)  : req 1-3 ✅ | req 4-5 ❌
```

---

### Exercice 5 — Leaderboard & Streams

**Structures Redis :** `Sorted Set` · `Streams` · `Hash`

| Composant | Structure | Description |
|-----------|-----------|-------------|
| Leaderboard vendeurs | `Sorted Set` | Score = montant × 100 + quantité |
| Journal des ventes | `Stream` (XADD) | Append-only, temps réel |
| Stats horaires | `Hash` | Agrégation par heure, TTL 24h |
| Consumer Group | `XREADGROUP` | Traitement parallèle sans doublon |

**Résultats :**
```
🏆 seller_A → 510,003 pts
🥈 seller_B → 350,004 pts
🥉 seller_C → 230,009 pts

📦 p1001 → 11 unités | p1002 → 9 unités | p2001 → 3 unités
⚙️  Consumer Group : 7 événements traités
```

---

## 🧪 Tests

### Lancer la suite complète

```bash
cd redis-tp-master1
python -m pytest tests/test_performance.py -v
```

### Résultats

```
platform win32 -- Python 3.8.2, pytest-8.3.5
collected 33 items

TestCatalogueProduits::test_create_product_stocke_les_champs     PASSED
TestCatalogueProduits::test_create_product_indexe_par_categorie  PASSED
TestCatalogueProduits::test_create_product_indexe_par_prix       PASSED
TestCatalogueProduits::test_create_product_promotion_ttl         PASSED
TestCatalogueProduits::test_update_stock_decremente              PASSED
TestCatalogueProduits::test_update_stock_refuse_negatif          PASSED
TestCatalogueProduits::test_update_stock_produit_inexistant      PASSED
TestCatalogueProduits::test_get_products_by_category_pagination  PASSED
TestSessions::test_create_session_existe_dans_redis              PASSED
TestSessions::test_create_session_ttl_correct                    PASSED
TestSessions::test_create_session_contient_user_id               PASSED
TestSessions::test_add_to_cart_ajoute_produit                    PASSED
TestSessions::test_add_to_cart_multiple_produits                 PASSED
TestSessions::test_limite_5_sessions_par_user                    PASSED
TestSessions::test_destroy_session_supprime_cle                  PASSED
TestSessions::test_update_activity_renouvelle_ttl                PASSED
TestRecommandations::test_add_rating_stocke_note                 PASSED
TestRecommandations::test_get_top_products_ordre_decroissant     PASSED
TestRecommandations::test_recommandations_exclut_produits_notes  PASSED
TestRecommandations::test_correlations_mises_a_jour              PASSED
TestRateLimiting::test_sliding_window_autorise_dans_limite       PASSED
TestRateLimiting::test_sliding_window_bloque_au_dela_limite      PASSED
TestRateLimiting::test_token_bucket_autorise_dans_capacite       PASSED
TestRateLimiting::test_token_bucket_bloque_bucket_vide           PASSED
TestRateLimiting::test_multi_level_autorise_requete_normale      PASSED
TestRateLimiting::test_multi_level_bloque_depassement_endpoint   PASSED
TestRateLimiting::test_performance_1000_requetes                 PASSED
TestLeaderboard::test_record_sale_alimente_stream                PASSED
TestLeaderboard::test_leaderboard_ordre_correct                  PASSED
TestLeaderboard::test_stats_horaires_incrementent                PASSED
TestLeaderboard::test_consumer_group_traite_evenements           PASSED
TestLeaderboard::test_performance_1000_ventes                    PASSED

================================ 33 passed in 7.11s ================================
```

### Seuils de performance validés

| Opération | Volume | Résultat | Seuil |
|-----------|--------|----------|-------|
| Création produits | 100 | < 0.5s | ✅ < 2s |
| Vérifications rate limit | 1 000 | < 1s | ✅ < 3s |
| Enregistrement ventes | 1 000 | < 2s | ✅ < 5s |

---

## 🏗️ Choix d'Architecture

| Besoin | Structure choisie | Pourquoi pas String/List ? |
|--------|-------------------|---------------------------|
| Stocker un produit | `Hash` | Champs nommés, HINCRBY atomique |
| Index par catégorie | `Set` | Pas de doublons, SMEMBERS O(N) |
| Tri par prix | `Sorted Set` | ZRANGEBYSCORE en O(log N) |
| Session utilisateur | `Hash + TTL` | Expiration automatique Redis |
| Classement vendeurs | `Sorted Set` | ZADD/ZREVRANGE en O(log N) |
| Journal d'événements | `Stream` | Append-only, Consumer Groups |
| Rate limiting précis | `Sorted Set` | Score = timestamp, ZREMRANGEBYSCORE |

---

## 🔧 Configuration Redis recommandée

```conf
# redis.conf — Configuration TechStore
maxmemory 2gb
maxmemory-policy allkeys-lru    # Éviction LRU si mémoire pleine

# Persistance hybride
save 900 1                       # RDB snapshot toutes les 15min
appendonly yes                   # AOF activé
appendfsync everysec             # Sync toutes les secondes (compromis)
```

---

## 📚 Références

- [Documentation Redis officielle](https://redis.io/docs/)
- [Redis Data Types](https://redis.io/docs/data-types/)
- [Redis Streams Guide](https://redis.io/docs/data-types/streams/)
- [Redis Rate Limiting Patterns](https://redis.io/learn/develop/dotnet/aspnetcore/rate-limiting/sliding-window)

---

*TP réalisé avec Redis 7.x · Python 3.8 · pytest 8.3.5*
