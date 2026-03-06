from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gestor_pedidos.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    price = db.Column(db.Float, nullable=False)

    def __repr__(self):
        return f'<Product {self.name}>'

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    address = db.Column(db.String(120), nullable=True)

    def __repr__(self):
        return f'<Client {self.name}>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)
    client = db.relationship('Client', backref=db.backref('orders', lazy=True))
    order_type = db.Column(db.String(20), nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)
    total_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    created_at = db.Column(db.DateTime, default=db.func.now())

    def __repr__(self):
        return f'<Order {self.id}>'

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    product = db.relationship('Product')
    order = db.relationship('Order', backref=db.backref('items', lazy=True))

    def __repr__(self):
        return f'<OrderItem {self.id}>'

# ORDERS ENDPOINTS
@app.route('/orders', methods=['POST'])
def create_order():
    try:
        data = request.get_json()
        
        # Valida��es
        if not data:
            return jsonify({'message': 'No data provided'}), 400
        
        required_fields = ['client_id', 'order_type', 'payment_method', 'items']
        for field in required_fields:
            if field not in data:
                return jsonify({'message': f"Missing required field: {field}"}), 400
        
        client_id = data['client_id']
        order_type = data['order_type']
        payment_method = data['payment_method']
        items = data['items']
        
        # Valida tipo de pedido
        if order_type not in ['retirada', 'entrega']:
            return jsonify({'message': 'order_type must be "retirada" or "entrega"'}), 400
        
        # Valida se cliente existe
        client = Client.query.get(client_id)
        if not client:
            return jsonify({'message': f"Client with ID {client_id} not found"}), 404
        
        # Valida se endere�o existe para entrega
        if order_type == 'entrega' and not client.address:
            return jsonify({'message': 'Client address is required for delivery orders'}), 400
        
        # Valida items
        if not items or len(items) == 0:
            return jsonify({'message': 'Order must have at least one item'}), 400
        
        # Calcula total e valida produtos
        total_price = 0
        for item in items:
            if 'product_id' not in item or 'quantity' not in item:
                return jsonify({'message': 'Each item must have product_id and quantity'}), 400
            
            if item['quantity'] <= 0:
                return jsonify({'message': 'Quantity must be greater than 0'}), 400
            
            product = Product.query.get(item['product_id'])
            if not product:
                return jsonify({'message': f"Product with ID {item['product_id']} not found"}), 404
            total_price += product.price * item['quantity']
        
        # Cria pedido
        new_order = Order(
            client_id=client_id, 
            order_type=order_type, 
            payment_method=payment_method, 
            total_price=total_price
        )
        db.session.add(new_order)
        db.session.flush()
        
        # Adiciona items
        for item in items:
            order_item = OrderItem(
                order_id=new_order.id, 
                product_id=item['product_id'], 
                quantity=item['quantity']
            )
            db.session.add(order_item)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Order created successfully!', 
            'order_id': new_order.id
        }), 201
        
    except IntegrityError as e:
        db.session.rollback()
        return jsonify({'message': 'Database integrity error', 'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/orders', methods=['GET'])
def get_orders():
    try:
        orders = Order.query.all()
        orders_data = []
        
        for order in orders:
            client = Client.query.get(order.client_id)
            items = OrderItem.query.filter_by(order_id=order.id).all()
            items_data = []
            
            for item in items:
                product = Product.query.get(item.product_id)
                items_data.append({
                    'product_id': item.product_id,
                    'product_name': product.name if product else 'Unknown',
                    'quantity': item.quantity,
                    'price': product.price if product else 0
                })
            
            # Estrutura consistente com o model Flutter
            orders_data.append({
                'id': order.id,
                'client_id': order.client_id,
                'client': {
                    'id': client.id,
                    'name': client.name,
                    'phone': client.phone,
                    'address': client.address
                } if client else None,
                'order_type': order.order_type,
                'payment_method': order.payment_method,
                'total_price': order.total_price,
                'status': order.status,
                'created_at': order.created_at.isoformat(),
                'items': items_data
            })
        
        return jsonify(orders_data), 200
        
    except Exception as e:
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/orders/<int:order_id>', methods=['GET'])
def get_order(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        client = Client.query.get(order.client_id)
        items = OrderItem.query.filter_by(order_id=order.id).all()
        items_data = []
        
        for item in items:
            product = Product.query.get(item.product_id)
            items_data.append({
                'product_id': item.product_id,
                'product_name': product.name if product else 'Unknown',
                'quantity': item.quantity,
                'price': product.price if product else 0
            })
        
        return jsonify({
            'id': order.id,
            'client_id': order.client_id,
            'client': {
                'id': client.id,
                'name': client.name,
                'phone': client.phone,
                'address': client.address
            } if client else None,
            'order_type': order.order_type,
            'payment_method': order.payment_method,
            'total_price': order.total_price,
            'status': order.status,
            'created_at': order.created_at.isoformat(),
            'items': items_data
        }), 200
        
    except Exception as e:
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/orders/<int:order_id>/status', methods=['PUT'])
def update_order_status(order_id):
    try:
        order = Order.query.get_or_404(order_id)
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({'message': 'Status is required'}), 400
        
        new_status = data.get('status')
        valid_statuses = ['pending', 'preparing', 'ready', 'delivered', 'cancelled']
        
        if new_status not in valid_statuses:
            return jsonify({
                'message': 'Invalid status provided.',
                'valid_statuses': valid_statuses
            }), 400
        
        order.status = new_status
        db.session.commit()
        
        return jsonify({
            'message': f"Order {order_id} status updated to {new_status}!"
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

# PRODUCTS ENDPOINTS
@app.route('/products', methods=['GET'])
def get_products():
    try:
        products = Product.query.all()
        return jsonify([{
            'id': product.id,
            'name': product.name,
            'price': product.price
        } for product in products]), 200
    except Exception as e:
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/products', methods=['POST'])
def add_product():
    try:
        data = request.get_json()
        
        if not data or 'name' not in data or 'price' not in data:
            return jsonify({'message': 'Name and price are required'}), 400
        
        if data['price'] <= 0:
            return jsonify({'message': 'Price must be greater than 0'}), 400
        
        new_product = Product(name=data['name'], price=data['price'])
        db.session.add(new_product)
        db.session.commit()
        
        return jsonify({
            'message': 'Product added successfully!',
            'id': new_product.id
        }), 201
        
    except IntegrityError:
        db.session.rollback()
        return jsonify({'message': 'Product with this name already exists'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/products/<int:product_id>', methods=['PUT'])
def update_product(product_id):
    try:
        product = Product.query.get_or_404(product_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'message': 'No data provided'}), 400
        
        if 'name' in data:
            product.name = data['name']
        if 'price' in data:
            if data['price'] <= 0:
                return jsonify({'message': 'Price must be greater than 0'}), 400
            product.price = data['price']
        
        db.session.commit()
        return jsonify({'message': 'Product updated successfully!'}), 200
        
    except IntegrityError:
        db.session.rollback()
        return jsonify({'message': 'Product with this name already exists'}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/products/<int:product_id>', methods=['DELETE'])
def delete_product(product_id):
    try:
        product = Product.query.get_or_404(product_id)
        db.session.delete(product)
        db.session.commit()
        return jsonify({'message': 'Product deleted successfully!'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

# CLIENTS ENDPOINTS
@app.route('/clients', methods=['GET'])
def get_clients():
    try:
        clients = Client.query.all()
        return jsonify([{
            'id': client.id,
            'name': client.name,
            'phone': client.phone,
            'address': client.address
        } for client in clients]), 200
    except Exception as e:
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/clients', methods=['POST'])
def add_client():
    try:
        data = request.get_json()
        
        if not data or 'name' not in data:
            return jsonify({'message': 'Name is required'}), 400
        
        new_client = Client(
            name=data['name'],
            phone=data.get('phone'),
            address=data.get('address')
        )
        db.session.add(new_client)
        db.session.commit()
        
        return jsonify({
            'message': 'Client added successfully!',
            'id': new_client.id
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/clients/<int:client_id>', methods=['PUT'])
def update_client(client_id):
    try:
        client = Client.query.get_or_404(client_id)
        data = request.get_json()
        
        if not data:
            return jsonify({'message': 'No data provided'}), 400
        
        client.name = data.get('name', client.name)
        client.phone = data.get('phone', client.phone)
        client.address = data.get('address', client.address)
        
        db.session.commit()
        return jsonify({'message': 'Client updated successfully!'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/clients/<int:client_id>', methods=['DELETE'])
def delete_client(client_id):
    try:
        client = Client.query.get_or_404(client_id)
        db.session.delete(client)
        db.session.commit()
        return jsonify({'message': 'Client deleted successfully!'}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'message': 'An error occurred', 'error': str(e)}), 500

@app.route('/')
def hello_world():
    return jsonify({'message': 'Gestor de Pedidos API', 'status': 'running'}), 200

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0')