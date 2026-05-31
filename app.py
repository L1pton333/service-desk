from flask import Flask, render_template, request, jsonify, redirect, url_for
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-for-csrf'

DATABASE = 'tickets.db'


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            client_name TEXT NOT NULL,
            priority TEXT DEFAULT 'Средний',
            status TEXT DEFAULT 'Новая',
            created_date TEXT NOT NULL,
            updated_date TEXT
        )
    ''')

    cursor.execute("SELECT COUNT(*) FROM tickets")
    count = cursor.fetchone()[0]

    if count == 0:
        test_tickets = [
            ('Не работает принтер', 'Принтер не печатает отчеты, выдает ошибку', 'Бухгалтерия', 'Высокий', 'В работе',
             datetime.now().isoformat(), None),
            ('Ошибка в 1С', 'При формировании отчета вылетает ошибка', 'Отдел продаж', 'Высокий', 'Новая',
             datetime.now().isoformat(), None),
            ('Замена картриджа', 'В принтере закончился тонер, требуется замена', 'Администрация', 'Низкий', 'Закрыта',
             datetime.now().isoformat(), None),
            ('Настройка почты', 'Помогите настроить Outlook на новом компьютере', 'HR отдел', 'Средний', 'В работе',
             datetime.now().isoformat(), None),
            ('Сбой в CRM', 'Не загружаются контрагенты', 'Отдел продаж', 'Высокий', 'Новая', datetime.now().isoformat(),
             None),
            ('Обновление Windows', 'Нужно обновить Windows на 5 компьютерах', 'Бухгалтерия', 'Средний', 'Закрыта',
             datetime.now().isoformat(), None),
        ]
        cursor.executemany('''
            INSERT INTO tickets (title, description, client_name, priority, status, created_date, updated_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', test_tickets)

    conn.commit()
    conn.close()
    print("База данных инициализирована")


@app.route('/')
def index():
    conn = get_db()
    tickets = conn.execute('SELECT * FROM tickets ORDER BY id DESC').fetchall()
    conn.close()

    new_count = sum(1 for t in tickets if t['status'] == 'Новая')
    work_count = sum(1 for t in tickets if t['status'] == 'В работе')
    closed_count = sum(1 for t in tickets if t['status'] == 'Закрыта')

    return render_template('index.html',
                           tickets=tickets[:5],
                           total=len(tickets),
                           new=new_count,
                           work=work_count,
                           closed=closed_count)


@app.route('/tickets')
def tickets_list():
    conn = get_db()
    tickets = conn.execute('SELECT * FROM tickets ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('tickets.html', tickets=tickets)


@app.route('/ticket/<int:ticket_id>')
def view_ticket(ticket_id):
    conn = get_db()
    ticket = conn.execute('SELECT * FROM tickets WHERE id = ?', (ticket_id,)).fetchone()
    conn.close()
    if ticket is None:
        return "Заявка не найдена", 404
    return render_template('ticket.html', ticket=ticket)


@app.route('/create_ticket', methods=['GET', 'POST'])
def create_ticket():
    if request.method == 'POST':
        title = request.form['title']
        description = request.form['description']
        client_name = request.form['client_name']
        priority = request.form['priority']

        conn = get_db()
        conn.execute('''
            INSERT INTO tickets (title, description, client_name, priority, status, created_date)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, description, client_name, priority, 'Новая', datetime.now().isoformat()))
        conn.commit()
        conn.close()

        return redirect(url_for('tickets_list'))

    return render_template('create_ticket.html')


@app.route('/update_status/<int:ticket_id>', methods=['POST'])
def update_status(ticket_id):
    new_status = request.form['status']
    conn = get_db()
    conn.execute('''
        UPDATE tickets SET status = ?, updated_date = ?
        WHERE id = ?
    ''', (new_status, datetime.now().isoformat(), ticket_id))
    conn.commit()
    conn.close()
    return redirect(url_for('view_ticket', ticket_id=ticket_id))


@app.route('/delete_ticket/<int:ticket_id>', methods=['POST'])
def delete_ticket(ticket_id):
    conn = get_db()
    conn.execute('DELETE FROM tickets WHERE id = ?', (ticket_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('tickets_list'))


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/api/tickets')
def api_tickets():
    conn = get_db()
    tickets = conn.execute('SELECT * FROM tickets ORDER BY id DESC').fetchall()
    conn.close()
    return jsonify([dict(ticket) for ticket in tickets])


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)