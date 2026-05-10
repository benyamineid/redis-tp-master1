import redis
import time

r = redis.Redis(host='localhost', port=6379, decode_responses=True)

# ─────────────────────────────────────────
def create_product(product_dict):
    pid = product_dict['id']
    r.hset(f'product:{pid}', mapping=product_dict)
    r.sadd(f'category:{product_dict["category"]}', pid)
    r.zadd('products_by_price', {pid: float(product_dict['price'])})
    if product_dict.get('promotion'):
        r.expire(f'product:{pid}', 86400)
    return True

# ─────────────────────────────────────────
def update_stock(product_id, quantity):
    current = r.hget(f'product:{product_id}', 'stock')
    if current is None:
        print(f"❌ Produit {product_id} introuvable")
        return False
    new_stock = int(current) + quantity
    if new_stock < 0:
        print(f"❌ Stock insuffisant (actuel: {current})")
        return False
    r.hset(f'product:{product_id}', 'stock', new_stock)
    r.lpush(f'stock_log:{product_id}', f'{time.time()}:{quantity}')
    r.ltrim(f'stock_log:{product_id}', 0, 99)
    return True

# ─────────────────────────────────────────
def get_products_by_category(category, offset=0, limit=10):
    ids = list(r.smembers(f'category:{category}'))
    paginated = ids[offset:offset + limit]
    products = [r.hgetall(f'product:{pid}') for pid in paginated]
    return {'total': len(ids), 'products': [p for p in products if p]}

# ─────────────────────────────────────────
if __name__ == '__main__':
    # Test create_product
    print("=== Test create_product ===")
    p = {'id': 'p2001', 'name': 'MacBook Pro', 'price': '2499.99',
         'stock': '20', 'category': 'computers'}
    create_product(p)
    print("Produit créé :", r.hgetall('product:p2001'))

    # Test update_stock
    print("\n=== Test update_stock ===")
    update_stock('p2001', -5)
    print("Stock après -5 :", r.hget('product:p2001', 'stock'))
    update_stock('p2001', -100)  # doit échouer

    # Test get_products_by_category
    print("\n=== Test get_products_by_category ===")
    result = get_products_by_category('electronics')
    print(f"Total: {result['total']} produits")
    for prod in result['products']:
        print(f"  - {prod.get('name')} | stock: {prod.get('stock')}")
