import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)

# Pajak/Admin Fee (Contoh: 1% atau 1000 rupiah)
PAJAK_PERSEN = 0.01 

def init_db():
    conn = sqlite3.connect('fidz_store.db')
    c = conn.cursor()
    # Tabel User: username dan saldo bersih
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (username TEXT PRIMARY KEY, balance INTEGER DEFAULT 0)''')
    conn.commit()
    conn.close()

# --- FITUR 1: DEPOSIT (OTOMATIS DARI QRIS) ---
@app.route('/webhook/qris', methods=['POST'])
def qris_webhook():
    data = request.json
    username = data.get('username')
    amount_raw = data.get('amount') # Nominal yang dibayar buyer
    
    # Hitung Pajak
    potongan = int(amount_raw * PAJAK_PERSEN)
    amount_net = amount_raw - potongan
    
    conn = sqlite3.connect('fidz_store.db')
    c = conn.cursor()
    c.execute("INSERT OR IGNORE INTO users (username, balance) VALUES (?, 0)", (username,))
    c.execute("UPDATE users SET balance = balance + ? WHERE username = ?", (amount_net, username))
    conn.commit()
    conn.close()
    
    return jsonify({
        "status": "success",
        "msg": f"Deposit masuk! Potongan pajak: Rp{potongan}. Saldo bersih: Rp{amount_net}"
    })

# --- FITUR 2: CEK SALDO ---
@app.route('/wallet/<username>', methods=['GET'])
def cek_wallet(username):
    conn = sqlite3.connect('fidz_store.db')
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE username = ?", (username,))
    res = c.fetchone()
    conn.close()
    if res:
        return jsonify({"username": username, "total_saldo": res[0]})
    return jsonify({"error": "User tidak ditemukan"}), 404

# --- FITUR 3: WITHDRAW (TARIK SALDO) ---
@app.route('/withdraw', methods=['POST'])
def withdraw():
    data = request.json
    username = data.get('username')
    amount_tarik = data.get('amount')
    
    conn = sqlite3.connect('fidz_store.db')
    c = conn.cursor()
    c.execute("SELECT balance FROM users WHERE username = ?", (username,))
    res = c.fetchone()
    
    if res and res[0] >= amount_tarik:
        # Kurangi saldo
        c.execute("UPDATE users SET balance = balance - ? WHERE username = ?", (amount_tarik, username))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "msg": f"Berhasil tarik Rp{amount_tarik}. Sisa saldo aman!"})
    
    conn.close()
    return jsonify({"status": "failed", "msg": "Saldo kagak cukup, kerja lagi bos!"}), 400

if __name__ == '__main__':
    init_db()
    print("Sistem Fidz Store Pay Jalan di Port 8080...")
    app.run(host='0.0.0.0', port=8080)

