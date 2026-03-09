import sqlite3
from typing import List, Dict
from datetime import datetime
import os

class PortfolioDatabase:
    def __init__(self, db_path: str = "portfolio.db"):
        self.db_path = os.path.join(os.path.dirname(__file__), db_path)
        self.init_db()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                qty INTEGER NOT NULL,
                avg_price REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                qty INTEGER NOT NULL,
                price REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cash_balance (
                id INTEGER PRIMARY KEY,
                balance REAL NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('SELECT COUNT(*) FROM cash_balance')
        if cursor.fetchone()[0] == 0:
            cursor.execute('INSERT INTO cash_balance (id, balance) VALUES (1, 1000000)')
        
        conn.commit()
        conn.close()
    
    def get_positions(self) -> List[Dict]:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT symbol, SUM(qty) as total_qty, 
                   SUM(qty * avg_price) / SUM(qty) as avg_price
            FROM positions
            GROUP BY symbol
            HAVING total_qty > 0
        ''')
        
        positions = []
        for row in cursor.fetchall():
            positions.append({
                'symbol': row[0],
                'qty': int(row[1]),
                'avgPrice': round(row[2], 2)
            })
        
        conn.close()
        return positions
    
    def add_position(self, symbol: str, qty: int, price: float, side: str):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        actual_qty = qty if side == 'BUY' else -qty
        
        cursor.execute('''
            INSERT INTO positions (symbol, qty, avg_price)
            VALUES (?, ?, ?)
        ''', (symbol, actual_qty, price))
        
        conn.commit()
        conn.close()
    
    def place_order(self, order_id: str, symbol: str, side: str, qty: int, price: float) -> Dict:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        total_value = qty * price
        
        if side == 'BUY':
            cursor.execute('SELECT balance FROM cash_balance WHERE id = 1')
            balance = cursor.fetchone()[0]
            
            if balance < total_value:
                conn.close()
                return {'status': 'REJECTED', 'reason': 'Insufficient funds'}
        
        cursor.execute('''
            INSERT INTO orders (order_id, symbol, side, qty, price, status)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (order_id, symbol, side, qty, price, 'EXECUTED'))
        
        if side == 'BUY':
            cursor.execute('UPDATE cash_balance SET balance = balance - ? WHERE id = 1', (total_value,))
        else:
            cursor.execute('UPDATE cash_balance SET balance = balance + ? WHERE id = 1', (total_value,))
        
        conn.commit()
        conn.close()
        
        return {'status': 'EXECUTED', 'order_id': order_id}
    
    def get_cash_balance(self) -> float:
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT balance FROM cash_balance WHERE id = 1')
        balance = cursor.fetchone()[0]
        
        conn.close()
        return round(balance, 2)
