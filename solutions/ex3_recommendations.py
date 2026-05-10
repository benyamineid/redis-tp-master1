import redis
import time

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

class RecommendationEngine:
    def __init__(self, redis_client):
        self.r = redis_client

    def add_user_rating(self, user_id, product_id, rating):
        """Ajoute une note utilisateur (1-5 étoiles)"""
        self.r.zadd(f"user_ratings:{user_id}", {product_id: rating})
        # Moyenne glissante des notes du produit
        existing = self.r.zscore("product_ratings", product_id) or 0
        count = self.r.zcard("product_ratings")
        new_score = (existing + rating) / 2 if existing else rating
        self.r.zadd("product_ratings", {product_id: new_score})
        self._update_correlations(user_id, product_id)

    def record_view(self, product_id):
        """Enregistre une consultation produit"""
        self.r.zincrby("product_views", 1, product_id)

    def get_recommendations(self, user_id, limit=5):
        """Génère des recommandations personnalisées"""
        # Produits déjà notés par l'utilisateur
        rated_products = set(self.r.zrange(f"user_ratings:{user_id}", 0, -1))

        # Top produits populaires
        popular = self.r.zrevrange("product_ratings", 0, 19)

        recommendations = {}
        for product in popular:
            if product in rated_products:
                continue
            pop_score = self.r.zscore("product_ratings", product) or 0
            sim_score = self._calculate_similarity(user_id, product)
            recommendations[product] = pop_score * 0.6 + sim_score * 0.4

        sorted_recs = sorted(recommendations.items(), key=lambda x: x[1], reverse=True)
        return sorted_recs[:limit]

    def _update_correlations(self, user_id, product_id):
        """Met à jour les co-occurrences produit-produit"""
        user_products = self.r.zrange(f"user_ratings:{user_id}", 0, -1)
        for other in user_products:
            if other != product_id:
                self.r.zincrby(f"correlation:{product_id}", 1, other)
                self.r.zincrby(f"correlation:{other}", 1, product_id)

    def _calculate_similarity(self, user_id, product_id):
        """Score de similarité basé sur les corrélations"""
        rated = self.r.zrange(f"user_ratings:{user_id}", 0, -1)
        score = 0
        for rated_product in rated:
            corr = self.r.zscore(f"correlation:{product_id}", rated_product) or 0
            score += corr
        return score

    def get_top_products(self, limit=5):
        """Retourne les produits les mieux notés"""
        return self.r.zrevrange("product_ratings", 0, limit - 1, withscores=True)

if __name__ == '__main__':
    engine = RecommendationEngine(r)

    # Simuler des notes utilisateurs
    print("=== Ajout de notes ===")
    engine.add_user_rating('user1', 'p1001', 5)
    engine.add_user_rating('user1', 'p1002', 3)
    engine.add_user_rating('user2', 'p1001', 4)
    engine.add_user_rating('user2', 'p2001', 5)
    engine.add_user_rating('user3', 'p1002', 4)
    engine.add_user_rating('user3', 'p2001', 3)
    print("Notes ajoutées ✅")

    # Simuler des consultations
    print("\n=== Enregistrement des vues ===")
    for _ in range(10): engine.record_view('p1001')
    for _ in range(5):  engine.record_view('p1002')
    for _ in range(8):  engine.record_view('p2001')
    print("Vues enregistrées ✅")

    # Top produits
    print("\n=== Top produits ===")
    top = engine.get_top_products()
    for product, score in top:
        print(f"  {product} → score: {score:.2f}")

    # Recommandations personnalisées
    print("\n=== Recommandations pour user1 ===")
    recs = engine.get_recommendations('user1')
    if recs:
        for product, score in recs:
            print(f"  {product} → score: {score:.2f}")
    else:
        print("  Aucune recommandation (tous les produits déjà notés)")

    print("\n=== Recommandations pour user3 ===")
    recs = engine.get_recommendations('user3')
    if recs:
        for product, score in recs:
            print(f"  {product} → score: {score:.2f}")
    else:
        print("  Aucune recommandation")
