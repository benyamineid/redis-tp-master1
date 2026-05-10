import redis
import time

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

class RateLimiter:
    def __init__(self, redis_client):
        self.r = redis_client

    def sliding_window(self, key, limit, window_seconds):
        """Sliding Window : fenêtre glissante précise"""
        now = time.time()
        window_start = now - window_seconds

        # Supprimer les anciennes requêtes
        self.r.zremrangebyscore(key, 0, window_start)

        # Compter les requêtes dans la fenêtre
        count = self.r.zcard(key)

        if count < limit:
            self.r.zadd(key, {str(now): now})
            self.r.expire(key, window_seconds)
            return True
        return False

    def token_bucket(self, key, capacity, refill_rate):
        """Token Bucket : autorise les bursts"""
        bucket_key = f"bucket:{key}"
        bucket = self.r.hgetall(bucket_key)

        if not bucket:
            self.r.hset(bucket_key, mapping={
                'tokens': capacity,
                'last_refill': time.time()
            })
            tokens = capacity
        else:
            tokens = float(bucket.get('tokens', capacity))
            last_refill = float(bucket.get('last_refill', time.time()))
            time_passed = time.time() - last_refill
            tokens = min(capacity, tokens + time_passed * refill_rate)
            self.r.hset(bucket_key, 'last_refill', time.time())

        if tokens >= 1:
            self.r.hset(bucket_key, 'tokens', tokens - 1)
            self.r.expire(bucket_key, 3600)
            return True
        return False

    def multi_level_limit(self, ip, user_id, endpoint):
        """Vérifie les 3 niveaux de limite"""
        limits = [
            (f"ip:{ip}",                    100, 60),
            (f"user:{user_id}",            1000, 3600),
            (f"endpoint:{endpoint}:{ip}",    50, 60),
        ]
        for key, limit, window in limits:
            if not self.sliding_window(key, limit, window):
                return False, f"Rate limit dépassé pour {key}"
        return True, "OK"


if __name__ == '__main__':
    limiter = RateLimiter(r)

    # Test Sliding Window
    print("=== Test Sliding Window (limite: 5 req/10s) ===")
    for i in range(7):
        result = limiter.sliding_window("test:sw", 5, 10)
        status = "✅ Autorisé" if result else "❌ Bloqué"
        print(f"  Requête {i+1}: {status}")

    # Test Token Bucket
    print("\n=== Test Token Bucket (capacité: 3, refill: 1/s) ===")
    for i in range(5):
        result = limiter.token_bucket("test:tb", 3, 1)
        status = "✅ Autorisé" if result else "❌ Bloqué"
        print(f"  Requête {i+1}: {status}")

    # Test Multi-niveaux
    print("\n=== Test Multi-niveaux ===")
    ok, msg = limiter.multi_level_limit("192.168.1.1", "user42", "/api/login")
    print(f"  Résultat: {'✅' if ok else '❌'} {msg}")

    # Simuler dépassement endpoint
    print("\n=== Simulation dépassement endpoint /api/login ===")
    blocked = 0
    for i in range(55):
        ok, _ = limiter.multi_level_limit("10.0.0.1", "user99", "/api/login")
        if not ok:
            blocked += 1
    print(f"  Requêtes bloquées sur 55 : {blocked}")
