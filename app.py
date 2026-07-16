# pyrefly: ignore [missing-import]
from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
# pyrefly: ignore [missing-import]
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, TextAreaField, SubmitField, SelectField
from wtforms.validators import DataRequired
from flask_wtf.file import FileField, FileAllowed
from werkzeug.utils import secure_filename  # pyrefly: ignore[missing-import]
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = 'super_secret_key'  # Change this to a random secret in production
app.config['UPLOAD_FOLDER'] = 'static/uploads'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg'}

# Create Database
def init_db():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            location TEXT,
            price INTEGER,
            description TEXT,
            image TEXT,
            property_type TEXT,
            owner_id INTEGER,
            map_link TEXT,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            full_name TEXT,
            phone TEXT,
            email TEXT,
            state TEXT,
            city TEXT,
            address TEXT,
            profile_pic TEXT,
            role TEXT DEFAULT 'user'
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS saved_properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            property_id INTEGER,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(property_id) REFERENCES properties(id),
            UNIQUE(user_id, property_id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            property_id INTEGER,
            user_full_name TEXT,
            email_id TEXT,
            phone_number TEXT,
            property_name TEXT,
            booking_date DATETIME DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(property_id) REFERENCES properties(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS property_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            property_id INTEGER,
            image TEXT,
            FOREIGN KEY(property_id) REFERENCES properties(id)
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contact_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            subject TEXT,
            message TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        conn = sqlite3.connect('properties.db')
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
        user_data = cursor.fetchone()
        conn.close()
        if user_data:
             user = {
                'username': user_data[1],
                'full_name': user_data[3],
                'email': user_data[5],
                'role': user_data[10] if len(user_data) > 10 else 'user'
             }
    return dict(current_user=user)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

def user_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or session.get('role') != 'user':
            flash('User access required.', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function


# Forms
class PropertyForm(FlaskForm):
    title = StringField('Property Title', validators=[DataRequired()])
    location = StringField('Location', validators=[DataRequired()])
    type = SelectField('Property Type', choices=[('House', 'House'), ('Land', 'Land'), ('Apartment', 'Apartment'), ('Commercial', 'Commercial')], validators=[DataRequired()])
    price = IntegerField('Price', validators=[DataRequired()])
    description = TextAreaField('Description', validators=[DataRequired()])
    map_link = StringField('Google Map Link')
    image = FileField('Main Property Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Publish Property')


# Routes
@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    location_query = request.args.get('location', '')
    type_query = request.args.get('type', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')

    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    # Base query
    query = """
        SELECT p.*, (CASE WHEN sp.id IS NOT NULL THEN 1 ELSE 0 END) as is_saved
        FROM properties p
        LEFT JOIN saved_properties sp ON p.id = sp.property_id AND sp.user_id = ?
        WHERE 1=1
    """
    params = [session['user_id']]

    # Add filter if location exists
    if location_query:
        query += " AND p.location LIKE ?"
        params.append(f'%{location_query}%')

    if type_query:
        query += " AND p.property_type = ?"
        params.append(type_query)
        
    if min_price:
        query += " AND p.price >= ?"
        params.append(float(min_price))
        
    if max_price:
        query += " AND p.price <= ?"
        params.append(float(max_price))

    cursor.execute(query, tuple(params))
    properties = cursor.fetchall()
    conn.close()
    return render_template('index.html', properties=properties)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        subject = request.form.get('subject')
        message = request.form.get('message')

        conn = sqlite3.connect('properties.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO contact_messages (name, email, subject, message) VALUES (?, ?, ?, ?)",
                       (name, email, subject, message))
        conn.commit()
        conn.close()

        flash('Your message has been sent successfully!')
        return redirect(url_for('contact'))
        
    return render_template('contact.html')

@app.route('/admin/messages')
@admin_required
def admin_messages():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contact_messages ORDER BY created_at DESC")
    messages = cursor.fetchall()
    
    cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = cursor.fetchone()
    conn.close()
    
    user_data = {
        'username': user[1],
        'full_name': user[3] if user[3] else 'Admin',
        'email': user[5] if user[5] else '',
    }
    
    return render_template('admin_messages.html', messages=messages, user=user_data)

@app.route('/admin/bookings')
@admin_required
def admin_bookings():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT b.id, b.user_full_name, b.email_id, b.phone_number, b.property_name, p.location, b.booking_date, b.status, b.property_id
        FROM bookings b
        LEFT JOIN properties p ON b.property_id = p.id
        ORDER BY b.booking_date DESC
    """)
    rows = cursor.fetchall()
    bookings = []
    for r in rows:
        bookings.append({
            'id': r[0],
            'user_full_name': r[1] if r[1] else 'N/A',
            'email_id': r[2] if r[2] else 'N/A',
            'phone_number': r[3] if r[3] else 'N/A',
            'property_name': r[4] if r[4] else 'N/A',
            'property_location': r[5] if r[5] else 'N/A',
            'booking_date': r[6],
            'status': r[7],
            'property_id': r[8]
        })
    
    cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = cursor.fetchone()
    conn.close()
    
    user_data = {
        'username': user[1],
        'full_name': user[3] if user[3] else 'Admin',
        'email': user[5] if user[5] else '',
    }
    
    return render_template('admin_bookings.html', bookings=bookings, user=user_data)

@app.route('/admin/bookings/approve/<int:booking_id>')
@admin_required
def approve_booking(booking_id):
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE bookings SET status='Approved' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()
    flash('Booking request approved successfully!', 'success')
    return redirect(url_for('admin_bookings'))

@app.route('/admin/bookings/reject/<int:booking_id>')
@admin_required
def reject_booking(booking_id):
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("UPDATE bookings SET status='Rejected' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()
    flash('Booking request has been rejected.', 'danger')
    return redirect(url_for('admin_bookings'))

@app.route('/details/<int:id>')
def details(id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM properties WHERE id=?", (id,))
    property_data = cursor.fetchone()
    
    if property_data is None:
        conn.close()
        return "Property not found", 404
        
    cursor.execute("SELECT * FROM property_images WHERE property_id=?", (id,))
    additional_images = cursor.fetchall()
    
    # Check if saved
    cursor.execute("SELECT 1 FROM saved_properties WHERE user_id=? AND property_id=?", (session['user_id'], id))
    is_saved = cursor.fetchone() is not None
    
    conn.close()
    return render_template('details.html', property=property_data, additional_images=additional_images, is_saved=is_saved)

@app.route('/add', methods=['GET', 'POST'])
@admin_required
def add_property():
    form = PropertyForm()
    
    if request.method == 'GET':
        type_arg = request.args.get('type')
        if type_arg:
            form.type.data = type_arg

    if form.validate_on_submit():
        title = form.title.data
        location = form.location.data
        property_type = form.type.data
        price = form.price.data
        description = form.description.data
        map_link = form.map_link.data
        image_filename = None

        if form.image.data:
            file = form.image.data
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                if not os.path.exists(app.config['UPLOAD_FOLDER']):
                    os.makedirs(app.config['UPLOAD_FOLDER'])
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_filename = filename

        conn = sqlite3.connect('properties.db')
        cursor = conn.cursor()
        cursor.execute("INSERT INTO properties (title, location, price, description, image, property_type, owner_id, map_link) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                       (title, location, price, description, image_filename, property_type, session['user_id'], map_link))
        
        property_id = cursor.lastrowid
        
        # Multiple secondary images logic (if present in request, skipping detailed wtforms mapping to handle simple multiple file upload)
        if 'additional_images' in request.files:
            files = request.files.getlist('additional_images')
            for f in files:
                if f and allowed_file(f.filename):
                    fname = secure_filename(f.filename)
                    f.save(os.path.join(app.config['UPLOAD_FOLDER'], fname))
                    cursor.execute("INSERT INTO property_images (property_id, image) VALUES (?, ?)", (property_id, fname))
                    
        conn.commit()
        conn.close()

        return redirect(url_for('index'))

    return render_template('add_property.html', form=form)

@app.route('/edit_property/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_property(id):
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM properties WHERE id=?", (id,))
    property_data = cursor.fetchone()
    
    if not property_data:
        conn.close()
        return "Property not found", 404
        
    form = PropertyForm()
    
    if request.method == 'GET':
        form.title.data = property_data[1]
        form.location.data = property_data[2]
        form.price.data = property_data[3]
        form.description.data = property_data[4]
        if len(property_data) > 6:
             form.type.data = property_data[6]
        if len(property_data) > 8:
             form.map_link.data = property_data[8]
    
    if form.validate_on_submit():
        title = form.title.data
        location = form.location.data
        property_type = form.type.data
        price = form.price.data
        description = form.description.data
        map_link = form.map_link.data
        
        image_filename = property_data[5]
        if form.image.data:
            file = form.image.data
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                if not os.path.exists(app.config['UPLOAD_FOLDER']):
                    os.makedirs(app.config['UPLOAD_FOLDER'])
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                image_filename = filename
        
        cursor.execute("""
            UPDATE properties 
            SET title=?, location=?, price=?, description=?, image=?, property_type=?, map_link=?
            WHERE id=?
        """, (title, location, price, description, image_filename, property_type, map_link, id))
        conn.commit()
        conn.close()
        flash('Property updated successfully!')
        return redirect(url_for('details', id=id))
        
    conn.close()
    return render_template('add_property.html', form=form, is_edit=True)

@app.route('/delete_property/<int:id>')
@admin_required
def delete_property(id):
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM properties WHERE id=?", (id,))
    cursor.execute("DELETE FROM saved_properties WHERE property_id=?", (id,))
    conn.commit()
    conn.close()
    
    flash('Property removed successfully.')
    return redirect(url_for('index'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        # we will auto-generate username from email
        full_name = request.form.get('full_name', '')
        email = request.form['email']
        password = request.form['password']
        hashed_password = generate_password_hash(password)
        username = email.split('@')[0] if email else 'user'

        try:
            conn = sqlite3.connect('properties.db')
            cursor = conn.cursor()
            # Default role is 'user', but we hardcode 'admin' for a specific test email for convenience
            role = 'admin' if email == 'admin@gmail.com' else 'user'
            cursor.execute("INSERT INTO users (username, full_name, email, password, role) VALUES (?, ?, ?, ?, ?)", 
                           (username, full_name, email, hashed_password, role))
            
            user_id = cursor.lastrowid
            session['user_id'] = user_id
            session['username'] = username
            session['role'] = role
            
            conn.commit()
            conn.close()
            flash('Registration successful! Welcome.')
            if role == 'user':
                return redirect(url_for('user_dashboard'))
            return redirect(url_for('dashboard'))
        except sqlite3.IntegrityError:
            if 'conn' in locals():
                conn.close()
            flash('Email or Username already exists. Please choose another or try logging in.')
            return redirect(url_for('register'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect('properties.db')
        cursor = conn.cursor()
        # Fallback to username for old accounts without email
        cursor.execute("SELECT * FROM users WHERE email=? OR username=?", (email, email))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[10] if len(user) > 10 and user[10] else 'user'
            if session['role'] == 'user':
                return redirect(url_for('user_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.')

    return render_template('login.html')

@app.route('/save_property/<int:property_id>')
def save_property(property_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM saved_properties WHERE user_id=? AND property_id=?", 
                   (session['user_id'], property_id))
    existing = cursor.fetchone()
    
    if existing:
        cursor.execute("DELETE FROM saved_properties WHERE id=?", (existing[0],))
        flash('Property removed from favorites.')
    else:
        try:
            cursor.execute("INSERT INTO saved_properties (user_id, property_id) VALUES (?, ?)", 
                           (session['user_id'], property_id))
            flash('Property saved to favorites!')
        except sqlite3.IntegrityError:
            pass
        
    conn.commit()
    conn.close()
    return redirect(request.referrer or url_for('user_dashboard'))

@app.route('/remove_saved_property/<int:property_id>')
def remove_saved_property(property_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM saved_properties WHERE user_id=? AND property_id=?", (session['user_id'], property_id))
    conn.commit()
    conn.close()
    
    flash('Property removed from saved list.')
    return redirect(url_for('user_dashboard'))

@app.route('/book/<int:property_id>', methods=['GET', 'POST'])
@user_required
def book_property(property_id):
    if request.method == 'POST':
        user_full_name = request.form.get('user_full_name')
        email_id = request.form.get('email_id')
        phone_number = request.form.get('phone_number')

        conn = sqlite3.connect('properties.db')
        cursor = conn.cursor()
        try:
            # Get property title for name snapshot
            cursor.execute("SELECT title FROM properties WHERE id=?", (property_id,))
            prop_data = cursor.fetchone()
            property_name = prop_data[0] if prop_data else "Unknown Property"

            cursor.execute("""
                INSERT INTO bookings (user_id, property_id, user_full_name, email_id, phone_number, property_name, status)
                VALUES (?, ?, ?, ?, ?, ?, 'Pending')
            """, (session['user_id'], property_id, user_full_name, email_id, phone_number, property_name))
            
            # Optionally sync phone/full_name back to user if they were empty
            cursor.execute("SELECT full_name, phone FROM users WHERE id=?", (session['user_id'],))
            u_row = cursor.fetchone()
            if u_row:
                update_fields = {}
                if not u_row[0] and user_full_name:
                    update_fields['full_name'] = user_full_name
                if not u_row[1] and phone_number:
                    update_fields['phone'] = phone_number
                
                if update_fields:
                    set_clause = ", ".join([f"{k}=?" for k in update_fields.keys()])
                    params = list(update_fields.values()) + [session['user_id']]
                    cursor.execute(f"UPDATE users SET {set_clause} WHERE id=?", tuple(params))

            conn.commit()
            flash('Booking request submitted successfully! Status is Pending.', 'success')
        except Exception as e:
            flash(f'Failed to request booking: {str(e)}', 'danger')
        conn.close()
        return redirect(url_for('user_dashboard'))
    
    # GET method
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    # Get user profile details
    cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user_row = cursor.fetchone()
    user_data = {
        'full_name': user_row[3] if user_row and user_row[3] else '',
        'phone': user_row[4] if user_row and user_row[4] else '',
        'email': user_row[5] if user_row and user_row[5] else ''
    }
    
    # Get property details
    cursor.execute("SELECT * FROM properties WHERE id=?", (property_id,))
    property_data = cursor.fetchone()
    conn.close()
    
    if not property_data:
        return "Property not found", 404
        
    return render_template('book_property.html', property=property_data, user=user_data)

@app.route('/dashboard', methods=['GET'])
@admin_required
def dashboard():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    # Fetch properties listed by this admin
    cursor.execute("SELECT * FROM properties WHERE owner_id=?", (session['user_id'],))
    admin_properties = cursor.fetchall()
    
    # Fetch user data for the sidebar/profile info
    cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = cursor.fetchone()
    conn.close()
    
    user_data = {
        'username': user[1],
        'full_name': user[3] if user[3] else 'Admin',
        'email': user[5] if user[5] else '',
    }
    
    return render_template('admin_dashboard.html', properties=admin_properties, user=user_data)

@app.route('/user_dashboard', methods=['GET', 'POST'])
@user_required
def user_dashboard():
    conn = sqlite3.connect('properties.db')
    cursor = conn.cursor()
    
    if request.method == 'POST':
        full_name = request.form['full_name']
        phone = request.form['phone']
        email = request.form['email']
        state = request.form['state']
        city = request.form['city']
        address = request.form['address']
        
        # Assume simple password update logic if passed
        new_password = request.form.get('password')
        password_update_sql = ""
        params = [full_name, phone, email, state, city, address]
        
        profile_pic = None
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                if not os.path.exists(app.config['UPLOAD_FOLDER']):
                    os.makedirs(app.config['UPLOAD_FOLDER'])
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                profile_pic = filename

        if new_password:
            hashed = generate_password_hash(new_password)
            password_update_sql = ", password=?"
            params.append(hashed)

        if profile_pic:
             params.append(profile_pic)
             params.append(session['user_id'])
             cursor.execute(f"UPDATE users SET full_name=?, phone=?, email=?, state=?, city=?, address=? {password_update_sql}, profile_pic=? WHERE id=?", tuple(params))
        else:
             params.append(session['user_id'])
             cursor.execute(f"UPDATE users SET full_name=?, phone=?, email=?, state=?, city=?, address=? {password_update_sql} WHERE id=?", tuple(params))
            
        conn.commit()
        flash('Profile updated successfully!')
        
    cursor.execute("SELECT * FROM users WHERE id=?", (session['user_id'],))
    user = cursor.fetchone()
    
    # Get user bookings
    cursor.execute("""
        SELECT b.id, b.booking_date, b.status, p.title, p.image, p.price, p.id
        FROM bookings b
        JOIN properties p ON b.property_id = p.id
        WHERE b.user_id = ?
    """, (session['user_id'],))
    bookings_data = cursor.fetchall()
    
    bookings = []
    for row in bookings_data:
        bookings.append({
            'booking_id': row[0],
            'date': row[1],
            'status': row[2],
            'property_title': row[3],
            'image': row[4],
            'price': row[5],
            'property_id': row[6]
        })

    # Get saved properties
    cursor.execute("""
        SELECT p.* FROM properties p
        JOIN saved_properties s ON p.id = s.property_id
        WHERE s.user_id = ?
    """, (session['user_id'],))
    saved_data = cursor.fetchall()
    
    saved_properties = []
    for row in saved_data:
        saved_properties.append({
            'id': row[0],
            'title': row[1],
            'price': row[3],
            'image': row[5]
        })
        
    conn.close()
    
    user_data = {
        'username': user[1],
        'full_name': user[3] if user[3] else 'Update Name',
        'phone': user[4] if user[4] else 'Update Phone',
        'email': user[5] if user[5] else 'No Email',
        'state': user[6],
        'city': user[7],
        'address': user[8],
        'profile_pic': user[9] if len(user) > 9 else None
    }
    
    return render_template('dashboard.html', user=user_data, bookings=bookings, saved_properties=saved_properties)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
