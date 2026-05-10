import redis
import json
import time

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

class SessionManager:
    def __init__(self, redis_client, session_ttl=1800):
        self.r = redis_client
        self.session_ttl = session_ttl

    def create_session(self, user_id):
        session_id = f"session:{user_id}:{time.time()}"
        self.r.hset(session_id, mapping={
            'user_id': user_id,
            'created_at': time.time(),
            'last_activity': time.time(),
            'cart': json.dumps([])
        })
        self.r.expire(session_id, self.session_ttl)
        self.r.zadd(f"user_sessions:{user_id}", {session_id: time.time()})
        # Max 5 sessions actives
        sessions = self.r.zrevrange(f"user_sessions:{user_id}", 0, -1)
        if len(sessions) > 5:
            oldest = sessions[-1]
            self.r.delete(oldest)
            self.r.zrem(f"user_sessions:{user_id}", oldest)
        return session_id

    def update_activity(self, session_id):
        if self.r.exists(session_id):
            self.r.hset(session_id, 'last_activity', time.time())
            self.r.expire(session_id, self.session_ttl)
            return True
        return False

    def add_to_cart(self, session_id, product_id, quantity):
        session = self.r.hgetall(session_id)
        if not session:
            return False
        cart = json.loads(session.get('cart', '[]'))
        cart.append({
            'product_id': product_id,
            'quantity': quantity,
            'added_at': time.time()
        })
        self.r.hset(session_id, 'cart', json.dumps(cart))
        self.update_activity(session_id)
        return True

    def get_cart(self, session_id):
        session = self.r.hgetall(session_id)
        if not session:
            return None
        return json.loads(session.get('cart', '[]'))

    def destroy_session(self, session_id):
        user_id = self.r.hget(session_id, 'user_id')
        self.r.delete(session_id)
        if user_id:
            self.r.zrem(f"user_sessions:{user_id}", session_id)
        return True

if __name__ == '__main__':
    sm = SessionManager(r)

    # Test création session
    print("=== Test create_session ===")
    sid = sm.create_session('user42')
    print(f"Session créée : {sid}")
    print(f"TTL : {r.ttl(sid)} secondes")

    # Test ajout au panier
    print("\n=== Test add_to_cart ===")
    sm.add_to_cart(sid, 'p1001', 2)
    sm.add_to_cart(sid, 'p1002', 1)
    cart = sm.get_cart(sid)
    print(f"Panier : {cart}")

    # Test limite 5 sessions
    print("\n=== Test limite sessions ===")
    for i in range(6):
        sm.create_session('user99')
    nb = r.zcard('user_sessions:user99')
    print(f"Sessions actives pour user99 : {nb} (max 5)")

    # Test destroy
    print("\n=== Test destroy_session ===")
    sm.destroy_session(sid)
    print(f"Session existe encore : {r.exists(sid) == 1}")
