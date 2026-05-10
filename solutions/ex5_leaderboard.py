import redis
import time

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

class RealTimeAnalytics:
    def __init__(self, redis_client):
        self.r = redis_client

    def record_sale(self, seller_id, product_id, amount, quantity):
        """Enregistre une vente dans le stream et met à jour les stats"""

        # 1. Stream temps réel
        self.r.xadd('sales_stream', {
            'seller_id': seller_id,
            'product_id': product_id,
            'amount': amount,
            'quantity': quantity,
            'timestamp': time.time()
        })

        # 2. Leaderboard vendeurs
        current = self.r.zscore('seller_leaderboard', seller_id) or 0
        new_score = current + (float(amount) * 100 + float(quantity))
        self.r.zadd('seller_leaderboard', {seller_id: new_score})

        # 3. Stats horaires
        hour = time.strftime('%Y%m%d%H')
        self.r.hincrby(f'sales_hourly:{hour}', product_id, int(quantity))
        self.r.expire(f'sales_hourly:{hour}', 86400)

    def get_top_sellers(self, limit=5):
        """Top vendeurs avec leurs scores"""
        return self.r.zrevrange('seller_leaderboard', 0, limit - 1, withscores=True)

    def get_hourly_stats(self):
        """Top produits vendus cette heure"""
        hour = time.strftime('%Y%m%d%H')
        stats = self.r.hgetall(f'sales_hourly:{hour}')
        sorted_stats = sorted(stats.items(), key=lambda x: int(x[1]), reverse=True)
        return sorted_stats[:10]

    def get_stream_history(self, count=5):
        """Derniers événements du stream"""
        events = self.r.xrevrange('sales_stream', count=count)
        return events


class AnalyticsConsumer:
    """Consumer Group pour traitement asynchrone"""
    def __init__(self, redis_client, group_name='analytics_group'):
        self.r = redis_client
        self.group_name = group_name
        try:
            self.r.xgroup_create('sales_stream', group_name, id='0', mkstream=True)
            print(f"  Groupe '{group_name}' créé ✅")
        except:
            print(f"  Groupe '{group_name}' existe déjà ✅")

    def process_events(self, consumer_name, batch_size=10):
        """Traite les événements par lots"""
        events = self.r.xreadgroup(
            self.group_name,
            consumer_name,
            {'sales_stream': '>'},
            count=batch_size,
            block=1000
        )
        if not events:
            return 0
        processed = 0
        for stream, messages in events:
            for message_id, data in messages:
                self.r.xack('sales_stream', self.group_name, message_id)
                processed += 1
        return processed


if __name__ == '__main__':
    analytics = RealTimeAnalytics(r)

    # Simuler des ventes
    print("=== Enregistrement des ventes ===")
    ventes = [
        ('seller_A', 'p1001', 1299.99, 3),
        ('seller_B', 'p1002', 999.99,  5),
        ('seller_A', 'p2001', 2499.99, 2),
        ('seller_C', 'p1001', 1299.99, 7),
        ('seller_B', 'p2001', 2499.99, 1),
        ('seller_C', 'p1002', 999.99,  4),
        ('seller_A', 'p1001', 1299.99, 1),
    ]
    for seller, product, amount, qty in ventes:
        analytics.record_sale(seller, product, amount, qty)
    print(f"  {len(ventes)} ventes enregistrées ✅")

    # Top vendeurs
    print("\n=== 🏆 Leaderboard Vendeurs ===")
    for seller, score in analytics.get_top_sellers():
        print(f"  {seller} → score: {score:,.0f}")

    # Stats horaires
    print("\n=== 📊 Top Produits (cette heure) ===")
    for product, qty in analytics.get_hourly_stats():
        print(f"  {product} → {qty} unités vendues")

    # Historique stream
    print("\n=== 📡 Derniers événements Stream ===")
    for event_id, data in analytics.get_stream_history(3):
        print(f"  [{event_id}] {data['seller_id']} vendu {data['quantity']}x {data['product_id']}")

    # Consumer Group
    print("\n=== ⚙️ Consumer Group ===")
    consumer = AnalyticsConsumer(r)
    processed = consumer.process_events('worker_1')
    print(f"  Événements traités : {processed}")
