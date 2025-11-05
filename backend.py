from flask import Flask, request, jsonify
import sqlite3
import sys
import os

# 设置输出中文
if sys.version_info.major == 3:
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 设置数据库路径（适配 Railway）
DATABASE = os.path.join(os.path.dirname(__file__), 'contacts.db')

app = Flask(__name__)
app.config['JSON_AS_ASCII'] = False  # JSON 不转义中文

@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response

# 处理 OPTIONS 预检请求
@app.route('/', methods=['OPTIONS'])
@app.route('/api/contacts', methods=['OPTIONS'])
@app.route('/api/contacts/<int:contact_id>', methods=['OPTIONS'])
def options_response(contact_id=None):
    return '', 200

# 初始化数据库
def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            address TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # 插入初始数据
    c.execute("SELECT COUNT(*) FROM contacts")
    if c.fetchone()[0] == 0:
        sample_data = [
            ('张三', '13800138000', 'zhangsan@email.com', '北京市朝阳区'),
            ('李四', '13900139000', 'lisi@email.com', '上海市浦东新区'),
            ('王五', '13600136000', 'wangwu@email.com', '广州市天河区')
        ]
        c.executemany(
            'INSERT INTO contacts (name, phone, email, address) VALUES (?, ?, ?, ?)',
            sample_data
        )

    conn.commit()
    conn.close()

# 数据库连接
def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# 返回 index.html 页面
@app.route('/')
def index():
    try:
        with open('index.html', 'r', encoding='utf-8') as f:
            html_content = f.read()
        return html_content, 200, {'Content-Type': 'text/html; charset=utf-8'}
    except FileNotFoundError:
        return '''
            <h2>index.html 未找到</h2>
            请将 index.html 和 app.py 放在同一目录下。
        '''

@app.route('/api')
def api_home():
    return jsonify({
        'message': '通讯录 API',
        'endpoints': {
            '获取所有联系人': 'GET /api/contacts',
            '添加联系人': 'POST /api/contacts',
            '修改联系人': 'PUT /api/contacts/<id>',
            '删除联系人': 'DELETE /api/contacts/<id>'
        }
    })

# 获取联系人
@app.route('/api/contacts', methods=['GET'])
def get_contacts():
    conn = get_db_connection()
    data = conn.execute(
        'SELECT * FROM contacts ORDER BY created_at DESC'
    ).fetchall()
    conn.close()

    return jsonify({
        'success': True,
        'data': [dict(row) for row in data]
    })

# 添加联系人
@app.route('/api/contacts', methods=['POST'])
def add_contact():
    data = request.get_json()
    if not data.get('name') or not data.get('phone'):
        return jsonify({'success': False, 'error': '姓名和电话为必填项'}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        'INSERT INTO contacts (name, phone, email, address) VALUES (?, ?, ?, ?)',
        (data['name'], data['phone'], data.get('email'), data.get('address'))
    )
    new_id = cur.lastrowid
    conn.commit()
    new_data = conn.execute('SELECT * FROM contacts WHERE id=?', (new_id,)).fetchone()
    conn.close()

    return jsonify({'success': True, 'data': dict(new_data)}), 201

# 修改联系人
@app.route('/api/contacts/<int:contact_id>', methods=['PUT'])
def update_contact(contact_id):
    data = request.get_json()
    conn = get_db_connection()

    exists = conn.execute('SELECT * FROM contacts WHERE id=?', (contact_id,)).fetchone()
    if not exists:
        return jsonify({'success': False, 'error': '联系人不存在'}), 404

    conn.execute(
        'UPDATE contacts SET name=?, phone=?, email=?, address=? WHERE id=?',
        (data['name'], data['phone'], data.get('email'), data.get('address'), contact_id)
    )
    conn.commit()
    updated = conn.execute('SELECT * FROM contacts WHERE id=?', (contact_id,)).fetchone()
    conn.close()

    return jsonify({'success': True, 'data': dict(updated)})

# 删除联系人
@app.route('/api/contacts/<int:contact_id>', methods=['DELETE'])
def delete_contact(contact_id):
    conn = get_db_connection()
    exists = conn.execute('SELECT * FROM contacts WHERE id=?', (contact_id,)).fetchone()
    if not exists:
        return jsonify({'success': False, 'error': '联系人不存在'}), 404

    conn.execute('DELETE FROM contacts WHERE id=?', (contact_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True, 'message': '联系人删除成功'})

if __name__ == '__main__':
    init_db()
    print("🚀 通讯录服务启动：http://localhost:5000")
    print("🌐 前端页面：http://localhost:5000/")
    app.run(debug=False, host='0.0.0.0', port=5000)
