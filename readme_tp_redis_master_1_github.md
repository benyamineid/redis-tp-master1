# 🔴 TP Redis – Master 1

## 📚 Bases de données NoSQL & Systèmes Distribués

Projet réalisé dans le cadre du module **Bases de données NoSQL**.

Ce TP a pour objectif d’explorer les fonctionnalités avancées de Redis dans un contexte d’application e-commerce temps réel.

---

# 👨‍💻 Auteur

**IDISSA Benyamine**  
Master 1 SRT  
Année universitaire : 2025-2026

---

# 🎯 Objectifs du projet

L’entreprise fictive **TechStore** rencontre plusieurs problèmes de performance avec son architecture PostgreSQL classique :

- Affichage des produits populaires en temps réel
- Gestion des sessions utilisateur à grande échelle
- Recommandations personnalisées
- Rate limiting API
- Analytics et leaderboard temps réel

L’objectif de ce TP est d’utiliser **Redis** afin d’améliorer les performances et réduire la latence.

---

# 🛠️ Technologies utilisées

- Redis 7
- Python 3
- Docker
- Redis CLI
- Pytest
- PostgreSQL (contexte initial)

---

# 📂 Structure du projet

```text
redis-tp-master1/
│
├── solutions/
│   ├── ex1_products.py
│   ├── ex2_sessions.py
│   ├── ex3_recommendations.py
│   ├── ex4_ratelimit.py
│   └── ex5_leaderboard.py
│
├── tests/
│   └── test_performance.py
│
├── data/
│   └── products.json
│
├── rapport/
│   └── rapport_redis_tp_final.pdf
│
└── README.md
```

---

# ⚙️ Installation

## 1. Cloner le projet

```bash
git clone https://github.com/benyamineid/redis-tp-master1.git
cd redis-tp-master1
```

---

## 2. Lancer Redis avec Docker

```bash
docker run -d --name redis-tp -p 6379:6379 redis:7-alpine
```

---

## 3. Installer les dépendances Python

```bash
pip install redis pandas matplotlib pytest
```

---

# 🚀 Fonctionnalités implémentées

## 🏪 Exercice 1 – Catalogue Produits

### Structures Redis utilisées
- Hash
- Set
- Sorted Set

### Fonctionnalités
- Création de produits
- Gestion du stock
- Recherche par catégorie
- Indexation par prix
- Expiration automatique des promotions (TTL)

---

## 👥 Exercice 2 – Gestion de Sessions

### Structures Redis utilisées
- Hash
- TTL
- Sorted Set

### Fonctionnalités
- Sessions utilisateur
- Expiration après inactivité
- Gestion du panier
- Limitation du nombre de sessions actives

---

## 🎯 Exercice 3 – Recommandations

### Structures Redis utilisées
- Sorted Sets

### Fonctionnalités
- Notes utilisateurs
- Produits populaires
- Recommandations personnalisées
- Corrélations produit-produit

---

## 🚦 Exercice 4 – Rate Limiting

### Algorithmes implémentés
- Sliding Window
- Token Bucket

### Fonctionnalités
- Limite par IP
- Limite par utilisateur
- Limite par endpoint
- Contrôle du trafic API

---

## 🏆 Exercice 5 – Leaderboard & Analytics Temps Réel

### Structures Redis utilisées
- Sorted Sets
- Streams
- Hash

### Fonctionnalités
- Classement des vendeurs
- Top produits
- Analytics temps réel
- Consumer Groups
- Agrégations horaires

---

# 📊 Optimisations réalisées

- Utilisation des TTL pour éviter les fuites mémoire
- HINCRBY pour garantir l’atomicité des stocks
- LTRIM pour limiter la taille des logs
- Utilisation des Sorted Sets pour les classements performants
- Streams Redis pour le traitement temps réel

---

# 📈 Performances observées

| Opération | Volume testé | Temps mesuré |
|---|---|---|
| Création produits | 100 produits | < 0.5s |
| Rate limiting | 1000 requêtes | < 1s |
| Enregistrement ventes | 1000 ventes | < 2s |
| Suite complète | 33 tests | 7.11s |

---

# 🧪 Tests

Lancement des tests :

```bash
pytest tests/
```

---

# 📚 Concepts Redis utilisés

- Hash
- Set
- Sorted Set
- TTL / EXPIRE
- Streams
- Consumer Groups
- Transactions Redis
- Atomicité
- Cache temps réel

---

# ⚠️ Limites identifiées

- Données principalement stockées en RAM
- Pas de jointures complexes comme en SQL
- Token Bucket non totalement atomique sans Lua
- Pagination avancée à améliorer avec SSCAN

---

# 🌟 Perspectives d’amélioration

- Intégration de RedisJSON
- Recherche avancée avec RediSearch
- Redis Cluster pour la scalabilité
- Dashboard Grafana/Prometheus
- Scripts Lua pour renforcer l’atomicité

---

# 📄 Rapport

Le rapport complet d’analyse technique est disponible dans le dossier :

```text
rapport/
```

---

# 🔗 Dépôt GitHub

Repository officiel :

https://github.com/benyamineid/redis-tp-master1

---

# ✅ Conclusion

Ce projet a permis de mettre en pratique plusieurs concepts avancés de Redis dans un environnement proche des architectures modernes à forte charge.

Les différents exercices démontrent comment Redis peut être utilisé comme solution performante pour :

- le cache,
- la gestion temps réel,
- les recommandations,
- les analytics,
- et la scalabilité applicative.

