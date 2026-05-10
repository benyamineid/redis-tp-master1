import pytest
import redis
import time
import json

# Connexion Redis de test
r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# ─── Import des modules ───────────────────────────────────────────
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'solutions'))

from ex1_products import create_product, update_stock, get_products_by_category
from ex2_sessions import SessionManager
from ex3_recommendations import RecommendationEngine
from ex4_ratelimit import RateLimiter
from ex5_leaderboard import RealTimeAnalytics, AnalyticsConsumer


# ─── Fixture : nettoyer Redis avant chaque test ───────────────────
@pytest.fixture(autouse=True)
def clean_redis():
    r.flushdb()
    yield
    r.flushdb()


# ══════════════════════════════════════════════════════════════════
# EXERCICE 1 — Catalogue Produits
# ══════════════════════════════════════════════════════════════════

class TestCatalogueProduits:

    def test_create_product_stocke_les_champs(self):
        p = {'id': 'p001', 'name': 'Test Product', 'price': '99.99',
             'stock': '10', 'category': 'test'}
        create_product(p)
        data = r.hgetall('product:p001')
        assert data['name'] == 'Test Product'
        assert data['price'] == '99.99'
        assert data['stock'] == '10'

    def test_create_product_indexe_par_categorie(self):
        p = {'id': 'p002', 'name': 'Produit A', 'price': '50.0',
             'stock': '5', 'category': 'electronics'}
        create_product(p)
        assert 'p002' in r.smembers('category:electronics')

    def test_create_product_indexe_par_prix(self):
        p = {'id': 'p003', 'name': 'Produit B', 'price': '150.0',
             'stock': '5', 'category': 'electronics'}
        create_product(p)
        assert r.zscore('products_by_price', 'p003') == 150.0

    def test_create_product_promotion_ttl(self):
        p = {'id': 'p004', 'name': 'Promo', 'price': '10.0',
             'stock': '5', 'category': 'promo', 'promotion': '1'}
        create_product(p)
        ttl = r.ttl('product:p004')
        assert 86390 <= ttl <= 86400

    def test_update_stock_decremente(self):
        p = {'id': 'p005', 'name': 'Stock Test', 'price': '10.0',
             'stock': '20', 'category': 'test'}
        create_product(p)
        result = update_stock('p005', -5)
        assert result is True
        assert r.hget('product:p005', 'stock') == '15'

    def test_update_stock_refuse_negatif(self):
        p = {'id': 'p006', 'name': 'Stock Negatif', 'price': '10.0',
             'stock': '3', 'category': 'test'}
        create_product(p)
        result = update_stock('p006', -10)
        assert result is False
        assert r.hget('product:p006', 'stock') == '3'  # inchangé

    def test_update_stock_produit_inexistant(self):
        result = update_stock('p999', -1)
        assert result is False

    def test_get_products_by_category_pagination(self):
        for i in range(5):
            create_product({'id': f'px00{i}', 'name': f'P{i}',
                           'price': '10.0', 'stock': '5', 'category': 'pagtest'})
        result = get_products_by_category('pagtest', offset=0, limit=3)
        assert result['total'] == 5
        assert len(result['products']) == 3

    def test_performance_create_100_produits(self):
        start = time.time()
        for i in range(100):
            create_product({'id': f'perf{i}', 'name': f'Produit {i}',
                           'price': str(i * 10), 'stock': '100', 'category': 'perf'})
        elapsed = time.time() - start
        assert elapsed < 2.0, f"Trop lent : {elapsed:.2f}s"
        print(f"\n  ⚡ 100 produits créés en {elapsed:.3f}s")


# ══════════════════════════════════════════════════════════════════
# EXERCICE 2 — Sessions
# ══════════════════════════════════════════════════════════════════

class TestSessions:

    def setup_method(self):
        self.sm = SessionManager(r, session_ttl=1800)

    def test_create_session_existe_dans_redis(self):
        sid = self.sm.create_session('u1')
        assert r.exists(sid) == 1

    def test_create_session_ttl_correct(self):
        sid = self.sm.create_session('u1')
        ttl = r.ttl(sid)
        assert 1790 <= ttl <= 1800

    def test_create_session_contient_user_id(self):
        sid = self.sm.create_session('u2')
        assert r.hget(sid, 'user_id') == 'u2'

    def test_add_to_cart_ajoute_produit(self):
        sid = self.sm.create_session('u3')
        self.sm.add_to_cart(sid, 'p1001', 2)
        cart = self.sm.get_cart(sid)
        assert len(cart) == 1
        assert cart[0]['product_id'] == 'p1001'
        assert cart[0]['quantity'] == 2

    def test_add_to_cart_multiple_produits(self):
        sid = self.sm.create_session('u4')
        self.sm.add_to_cart(sid, 'p1001', 1)
        self.sm.add_to_cart(sid, 'p1002', 3)
        cart = self.sm.get_cart(sid)
        assert len(cart) == 2

    def test_limite_5_sessions_par_user(self):
        for _ in range(7):
            self.sm.create_session('u_limit')
        count = r.zcard('user_sessions:u_limit')
        assert count <= 5

    def test_destroy_session_supprime_cle(self):
        sid = self.sm.create_session('u5')
        self.sm.destroy_session(sid)
        assert r.exists(sid) == 0

    def test_update_activity_renouvelle_ttl(self):
        sid = self.sm.create_session('u6')
        time.sleep(1)
        self.sm.update_activity(sid)
        ttl = r.ttl(sid)
        assert ttl >= 1799


# ══════════════════════════════════════════════════════════════════
# EXERCICE 3 — Recommandations
# ══════════════════════════════════════════════════════════════════

class TestRecommandations:

    def setup_method(self):
        self.engine = RecommendationEngine(r)

    def test_add_rating_stocke_note(self):
        self.engine.add_user_rating('u1', 'p1', 5)
        score = r.zscore('user_ratings:u1', 'p1')
        assert score == 5.0

    def test_get_top_products_ordre_decroissant(self):
        self.engine.add_user_rating('u1', 'p1', 5)
        self.engine.add_user_rating('u1', 'p2', 3)
        self.engine.add_user_rating('u2', 'p3', 4)
        top = self.engine.get_top_products(3)
        scores = [s for _, s in top]
        assert scores == sorted(scores, reverse=True)

    def test_recommandations_exclut_produits_notes(self):
        self.engine.add_user_rating('u1', 'p1', 5)
        self.engine.add_user_rating('u1', 'p2', 3)
        self.engine.add_user_rating('u2', 'p3', 4)
        recs = self.engine.get_recommendations('u1')
        rec_ids = [pid for pid, _ in recs]
        assert 'p1' not in rec_ids
        assert 'p2' not in rec_ids

    def test_correlations_mises_a_jour(self):
        self.engine.add_user_rating('u1', 'p1', 5)
        self.engine.add_user_rating('u1', 'p2', 4)
        corr = r.zscore('correlation:p1', 'p2')
        assert corr is not None and corr >= 1


# ══════════════════════════════════════════════════════════════════
# EXERCICE 4 — Rate Limiting
# ══════════════════════════════════════════════════════════════════

class TestRateLimiting:

    def setup_method(self):
        self.limiter = RateLimiter(r)

    def test_sliding_window_autorise_dans_limite(self):
        for i in range(5):
            assert self.limiter.sliding_window('sw_test', 5, 60) is True

    def test_sliding_window_bloque_au_dela_limite(self):
        for _ in range(5):
            self.limiter.sliding_window('sw_block', 5, 60)
        assert self.limiter.sliding_window('sw_block', 5, 60) is False

    def test_token_bucket_autorise_dans_capacite(self):
        for i in range(3):
            assert self.limiter.token_bucket('tb_test', 3, 1) is True

    def test_token_bucket_bloque_bucket_vide(self):
        for _ in range(3):
            self.limiter.token_bucket('tb_block', 3, 1)
        assert self.limiter.token_bucket('tb_block', 3, 1) is False

    def test_multi_level_autorise_requete_normale(self):
        ok, msg = self.limiter.multi_level_limit('1.2.3.4', 'u1', '/api/products')
        assert ok is True
        assert msg == 'OK'

    def test_multi_level_bloque_depassement_endpoint(self):
        for _ in range(50):
            self.limiter.multi_level_limit('5.5.5.5', 'u2', '/api/login')
        ok, msg = self.limiter.multi_level_limit('5.5.5.5', 'u2', '/api/login')
        assert ok is False
        assert 'Rate limit' in msg

    def test_performance_1000_requetes(self):
        start = time.time()
        for i in range(1000):
            self.limiter.sliding_window(f'perf:{i % 10}', 500, 60)
        elapsed = time.time() - start
        assert elapsed < 3.0
        print(f"\n  ⚡ 1000 checks en {elapsed:.3f}s")


# ══════════════════════════════════════════════════════════════════
# EXERCICE 5 — Leaderboard & Streams
# ══════════════════════════════════════════════════════════════════

class TestLeaderboard:

    def setup_method(self):
        self.analytics = RealTimeAnalytics(r)

    def test_record_sale_alimente_stream(self):
        self.analytics.record_sale('s1', 'p1', 100.0, 2)
        length = r.xlen('sales_stream')
        assert length >= 1

    def test_leaderboard_ordre_correct(self):
        self.analytics.record_sale('seller_A', 'p1', 500.0, 10)
        self.analytics.record_sale('seller_B', 'p1', 200.0, 5)
        top = self.analytics.get_top_sellers(2)
        assert top[0][0] == 'seller_A'
        assert top[1][0] == 'seller_B'

    def test_stats_horaires_incrementent(self):
        self.analytics.record_sale('s1', 'p1', 100.0, 3)
        self.analytics.record_sale('s2', 'p1', 100.0, 7)
        stats = dict(self.analytics.get_hourly_stats())
        assert int(stats.get('p1', 0)) == 10

    def test_consumer_group_traite_evenements(self):
        self.analytics.record_sale('s1', 'p1', 100.0, 1)
        self.analytics.record_sale('s2', 'p2', 200.0, 2)
        consumer = AnalyticsConsumer(r, group_name='test_group')
        processed = consumer.process_events('worker_test')
        assert processed >= 2

    def test_performance_1000_ventes(self):
        start = time.time()
        for i in range(1000):
            self.analytics.record_sale(f'seller_{i%5}', f'p{i%10}',
                                       float(i * 10), i % 20 + 1)
        elapsed = time.time() - start
        assert elapsed < 5.0
        print(f"\n  ⚡ 1000 ventes enregistrées en {elapsed:.3f}s")
